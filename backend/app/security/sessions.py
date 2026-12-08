"""Server-side administrator sessions with CSRF tokens.

Sessions live in memory (single application instance). Restarting the server
signs administrators out, which is an acceptable and secure trade-off.
"""

from __future__ import annotations

import hmac
import secrets
import threading
import time
from dataclasses import dataclass

SESSION_COOKIE = "rs_admin_session"


@dataclass
class Session:
    session_id: str
    username: str
    display_name: str
    csrf_token: str
    created: float
    last_seen: float


class SessionManager:
    def __init__(self, ttl_minutes: int, idle_minutes: int):
        self.ttl = ttl_minutes * 60
        self.idle = idle_minutes * 60
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

    def create(self, username: str, display_name: str) -> Session:
        now = time.time()
        session = Session(
            session_id=secrets.token_urlsafe(32),
            username=username,
            display_name=display_name,
            csrf_token=secrets.token_urlsafe(32),
            created=now,
            last_seen=now,
        )
        with self._lock:
            self._purge(now)
            self._sessions[session.session_id] = session
        return session

    def get(self, session_id: str | None) -> Session | None:
        if not session_id:
            return None
        now = time.time()
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            if now - session.created > self.ttl or now - session.last_seen > self.idle:
                self._sessions.pop(session_id, None)
                return None
            session.last_seen = now
            return session

    def destroy(self, session_id: str | None) -> None:
        if session_id:
            with self._lock:
                self._sessions.pop(session_id, None)

    def destroy_user(self, username: str) -> None:
        with self._lock:
            for sid in [s for s, v in self._sessions.items() if v.username == username]:
                self._sessions.pop(sid, None)

    @staticmethod
    def csrf_ok(session: Session, supplied: str | None) -> bool:
        return bool(supplied) and hmac.compare_digest(session.csrf_token, supplied)

    def _purge(self, now: float) -> None:
        expired = [sid for sid, s in self._sessions.items() if now - s.created > self.ttl or now - s.last_seen > self.idle]
        for sid in expired:
            self._sessions.pop(sid, None)
