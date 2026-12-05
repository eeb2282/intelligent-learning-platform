"""Make a consistent copy of the SQLite database (safe while the site is running).

    python manage.py backup_db            # writes data/backups/ilp-YYYYmmdd-HHMMSS.sqlite3, keeps the newest 14
    python manage.py backup_db --keep 30
"""
import sqlite3
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


def sqlite_path():
    db = settings.DATABASES["default"]
    if db["ENGINE"] != "django.db.backends.sqlite3":
        raise CommandError("backup_db only handles the SQLite database. Use your database's own tools for PostgreSQL.")
    return Path(db["NAME"])


def backup_dir():
    return sqlite_path().parent / "backups"


def copy_sqlite(src: Path, dest: Path):
    """Copy with SQLite's online backup API so a running server never leaves a half-written copy."""
    with sqlite3.connect(src) as s, sqlite3.connect(dest) as d:
        s.backup(d)
    with sqlite3.connect(dest) as d:
        if d.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise CommandError(f"The copy at {dest} failed SQLite's integrity check.")


class Command(BaseCommand):
    help = "Back up the learning records (SQLite) to data/backups/."

    def add_arguments(self, parser):
        parser.add_argument("--keep", type=int, default=14, help="How many backups to keep (oldest are removed).")

    def handle(self, *args, keep, **opts):
        src = sqlite_path()
        if not src.exists():
            raise CommandError(f"No database found at {src}. Run setup first.")
        out = backup_dir()
        out.mkdir(parents=True, exist_ok=True)
        stamp = f"ilp-{datetime.now():%Y%m%d-%H%M%S}"
        dest, n = out / f"{stamp}.sqlite3", 1
        while dest.exists():  # never overwrite an existing backup (e.g. two runs in the same second)
            n += 1
            dest = out / f"{stamp}-{n}.sqlite3"
        copy_sqlite(src, dest)
        old = sorted(out.glob("ilp-*.sqlite3"))[:-max(keep, 1)]
        for f in old:
            f.unlink()
        self.stdout.write(self.style.SUCCESS(f"Backup saved: {dest}"))
        if old:
            self.stdout.write(f"Removed {len(old)} older backup(s).")
