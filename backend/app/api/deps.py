"""Shared FastAPI dependencies and container."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Request

from app.core.config import Settings
from app.core.errors import AppError
from app.security.passwords import CredentialStore
from app.security.rate_limit import RateLimiter
from app.security.sessions import SESSION_COOKIE, Session, SessionManager
from app.security.tokens import TokenService
from app.services.domain import EventService
from app.services.excel_store import ExcelStore


@dataclass
class AppContainer:
    settings: Settings
    store: ExcelStore
    tokens: TokenService
    credentials: CredentialStore
    sessions: SessionManager
    limiter: RateLimiter
    service: EventService


def get_container(request: Request) -> AppContainer:
    return request.app.state.container


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def require_admin(request: Request, container: AppContainer = Depends(get_container)) -> Session:
    sid = request.cookies.get(SESSION_COOKIE)
    session = container.sessions.get(sid)
    if session is None:
        raise AppError(401, "unauthorized", "Please sign in to access the administrator dashboard.")
    return session


def require_csrf(request: Request, session: Session = Depends(require_admin)) -> Session:
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        supplied = request.headers.get("x-csrf-token")
        if not SessionManager.csrf_ok(session, supplied):
            raise AppError(403, "csrf_failed", "Security token expired or missing. Please refresh and try again.")
    return session
