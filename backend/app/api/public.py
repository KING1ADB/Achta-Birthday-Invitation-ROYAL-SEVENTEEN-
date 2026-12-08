"""Public invitation API endpoints (scoped strictly to the bearer token)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse

from app.api.deps import AppContainer, client_ip, get_container
from app.core.errors import AppError
from app.schemas.requests import RsvpRequest

router = APIRouter(prefix="/api/v1/invitations", tags=["Invitations"])


def _limit(request: Request, container: AppContainer, bucket: str, limit: int, window: int) -> None:
    ip = client_ip(request)
    if not container.limiter.hit(f"pub:{bucket}:{ip}", limit, window):
        raise AppError(429, "rate_limited", "Too many requests. Please wait a moment and try again.")


@router.get("/{token}")
def get_invitation(token: str, request: Request, container: AppContainer = Depends(get_container)) -> dict:
    _limit(request, container, "get", 60, 60)
    return container.service.public_invitation(token)


@router.post("/{token}/open")
def record_invitation_open(token: str, request: Request, container: AppContainer = Depends(get_container)) -> dict:
    _limit(request, container, "open", 30, 60)
    container.service.record_open(token)
    return {"recorded": True}


@router.post("/{token}/rsvp")
def submit_rsvp(
    token: str,
    body: RsvpRequest,
    request: Request,
    container: AppContainer = Depends(get_container),
) -> dict:
    _limit(request, container, "rsvp", 20, 60)
    return container.service.submit_rsvp(token, body)


@router.get("/{token}/wishlist")
def get_wishlist(token: str, request: Request, container: AppContainer = Depends(get_container)) -> dict:
    _limit(request, container, "wish", 60, 60)
    return container.service.public_wishlist(token)


@router.get("/{token}/portrait")
def get_portrait(token: str, request: Request, container: AppContainer = Depends(get_container)):
    _limit(request, container, "img", 60, 60)
    path = container.service.portrait_path(token)
    return FileResponse(path, media_type="image/webp")
