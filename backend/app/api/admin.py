"""Administrator API endpoints (session cookie + CSRF token)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import AppContainer, client_ip, get_container, require_admin, require_csrf
from app.core import constants as C
from app.core.errors import AppError, not_found
from app.schemas.requests import (
    BulkLinksRequest,
    ChangePasswordRequest,
    GuestCreate,
    GuestUpdate,
    ImportCommit,
    LoginRequest,
    MarkSentRequest,
    SettingsUpdate,
    WishItemCreate,
    WishItemUpdate,
    WishReorder,
)
from app.security.passwords import validate_password
from app.security.sessions import SESSION_COOKIE, Session
from app.services.event import event_info
from app.services.exporter import (
    export_attendees_report,
    export_import_template,
    export_invitation_links,
    export_status_report,
    recalculate_xlsx_if_supported,
)
from app.services.importer import commit_import, preview_import
from app.services.uploads import delete_portrait_file, save_portrait

router = APIRouter(prefix="/api/v1/admin", tags=["Administration"])

XLSX_MEDIA = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _xlsx_response(content: bytes, filename: str) -> Response:
    return Response(
        content=content,
        media_type=XLSX_MEDIA,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store, max-age=0",
        },
    )


# ------------------------------------------------------------------ auth
@router.post("/login")
def admin_login(
    body: LoginRequest,
    request: Request,
    response: Response,
    container: AppContainer = Depends(get_container),
) -> dict:
    ip = client_ip(request)
    if not container.limiter.hit(f"login:{ip}", 10, 300):
        raise AppError(429, "rate_limited", "Too many sign-in attempts. Please wait 5 minutes.")
    if not container.credentials.verify(body.username, body.password):
        raise AppError(401, "invalid_credentials", "Invalid username or password.")

    display_name, status = container.service.admin_display_name(body.username)
    if status != "Active":
        raise AppError(403, "account_disabled", "This administrator account is disabled.")

    session = container.sessions.create(body.username.lower(), display_name)
    container.service.record_admin_login(body.username.lower(), display_name)
    response.set_cookie(
        key=SESSION_COOKIE,
        value=session.session_id,
        httponly=True,
        secure=container.settings.cookie_secure,
        samesite="lax",
        max_age=container.settings.session_ttl_minutes * 60,
        path="/",
    )
    return {
        "username": session.username,
        "display_name": session.display_name,
        "csrf_token": session.csrf_token,
    }


@router.post("/logout")
def admin_logout(
    request: Request,
    response: Response,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    container.sessions.destroy(request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"signed_out": True}


@router.get("/me")
def admin_me(session: Session = Depends(require_admin)) -> dict:
    return {
        "username": session.username,
        "display_name": session.display_name,
        "csrf_token": session.csrf_token,
    }


@router.post("/change-password")
def change_password(
    body: ChangePasswordRequest,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    if not container.credentials.verify(session.username, body.current_password):
        raise AppError(401, "invalid_credentials", "Current password is incorrect.")
    try:
        validate_password(body.new_password)
    except ValueError as exc:
        raise AppError(422, "weak_password", str(exc)) from exc
    container.credentials.set_password(session.username, body.new_password)
    with container.store.transaction() as data:
        container.store.add_log(data, "Password Changed", "", f"{session.username} updated password", session.username)
    return {"updated": True}


# ------------------------------------------------------------------ dashboard
@router.get("/dashboard")
def get_dashboard(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.dashboard()


# ------------------------------------------------------------------ guests
@router.get("/guests")
def list_guests(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.list_guests()


@router.post("/guests", status_code=201)
def create_guest(
    body: GuestCreate,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.create_guest(body, session.username)


@router.get("/guests/{guest_id}")
def get_guest(
    guest_id: str,
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.get_guest(guest_id)


@router.patch("/guests/{guest_id}")
def update_guest(
    guest_id: str,
    body: GuestUpdate,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.update_guest(guest_id, body, session.username)


@router.delete("/guests/{guest_id}")
def delete_guest(
    guest_id: str,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    container.service.delete_guest(guest_id, session.username)
    return {"deleted": True}


@router.post("/guests/{guest_id}/regenerate-link")
def regenerate_link(
    guest_id: str,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.regenerate_link(guest_id, session.username)


@router.post("/guests/{guest_id}/revoke-link")
def revoke_link(
    guest_id: str,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.revoke_link(guest_id, session.username)


@router.post("/guests/{guest_id}/mark-sent")
def mark_sent(
    guest_id: str,
    body: MarkSentRequest | None = None,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    sent = True if body is None else body.sent
    return container.service.mark_sent(guest_id, sent, session.username)


@router.post("/guests/{guest_id}/reset-test")
def reset_test_guest(
    guest_id: str,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.reset_test_guest(guest_id, session.username)


@router.post("/guests/bulk-links")
def bulk_generate_links(
    body: BulkLinksRequest,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.bulk_generate_links(body.guest_ids, session.username)


@router.post("/guests/import/preview")
async def import_preview(
    file: UploadFile = File(...),
    _session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    content = await file.read()
    if len(content) > container.settings.max_upload_bytes:
        raise AppError(413, "file_too_large", "Import file must be under 2 MB.")
    with container.store.view() as data:
        return preview_import(data, file.filename or "", content)


@router.post("/guests/import")
def import_guests(
    body: ImportCommit,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return commit_import(container.service, body, session.username)


# ------------------------------------------------------------------ sample & launch flags
@router.post("/sample")
def create_sample(
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.create_sample(session.username)


@router.post("/flags/sample-approved")
def set_sample_approved(
    approved: bool = Query(True),
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.set_flag("Sample_Approved", approved, session.username)


@router.post("/flags/published")
def set_published(
    published: bool = Query(True),
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.set_flag("Publication_Status", published, session.username)


# ------------------------------------------------------------------ exports
@router.get("/export/excel")
def download_excel(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> Response:
    raw = container.store.export_bytes()
    content = recalculate_xlsx_if_supported(raw, container.settings.libreoffice_path)
    return _xlsx_response(content, "Birthday_Management.xlsx")


@router.get("/export/attendees")
def download_attendees(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> Response:
    with container.store.view() as data:
        content = export_attendees_report(data, container.settings.workbook_timezone)
    stamp = datetime.now().strftime("%Y%m%d")
    return _xlsx_response(content, f"Royal_Seventeen_Confirmed_Attendees_{stamp}.xlsx")


@router.get("/export/pending")
def download_pending(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> Response:
    with container.store.view() as data:
        content = export_status_report(data, C.RSVP_PENDING, "Pending_Invitations", container.settings.workbook_timezone)
    stamp = datetime.now().strftime("%Y%m%d")
    return _xlsx_response(content, f"Royal_Seventeen_Pending_Invitations_{stamp}.xlsx")


@router.get("/export/declined")
def download_declined(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> Response:
    with container.store.view() as data:
        content = export_status_report(data, C.RSVP_DECLINED, "Declined_Invitations", container.settings.workbook_timezone)
    stamp = datetime.now().strftime("%Y%m%d")
    return _xlsx_response(content, f"Royal_Seventeen_Declined_Invitations_{stamp}.xlsx")


@router.get("/export/links")
def download_links(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> Response:
    content = export_invitation_links(container.service)
    stamp = datetime.now().strftime("%Y%m%d")
    return _xlsx_response(content, f"Royal_Seventeen_Invitation_Links_{stamp}.xlsx")


@router.get("/export/import-template")
def download_import_template(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> Response:
    with container.store.view() as data:
        titles = event_info(data.settings).titles
    return _xlsx_response(export_import_template(titles), "Royal_Seventeen_Guest_Import_Template.xlsx")


# ------------------------------------------------------------------ history & logs
@router.get("/rsvp-history")
def get_rsvp_history(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.rsvp_history()


@router.get("/activity-logs")
def get_activity_logs(
    limit: int = Query(300, ge=1, le=2000),
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.activity_logs(limit=limit)


# ------------------------------------------------------------------ wishlist
@router.get("/wishlist")
def list_wishlist(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.admin_wishlist()


@router.post("/wishlist", status_code=201)
def create_wishlist_item(
    body: WishItemCreate,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.create_item(body, session.username)


@router.patch("/wishlist/{item_id}")
def update_wishlist_item(
    item_id: str,
    body: WishItemUpdate,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.update_item(item_id, body, session.username)


@router.delete("/wishlist/{item_id}")
def delete_wishlist_item(
    item_id: str,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    container.service.delete_item(item_id, session.username)
    return {"deleted": True}


@router.post("/wishlist/reorder")
def reorder_wishlist(
    body: WishReorder,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    container.service.reorder_items(body.item_ids, session.username)
    return {"reordered": True}


# ------------------------------------------------------------------ settings & portrait
@router.get("/settings")
def get_settings(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.get_settings()


@router.patch("/settings")
def update_settings(
    body: SettingsUpdate,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.service.update_settings(body.values, session.username)


@router.get("/settings/portrait")
def get_admin_portrait(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
):
    path = container.service.portrait_path(None)
    return FileResponse(path, media_type="image/webp")


@router.post("/settings/portrait")
async def upload_portrait(
    file: UploadFile = File(...),
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    content = await file.read()
    filename = save_portrait(content, container.settings.uploads_dir, container.settings.max_upload_bytes)
    previous = container.service.set_portrait(filename, session.username)
    delete_portrait_file(previous, container.settings.uploads_dir)
    return {"filename": filename, "has_portrait": True}


@router.delete("/settings/portrait")
def remove_portrait(
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    previous = container.service.set_portrait(None, session.username)
    delete_portrait_file(previous, container.settings.uploads_dir)
    return {"has_portrait": False}


# ------------------------------------------------------------------ backups
@router.post("/backup")
def create_backup(
    reason: Literal["manual", "before-edit", "before-publish"] = Query("manual"),
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    info = container.store.backup(reason=reason, force=True)
    with container.store.transaction() as data:
        container.store.add_log(data, "Backup Created", "", info.name if info else "", session.username)
    return {
        "name": info.name,
        "created_at": info.created_at.isoformat(),
        "size": info.size,
        "reason": info.reason,
    }


@router.get("/backups")
def list_backups(
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict:
    return {
        "backups": [
            {"name": b.name, "created_at": b.created_at.isoformat(), "size": b.size, "reason": b.reason}
            for b in container.store.list_backups()
        ]
    }


@router.get("/backups/{name}")
def download_backup(
    name: str,
    _session: Session = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> Response:
    path = container.store.backup_path(name)
    if path is None:
        raise not_found("Backup not found.")
    return _xlsx_response(path.read_bytes(), path.name)


@router.post("/backups/{name}/restore")
def restore_backup(
    name: str,
    session: Session = Depends(require_csrf),
    container: AppContainer = Depends(get_container),
) -> dict:
    try:
        container.store.restore(name, session.username)
    except FileNotFoundError as exc:
        raise not_found("Backup not found.") from exc
    return {"restored": name}
