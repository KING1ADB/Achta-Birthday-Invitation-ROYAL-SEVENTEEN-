"""Invitation token handling.

* Tokens are 256-bit random values (``secrets.token_urlsafe(32)``).
* Only an HMAC-SHA256 hash (keyed with a server-side pepper) is used for lookup.
* The raw token is additionally stored Fernet-encrypted so the administrator can
  re-copy / re-share a link. Without LINK_ENCRYPTION_KEY the value is useless.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets

from cryptography.fernet import Fernet, InvalidToken

TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{40,64}$")


class TokenService:
    def __init__(self, pepper: bytes, encryption_key: bytes, public_base_url: str):
        self._pepper = pepper
        self._fernet = Fernet(encryption_key)
        self.public_base_url = public_base_url.rstrip("/")

    @staticmethod
    def generate() -> str:
        return secrets.token_urlsafe(32)

    @staticmethod
    def looks_valid(token: str) -> bool:
        return bool(token) and bool(TOKEN_RE.match(token))

    def hash(self, token: str) -> str:
        return hmac.new(self._pepper, token.encode("utf-8"), hashlib.sha256).hexdigest()

    def encrypt(self, token: str) -> str:
        return self._fernet.encrypt(token.encode("utf-8")).decode("ascii")

    def decrypt(self, encrypted: str) -> str | None:
        if not encrypted:
            return None
        try:
            return self._fernet.decrypt(encrypted.encode("ascii")).decode("utf-8")
        except (InvalidToken, ValueError):
            return None

    def link_for(self, token: str) -> str:
        return f"{self.public_base_url}/invite/{token}"
