"""The single gateway to Birthday_Management.xlsx.

Responsibilities
----------------
* Automatic workbook creation (never overwriting an existing workbook).
* Serialised read-modify-write transactions (thread lock + cross-process file lock).
* Atomic replacement: write to a temp file, fsync, verify by re-opening, then os.replace.
* Detection of external edits (e.g. the file was edited in Excel and re-uploaded):
  the workbook on disk is reloaded before the next read/transaction.
* Recovery from interrupted writes / corrupt files using the latest valid backup.
* Timestamped backups with retention, integrity verification and restore.
"""

from __future__ import annotations

import copy
import logging
import os
import re
import shutil
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from filelock import FileLock, Timeout

from app.core import constants as C
from app.services.models import Data, LogEntry
from app.services.workbook_builder import build_workbook
from app.services.workbook_loader import WorkbookFormatError, parse_workbook
from app.utils.text import clean_text, utc_now

log = logging.getLogger("royal.storage")

BACKUP_NAME_RE = re.compile(r"^Birthday_Management_(\d{8}-\d{6}(?:-\d{3})?)(?:_([a-z0-9-]{1,40}))?\.xlsx$")


class StorageError(Exception):
    """Raised when the workbook cannot be saved. Callers must not report success."""


@dataclass
class BackupInfo:
    name: str
    created_at: datetime
    size: int
    reason: str


class ExcelStore:
    def __init__(self, workbook_path: Path, backups_dir: Path, workbook_tz: str, backup_retention: int = 200):
        self.path = workbook_path
        self.backups_dir = backups_dir
        self.tz = workbook_tz
        self.retention = backup_retention
        self.tmp_path = workbook_path.with_name(workbook_path.stem + ".tmp.xlsx")
        self._lock = threading.RLock()
        self._file_lock = FileLock(str(workbook_path.with_name(workbook_path.name + ".lock")), timeout=30)
        self._data: Data | None = None
        self._disk_signature: tuple[int, int] | None = None
        self._last_backup_signature: tuple[int, int] | None = None
        self.last_saved_at: datetime | None = None
        self.change_counter = 0
        self._skip = False

    # ------------------------------------------------------------------ lifecycle
    def initialize(self, seed: "callable | None" = None) -> str:
        """Load (or create) the workbook. Returns a short description of what happened."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.backups_dir.mkdir(parents=True, exist_ok=True)
        with self._lock, self._locked_file():
            outcome = "loaded"
            if self.tmp_path.exists():
                # A previous write was interrupted before the atomic replace: the main file is intact.
                log.warning("Removing leftover temporary workbook from an interrupted write")
                self.tmp_path.unlink(missing_ok=True)
            if self.path.exists():
                try:
                    self._data = parse_workbook(self.path, self.tz)
                except WorkbookFormatError as exc:
                    log.error("Workbook is unreadable (%s); attempting recovery from backup", exc)
                    self._quarantine_corrupt()
                    outcome = self._recover_from_backup_locked()
            else:
                backups = self.list_backups()
                if backups:
                    log.warning("Workbook missing; restoring latest valid backup")
                    outcome = self._recover_from_backup_locked()
                else:
                    self._data = Data()
                    if seed:
                        seed(self._data)
                    self._add_log_locked("Workbook Created", "", "New Birthday_Management.xlsx workbook created", "System")
                    self._save_locked()
                    outcome = "created"
            self._ensure_settings_complete()
            self._disk_signature = self._signature()
            if outcome != "created":
                self._backup_locked("startup")
            return outcome

    def _ensure_settings_complete(self) -> None:
        assert self._data is not None
        for key, value in C.SETTINGS_DEFAULTS.items():
            self._data.settings.setdefault(key, value)

    # ------------------------------------------------------------------ locking
    @contextmanager
    def _locked_file(self) -> Iterator[None]:
        try:
            with self._file_lock:
                yield
        except Timeout as exc:
            raise StorageError("The workbook is busy. Please try again.") from exc

    def _signature(self) -> tuple[int, int] | None:
        try:
            st = self.path.stat()
            return (st.st_mtime_ns, st.st_size)
        except FileNotFoundError:
            return None

    def _refresh_if_changed_locked(self) -> None:
        sig = self._signature()
        if sig is not None and sig != self._disk_signature:
            try:
                fresh = parse_workbook(self.path, self.tz)
            except WorkbookFormatError as exc:
                log.error("Workbook changed on disk but is unreadable (%s); keeping in-memory copy", exc)
                self._quarantine_corrupt()
                self._save_locked()
                return
            log.info("Workbook changed on disk; reloaded")
            self._data = fresh
            self._ensure_settings_complete()
            self._disk_signature = sig
            self.change_counter += 1
        elif sig is None and self._data is not None:
            log.warning("Workbook deleted from disk; rewriting from memory")
            self._save_locked()

    # ------------------------------------------------------------------ public API
    def read(self) -> Data:
        """Return a consistent snapshot for read-only use (deep copy, safe outside the lock)."""
        with self._lock:
            with self._locked_file():
                self._refresh_if_changed_locked()
            assert self._data is not None
            return copy.deepcopy(self._data)

    @contextmanager
    def view(self) -> Iterator[Data]:
        """Read-only access without copying. Callers must not mutate or hold references."""
        with self._lock:
            with self._locked_file():
                self._refresh_if_changed_locked()
            assert self._data is not None
            yield self._data

    @contextmanager
    def transaction(self) -> Iterator[Data]:
        """Serialised read-modify-write. Changes are discarded if the save fails."""
        with self._lock, self._locked_file():
            self._refresh_if_changed_locked()
            assert self._data is not None
            snapshot = copy.deepcopy(self._data)
            self._skip = False
            try:
                yield self._data
                if not self._skip:
                    self._save_locked()
            except BaseException:
                self._data = snapshot
                raise
            finally:
                self._skip = False

    def skip_save(self) -> None:
        """Inside a transaction: nothing changed, so do not rewrite the workbook."""
        self._skip = True

    def add_log(self, data: Data, action: str, guest_id: str, description: str, performed_by: str, result: str = "Success") -> None:
        entry = LogEntry(
            log_id=data.next_log_id(),
            timestamp=utc_now(),
            action=clean_text(action, 80),
            guest_id=guest_id,
            description=clean_text(description, 500),
            performed_by=clean_text(performed_by, 60),
            result=result,
        )
        data.logs.append(entry)
        if len(data.logs) > C.MAX_ACTIVITY_LOGS:
            del data.logs[: len(data.logs) - C.MAX_ACTIVITY_LOGS]

    def _add_log_locked(self, action: str, guest_id: str, description: str, performed_by: str) -> None:
        assert self._data is not None
        self.add_log(self._data, action, guest_id, description, performed_by)

    # ------------------------------------------------------------------ saving
    def _save_locked(self) -> None:
        assert self._data is not None
        saved_at = utc_now()
        try:
            wb = build_workbook(self._data, self.tz, saved_at)
            with open(self.tmp_path, "wb") as handle:
                wb.save(handle)
                handle.flush()
                os.fsync(handle.fileno())
            # Integrity verification before the file becomes authoritative.
            parse_workbook(self.tmp_path, self.tz)
            self._replace_with_retry(self.tmp_path, self.path)
        except Exception as exc:  # noqa: BLE001
            self.tmp_path.unlink(missing_ok=True)
            log.exception("Workbook save failed")
            raise StorageError("The workbook could not be saved.") from exc
        self._disk_signature = self._signature()
        self.last_saved_at = saved_at
        self.change_counter += 1

    @staticmethod
    def _replace_with_retry(src: Path, dst: Path, attempts: int = 8) -> None:
        for attempt in range(attempts):
            try:
                os.replace(src, dst)
                return
            except PermissionError:
                # Windows: the target may be briefly locked (antivirus / Excel preview).
                if attempt == attempts - 1:
                    raise
                time.sleep(0.15 * (attempt + 1))

    # ------------------------------------------------------------------ backups
    def _quarantine_corrupt(self) -> None:
        if not self.path.exists():
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        target = self.backups_dir / f"corrupt_{stamp}_{self.path.name}"
        try:
            shutil.copy2(self.path, target)
        except OSError:
            log.exception("Could not quarantine corrupt workbook")

    def _recover_from_backup_locked(self) -> str:
        for info in self.list_backups():
            candidate = self.backups_dir / info.name
            try:
                self._data = parse_workbook(candidate, self.tz)
            except WorkbookFormatError:
                log.warning("Backup %s is not readable, trying an older one", info.name)
                continue
            self._ensure_settings_complete()
            self._add_log_locked("Workbook Recovered", "", f"Workbook restored automatically from backup {info.name}", "System")
            self._save_locked()
            return f"recovered:{info.name}"
        raise StorageError("The workbook is corrupt and no valid backup is available. Manual recovery is required.")

    def backup(self, reason: str = "manual", force: bool = True) -> BackupInfo | None:
        with self._lock, self._locked_file():
            self._refresh_if_changed_locked()
            if not force and self._signature() == self._last_backup_signature:
                return None
            return self._backup_locked(reason)

    def _backup_locked(self, reason: str) -> BackupInfo | None:
        if not self.path.exists():
            return None
        now = datetime.now()
        stamp = now.strftime("%Y%m%d-%H%M%S") + f"-{now.microsecond // 1000:03d}"
        safe_reason = re.sub(r"[^a-z0-9-]", "-", reason.lower())[:40].strip("-") or "manual"
        name = f"Birthday_Management_{stamp}_{safe_reason}.xlsx"
        target = self.backups_dir / name
        shutil.copy2(self.path, target)
        try:
            parse_workbook(target, self.tz)
        except WorkbookFormatError:
            target.unlink(missing_ok=True)
            raise StorageError("Backup verification failed.")
        self._last_backup_signature = self._signature()
        self._apply_retention()
        return BackupInfo(name=name, created_at=now, size=target.stat().st_size, reason=safe_reason)

    def _apply_retention(self) -> None:
        backups = self.list_backups()
        for info in backups[self.retention:]:
            (self.backups_dir / info.name).unlink(missing_ok=True)

    def list_backups(self) -> list[BackupInfo]:
        """Newest first."""
        out: list[BackupInfo] = []
        if not self.backups_dir.exists():
            return out
        for p in self.backups_dir.iterdir():
            m = BACKUP_NAME_RE.match(p.name)
            if not m or not p.is_file():
                continue
            raw = m.group(1)
            fmt = "%Y%m%d-%H%M%S-%f" if raw.count("-") == 2 else "%Y%m%d-%H%M%S"
            try:
                created = datetime.strptime(raw if raw.count("-") == 1 else raw + "000", fmt)
            except ValueError:
                continue
            out.append(BackupInfo(name=p.name, created_at=created, size=p.stat().st_size, reason=m.group(2) or ""))
        out.sort(key=lambda b: b.name, reverse=True)
        return out

    def backup_path(self, name: str) -> Path | None:
        if not BACKUP_NAME_RE.match(name):
            return None
        p = self.backups_dir / name
        return p if p.is_file() else None

    def restore(self, name: str, performed_by: str) -> None:
        source = self.backup_path(name)
        if source is None:
            raise FileNotFoundError(name)
        with self._lock, self._locked_file():
            restored = parse_workbook(source, self.tz)  # validates before touching live data
            self._backup_locked("before-restore")
            previous = self._data
            self._data = restored
            self._ensure_settings_complete()
            try:
                self._add_log_locked("Backup Restored", "", f"Workbook restored from {name}", performed_by)
                self._save_locked()
            except Exception:
                self._data = previous
                raise

    def export_bytes(self) -> bytes:
        """Return the current workbook bytes (a fresh, consistent copy)."""
        with self._lock, self._locked_file():
            self._refresh_if_changed_locked()
            return self.path.read_bytes()

    def file_info(self) -> dict:
        sig = self._signature()
        return {
            "exists": sig is not None,
            "size": sig[1] if sig else 0,
            "last_saved_at": self.last_saved_at.astimezone(timezone.utc).isoformat() if self.last_saved_at else None,
        }
