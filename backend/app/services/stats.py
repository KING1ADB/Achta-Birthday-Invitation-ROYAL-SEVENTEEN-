"""Authoritative attendance statistics computed in Python.

These mirror, rule for rule, the Excel formulas written by the workbook builder.
Only active, non-test guests are counted.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass

from app.core.constants import (
    INV_NOT_SENT,
    INV_SENT,
    PLUS_CONFIRMED,
    PLUS_DECLINED,
    PLUS_PENDING,
    RSVP_CONFIRMED,
    RSVP_DECLINED,
    RSVP_PENDING,
)
from app.services.models import Guest


def guest_attendees(g: Guest) -> int:
    """Mirror of the Confirmed_Attendees row formula."""
    if not g.is_active or g.is_test:
        return 0
    if g.rsvp_status != RSVP_CONFIRMED:
        return 0
    return 1 + (1 if g.plus_one_allowed and g.plus_one_status == PLUS_CONFIRMED else 0)


@dataclass
class Stats:
    total_registered: int
    invitations_sent: int
    invitations_not_sent: int
    confirmed: int
    declined: int
    pending: int
    sent_awaiting: int
    plus_ones_permitted: int
    plus_ones_confirmed: int
    plus_ones_declined: int
    plus_ones_pending: int
    total_attendees: int
    response_rate: float
    confirmation_rate: float
    links_generated: int
    invitations_opened: int

    def as_dict(self) -> dict:
        return asdict(self)


def compute_stats(guests: list[Guest]) -> Stats:
    real = [g for g in guests if g.is_active and not g.is_test]
    sent = [g for g in real if g.invitation_status == INV_SENT]
    allowed_confirmed = [g for g in real if g.plus_one_allowed and g.rsvp_status == RSVP_CONFIRMED]

    responded_sent = sum(1 for g in sent if g.rsvp_status in (RSVP_CONFIRMED, RSVP_DECLINED))
    confirmed = sum(1 for g in real if g.rsvp_status == RSVP_CONFIRMED)

    return Stats(
        total_registered=len(real),
        invitations_sent=len(sent),
        invitations_not_sent=sum(1 for g in real if g.invitation_status == INV_NOT_SENT),
        confirmed=confirmed,
        declined=sum(1 for g in real if g.rsvp_status == RSVP_DECLINED),
        pending=sum(1 for g in real if g.rsvp_status == RSVP_PENDING),
        sent_awaiting=sum(1 for g in sent if g.rsvp_status == RSVP_PENDING),
        plus_ones_permitted=sum(1 for g in real if g.plus_one_allowed),
        plus_ones_confirmed=sum(1 for g in allowed_confirmed if g.plus_one_status == PLUS_CONFIRMED),
        plus_ones_declined=sum(1 for g in allowed_confirmed if g.plus_one_status == PLUS_DECLINED),
        plus_ones_pending=sum(1 for g in allowed_confirmed if g.plus_one_status == PLUS_PENDING),
        total_attendees=sum(guest_attendees(g) for g in real),
        response_rate=round(responded_sent / len(sent), 4) if sent else 0.0,
        confirmation_rate=round(confirmed / len(real), 4) if real else 0.0,
        links_generated=sum(1 for g in real if g.has_link),
        invitations_opened=sum(1 for g in real if g.open_count > 0),
    )


def status_breakdown(guests: list[Guest]) -> dict[str, int]:
    real = [g for g in guests if g.is_active and not g.is_test]
    counts = Counter(g.rsvp_status for g in real)
    return {RSVP_CONFIRMED: counts[RSVP_CONFIRMED], RSVP_DECLINED: counts[RSVP_DECLINED], RSVP_PENDING: counts[RSVP_PENDING]}
