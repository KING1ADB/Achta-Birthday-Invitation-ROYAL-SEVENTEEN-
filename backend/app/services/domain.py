"""Business rules: invitations, RSVP, plus-ones, guests, wishlist and settings."""

from __future__ import annotations

import hmac
import uuid
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core import constants as C
from app.core.config import Settings
from app.core.errors import INVITATION_UNAVAILABLE, AppError, not_found
from app.schemas.requests import GuestCreate, GuestUpdate, RsvpRequest, WishItemCreate, WishItemUpdate
from app.security.tokens import TokenService
from app.services.event import EventInfo, event_info, parse_aware
from app.services.excel_store import ExcelStore
from app.services.models import Data, Guest, RsvpEntry, WishItem
from app.services.stats import compute_stats, guest_attendees, status_breakdown
from app.utils.text import (
    PhoneError,
    clean_text,
    iso,
    normalize_phone,
    split_plus_one_marker,
    utc_now,
    whatsapp_digits,
)

OPEN_DEDUP_SECONDS = 60
SAMPLE_NAME = "Sophia Example"


class EventService:
    def __init__(self, store: ExcelStore, tokens: TokenService, settings: Settings):
        self.store = store
        self.tokens = tokens
        self.settings = settings
        self._request_cache: OrderedDict[str, str] = OrderedDict()

    # =========================================================== helpers
    def _now(self) -> datetime:
        return utc_now()

    def _find_by_token(self, data: Data, token: str) -> Guest | None:
        if not self.tokens.looks_valid(token):
            return None
        digest = self.tokens.hash(token)
        for g in data.guests:
            if g.token_hash and hmac.compare_digest(g.token_hash, digest):
                return g
        return None

    def _resolve(self, data: Data, token: str) -> tuple[Guest, EventInfo]:
        g = self._find_by_token(data, token)
        if g is None or not g.is_active:
            raise AppError(404, "invitation_unavailable", INVITATION_UNAVAILABLE)
        info = event_info(data.settings)
        if info.link_expiry and self._now() > info.link_expiry and not g.is_test:
            raise AppError(410, "invitation_expired", "This invitation link has expired. Thank you for being part of the celebration.")
        if not info.published and not g.is_test:
            raise AppError(403, "invitation_not_published", "This invitation is not available yet. Please try again a little later.")
        return g, info

    def _rsvp_open(self, info: EventInfo) -> bool:
        return info.rsvp_deadline is None or self._now() <= info.rsvp_deadline

    def link_for_guest(self, g: Guest) -> str | None:
        token = self.tokens.decrypt(g.link_encrypted)
        return self.tokens.link_for(token) if token else None

    @staticmethod
    def _fill_template(template: str, values: dict[str, str]) -> str:
        out = template
        for key, value in values.items():
            out = out.replace("{" + key + "}", value)
        return out

    def whatsapp_message(self, data: Data, g: Guest, link: str) -> str:
        info = event_info(data.settings)
        template = data.settings.get("WhatsApp_Template") or C.DEFAULT_WHATSAPP_TEMPLATE
        return self._fill_template(
            template,
            {
                "guest_name": g.display_name,
                "invitation_link": link,
                "event_date": info.date_display,
                "event_time": info.time_display,
                "celebrant_name": info.celebrant_name,
                "venue": info.venue,
                "age_ordinal": info.age_ordinal,
            },
        )

    @staticmethod
    def whatsapp_url(phone: str, message: str) -> str:
        digits = whatsapp_digits(phone)
        base = f"https://wa.me/{digits}" if digits else "https://wa.me/"
        return f"{base}?text={quote(message, safe='')}"

    def _titles(self, data: Data) -> list[str]:
        return event_info(data.settings).titles

    def _validate_title(self, data: Data, title: str) -> str:
        title = clean_text(title, 20)
        if not title:
            return ""
        for allowed in self._titles(data):
            if allowed.lower() == title.lower():
                return allowed
        raise AppError(422, "invalid_title", f"“{title}” is not an allowed title. Allowed: {', '.join(self._titles(data))}.")

    def _phone(self, data: Data, raw: str) -> str:
        try:
            return normalize_phone(raw, data.settings.get("Default_Country_Code", "237"))
        except PhoneError as exc:
            raise AppError(422, "invalid_phone", str(exc)) from exc

    def _record_history(self, data: Data, g: Guest, prev_r: str, prev_p: str, source: str, request_id: str) -> None:
        if prev_r == g.rsvp_status and prev_p == g.plus_one_status:
            return
        data.history.append(
            RsvpEntry(
                response_id=data.next_response_id(),
                guest_id=g.guest_id,
                guest_name=g.display_name,
                previous_rsvp=prev_r,
                new_rsvp=g.rsvp_status,
                previous_plus_one=prev_p,
                new_plus_one=g.plus_one_status,
                timestamp=self._now(),
                source=source,
                request_id=request_id,
            )
        )

    # =========================================================== public: invitation
    def public_invitation(self, token: str) -> dict:
        with self.store.view() as data:
            g, info = self._resolve(data, token)
            s = data.settings
            portrait = bool(s.get("Celebrant_Photo")) and (self.settings.uploads_dir / s["Celebrant_Photo"]).is_file()
            return {
                "guest": self._public_guest(g),
                "event": {
                    "celebrant_name": info.celebrant_name,
                    "age": info.age,
                    "age_ordinal": info.age_ordinal,
                    "title": info.title,
                    "subtitle": info.subtitle,
                    "start_iso": info.start.isoformat(),
                    "timezone": info.timezone,
                    "date_display": info.date_display,
                    "time_display": info.time_display,
                    "venue": info.venue,
                    "venue_name": info.venue_name,
                    "venue_detail": info.venue_detail,
                    "dress_code": info.dress_code,
                    "dress_code_description": s.get("Dress_Code_Description", ""),
                    "directions_url": info.directions_url,
                    "contact_information": s.get("Contact_Information", ""),
                    "has_portrait": portrait,
                    "website_title": s.get("Website_Title", ""),
                },
                "texts": {
                    "exclusive": self._fill_template(s.get("Invitation_Exclusive_Text", ""), {"guest_name": g.display_name}),
                    "exclusive_template": s.get("Invitation_Exclusive_Text", ""),
                    "message": s.get("Invitation_Message", ""),
                    "rsvp_question": s.get("RSVP_Question", ""),
                    "rsvp_yes": s.get("RSVP_Yes_Message", ""),
                    "rsvp_no": s.get("RSVP_No_Message", ""),
                    "plus_one_question": s.get("Plus_One_Question", ""),
                    "countdown_complete": s.get("Countdown_Completion_Message", ""),
                },
                "rsvp": {"open": self._rsvp_open(info), "deadline_iso": info.rsvp_deadline.isoformat() if info.rsvp_deadline else None},
                "server_time": iso(self._now()),
            }

    @staticmethod
    def _public_guest(g: Guest) -> dict:
        return {
            "title": g.title,
            "full_name": g.full_name,
            "display_name": g.display_name,
            "plus_one_allowed": g.plus_one_allowed,
            "rsvp_status": g.rsvp_status,
            "plus_one_status": g.plus_one_status,
            "plus_one_name": g.plus_one_name,
            "is_test": g.is_test,
        }

    def portrait_path(self, token: str | None):
        with self.store.view() as data:
            if token is not None:
                self._resolve(data, token)
            name = data.settings.get("Celebrant_Photo", "")
        path = self.settings.uploads_dir / name if name else None
        if not path or not path.is_file():
            raise not_found()
        return path

    def record_open(self, token: str) -> None:
        with self.store.view() as data:
            g, _ = self._resolve(data, token)
            now = self._now()
            if g.last_opened_at and (now - g.last_opened_at).total_seconds() < OPEN_DEDUP_SECONDS:
                return
        with self.store.transaction() as data:
            g, _ = self._resolve(data, token)
            now = self._now()
            if g.last_opened_at and (now - g.last_opened_at).total_seconds() < OPEN_DEDUP_SECONDS:
                self.store.skip_save()
                return
            g.first_opened_at = g.first_opened_at or now
            g.last_opened_at = now
            g.open_count += 1

    # =========================================================== public: RSVP
    def _remember_request(self, request_id: str, guest_id: str) -> None:
        self._request_cache[request_id] = guest_id
        self._request_cache.move_to_end(request_id)
        while len(self._request_cache) > 10000:
            self._request_cache.popitem(last=False)

    def _rsvp_result(self, data: Data, g: Guest, replayed: bool, changed: bool) -> dict:
        s = data.settings
        message = s.get("RSVP_Yes_Message", "") if g.rsvp_status == C.RSVP_CONFIRMED else s.get("RSVP_No_Message", "") if g.rsvp_status == C.RSVP_DECLINED else ""
        return {
            "guest": self._public_guest(g),
            "message": message,
            "replayed": replayed,
            "changed": changed,
            "saved": True,
        }

    def submit_rsvp(self, token: str, body: RsvpRequest, source: str = C.SOURCE_INVITATION) -> dict:
        with self.store.transaction() as data:
            g, info = self._resolve(data, token)

            # ---- idempotency ------------------------------------------------------
            owner = self._request_cache.get(body.request_id)
            if owner is None and any(h.request_id == body.request_id for h in data.history):
                owner = next(h.guest_id for h in data.history if h.request_id == body.request_id)
            if owner is not None:
                self.store.skip_save()
                if owner != g.guest_id:
                    raise AppError(409, "duplicate_request", "This request was already processed.")
                return self._rsvp_result(data, g, replayed=True, changed=False)

            if not self._rsvp_open(info):
                raise AppError(403, "rsvp_closed", "The RSVP deadline has passed. Please contact the host directly if your plans have changed.")
            if body.response is None and body.plus_one is None:
                raise AppError(422, "empty_rsvp", "Please choose a response.")
            if body.plus_one is not None and not g.plus_one_allowed:
                raise AppError(422, "plus_one_not_permitted", "This invitation does not include an additional guest.")

            prev_r, prev_p, prev_name = g.rsvp_status, g.plus_one_status, g.plus_one_name
            default_plus = C.PLUS_PENDING if g.plus_one_allowed else C.PLUS_NA

            if body.response == "no":
                if body.plus_one == "yes":
                    raise AppError(422, "invalid_combination", "A plus-one can only attend together with the invited guest.")
                new_r, new_p = C.RSVP_DECLINED, default_plus
            elif body.response == "yes":
                new_r = C.RSVP_CONFIRMED
                if body.plus_one is not None:
                    new_p = C.PLUS_CONFIRMED if body.plus_one == "yes" else C.PLUS_DECLINED
                elif prev_r == C.RSVP_CONFIRMED:
                    new_p = prev_p
                else:
                    new_p = default_plus
            else:  # plus-one only update
                if prev_r != C.RSVP_CONFIRMED:
                    raise AppError(409, "confirm_first", "Please confirm your own attendance first.")
                new_r = prev_r
                new_p = C.PLUS_CONFIRMED if body.plus_one == "yes" else C.PLUS_DECLINED

            if new_p == C.PLUS_CONFIRMED:
                new_name = clean_text(body.plus_one_name, 80) if body.plus_one_name is not None else prev_name
            else:
                new_name = ""

            changed = (new_r, new_p, new_name) != (prev_r, prev_p, prev_name)
            self._remember_request(body.request_id, g.guest_id)
            if not changed:
                self.store.skip_save()
                return self._rsvp_result(data, g, replayed=False, changed=False)

            now = self._now()
            g.rsvp_status, g.plus_one_status, g.plus_one_name = new_r, new_p, new_name
            g.rsvp_submitted_at = now
            g.last_updated_at = now
            self._record_history(data, g, prev_r, prev_p, source, body.request_id)
            result = self._rsvp_result(data, g, replayed=False, changed=True)
        # Only reached when the workbook save succeeded (transaction raises otherwise).
        return result

    # =========================================================== public: wishlist
    def public_wishlist(self, token: str) -> dict:
        with self.store.view() as data:
            g, info = self._resolve(data, token)
            items = [w for w in data.wishlist if w.is_visible]
            return {
                "guest": {"display_name": g.display_name},
                "celebrant_name": info.celebrant_name,
                "items": [self._public_item(w) for w in self._sorted_items(items)],
            }

    @staticmethod
    def _sorted_items(items: list[WishItem]) -> list[WishItem]:
        prio = {p: i for i, p in enumerate(C.WISH_PRIORITIES)}
        return sorted(items, key=lambda w: (w.display_order, prio.get(w.priority, 9), w.item_id))

    @staticmethod
    def _public_item(w: WishItem) -> dict:
        return {
            "id": w.item_id,
            "name": w.name,
            "category": w.category,
            "description": w.description,
            "estimated_price": w.estimated_price,
            "currency": w.currency,
            "image_url": w.image_url or None,
            "purchase_url": w.purchase_url or None,
            "priority": w.priority,
            "availability": w.availability,
        }

    # =========================================================== admin: dashboard
    def dashboard(self) -> dict:
        with self.store.view() as data:
            stats = compute_stats(data.guests)
            info = event_info(data.settings)
            real_ids = {g.guest_id for g in data.guests if g.is_active and not g.is_test}
            tz = ZoneInfo(self.settings.workbook_timezone)
            timeline: dict[str, dict[str, int]] = {}
            for h in data.history:
                if h.guest_id not in real_ids:
                    continue
                day = h.timestamp.astimezone(tz).date().isoformat()
                bucket = timeline.setdefault(day, {"Confirmed": 0, "Declined": 0, "Pending": 0})
                if h.new_rsvp in bucket:
                    bucket[h.new_rsvp] += 1
            recent = [
                {
                    "response_id": h.response_id,
                    "guest_name": h.guest_name,
                    "new_rsvp": h.new_rsvp,
                    "new_plus_one": h.new_plus_one,
                    "timestamp": iso(h.timestamp),
                    "source": h.source,
                    "is_test": h.guest_id not in real_ids,
                }
                for h in reversed(data.history[-8:])
            ]
            samples = [g for g in data.guests if g.is_test and g.is_active]
            return {
                "stats": stats.as_dict(),
                "breakdown": status_breakdown(data.guests),
                "timeline": [{"date": d, **v} for d, v in sorted(timeline.items())],
                "recent": recent,
                "launch": {
                    "sample_created": bool(samples),
                    "sample_approved": info.sample_approved,
                    "published": info.published,
                    "links_generated": stats.links_generated,
                    "registered": stats.total_registered,
                },
                "event": {
                    "start_iso": info.start.isoformat(),
                    "rsvp_deadline_iso": info.rsvp_deadline.isoformat() if info.rsvp_deadline else None,
                    "rsvp_open": self._rsvp_open(info),
                    "celebrant_name": info.celebrant_name,
                    "title": info.title,
                },
                "workbook": self.store.file_info(),
                "change_counter": self.store.change_counter,
                "server_time": iso(self._now()),
            }

    # =========================================================== admin: guests
    def admin_guest(self, data: Data, g: Guest) -> dict:
        link = self.link_for_guest(g)
        message = self.whatsapp_message(data, g, link) if link else None
        return {
            "guest_id": g.guest_id,
            "title": g.title,
            "full_name": g.full_name,
            "display_name": g.display_name,
            "phone_number": g.phone_number,
            "plus_one_allowed": g.plus_one_allowed,
            "invitation_status": g.invitation_status,
            "invitation_sent_at": iso(g.invitation_sent_at),
            "rsvp_status": g.rsvp_status,
            "plus_one_status": g.plus_one_status,
            "plus_one_name": g.plus_one_name,
            "confirmed_attendees": guest_attendees(g),
            "first_opened_at": iso(g.first_opened_at),
            "last_opened_at": iso(g.last_opened_at),
            "open_count": g.open_count,
            "rsvp_submitted_at": iso(g.rsvp_submitted_at),
            "last_updated_at": iso(g.last_updated_at),
            "admin_notes": g.admin_notes,
            "is_active": g.is_active,
            "is_test": g.is_test,
            "has_link": g.has_link,
            "invitation_link": link,
            "whatsapp_message": message,
            "whatsapp_url": self.whatsapp_url(g.phone_number, message) if message else None,
        }

    def list_guests(self) -> dict:
        with self.store.view() as data:
            return {
                "guests": [self.admin_guest(data, g) for g in data.guests],
                "titles": self._titles(data),
                "sample_approved": event_info(data.settings).sample_approved,
            }

    def get_guest(self, guest_id: str) -> dict:
        with self.store.view() as data:
            g = data.guest_by_id(guest_id)
            if g is None:
                raise not_found("Guest not found.")
            return self.admin_guest(data, g)

    def _new_guest(self, data: Data, body: GuestCreate) -> Guest:
        name, marker = split_plus_one_marker(body.full_name)
        if not name:
            raise AppError(422, "invalid_name", "Please enter the guest's name.")
        allowed = body.plus_one_allowed or marker
        now = self._now()
        return Guest(
            guest_id=data.next_guest_id(),
            title=self._validate_title(data, body.title),
            full_name=name,
            phone_number=self._phone(data, body.phone_number),
            plus_one_allowed=allowed,
            plus_one_status=C.PLUS_PENDING if allowed else C.PLUS_NA,
            admin_notes=clean_text(body.admin_notes, 1000, multiline=True),
            is_test=body.is_test,
            last_updated_at=now,
        )

    def create_guest(self, body: GuestCreate, admin: str) -> dict:
        with self.store.transaction() as data:
            g = self._new_guest(data, body)
            data.guests.append(g)
            self.store.add_log(data, "Guest Added", g.guest_id, f"{g.display_name}{' (test)' if g.is_test else ''} added", admin)
            return self.admin_guest(data, g)

    def update_guest(self, guest_id: str, body: GuestUpdate, admin: str) -> dict:
        with self.store.transaction() as data:
            g = data.guest_by_id(guest_id)
            if g is None:
                raise not_found("Guest not found.")
            prev_r, prev_p = g.rsvp_status, g.plus_one_status
            changes: list[str] = []
            fields = body.model_dump(exclude_unset=True)

            if "title" in fields:
                g.title = self._validate_title(data, body.title or "")
                changes.append("title")
            if "full_name" in fields:
                name, marker = split_plus_one_marker(body.full_name or "")
                if not name:
                    raise AppError(422, "invalid_name", "Please enter the guest's name.")
                g.full_name = name
                changes.append("name")
                if marker and "plus_one_allowed" not in fields:
                    fields["plus_one_allowed"] = True
                    body.plus_one_allowed = True
            if "phone_number" in fields:
                g.phone_number = self._phone(data, body.phone_number or "")
                changes.append("phone")
            if "admin_notes" in fields:
                g.admin_notes = clean_text(body.admin_notes, 1000, multiline=True)
                changes.append("notes")
            if "is_active" in fields and body.is_active is not None and body.is_active != g.is_active:
                g.is_active = body.is_active
                changes.append("activated" if g.is_active else "deactivated")

            if "plus_one_allowed" in fields and body.plus_one_allowed is not None and body.plus_one_allowed != g.plus_one_allowed:
                g.plus_one_allowed = body.plus_one_allowed
                g.plus_one_status = C.PLUS_PENDING if g.plus_one_allowed else C.PLUS_NA
                g.plus_one_name = ""
                changes.append("plus-one granted" if g.plus_one_allowed else "plus-one revoked")

            if "rsvp_status" in fields and body.rsvp_status and body.rsvp_status != g.rsvp_status:
                g.rsvp_status = body.rsvp_status
                if g.rsvp_status != C.RSVP_CONFIRMED and g.plus_one_allowed:
                    g.plus_one_status = C.PLUS_PENDING
                    g.plus_one_name = ""
                g.rsvp_submitted_at = self._now()
                changes.append(f"RSVP corrected to {g.rsvp_status}")

            if "plus_one_status" in fields and body.plus_one_status and body.plus_one_status != g.plus_one_status:
                if not g.plus_one_allowed:
                    raise AppError(422, "plus_one_not_permitted", "Grant plus-one permission before setting a plus-one status.")
                if body.plus_one_status == C.PLUS_NA:
                    raise AppError(422, "invalid_plus_one", "Use Pending, Confirmed or Declined for eligible guests.")
                if body.plus_one_status in (C.PLUS_CONFIRMED, C.PLUS_DECLINED) and g.rsvp_status != C.RSVP_CONFIRMED:
                    raise AppError(422, "confirm_first", "The primary guest must be confirmed before the plus-one can be set.")
                g.plus_one_status = body.plus_one_status
                if g.plus_one_status != C.PLUS_CONFIRMED:
                    g.plus_one_name = ""
                changes.append(f"plus-one corrected to {g.plus_one_status}")
            if "plus_one_name" in fields and body.plus_one_name is not None:
                if body.plus_one_name and g.plus_one_status != C.PLUS_CONFIRMED:
                    raise AppError(422, "invalid_plus_one", "A plus-one name can only be stored for a confirmed plus-one.")
                g.plus_one_name = clean_text(body.plus_one_name, 80)
                changes.append("plus-one name")

            if "invitation_status" in fields and body.invitation_status and body.invitation_status != g.invitation_status:
                self._set_sent(g, body.invitation_status == C.INV_SENT)
                changes.append(f"invitation {g.invitation_status}")

            if not changes:
                self.store.skip_save()
                return self.admin_guest(data, g)
            g.last_updated_at = self._now()
            self._record_history(data, g, prev_r, prev_p, C.SOURCE_ADMIN, f"admin-{uuid.uuid4()}")
            self.store.add_log(data, "Guest Updated", g.guest_id, f"{g.display_name}: {', '.join(changes)}", admin)
            return self.admin_guest(data, g)

    def delete_guest(self, guest_id: str, admin: str) -> None:
        """Permanent deletion (used for test records and data-retention requests)."""
        with self.store.transaction() as data:
            g = data.guest_by_id(guest_id)
            if g is None:
                raise not_found("Guest not found.")
            data.guests.remove(g)
            data.history = [h for h in data.history if h.guest_id != guest_id]
            self.store.add_log(data, "Guest Deleted", guest_id, f"{g.display_name} permanently deleted with RSVP history", admin)

    def _set_sent(self, g: Guest, sent: bool) -> None:
        if sent and not g.has_link:
            raise AppError(409, "no_link", "Generate an invitation link before marking the invitation as sent.")
        g.invitation_status = C.INV_SENT if sent else C.INV_NOT_SENT
        g.invitation_sent_at = self._now() if sent else None

    def mark_sent(self, guest_id: str, sent: bool, admin: str) -> dict:
        with self.store.transaction() as data:
            g = data.guest_by_id(guest_id)
            if g is None:
                raise not_found("Guest not found.")
            if (g.invitation_status == C.INV_SENT) == sent:
                self.store.skip_save()
                return self.admin_guest(data, g)
            self._set_sent(g, sent)
            g.last_updated_at = self._now()
            self.store.add_log(data, "Invitation Marked Sent" if sent else "Invitation Marked Not Sent", g.guest_id, g.display_name, admin)
            return self.admin_guest(data, g)

    def _generate_link_locked(self, data: Data, g: Guest, admin: str) -> str:
        info = event_info(data.settings)
        if not g.is_active:
            raise AppError(409, "guest_inactive", "Reactivate this guest before generating a link.")
        if not g.is_test and not info.sample_approved:
            raise AppError(409, "sample_not_approved", "Review and approve the sample invitation before generating real invitation links.")
        regenerated = g.has_link
        token = self.tokens.generate()
        g.token_hash = self.tokens.hash(token)
        g.link_encrypted = self.tokens.encrypt(token)
        if regenerated and g.invitation_status == C.INV_SENT:
            g.invitation_status = C.INV_NOT_SENT
            g.invitation_sent_at = None
        g.last_updated_at = self._now()
        self.store.add_log(
            data,
            "Invitation Link Regenerated" if regenerated else "Invitation Link Generated",
            g.guest_id,
            f"{g.display_name}{' — previous link revoked' if regenerated else ''}",
            admin,
        )
        return self.tokens.link_for(token)

    def regenerate_link(self, guest_id: str, admin: str) -> dict:
        with self.store.transaction() as data:
            g = data.guest_by_id(guest_id)
            if g is None:
                raise not_found("Guest not found.")
            self._generate_link_locked(data, g, admin)
            return self.admin_guest(data, g)

    def bulk_generate_links(self, guest_ids: list[str] | None, admin: str) -> dict:
        with self.store.transaction() as data:
            info = event_info(data.settings)
            targets = [
                g for g in data.guests
                if g.is_active and not g.has_link and (guest_ids is None or g.guest_id in guest_ids)
            ]
            if any(not g.is_test for g in targets) and not info.sample_approved:
                raise AppError(409, "sample_not_approved", "Review and approve the sample invitation before generating real invitation links.")
            for g in targets:
                self._generate_link_locked(data, g, admin)
            if not targets:
                self.store.skip_save()
            return {"generated": len(targets)}

    def revoke_link(self, guest_id: str, admin: str) -> dict:
        with self.store.transaction() as data:
            g = data.guest_by_id(guest_id)
            if g is None:
                raise not_found("Guest not found.")
            if not g.has_link:
                self.store.skip_save()
                return self.admin_guest(data, g)
            g.token_hash = ""
            g.link_encrypted = ""
            g.last_updated_at = self._now()
            self.store.add_log(data, "Invitation Link Revoked", g.guest_id, g.display_name, admin)
            return self.admin_guest(data, g)

    def create_sample(self, admin: str) -> dict:
        with self.store.transaction() as data:
            existing = next((g for g in data.guests if g.is_test and g.full_name == SAMPLE_NAME), None)
            if existing is None:
                existing = self._new_guest(
                    data, GuestCreate(title="Miss", full_name=SAMPLE_NAME, plus_one_allowed=True, is_test=True, admin_notes="Sample invitation for review. Excluded from statistics.")
                )
                data.guests.append(existing)
                self.store.add_log(data, "Sample Invitation Created", existing.guest_id, "Miss Sophia Example (test record)", admin)
            existing.is_active = True
            if not existing.has_link:
                self._generate_link_locked(data, existing, admin)
            return self.admin_guest(data, existing)

    def reset_test_guest(self, guest_id: str, admin: str) -> dict:
        with self.store.transaction() as data:
            g = data.guest_by_id(guest_id)
            if g is None or not g.is_test:
                raise AppError(422, "not_test", "Only test invitations can be reset.")
            prev_r, prev_p = g.rsvp_status, g.plus_one_status
            g.rsvp_status = C.RSVP_PENDING
            g.plus_one_status = C.PLUS_PENDING if g.plus_one_allowed else C.PLUS_NA
            g.plus_one_name = ""
            g.rsvp_submitted_at = None
            g.open_count = 0
            g.first_opened_at = g.last_opened_at = None
            g.last_updated_at = self._now()
            self._record_history(data, g, prev_r, prev_p, C.SOURCE_ADMIN, f"admin-{uuid.uuid4()}")
            self.store.add_log(data, "Test Invitation Reset", g.guest_id, g.display_name, admin)
            return self.admin_guest(data, g)

    def set_flag(self, key: str, value: bool, admin: str) -> dict:
        with self.store.transaction() as data:
            if key == "Sample_Approved":
                if value and not any(g.is_test for g in data.guests):
                    raise AppError(409, "no_sample", "Create and review the sample invitation first.")
                data.settings[key] = C.YES if value else C.NO
                if not value:
                    data.settings["Publication_Status"] = "Draft"
            elif key == "Publication_Status":
                if value and data.settings.get("Sample_Approved") != C.YES:
                    raise AppError(409, "sample_not_approved", "Approve the sample invitation before publishing.")
                data.settings[key] = "Published" if value else "Draft"
            else:  # pragma: no cover
                raise AppError(400, "bad_flag", "Unknown setting.")
            self.store.add_log(data, "Setting Changed", "", f"{key} = {data.settings[key]}", admin)
            return {"sample_approved": data.settings["Sample_Approved"] == C.YES, "published": data.settings["Publication_Status"] == "Published"}

    def rsvp_history(self) -> dict:
        with self.store.view() as data:
            test_ids = {g.guest_id for g in data.guests if g.is_test}
            return {
                "history": [
                    {
                        "response_id": h.response_id,
                        "guest_id": h.guest_id,
                        "guest_name": h.guest_name,
                        "previous_rsvp": h.previous_rsvp,
                        "new_rsvp": h.new_rsvp,
                        "previous_plus_one": h.previous_plus_one,
                        "new_plus_one": h.new_plus_one,
                        "timestamp": iso(h.timestamp),
                        "source": h.source,
                        "is_test": h.guest_id in test_ids,
                    }
                    for h in reversed(data.history)
                ]
            }

    def activity_logs(self, limit: int = 300) -> dict:
        with self.store.view() as data:
            return {
                "logs": [
                    {
                        "log_id": entry.log_id,
                        "timestamp": iso(entry.timestamp),
                        "action": entry.action,
                        "guest_id": entry.guest_id,
                        "description": entry.description,
                        "performed_by": entry.performed_by,
                        "result": entry.result,
                    }
                    for entry in reversed(data.logs[-limit:])
                ]
            }

    # =========================================================== admin: wishlist
    def admin_wishlist(self) -> dict:
        with self.store.view() as data:
            return {
                "items": [
                    {**self._public_item(w), "display_order": w.display_order, "is_visible": w.is_visible,
                     "created_at": iso(w.created_at), "updated_at": iso(w.updated_at)}
                    for w in self._sorted_items(list(data.wishlist))
                ],
                "categories": list(C.WISH_CATEGORIES),
            }

    def create_item(self, body: WishItemCreate, admin: str) -> dict:
        with self.store.transaction() as data:
            now = self._now()
            item = WishItem(
                item_id=data.next_item_id(),
                name=clean_text(body.name, 120),
                category=clean_text(body.category, 40) or "Other",
                description=clean_text(body.description, 600, multiline=True),
                estimated_price=body.estimated_price,
                currency=clean_text(body.currency, 8).upper() or "XAF",
                image_url=clean_text(body.image_url, 2000),
                purchase_url=clean_text(body.purchase_url, 2000),
                priority=body.priority,
                display_order=(max((w.display_order for w in data.wishlist), default=0) + 10),
                availability=body.availability,
                is_visible=body.is_visible,
                created_at=now,
                updated_at=now,
            )
            data.wishlist.append(item)
            self.store.add_log(data, "Wishlist Item Added", "", f"{item.item_id} {item.name}", admin)
            return {"id": item.item_id}

    def update_item(self, item_id: str, body: WishItemUpdate, admin: str) -> dict:
        with self.store.transaction() as data:
            item = data.item_by_id(item_id)
            if item is None:
                raise not_found("Wishlist item not found.")
            fields = body.model_dump(exclude_unset=True)
            for key in ("name", "category", "description", "image_url", "purchase_url"):
                if key in fields and fields[key] is not None:
                    limit = 2000 if key in ("image_url", "purchase_url") else (600 if key == "description" else 120)
                    setattr(item, key, clean_text(fields[key], limit, multiline=key == "description"))
            if "currency" in fields and body.currency is not None:
                item.currency = clean_text(body.currency, 8).upper()
            if body.clear_price:
                item.estimated_price = None
            elif "estimated_price" in fields:
                item.estimated_price = body.estimated_price
            for key in ("priority", "availability", "is_visible"):
                if key in fields and fields[key] is not None:
                    setattr(item, key, fields[key])
            item.updated_at = self._now()
            self.store.add_log(data, "Wishlist Item Updated", "", f"{item.item_id} {item.name}", admin)
            return {"id": item.item_id}

    def delete_item(self, item_id: str, admin: str) -> None:
        with self.store.transaction() as data:
            item = data.item_by_id(item_id)
            if item is None:
                raise not_found("Wishlist item not found.")
            data.wishlist.remove(item)
            self.store.add_log(data, "Wishlist Item Deleted", "", f"{item.item_id} {item.name}", admin)

    def reorder_items(self, item_ids: list[str], admin: str) -> None:
        with self.store.transaction() as data:
            known = {w.item_id: w for w in data.wishlist}
            if set(item_ids) != set(known):
                raise AppError(422, "invalid_order", "The order must include every wishlist item exactly once.")
            for index, iid in enumerate(item_ids):
                known[iid].display_order = (index + 1) * 10
            self.store.add_log(data, "Wishlist Reordered", "", f"{len(item_ids)} items", admin)

    # =========================================================== admin: settings
    EDITABLE_SETTINGS = tuple(k for k in C.SETTINGS_DEFAULTS if k not in ("Celebrant_Photo",))

    def get_settings(self) -> dict:
        with self.store.view() as data:
            info = event_info(data.settings)
            return {
                "values": {k: data.settings.get(k, "") for k in C.SETTINGS_DEFAULTS},
                "descriptions": dict(C.SETTINGS_DESCRIPTIONS),
                "computed": {
                    "start_iso": info.start.isoformat(),
                    "date_display": info.date_display,
                    "time_display": info.time_display,
                    "has_portrait": bool(data.settings.get("Celebrant_Photo")),
                },
            }

    def _validate_setting(self, data: Data, key: str, value: str) -> str:
        multiline = key in ("WhatsApp_Template", "Dress_Code_Description", "Contact_Information", "Invitation_Message")
        value = clean_text(value, 2000, multiline=multiline)
        if key == "Event_Date":
            try:
                datetime.strptime(value, "%Y-%m-%d")
            except ValueError as exc:
                raise AppError(422, "invalid_setting", "Event date must use the YYYY-MM-DD format.") from exc
        elif key == "Event_Time":
            try:
                datetime.strptime(value, "%H:%M")
            except ValueError as exc:
                raise AppError(422, "invalid_setting", "Event time must use the 24-hour HH:MM format.") from exc
        elif key == "Event_Timezone":
            try:
                ZoneInfo(value)
            except (ZoneInfoNotFoundError, ValueError) as exc:
                raise AppError(422, "invalid_setting", "Unknown timezone. Example: Africa/Douala.") from exc
        elif key == "Birthday_Age":
            if not value.isdigit() or not 1 <= int(value) <= 120:
                raise AppError(422, "invalid_setting", "Age must be a whole number.")
        elif key in ("RSVP_Deadline", "Invitation_Link_Expiry"):
            if value and parse_aware(value, timezone(timedelta(hours=1))) is None:
                raise AppError(422, "invalid_setting", f"{key.replace('_', ' ')} must be an ISO date-time, e.g. 2026-12-19T23:59:00+01:00.")
        elif key == "Venue_Directions_URL":
            if value and not value.startswith("https://"):
                raise AppError(422, "invalid_setting", "The directions link must start with https://")
        elif key in ("Directions_Verified", "Sample_Approved"):
            if value not in (C.YES, C.NO):
                raise AppError(422, "invalid_setting", f"{key.replace('_', ' ')} must be Yes or No.")
        elif key == "Publication_Status":
            if value not in ("Draft", "Published"):
                raise AppError(422, "invalid_setting", "Publication status must be Draft or Published.")
        elif key == "Default_Country_Code":
            if value and (not value.isdigit() or len(value) > 4):
                raise AppError(422, "invalid_setting", "Country code must contain 1 to 4 digits (e.g. 237).")
        elif key == "WhatsApp_Template":
            if "{invitation_link}" not in value:
                raise AppError(422, "invalid_setting", "The WhatsApp template must contain {invitation_link}.")
        elif key == "Guest_Titles":
            titles = [t.strip() for t in value.split(",") if t.strip()]
            if not titles:
                raise AppError(422, "invalid_setting", "Provide at least one title.")
            value = ", ".join(dict.fromkeys(titles))
        elif key in ("Celebrant_Name", "Event_Title", "Venue", "Dress_Code") and not value:
            raise AppError(422, "invalid_setting", f"{key.replace('_', ' ')} cannot be empty.")
        return value

    def update_settings(self, values: dict[str, str], admin: str) -> dict:
        unknown = [k for k in values if k not in self.EDITABLE_SETTINGS]
        if unknown:
            raise AppError(422, "invalid_setting", f"Unknown or read-only settings: {', '.join(unknown)}")
        with self.store.transaction() as data:
            changed = []
            pending = {k: self._validate_setting(data, k, v) for k, v in values.items()}
            if pending.get("Publication_Status") == "Published" and pending.get("Sample_Approved", data.settings.get("Sample_Approved")) != C.YES:
                raise AppError(409, "sample_not_approved", "Approve the sample invitation before publishing.")
            for key, value in pending.items():
                if data.settings.get(key) != value:
                    data.settings[key] = value
                    changed.append(key)
            if not changed:
                self.store.skip_save()
            else:
                self.store.add_log(data, "Event Settings Updated", "", ", ".join(changed), admin)
        return self.get_settings()

    def set_portrait(self, filename: str | None, admin: str) -> str | None:
        with self.store.transaction() as data:
            previous = data.settings.get("Celebrant_Photo", "")
            data.settings["Celebrant_Photo"] = filename or ""
            self.store.add_log(data, "Celebrant Photo Updated" if filename else "Celebrant Photo Removed", "", filename or "", admin)
            return previous or None

    # =========================================================== admin: accounts
    def record_admin_login(self, username: str, display_name: str) -> None:
        with self.store.transaction() as data:
            meta = next((a for a in data.admins if a.username.lower() == username.lower()), None)
            now = self._now()
            if meta is None:
                from app.services.models import AdminMeta

                meta = AdminMeta(admin_id=data.next_admin_id(), display_name=display_name, username=username, role="Owner", created_at=now)
                data.admins.append(meta)
            meta.last_login_at = now
            self.store.add_log(data, "Admin Login", "", f"{username} signed in", username)

    def admin_display_name(self, username: str) -> tuple[str, str]:
        with self.store.view() as data:
            meta = next((a for a in data.admins if a.username.lower() == username.lower()), None)
            if meta is None:
                return username, "Active"
            return meta.display_name or username, meta.account_status
