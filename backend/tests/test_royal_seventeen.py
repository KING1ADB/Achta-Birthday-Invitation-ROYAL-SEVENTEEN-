"""Comprehensive backend tests covering all Section 22 acceptance scenarios."""

from __future__ import annotations

import io
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from app.core import constants as C
from app.core.config import Settings
from app.main import create_app
from app.services.workbook_builder import ATTENDEES_ROW_FORMULA, DASHBOARD_FIRST_ROW, DASHBOARD_METRICS
from tests.conftest import make_test_settings


def _approve_and_publish(client: TestClient, headers: dict[str, str]) -> None:
    r1 = client.post("/api/v1/admin/flags/sample-approved?approved=true", headers=headers)
    assert r1.status_code == 200, r1.text
    r2 = client.post("/api/v1/admin/flags/published?published=true", headers=headers)
    assert r2.status_code == 200, r2.text


def _token_from_link(link: str) -> str:
    return link.rsplit("/invite/", 1)[1]


def test_health_and_security_headers(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["referrer-policy"] == "no-referrer"
    assert "noindex" in res.headers["x-robots-tag"]
    assert "no-store" in res.headers["cache-control"]


def test_admin_auth_and_csrf_protection(client: TestClient):
    # Unauthenticated access rejected
    assert client.get("/api/v1/admin/dashboard").status_code == 401
    # Wrong password rejected
    assert client.post("/api/v1/admin/login", json={"username": "admin", "password": "wrong-password"}).status_code == 401
    # Valid login succeeds
    res = client.post("/api/v1/admin/login", json={"username": "admin", "password": "TestAdmin!Password2026"})
    assert res.status_code == 200
    csrf = res.json()["csrf_token"]
    # Mutating without CSRF rejected
    assert client.post("/api/v1/admin/guests", json={"title": "Miss", "full_name": "Claire"}).status_code == 403
    # Mutating with CSRF succeeds
    r = client.post(
        "/api/v1/admin/guests",
        json={"title": "Miss", "full_name": "Claire"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    # Logout destroys session
    assert client.post("/api/v1/admin/logout", headers={"X-CSRF-Token": csrf}).status_code == 200
    assert client.get("/api/v1/admin/dashboard").status_code == 401


def test_sample_invitation_excluded_from_production_stats(client: TestClient, admin_headers: dict[str, str]):
    guests = client.get("/api/v1/admin/guests").json()["guests"]
    sample = next(g for g in guests if g["is_test"])
    assert sample["display_name"] == "Miss Sophia Example"
    assert sample["plus_one_allowed"] is True
    assert sample["invitation_link"]

    token = _token_from_link(sample["invitation_link"])
    # Sample works even in Draft mode
    inv = client.get(f"/api/v1/invitations/{token}")
    assert inv.status_code == 200
    assert inv.json()["guest"]["display_name"] == "Miss Sophia Example"
    assert "exclusively reserved for Miss Sophia Example" in inv.json()["texts"]["exclusive"]

    # Sample confirms YES + plus-one YES
    r = client.post(
        f"/api/v1/invitations/{token}/rsvp",
        json={"response": "yes", "plus_one": "yes", "plus_one_name": "Alex", "request_id": str(uuid.uuid4())},
    )
    assert r.status_code == 200
    assert r.json()["saved"] is True

    # Production dashboard stats must remain 0
    dash = client.get("/api/v1/admin/dashboard").json()["stats"]
    assert dash["total_registered"] == 0
    assert dash["confirmed"] == 0
    assert dash["total_attendees"] == 0


def test_invalid_and_revoked_links(client: TestClient, admin_headers: dict[str, str]):
    # Invalid link
    assert client.get("/api/v1/invitations/not-a-valid-token-at-all").status_code == 404

    _approve_and_publish(client, admin_headers)
    g = client.post(
        "/api/v1/admin/guests",
        json={"title": "Mr", "full_name": "Samuel Etouke", "plus_one_allowed": False},
        headers=admin_headers,
    ).json()
    g = client.post(f"/api/v1/admin/guests/{g['guest_id']}/regenerate-link", headers=admin_headers).json()
    old_token = _token_from_link(g["invitation_link"])
    assert client.get(f"/api/v1/invitations/{old_token}").status_code == 200

    # Regenerate revokes old token
    g2 = client.post(f"/api/v1/admin/guests/{g['guest_id']}/regenerate-link", headers=admin_headers).json()
    new_token = _token_from_link(g2["invitation_link"])
    assert old_token != new_token
    assert client.get(f"/api/v1/invitations/{old_token}").status_code == 404
    assert client.get(f"/api/v1/invitations/{new_token}").status_code == 200

    # Explicit revoke
    client.post(f"/api/v1/admin/guests/{g['guest_id']}/revoke-link", headers=admin_headers)
    assert client.get(f"/api/v1/invitations/{new_token}").status_code == 404


def test_rsvp_plus_one_rules_and_idempotency(client: TestClient, admin_headers: dict[str, str]):
    _approve_and_publish(client, admin_headers)
    # Guest with plus-one allowed
    g_plus = client.post(
        "/api/v1/admin/guests",
        json={"title": "Miss", "full_name": "Nadine Bella (+1)"},
        headers=admin_headers,
    ).json()
    assert g_plus["full_name"] == "Nadine Bella"  # (+1) stripped from display name
    assert g_plus["plus_one_allowed"] is True
    g_plus = client.post(f"/api/v1/admin/guests/{g_plus['guest_id']}/regenerate-link", headers=admin_headers).json()
    tok_plus = _token_from_link(g_plus["invitation_link"])

    # Guest WITHOUT plus-one
    g_solo = client.post(
        "/api/v1/admin/guests",
        json={"title": "Mr", "full_name": "Paul Kamga", "plus_one_allowed": False},
        headers=admin_headers,
    ).json()
    g_solo = client.post(f"/api/v1/admin/guests/{g_solo['guest_id']}/regenerate-link", headers=admin_headers).json()
    tok_solo = _token_from_link(g_solo["invitation_link"])

    # Unauthorised plus-one rejected on backend
    bad = client.post(
        f"/api/v1/invitations/{tok_solo}/rsvp",
        json={"response": "yes", "plus_one": "yes", "request_id": str(uuid.uuid4())},
    )
    assert bad.status_code == 422

    # YES alone -> 1 attendee (plus-one pending)
    req1 = str(uuid.uuid4())
    r1 = client.post(f"/api/v1/invitations/{tok_plus}/rsvp", json={"response": "yes", "request_id": req1})
    assert r1.status_code == 200
    assert r1.json()["guest"]["rsvp_status"] == C.RSVP_CONFIRMED
    assert r1.json()["guest"]["plus_one_status"] == C.PLUS_PENDING
    assert client.get("/api/v1/admin/dashboard").json()["stats"]["total_attendees"] == 1

    # Duplicate request_id is idempotent (replayed, no extra history row)
    hist_before = len(client.get("/api/v1/admin/rsvp-history").json()["history"])
    r_dup = client.post(f"/api/v1/invitations/{tok_plus}/rsvp", json={"response": "yes", "request_id": req1})
    assert r_dup.status_code == 200
    assert r_dup.json()["replayed"] is True
    assert len(client.get("/api/v1/admin/rsvp-history").json()["history"]) == hist_before

    # Confirm plus-one -> 2 attendees
    r2 = client.post(
        f"/api/v1/invitations/{tok_plus}/rsvp",
        json={"plus_one": "yes", "plus_one_name": "Marc", "request_id": str(uuid.uuid4())},
    )
    assert r2.status_code == 200
    assert client.get("/api/v1/admin/dashboard").json()["stats"]["total_attendees"] == 2

    # Decline plus-one -> 1 attendee
    r3 = client.post(
        f"/api/v1/invitations/{tok_plus}/rsvp",
        json={"plus_one": "no", "request_id": str(uuid.uuid4())},
    )
    assert r3.status_code == 200
    assert client.get("/api/v1/admin/dashboard").json()["stats"]["total_attendees"] == 1

    # Re-confirm plus-one then change primary YES -> NO resets plus-one
    client.post(f"/api/v1/invitations/{tok_plus}/rsvp", json={"plus_one": "yes", "request_id": str(uuid.uuid4())})
    r4 = client.post(f"/api/v1/invitations/{tok_plus}/rsvp", json={"response": "no", "request_id": str(uuid.uuid4())})
    assert r4.status_code == 200
    assert r4.json()["guest"]["rsvp_status"] == C.RSVP_DECLINED
    assert r4.json()["guest"]["plus_one_status"] == C.PLUS_PENDING
    assert client.get("/api/v1/admin/dashboard").json()["stats"]["total_attendees"] == 0

    # Revoking plus-one permission clears plus-one status
    client.post(f"/api/v1/invitations/{tok_plus}/rsvp", json={"response": "yes", "plus_one": "yes", "request_id": str(uuid.uuid4())})
    assert client.get("/api/v1/admin/dashboard").json()["stats"]["total_attendees"] == 2
    upd = client.patch(
        f"/api/v1/admin/guests/{g_plus['guest_id']}",
        json={"plus_one_allowed": False},
        headers=admin_headers,
    ).json()
    assert upd["plus_one_status"] == C.PLUS_NA
    assert client.get("/api/v1/admin/dashboard").json()["stats"]["total_attendees"] == 1


def test_calculation_acceptance_example_10_guests(client: TestClient, admin_headers: dict[str, str], settings: Settings):
    """Section 22 calculation acceptance example:
    10 registered, 10 sent, 6 confirmed primary, 2 declined, 2 pending, 3 confirmed plus-ones
    => Total confirmed attendees = 9, RSVP response rate = 80%, Primary confirmation rate = 60%.
    """
    _approve_and_publish(client, admin_headers)
    tokens: list[tuple[str, str, bool]] = []
    for i in range(10):
        plus = i < 4  # 4 eligible for plus-one
        g = client.post(
            "/api/v1/admin/guests",
            json={"title": "Miss", "full_name": f"Guest {i+1}", "plus_one_allowed": plus},
            headers=admin_headers,
        ).json()
        g = client.post(f"/api/v1/admin/guests/{g['guest_id']}/regenerate-link", headers=admin_headers).json()
        client.post(f"/api/v1/admin/guests/{g['guest_id']}/mark-sent", json={"sent": True}, headers=admin_headers)
        tokens.append((g["guest_id"], _token_from_link(g["invitation_link"]), plus))

    # 6 confirmed primary (first 3 with confirmed plus-one, 4th with pending plus-one, 5th & 6th without plus-one)
    for idx in range(6):
        _, tok, _ = tokens[idx]
        payload = {"response": "yes", "request_id": str(uuid.uuid4())}
        if idx < 3:
            payload["plus_one"] = "yes"
        assert client.post(f"/api/v1/invitations/{tok}/rsvp", json=payload).status_code == 200

    # 2 declined primary
    for idx in (6, 7):
        _, tok, _ = tokens[idx]
        assert client.post(f"/api/v1/invitations/{tok}/rsvp", json={"response": "no", "request_id": str(uuid.uuid4())}).status_code == 200

    # 2 remain pending (8, 9)
    stats = client.get("/api/v1/admin/dashboard").json()["stats"]
    assert stats["total_registered"] == 10
    assert stats["invitations_sent"] == 10
    assert stats["confirmed"] == 6
    assert stats["declined"] == 2
    assert stats["pending"] == 2
    assert stats["plus_ones_confirmed"] == 3
    assert stats["total_attendees"] == 9
    assert stats["response_rate"] == pytest.approx(0.8)
    assert stats["confirmation_rate"] == pytest.approx(0.6)

    # Verify the Excel workbook contains the exact formulas and server snapshot values
    wb = load_workbook(settings.workbook_path, data_only=False)
    assert set(wb.sheetnames) == {
        C.SHEET_DASHBOARD,
        C.SHEET_GUESTS,
        C.SHEET_HISTORY,
        C.SHEET_WISHLIST,
        C.SHEET_SETTINGS,
        C.SHEET_LOGS,
        C.SHEET_ADMINS,
    }
    ws_dash = wb[C.SHEET_DASHBOARD]
    for idx, (_label, formula, attr, _fmt) in enumerate(DASHBOARD_METRICS):
        row = DASHBOARD_FIRST_ROW + idx
        assert ws_dash.cell(row=row, column=2).value == formula
        assert ws_dash.cell(row=row, column=3).value == stats[attr]
    ws_guests = wb[C.SHEET_GUESTS]
    assert ws_guests.cell(row=2, column=14).value == ATTENDEES_ROW_FORMULA
    wb.close()


def test_concurrent_rsvp_submissions(client: TestClient, admin_headers: dict[str, str]):
    _approve_and_publish(client, admin_headers)
    tokens: list[str] = []
    for i in range(6):
        g = client.post(
            "/api/v1/admin/guests",
            json={"title": "Mr", "full_name": f"Concurrent {i}", "plus_one_allowed": False},
            headers=admin_headers,
        ).json()
        g = client.post(f"/api/v1/admin/guests/{g['guest_id']}/regenerate-link", headers=admin_headers).json()
        tokens.append(_token_from_link(g["invitation_link"]))

    def submit(tok: str) -> int:
        res = client.post(f"/api/v1/invitations/{tok}/rsvp", json={"response": "yes", "request_id": str(uuid.uuid4())})
        return res.status_code

    with ThreadPoolExecutor(max_workers=6) as pool:
        codes = list(pool.map(submit, tokens))

    assert all(c == 200 for c in codes)
    stats = client.get("/api/v1/admin/dashboard").json()["stats"]
    assert stats["confirmed"] == 6
    assert stats["total_attendees"] == 6


def test_formula_injection_prevention(client: TestClient, admin_headers: dict[str, str], settings: Settings):
    evil = "=CMD|' /C calc'!A0"
    g = client.post(
        "/api/v1/admin/guests",
        json={"title": "Mr", "full_name": evil, "admin_notes": "+1+1"},
        headers=admin_headers,
    ).json()
    assert g["full_name"] == evil

    wb = load_workbook(settings.workbook_path, data_only=False)
    ws = wb[C.SHEET_GUESTS]
    cell = next(ws.cell(row=r, column=3) for r in range(2, ws.max_row + 1) if ws.cell(row=r, column=1).value == g["guest_id"])
    assert cell.data_type == "s"
    assert cell.quotePrefix is True
    wb.close()


def test_bulk_guest_import_xlsx_and_csv(client: TestClient, admin_headers: dict[str, str]):
    _approve_and_publish(client, admin_headers)
    wb = Workbook()
    ws = wb.active
    ws.append(["Title", "Full Name", "Phone Number", "Plus One Allowed"])
    ws.append(["Miss", "Amina Ndiaye (+1)", "690000001", "No"])
    ws.append(["Mr", "Lucas Mbarga", "+237670000002", "No"])
    ws.append(["InvalidTitle", "Bad Row", "123", "Maybe"])
    buf = io.BytesIO()
    wb.save(buf)

    prev = client.post(
        "/api/v1/admin/guests/import/preview",
        files={"file": ("guests.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=admin_headers,
    )
    assert prev.status_code == 200, prev.text
    body = prev.json()
    assert body["total_rows"] == 3
    assert body["valid_rows"] == 2
    assert body["error_rows"] == 1
    assert body["rows"][0]["full_name"] == "Amina Ndiaye"
    assert body["rows"][0]["plus_one_allowed"] is True
    assert body["rows"][0]["phone_number"] == "+237690000001"

    commit = client.post(
        "/api/v1/admin/guests/import",
        json={
            "generate_links": True,
            "rows": [
                {
                    "title": r["title"],
                    "full_name": r["full_name"],
                    "phone_number": r["phone_number"],
                    "plus_one_allowed": r["plus_one_allowed"],
                    "include": r["include"],
                }
                for r in body["rows"]
            ],
        },
        headers=admin_headers,
    )
    assert commit.status_code == 200, commit.text
    assert commit.json()["imported"] == 2

    guests = client.get("/api/v1/admin/guests").json()["guests"]
    amina = next(g for g in guests if g["full_name"] == "Amina Ndiaye")
    assert amina["has_link"] is True
    assert amina["whatsapp_url"].startswith("https://wa.me/237690000001?text=")


def test_wishlist_exports_backup_restore_and_restart_persistence(tmp_path: Path):
    cfg = make_test_settings(tmp_path, seed_sample=True)
    app1 = create_app(cfg)
    with TestClient(app1) as c1:
        csrf = c1.post("/api/v1/admin/login", json={"username": "admin", "password": "TestAdmin!Password2026"}).json()["csrf_token"]
        h = {"X-CSRF-Token": csrf}

        # Add wishlist item
        created = c1.post(
            "/api/v1/admin/wishlist",
            json={"name": "Silver Watch", "category": "Accessories", "estimated_price": 75000, "priority": "High"},
            headers=h,
        )
        assert created.status_code == 201
        item_id = created.json()["id"]

        # Create backup before deleting
        bak = c1.post("/api/v1/admin/backup?reason=manual", headers=h).json()
        assert bak["name"].endswith("_manual.xlsx")

        # Exports all return valid xlsx
        for ep in ("excel", "attendees", "pending", "declined", "links", "import-template"):
            r = c1.get(f"/api/v1/admin/export/{ep}")
            assert r.status_code == 200
            assert r.content[:2] == b"PK"

        # Delete wishlist item, then restore backup
        assert c1.delete(f"/api/v1/admin/wishlist/{item_id}", headers=h).status_code == 200
        assert not any(w["id"] == item_id for w in c1.get("/api/v1/admin/wishlist").json()["items"])

        assert c1.post(f"/api/v1/admin/backups/{bak['name']}/restore", headers=h).status_code == 200
        assert any(w["id"] == item_id for w in c1.get("/api/v1/admin/wishlist").json()["items"])

    # Restart application with the same storage_dir — data must persist without loss
    app2 = create_app(cfg)
    with TestClient(app2) as c2:
        csrf2 = c2.post("/api/v1/admin/login", json={"username": "admin", "password": "TestAdmin!Password2026"}).json()["csrf_token"]
        items = c2.get("/api/v1/admin/wishlist", headers={"X-CSRF-Token": csrf2}).json()["items"]
        assert any(w["name"] == "Silver Watch" for w in items)
