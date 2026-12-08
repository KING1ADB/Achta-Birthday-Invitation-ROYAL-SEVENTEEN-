"""Application errors with consistent JSON representation."""

from __future__ import annotations


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, details: object | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details


def not_found(message: str = "The requested item was not found.") -> AppError:
    return AppError(404, "not_found", message)


INVITATION_UNAVAILABLE = "This invitation link is not valid. Please check the link you received or contact the host."
