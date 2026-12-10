"""FastAPI application factory for Royal Seventeen."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.admin import router as admin_router
from app.api.deps import AppContainer
from app.api.public import router as public_router
from app.core import constants as C
from app.core.config import Settings, load_settings
from app.core.errors import AppError
from app.security.headers import RedactTokensFilter, SecurityHeadersMiddleware
from app.security.passwords import CredentialStore
from app.security.rate_limit import RateLimiter
from app.security.sessions import SessionManager
from app.security.tokens import TokenService
from app.services.domain import SAMPLE_NAME, EventService
from app.services.excel_store import ExcelStore, StorageError
from app.services.models import AdminMeta, Data, Guest, WishItem
from app.utils.text import utc_now

log = logging.getLogger("royal.app")


def _configure_logging() -> None:
    redactor = RedactTokensFilter()
    for name in ("", "uvicorn", "uvicorn.access", "uvicorn.error", "royal.app", "royal.storage"):
        logger = logging.getLogger(name)
        if not any(isinstance(f, RedactTokensFilter) for f in logger.filters):
            logger.addFilter(redactor)


def _seed_initial_data(data: Data, tokens: TokenService, seed_sample: bool) -> None:
    if not seed_sample:
        return
    now = utc_now()
    sample_token = tokens.generate()
    data.guests.append(
        Guest(
            guest_id=data.next_guest_id(),
            title="Miss",
            full_name=SAMPLE_NAME,
            phone_number="+237690000000",
            plus_one_allowed=True,
            token_hash=tokens.hash(sample_token),
            link_encrypted=tokens.encrypt(sample_token),
            invitation_status=C.INV_NOT_SENT,
            rsvp_status=C.RSVP_PENDING,
            plus_one_status=C.PLUS_PENDING,
            last_updated_at=now,
            admin_notes="Sample invitation (+1 allowed) for review and testing. Excluded from production statistics.",
            is_active=True,
            is_test=True,
        )
    )
    sample_solo_token = tokens.generate()
    data.guests.append(
        Guest(
            guest_id=data.next_guest_id(),
            title="Mr",
            full_name="Daniel Example",
            phone_number="+237690000001",
            plus_one_allowed=False,
            token_hash=tokens.hash(sample_solo_token),
            link_encrypted=tokens.encrypt(sample_solo_token),
            invitation_status=C.INV_NOT_SENT,
            rsvp_status=C.RSVP_PENDING,
            plus_one_status=C.PLUS_NA,
            last_updated_at=now,
            admin_notes="Second sample invitation (solo guest, no +1) for testing. Excluded from production statistics.",
            is_active=True,
            is_test=True,
        )
    )
    wishlist_items = [
        # Fashion
        ("New Balance Sneakers", "Fashion", "Preferably in blue.", None, "High", 10, "/wishlist/new-balance.webp"),
        ("Veils (Modal & Jersey)", "Fashion", "Modal and jersey veils, preferably in many colours.", None, "High", 20, "/wishlist/veils.webp"),
        ("Beautiful Hijabs", "Fashion", "Very beautiful, elegant hijabs.", None, "High", 30, "/wishlist/hijabs.webp"),
        ("Cute Prayer Outfits", "Fashion", "Comfortable and cute prayer outfits.", None, "Medium", 40, "/wishlist/prayer-outfits.webp"),
        ("Daniel Caesar Shirt (Size M)", "Fashion", "A Daniel Caesar shirt in size M (taille M).", None, "Medium", 50, "/wishlist/daniel-caesar.webp"),
        ("Long Beautiful Skirts", "Fashion", "Long, flowing, beautiful skirts.", None, "Medium", 60, "/wishlist/long-skirts.webp"),
        ("Beautiful Top to Match My Skirt", "Fashion", "A beautiful top that goes well with long skirts.", None, "Medium", 70, "/wishlist/matching-top.webp"),
        # Beauty
        ("Good Perfume", "Beauty", "A lovely, long-lasting signature perfume.", None, "High", 80, "/wishlist/perfume.webp"),
        ("Skincare Products (x2 each)", "Beauty", "All my skincare products — two bottles each so I can keep them for long.", None, "High", 90, "/wishlist/skincare.webp"),
        ("Kiko Lip Gloss", "Beauty", "Kiko Milano lip gloss.", None, "Medium", 100, "/wishlist/kiko-gloss.webp"),
        # Accessories
        ("Fine Jewelry (Earrings, Bracelet & Rings)", "Accessories", "Earrings, bracelet (gold or silver — I'm a silver girl though!), and cute, fine rings.", None, "High", 110, "/wishlist/jewelry.webp"),
        ("Sac à Main (Handbag)", "Accessories", "A chic handbag (sac à main).", None, "Medium", 120, "/wishlist/handbag.webp"),
        ("Cute Phone Cases", "Accessories", "Cute phone cases.", None, "Low", 130, "/wishlist/phone-cases.webp"),
        # Electronics
        ("Nintendo Switch Games", "Electronics", "Games for my Nintendo Switch.", None, "High", 140, "/wishlist/switch-games.webp"),
        ("Ice Making Machine", "Electronics", "A compact ice making machine.", None, "Medium", 150, "/wishlist/ice-maker.webp"),
        # Books
        ("The Hamilton Book", "Books", "The Hamilton book (Hamilton: The Revolution).", None, "Medium", 160, "/wishlist/hamilton-book.webp"),
        # Experiences
        ("Hamilton Performance by My Friends", "Experiences", "My friends should perform Hamilton for me — either Act 1 or Act 2, or both, because why not!", None, "High", 170, ""),
        ("Hamilton Monopoly Board Game", "Experiences", "Monopoly: Hamilton Edition board game.", None, "Medium", 180, "/wishlist/hamilton-monopoly.webp"),
        ("A Cute Handwritten Letter", "Experiences", "A heartfelt, good, cute personal letter.", None, "High", 190, "/wishlist/handwritten-letter.webp"),
        # Other
        ("Bouquets of Flowers (No Roses!)", "Other", "Many types of flowers — I am not a fan of roses, so please no roses!", None, "High", 200, "/wishlist/bouquets.webp"),
        ("Small Doudou (Plushie)", "Other", "A cute small doudou.", None, "Low", 220, "/wishlist/doudou.webp"),
    ]
    for name, cat, desc, price, prio, order, img in wishlist_items:
        data.wishlist.append(
            WishItem(
                item_id=data.next_item_id(),
                name=name,
                category=cat,
                description=desc,
                estimated_price=price,
                currency="XAF",
                image_url=img,
                priority=prio,
                display_order=order,
                availability="Available",
                is_visible=True,
                created_at=now,
                updated_at=now,
            )
        )


DEFAULT_WISHLIST_IMAGES: dict[str, str] = {
    "new balance": "/wishlist/new-balance.webp",
    "veils": "/wishlist/veils.webp",
    "hijabs": "/wishlist/hijabs.webp",
    "prayer outfit": "/wishlist/prayer-outfits.webp",
    "daniel caesar": "/wishlist/daniel-caesar.webp",
    "skirt": "/wishlist/long-skirts.webp",
    "top": "/wishlist/matching-top.webp",
    "perfume": "/wishlist/perfume.webp",
    "skincare": "/wishlist/skincare.webp",
    "kiko": "/wishlist/kiko-gloss.webp",
    "jewelry": "/wishlist/jewelry.webp",
    "sac": "/wishlist/handbag.webp",
    "phone case": "/wishlist/phone-cases.webp",
    "switch": "/wishlist/switch-games.webp",
    "ice making": "/wishlist/ice-maker.webp",
    "hamilton book": "/wishlist/hamilton-book.webp",
    "monopoly": "/wishlist/hamilton-monopoly.webp",
    "letter": "/wishlist/handwritten-letter.webp",
    "bouquet": "/wishlist/bouquets.webp",
    "doudou": "/wishlist/doudou.webp",
}


def _backfill_wishlist_images(store: ExcelStore) -> None:
    """Attach bundled wishlist images to existing items whose image_url is still empty."""
    with store.transaction() as data:
        updated = 0
        for item in data.wishlist:
            if item.image_url:
                continue
            low = item.name.lower()
            # Match "top" before "skirt" because "Beautiful Top to Match My Skirt" contains both
            if "top" in low:
                item.image_url = "/wishlist/matching-top.webp"
                item.updated_at = utc_now()
                updated += 1
                continue
            for keyword, path in DEFAULT_WISHLIST_IMAGES.items():
                if keyword in low:
                    item.image_url = path
                    item.updated_at = utc_now()
                    updated += 1
                    break
        if updated:
            store.add_log(data, "Wishlist Images Updated", "", f"Populated {updated} wishlist item image(s)", "System")
        else:
            store.skip_save()


def _bootstrap_admin(settings: Settings, store: ExcelStore, creds: CredentialStore) -> None:
    if creds.has_any():
        return
    username = (settings.bootstrap_admin_username or "").strip().lower()
    password = settings.bootstrap_admin_password or ""
    display = settings.bootstrap_admin_display_name or "Administrator"

    if username and password:
        creds.set_password(username, password)
    elif not settings.is_production:
        username = "admin"
        password = "RoyalSeventeen!2026"
        creds.set_password(username, password)
        log.warning(
            "Development mode: created default admin account '%s' with password '%s'. "
            "Change this password before deploying to production.",
            username,
            password,
        )
    else:
        log.warning(
            "No administrator account configured. Run `python -m app.cli create-admin` "
            "or set ADMIN_USERNAME and ADMIN_PASSWORD before deploying."
        )
        return

    with store.transaction() as data:
        if not any(a.username.lower() == username for a in data.admins):
            data.admins.append(
                AdminMeta(
                    admin_id=data.next_admin_id(),
                    display_name=display,
                    username=username,
                    role="Owner",
                    account_status="Active",
                    created_at=utc_now(),
                )
            )
            store.add_log(data, "Admin Bootstrapped", "", f"Administrator '{username}' initialised", "System")
        else:
            store.skip_save()


async def _backup_loop(store: ExcelStore, interval_hours: int) -> None:
    seconds = max(300, interval_hours * 3600)
    while True:
        await asyncio.sleep(seconds)
        try:
            store.backup(reason="scheduled", force=False)
        except Exception:  # noqa: BLE001
            log.exception("Scheduled backup failed")


def create_app(settings: Settings | None = None) -> FastAPI:
    _configure_logging()
    cfg = settings or load_settings()

    store = ExcelStore(
        workbook_path=cfg.workbook_path,
        backups_dir=cfg.backups_dir,
        workbook_tz=cfg.workbook_timezone,
        backup_retention=cfg.backup_retention,
    )
    tokens = TokenService(cfg.token_pepper, cfg.link_encryption_key, cfg.public_base_url)
    credentials = CredentialStore(cfg.credentials_path)
    sessions = SessionManager(cfg.session_ttl_minutes, cfg.session_idle_minutes)
    limiter = RateLimiter(enabled=cfg.rate_limit_enabled)
    service = EventService(store=store, tokens=tokens, settings=cfg)
    container = AppContainer(
        settings=cfg,
        store=store,
        tokens=tokens,
        credentials=credentials,
        sessions=sessions,
        limiter=limiter,
        service=service,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        outcome = store.initialize(seed=lambda d: _seed_initial_data(d, tokens, cfg.seed_sample_data))
        log.info("Workbook initialised (%s): %s", outcome, cfg.workbook_path)
        _backfill_wishlist_images(store)
        _bootstrap_admin(cfg, store, credentials)
        task: asyncio.Task | None = None
        if cfg.backup_interval_hours > 0 and cfg.environment != "test":
            task = asyncio.create_task(_backup_loop(store, cfg.backup_interval_hours))
        try:
            yield
        finally:
            if task:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

    app = FastAPI(
        title="Royal Seventeen API",
        version="1.0.0",
        description="Personalised 17th Birthday Invitation & Excel-backed Attendance Management API",
        docs_url="/api/docs" if cfg.docs_enabled else None,
        redoc_url="/api/redoc" if cfg.docs_enabled else None,
        openapi_url="/api/openapi.json" if cfg.docs_enabled else None,
        lifespan=lifespan,
    )
    app.state.container = container

    # Middleware
    app.add_middleware(SecurityHeadersMiddleware, hsts=cfg.is_production)
    if cfg.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cfg.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Content-Type", "X-CSRF-Token"],
        )

    # Exception handlers
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        payload: dict = {"error": {"code": exc.code, "message": exc.message}}
        if exc.details is not None:
            payload["error"]["details"] = exc.details
        return JSONResponse(status_code=exc.status, content=payload)

    @app.exception_handler(StorageError)
    async def handle_storage_error(_request: Request, _exc: StorageError) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={"error": {"code": "storage_unavailable", "message": "Unable to save changes right now. Please try again in a moment."}},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_request: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else None
        msg = first.get("msg", "Invalid request data.") if first else "Invalid request data."
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "validation_error", "message": msg}},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(_request: Request, _exc: Exception) -> JSONResponse:
        log.exception("Unhandled server error")
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "internal_error", "message": "An unexpected error occurred. Please try again."}},
        )

    # Health check
    @app.get("/api/health", tags=["System"])
    def health() -> dict:
        info = store.file_info()
        return {"status": "ok" if info["exists"] else "degraded", "workbook": info}

    # Routers
    app.include_router(public_router)
    app.include_router(admin_router)

    # Frontend SPA static serving (when dist exists)
    dist: Path = cfg.frontend_dist
    if dist.is_dir():
        assets_dir = dist / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str):
            if full_path.startswith("api/"):
                return JSONResponse(status_code=404, content={"error": {"code": "not_found", "message": "Endpoint not found."}})
            candidate = (dist / full_path).resolve()
            if full_path and candidate.is_file():
                try:
                    candidate.relative_to(dist.resolve())
                    return FileResponse(candidate)
                except ValueError:
                    pass
            index_file = dist / "index.html"
            if index_file.is_file():
                return FileResponse(index_file)
            return JSONResponse(status_code=404, content={"error": {"code": "not_found", "message": "Not found."}})

    return app


app = create_app()
