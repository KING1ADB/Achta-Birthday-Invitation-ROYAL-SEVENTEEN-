"""Pydantic request schemas (responses are plain dicts built by the services)."""

from __future__ import annotations

from typing import Literal
from urllib.parse import parse_qs, urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator

UUID_PATTERN = r"^[A-Za-z0-9-]{8,64}$"


def _unwrap_image_search_url(url: str) -> str:
    """If a user pastes a Bing/Google Images search link, extract the direct image URL."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    qs = parse_qs(parsed.query)
    if "bing.com" in host and "mediaurl" in qs:
        inner = qs["mediaurl"][0]
        if inner.lower().startswith("https://"):
            return inner
    if "google." in host and "imgurl" in qs:
        inner = qs["imgurl"][0]
        if inner.lower().startswith("https://"):
            return inner
    return url


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ---------------------------------------------------------------- public
class RsvpRequest(StrictModel):
    response: Literal["yes", "no"] | None = Field(default=None, description="Primary guest answer. Omit to only update the plus-one.")
    plus_one: Literal["yes", "no"] | None = Field(default=None, description="Plus-one answer (eligible guests only).")
    plus_one_name: str | None = Field(default=None, max_length=80)
    request_id: str = Field(pattern=UUID_PATTERN, description="Client generated idempotency key (UUID).")


# ---------------------------------------------------------------- admin auth
class LoginRequest(StrictModel):
    username: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=1, max_length=256)


class ChangePasswordRequest(StrictModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)


# ---------------------------------------------------------------- guests
class GuestCreate(StrictModel):
    title: str = Field(default="", max_length=20)
    full_name: str = Field(min_length=1, max_length=120)
    phone_number: str = Field(default="", max_length=40)
    plus_one_allowed: bool = False
    admin_notes: str = Field(default="", max_length=1000)
    is_test: bool = False


class GuestUpdate(StrictModel):
    title: str | None = Field(default=None, max_length=20)
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    phone_number: str | None = Field(default=None, max_length=40)
    plus_one_allowed: bool | None = None
    admin_notes: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None
    rsvp_status: Literal["Pending", "Confirmed", "Declined"] | None = None
    plus_one_status: Literal["Not Applicable", "Pending", "Confirmed", "Declined"] | None = None
    plus_one_name: str | None = Field(default=None, max_length=80)
    invitation_status: Literal["Not Sent", "Sent"] | None = None


class MarkSentRequest(StrictModel):
    sent: bool = True


class BulkLinksRequest(StrictModel):
    guest_ids: list[str] | None = Field(default=None, max_length=2000)


class ImportRow(StrictModel):
    title: str = Field(default="", max_length=40)
    full_name: str = Field(default="", max_length=200)
    phone_number: str = Field(default="", max_length=40)
    plus_one_allowed: bool = False
    include: bool = True


class ImportCommit(StrictModel):
    rows: list[ImportRow] = Field(max_length=2000)
    generate_links: bool = False


# ---------------------------------------------------------------- wishlist
class WishItemCreate(StrictModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="Other", max_length=40)
    description: str = Field(default="", max_length=600)
    estimated_price: float | None = Field(default=None, ge=0, le=1_000_000_000)
    currency: str = Field(default="XAF", max_length=8)
    image_url: str = Field(default="", max_length=2000)
    purchase_url: str = Field(default="", max_length=2000)
    priority: Literal["High", "Medium", "Low"] = "Medium"
    availability: Literal["Available", "Reserved", "Received"] = "Available"
    is_visible: bool = True

    @field_validator("image_url", "purchase_url")
    @classmethod
    def _https_only(cls, v: str, info) -> str:
        if not v:
            return v
        if info.field_name == "image_url" and v.startswith("/wishlist/"):
            return v
        if not v.lower().startswith("https://"):
            raise ValueError("Links must start with https://")
        return _unwrap_image_search_url(v)


class WishItemUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    category: str | None = Field(default=None, max_length=40)
    description: str | None = Field(default=None, max_length=600)
    estimated_price: float | None = Field(default=None, ge=0, le=1_000_000_000)
    clear_price: bool = False
    currency: str | None = Field(default=None, max_length=8)
    image_url: str | None = Field(default=None, max_length=2000)
    purchase_url: str | None = Field(default=None, max_length=2000)
    priority: Literal["High", "Medium", "Low"] | None = None
    availability: Literal["Available", "Reserved", "Received"] | None = None
    is_visible: bool | None = None

    @field_validator("image_url", "purchase_url")
    @classmethod
    def _https_only(cls, v: str | None, info) -> str | None:
        if not v:
            return v
        if info.field_name == "image_url" and v.startswith("/wishlist/"):
            return v
        if not v.lower().startswith("https://"):
            raise ValueError("Links must start with https://")
        return _unwrap_image_search_url(v)


class WishReorder(StrictModel):
    item_ids: list[str] = Field(max_length=500)


# ---------------------------------------------------------------- settings
class SettingsUpdate(StrictModel):
    values: dict[str, str]
