"""Security headers, cache policy and log redaction."""

from __future__ import annotations

import logging
import re

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob: https:; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "media-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'self'; "
    "frame-ancestors 'none'; "
    "manifest-src 'self'"
)

_TOKEN_PATH = re.compile(r"(/invit(?:e|ations)/)[A-Za-z0-9_-]{8,}")


def redact(text: str) -> str:
    return _TOKEN_PATH.sub(r"\1[redacted]", text)


class RedactTokensFilter(logging.Filter):
    """Removes invitation tokens from access / application logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        if record.args:
            record.args = tuple(redact(a) if isinstance(a, str) else a for a in record.args)
        if isinstance(record.msg, str):
            record.msg = redact(record.msg)
        return True


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, hsts: bool):
        super().__init__(app)
        self.hsts = hsts

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        h = response.headers
        csp = CSP + ("; upgrade-insecure-requests" if self.hsts else "")
        if path.startswith("/api/docs"):
            cdn = " https://cdn.jsdelivr.net"
            csp = csp.replace("script-src 'self'", "script-src 'self' 'unsafe-inline'" + cdn).replace(
                "style-src 'self' 'unsafe-inline'", "style-src 'self' 'unsafe-inline'" + cdn
            )
        h.setdefault("Content-Security-Policy", csp)
        h["X-Content-Type-Options"] = "nosniff"
        h["X-Frame-Options"] = "DENY"
        h["Referrer-Policy"] = "no-referrer"
        h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()"
        h["Cross-Origin-Opener-Policy"] = "same-origin"
        h["Cross-Origin-Resource-Policy"] = "same-origin"
        h["X-Robots-Tag"] = "noindex, nofollow, noarchive, nosnippet"
        if self.hsts:
            h["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if path.startswith("/assets/") or path.startswith("/fonts/"):
            h["Cache-Control"] = "public, max-age=31536000, immutable"
        elif path in ("/favicon.svg", "/og-image.png", "/apple-touch-icon.png", "/robots.txt", "/site.webmanifest", "/icon-192.png", "/icon-512.png"):
            h["Cache-Control"] = "public, max-age=86400"
        else:
            # HTML pages carry private tokens in their URL and API responses are personal.
            h["Cache-Control"] = "no-store, max-age=0"
            h["Pragma"] = "no-cache"
        return response
