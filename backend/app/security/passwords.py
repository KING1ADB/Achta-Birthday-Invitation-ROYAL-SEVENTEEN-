"""Administrator credentials (Argon2id hashes) kept OUTSIDE the workbook."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher()  # Argon2id with library-recommended parameters
# Pre-computed hash used to equalise timing when the username does not exist.
_DUMMY_HASH = _hasher.hash("royal-seventeen-timing-equaliser")

MIN_PASSWORD_LENGTH = 12


class CredentialStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()

    def _read(self) -> dict:
        if not self.path.exists():
            return {"admins": {}}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        try:
            os.chmod(tmp, 0o600)
        except OSError:  # pragma: no cover
            pass
        os.replace(tmp, self.path)

    def has_any(self) -> bool:
        return bool(self._read().get("admins"))

    def usernames(self) -> list[str]:
        return list(self._read().get("admins", {}).keys())

    def set_password(self, username: str, password: str) -> None:
        validate_password(password)
        with self._lock:
            data = self._read()
            data.setdefault("admins", {})[username.lower()] = {"password_hash": _hasher.hash(password)}
            self._write(data)

    def remove(self, username: str) -> None:
        with self._lock:
            data = self._read()
            data.get("admins", {}).pop(username.lower(), None)
            self._write(data)

    def verify(self, username: str, password: str) -> bool:
        record = self._read().get("admins", {}).get(username.lower())
        stored = record.get("password_hash") if record else None
        try:
            _hasher.verify(stored or _DUMMY_HASH, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False
        if stored is None:
            return False
        if _hasher.check_needs_rehash(stored):
            with self._lock:
                data = self._read()
                data["admins"][username.lower()]["password_hash"] = _hasher.hash(password)
                self._write(data)
        return True


def validate_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
    classes = sum(
        [
            any(c.islower() for c in password),
            any(c.isupper() for c in password),
            any(c.isdigit() for c in password),
            any(not c.isalnum() for c in password),
        ]
    )
    if classes < 3:
        raise ValueError("Password must mix at least three of: lowercase, uppercase, digits, symbols.")
