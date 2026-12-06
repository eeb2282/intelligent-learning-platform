"""Restore the SQLite database from a backup made by backup_db.

    python manage.py restore_db                       # lists available backups
    python manage.py restore_db ilp-20261205-0930.sqlite3 --yes

Stop the site first. The current database is backed up before it is replaced.
"""
import os
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from .backup_db import _private, backup_dir, check_integrity, copy_sqlite, sqlite_path


class Command(BaseCommand):
    help = "Restore learning records from data/backups/ (stop the site first)."

    def add_arguments(self, parser):
        parser.add_argument("backup", nargs="?", help="Backup file name (from data/backups/) or path.")
        parser.add_argument("--yes", action="store_true", help="Confirm replacing the current database.")

    def handle(self, *args, backup=None, yes=False, **opts):
        folder = backup_dir()
        if not backup:
            files = sorted(folder.glob("ilp-*.sqlite3"), reverse=True)
            if not files:
                self.stdout.write("No backups found in " + str(folder))
            for f in files:
                self.stdout.write(f"  {f.name}  ({f.stat().st_size // 1024} KB)")
            return
        src = Path(backup)
        if not src.exists():
            src = folder / backup
        if not src.exists():
            raise CommandError(f"Backup not found: {backup}")
        if not yes:
            raise CommandError("This replaces the current records. Stop the site, then run again with --yes.")
        check_integrity(src)  # refuse a damaged backup before touching the live database
        target = sqlite_path()
        if target.exists():
            call_command("backup_db", keep=1000, stdout=self.stdout)  # safety copy of the current state
        # Build the replacement beside the live file, verify it, then swap it in; stale WAL files of the
        # old database must not be replayed into the restored one.
        tmp = target.with_name(target.name + ".restoring")
        tmp.unlink(missing_ok=True)
        try:
            copy_sqlite(src, tmp)
            for suffix in ("-wal", "-shm", "-journal"):
                target.with_name(target.name + suffix).unlink(missing_ok=True)
            os.replace(tmp, target)
        finally:
            tmp.unlink(missing_ok=True)
        _private(target, 0o600)
        check_integrity(target)
        self.stdout.write(self.style.SUCCESS(f"Restored from {src.name}. Start the site again."))
