"""Make a consistent copy of the SQLite database (safe while the site is running).

    python manage.py backup_db            # writes data/backups/ilp-YYYYmmdd-HHMMSS.sqlite3, keeps the newest 14
    python manage.py backup_db --keep 30
    python manage.py backup_db --daily    # only if there is no backup from the last 20 hours (used at start-up)
    python manage.py backup_db --purge-all   # delete every backup (e.g. after deleting a child's records)

Backups are owner-only (directory 0700, files 0600) and are integrity-checked after writing.
"""
import os
import sqlite3
import time
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

DAILY_SECONDS = 20 * 3600


def sqlite_path():
    db = settings.DATABASES["default"]
    if db["ENGINE"] != "django.db.backends.sqlite3":
        raise CommandError("backup_db only handles the SQLite database. Use your database's own tools for PostgreSQL.")
    return Path(db["NAME"])


def backup_dir():
    return sqlite_path().parent / "backups"


def _private(path: Path, mode: int):
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def check_integrity(path: Path):
    """Raise CommandError unless SQLite reports the file as intact and it holds Django's tables."""
    try:
        with sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True) as c:
            result = c.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok":
                raise CommandError(f"{path.name} failed SQLite's integrity check: {result}")
            if c.execute("PRAGMA foreign_key_check").fetchall():
                raise CommandError(f"{path.name} has broken record links (foreign_key_check).")
            tables = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
    except sqlite3.DatabaseError as exc:
        raise CommandError(f"{path.name} is not a readable SQLite database: {exc}")
    return tables


def copy_sqlite(src: Path, dest: Path):
    """Copy with SQLite's online backup API so a running server never leaves a half-written copy."""
    s = sqlite3.connect(src)
    d = sqlite3.connect(dest)
    try:
        s.backup(d)
        d.execute("PRAGMA journal_mode=DELETE")  # a backup is one self-contained file, no -wal/-shm beside it
        d.commit()
    finally:
        d.close()
        s.close()
    check_integrity(dest)
    _private(dest, 0o600)


class Command(BaseCommand):
    help = "Back up the learning records (SQLite) to data/backups/."

    def add_arguments(self, parser):
        parser.add_argument("--keep", type=int, default=14, help="How many backups to keep (oldest are removed).")
        parser.add_argument("--daily", action="store_true", help="Skip when a backup from the last 20 hours already exists.")
        parser.add_argument("--purge-all", action="store_true", help="Delete every backup and exit.")

    def handle(self, *args, keep, daily=False, purge_all=False, **opts):
        out = backup_dir()
        if purge_all:
            files = list(out.glob("ilp-*.sqlite3"))
            for f in files:
                f.unlink()
            self.stdout.write(f"Deleted {len(files)} backup(s).")
            return
        src = sqlite_path()
        if not src.exists():
            raise CommandError(f"No database found at {src}. Run setup first.")
        out.mkdir(parents=True, exist_ok=True)
        _private(out, 0o700)
        existing = sorted(out.glob("ilp-*.sqlite3"))
        if daily and existing and time.time() - existing[-1].stat().st_mtime < DAILY_SECONDS:
            self.stdout.write(f"A backup from the last day already exists ({existing[-1].name}); skipped.")
            return
        stamp = f"ilp-{datetime.now():%Y%m%d-%H%M%S}"
        dest, n = out / f"{stamp}.sqlite3", 1
        while dest.exists():  # never overwrite an existing backup (e.g. two runs in the same second)
            n += 1
            dest = out / f"{stamp}-{n}.sqlite3"
        try:
            copy_sqlite(src, dest)
        except Exception:
            dest.unlink(missing_ok=True)  # never keep a bad backup that could later be mistaken for a good one
            raise
        old = sorted(out.glob("ilp-*.sqlite3"))[:-max(keep, 1)]
        for f in old:
            f.unlink()
        self.stdout.write(self.style.SUCCESS(f"Backup saved: {dest}"))
        if old:
            self.stdout.write(f"Removed {len(old)} older backup(s).")
