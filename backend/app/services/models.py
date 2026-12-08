"""In-memory domain records mirrored 1:1 to worksheet rows."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.core.constants import INV_NOT_SENT, PLUS_NA, RSVP_PENDING, SETTINGS_DEFAULTS


@dataclass
class Guest:
    guest_id: str
    title: str
    full_name: str
    phone_number: str = ""
    plus_one_allowed: bool = False
    token_hash: str = ""
    link_encrypted: str = ""
    invitation_status: str = INV_NOT_SENT
    invitation_sent_at: datetime | None = None
    rsvp_status: str = RSVP_PENDING
    plus_one_status: str = PLUS_NA
    plus_one_name: str = ""
    first_opened_at: datetime | None = None
    last_opened_at: datetime | None = None
    open_count: int = 0
    rsvp_submitted_at: datetime | None = None
    last_updated_at: datetime | None = None
    admin_notes: str = ""
    is_active: bool = True
    is_test: bool = False

    @property
    def display_name(self) -> str:
        return f"{self.title} {self.full_name}".strip() if self.title else self.full_name

    @property
    def has_link(self) -> bool:
        return bool(self.token_hash)


@dataclass
class RsvpEntry:
    response_id: str
    guest_id: str
    guest_name: str
    previous_rsvp: str
    new_rsvp: str
    previous_plus_one: str
    new_plus_one: str
    timestamp: datetime
    source: str
    request_id: str = ""


@dataclass
class WishItem:
    item_id: str
    name: str
    category: str = "Other"
    description: str = ""
    estimated_price: float | None = None
    currency: str = "XAF"
    image_url: str = ""
    purchase_url: str = ""
    priority: str = "Medium"
    display_order: int = 0
    availability: str = "Available"
    is_visible: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class LogEntry:
    log_id: str
    timestamp: datetime
    action: str
    guest_id: str
    description: str
    performed_by: str
    result: str = "Success"


@dataclass
class AdminMeta:
    admin_id: str
    display_name: str
    username: str
    role: str = "Owner"
    account_status: str = "Active"
    created_at: datetime | None = None
    last_login_at: datetime | None = None


@dataclass
class Data:
    guests: list[Guest] = field(default_factory=list)
    history: list[RsvpEntry] = field(default_factory=list)
    wishlist: list[WishItem] = field(default_factory=list)
    settings: dict[str, str] = field(default_factory=lambda: dict(SETTINGS_DEFAULTS))
    logs: list[LogEntry] = field(default_factory=list)
    admins: list[AdminMeta] = field(default_factory=list)

    # ---- id helpers -------------------------------------------------------------
    @staticmethod
    def _next(prefix: str, existing: list[str], width: int) -> str:
        highest = 0
        for value in existing:
            if value.startswith(prefix):
                try:
                    highest = max(highest, int(value[len(prefix):]))
                except ValueError:
                    continue
        return f"{prefix}{highest + 1:0{width}d}"

    def next_guest_id(self) -> str:
        return self._next("G", [g.guest_id for g in self.guests], 4)

    def next_response_id(self) -> str:
        return self._next("R", [h.response_id for h in self.history], 6)

    def next_item_id(self) -> str:
        return self._next("W", [w.item_id for w in self.wishlist], 3)

    def next_log_id(self) -> str:
        return self._next("L", [entry.log_id for entry in self.logs], 6)

    def next_admin_id(self) -> str:
        return self._next("A", [a.admin_id for a in self.admins], 3)

    def guest_by_id(self, guest_id: str) -> Guest | None:
        return next((g for g in self.guests if g.guest_id == guest_id), None)

    def item_by_id(self, item_id: str) -> WishItem | None:
        return next((w for w in self.wishlist if w.item_id == item_id), None)
