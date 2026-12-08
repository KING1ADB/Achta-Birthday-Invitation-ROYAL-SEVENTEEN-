"""Application configuration loaded from environment variables.

All secrets come from the environment (or, for local development only, from an
auto-generated secrets file kept outside the workbook and outside Git).
"""

from __future__ import annotations

import json
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from cryptography.fernet import Fernet

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    try:
        return int(raw) if raw not in (None, "") else default
    except ValueError:
        return default


def _env_list(name: str, default: list[str]) -> list[str]:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass
class Settings:
    environment: str = "development"
    storage_dir: Path = PROJECT_DIR / "storage"
    workbook_name: str = "Birthday_Management.xlsx"
    frontend_dist: Path = PROJECT_DIR / "frontend" / "dist"
    public_base_url: str = "http://localhost:8000"
    workbook_timezone: str = "Africa/Douala"
    cors_origins: list[str] = field(default_factory=list)
    cookie_secure: bool = False
    session_ttl_minutes: int = 480
    session_idle_minutes: int = 120
    backup_retention: int = 200
    backup_interval_hours: int = 6
    seed_sample_data: bool = False
    token_pepper: bytes = b""
    link_encryption_key: bytes = b""
    bootstrap_admin_username: str | None = None
    bootstrap_admin_password: str | None = None
    bootstrap_admin_display_name: str = "Administrator"
    libreoffice_path: str | None = None
    rate_limit_enabled: bool = True
    max_upload_bytes: int = 2 * 1024 * 1024
    docs_enabled: bool = True

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def workbook_path(self) -> Path:
        return self.storage_dir / self.workbook_name

    @property
    def backups_dir(self) -> Path:
        return self.storage_dir / "backups"

    @property
    def secrets_dir(self) -> Path:
        return self.storage_dir / "secrets"

    @property
    def uploads_dir(self) -> Path:
        return self.storage_dir / "uploads"

    @property
    def credentials_path(self) -> Path:
        return self.secrets_dir / "admin_credentials.json"


def _load_or_create_dev_secrets(secrets_dir: Path) -> dict[str, str]:
    """Persist generated secrets so invitation links survive restarts in development."""
    secrets_dir.mkdir(parents=True, exist_ok=True)
    path = secrets_dir / "app_secrets.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    data = {
        "TOKEN_PEPPER": secrets.token_urlsafe(48),
        "LINK_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii"),
    }
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:  # pragma: no cover - Windows
        pass
    return data


def load_settings() -> Settings:
    env = os.environ.get("APP_ENV", "development").strip().lower()
    storage_dir = Path(os.environ.get("STORAGE_DIR") or (PROJECT_DIR / "storage")).resolve()
    public_base_url = (
        os.environ.get("PUBLIC_BASE_URL")
        or os.environ.get("RENDER_EXTERNAL_URL")
        or (f"https://{os.environ['RAILWAY_PUBLIC_DOMAIN']}" if os.environ.get("RAILWAY_PUBLIC_DOMAIN") else "")
        or "http://localhost:8000"
    ).rstrip("/")

    s = Settings(
        environment=env,
        storage_dir=storage_dir,
        frontend_dist=Path(os.environ.get("FRONTEND_DIST") or (PROJECT_DIR / "frontend" / "dist")).resolve(),
        public_base_url=public_base_url,
        workbook_timezone=os.environ.get("WORKBOOK_TIMEZONE", "Africa/Douala"),
        cors_origins=_env_list("CORS_ORIGINS", []),
        cookie_secure=_env_bool("COOKIE_SECURE", env == "production"),
        session_ttl_minutes=_env_int("SESSION_TTL_MINUTES", 480),
        session_idle_minutes=_env_int("SESSION_IDLE_MINUTES", 120),
        backup_retention=_env_int("BACKUP_RETENTION", 200),
        backup_interval_hours=_env_int("BACKUP_INTERVAL_HOURS", 6),
        seed_sample_data=_env_bool("SEED_SAMPLE_DATA", env != "production"),
        bootstrap_admin_username=os.environ.get("ADMIN_USERNAME") or None,
        bootstrap_admin_password=os.environ.get("ADMIN_PASSWORD") or None,
        bootstrap_admin_display_name=os.environ.get("ADMIN_DISPLAY_NAME", "Administrator"),
        libreoffice_path=os.environ.get("LIBREOFFICE_PATH") or None,
        rate_limit_enabled=_env_bool("RATE_LIMIT_ENABLED", True),
        docs_enabled=_env_bool("API_DOCS_ENABLED", env != "production"),
    )

    pepper = os.environ.get("TOKEN_PEPPER")
    enc_key = os.environ.get("LINK_ENCRYPTION_KEY")
    if not pepper or not enc_key:
        if s.is_production:
            raise RuntimeError(
                "TOKEN_PEPPER and LINK_ENCRYPTION_KEY must be set in production. "
                "Run `python -m app.cli generate-secrets` to create them."
            )
        generated = _load_or_create_dev_secrets(s.secrets_dir)
        pepper = pepper or generated["TOKEN_PEPPER"]
        enc_key = enc_key or generated["LINK_ENCRYPTION_KEY"]
    s.token_pepper = pepper.encode("utf-8")
    s.link_encryption_key = enc_key.encode("ascii")
    # Validate the Fernet key early so misconfiguration fails fast.
    Fernet(s.link_encryption_key)
    return s
