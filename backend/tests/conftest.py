"""Pytest fixtures providing isolated test apps and authenticated admin clients."""

from __future__ import annotations

import secrets
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def make_test_settings(tmp_path: Path, seed_sample: bool = True) -> Settings:
    return Settings(
        environment="test",
        storage_dir=tmp_path / "storage",
        frontend_dist=tmp_path / "no_dist",
        public_base_url="https://royalseventeen.example",
        workbook_timezone="Africa/Douala",
        cookie_secure=False,
        seed_sample_data=seed_sample,
        token_pepper=secrets.token_urlsafe(32).encode("utf-8"),
        link_encryption_key=Fernet.generate_key(),
        bootstrap_admin_username="admin",
        bootstrap_admin_password="TestAdmin!Password2026",
        bootstrap_admin_display_name="Achta",
        rate_limit_enabled=False,
        backup_interval_hours=0,
    )


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    return make_test_settings(tmp_path, seed_sample=True)


@pytest.fixture()
def client(settings: Settings):
    app = create_app(settings)
    with TestClient(app) as tc:
        yield tc


@pytest.fixture()
def admin_headers(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/admin/login",
        json={"username": "admin", "password": "TestAdmin!Password2026"},
    )
    assert res.status_code == 200, res.text
    csrf = res.json()["csrf_token"]
    return {"X-CSRF-Token": csrf}
