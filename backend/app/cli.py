"""Administrative & DevOps CLI for Royal Seventeen.

Usage:
  python -m app.cli generate-secrets
  python -m app.cli create-admin --username admin --display-name "Achta"
  python -m app.cli verify-workbook
  python -m app.cli backup --reason manual
  python -m app.cli restore --name Birthday_Management_....xlsx
  python -m app.cli purge-data --confirm
"""

from __future__ import annotations

import argparse
import getpass
import secrets
import sys

from cryptography.fernet import Fernet

from app.core.config import load_settings
from app.security.passwords import CredentialStore, validate_password
from app.services.excel_store import ExcelStore
from app.services.models import AdminMeta
from app.services.stats import compute_stats
from app.services.workbook_loader import parse_workbook
from app.utils.text import utc_now


def cmd_generate_secrets(_args) -> int:
    print("# Copy these into your production .env file (keep secret, never commit to Git):")
    print(f"TOKEN_PEPPER={secrets.token_urlsafe(48)}")
    print(f"LINK_ENCRYPTION_KEY={Fernet.generate_key().decode('ascii')}")
    return 0


def cmd_create_admin(args) -> int:
    cfg = load_settings()
    password = args.password or getpass.getpass("Admin password (min 12 chars, 3 char classes): ")
    validate_password(password)
    creds = CredentialStore(cfg.credentials_path)
    username = args.username.strip().lower()
    creds.set_password(username, password)

    store = ExcelStore(cfg.workbook_path, cfg.backups_dir, cfg.workbook_timezone, cfg.backup_retention)
    store.initialize()
    with store.transaction() as data:
        existing = next((a for a in data.admins if a.username.lower() == username), None)
        if existing:
            existing.display_name = args.display_name
            existing.account_status = "Active"
        else:
            data.admins.append(
                AdminMeta(
                    admin_id=data.next_admin_id(),
                    display_name=args.display_name,
                    username=username,
                    role="Owner",
                    account_status="Active",
                    created_at=utc_now(),
                )
            )
        store.add_log(data, "Admin Created/Updated", "", f"CLI updated admin '{username}'", "CLI")
    print(f"Administrator '{username}' saved successfully.")
    return 0


def cmd_verify_workbook(_args) -> int:
    cfg = load_settings()
    if not cfg.workbook_path.exists():
        print(f"ERROR: Workbook not found at {cfg.workbook_path}", file=sys.stderr)
        return 1
    data = parse_workbook(cfg.workbook_path, cfg.workbook_timezone)
    stats = compute_stats(data.guests)
    print(f"Workbook OK: {cfg.workbook_path}")
    print(f"  Registered guests (active, non-test): {stats.total_registered}")
    print(f"  Confirmed primary: {stats.confirmed} | Confirmed plus-ones: {stats.plus_ones_confirmed} | Total attendees: {stats.total_attendees}")
    print(f"  RSVP history entries: {len(data.history)} | Wishlist items: {len(data.wishlist)} | Logs: {len(data.logs)}")
    return 0


def cmd_backup(args) -> int:
    cfg = load_settings()
    store = ExcelStore(cfg.workbook_path, cfg.backups_dir, cfg.workbook_timezone, cfg.backup_retention)
    store.initialize()
    info = store.backup(reason=args.reason, force=True)
    print(f"Backup created: {info.name} ({info.size} bytes)")
    return 0


def cmd_restore(args) -> int:
    cfg = load_settings()
    store = ExcelStore(cfg.workbook_path, cfg.backups_dir, cfg.workbook_timezone, cfg.backup_retention)
    store.initialize()
    store.restore(args.name, performed_by="CLI")
    print(f"Restored workbook from: {args.name}")
    return 0


def cmd_purge_data(args) -> int:
    if not args.confirm:
        print("Pass --confirm to permanently remove all guest data, RSVP history, and backups after the event.", file=sys.stderr)
        return 1
    cfg = load_settings()
    for path in (cfg.workbook_path, cfg.workbook_path.with_name(cfg.workbook_path.name + ".lock")):
        path.unlink(missing_ok=True)
    if cfg.backups_dir.exists():
        for f in cfg.backups_dir.iterdir():
            if f.is_file():
                f.unlink(missing_ok=True)
    if cfg.uploads_dir.exists():
        for f in cfg.uploads_dir.iterdir():
            if f.is_file():
                f.unlink(missing_ok=True)
    print("All event guest data, backups, and uploaded portraits have been permanently deleted.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="royal-seventeen-cli")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("generate-secrets").set_defaults(func=cmd_generate_secrets)

    p_admin = sub.add_parser("create-admin")
    p_admin.add_argument("--username", required=True)
    p_admin.add_argument("--display-name", default="Administrator")
    p_admin.add_argument("--password", default=None)
    p_admin.set_defaults(func=cmd_create_admin)

    sub.add_parser("verify-workbook").set_defaults(func=cmd_verify_workbook)

    p_bak = sub.add_parser("backup")
    p_bak.add_argument("--reason", default="cli")
    p_bak.set_defaults(func=cmd_backup)

    p_res = sub.add_parser("restore")
    p_res.add_argument("--name", required=True)
    p_res.set_defaults(func=cmd_restore)

    p_purge = sub.add_parser("purge-data")
    p_purge.add_argument("--confirm", action="store_true")
    p_purge.set_defaults(func=cmd_purge_data)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
