"""Run the maths engine compatibility checks and save the report to data/engine_compat.json.

    python3 manage.py check_engine
"""
from django.core.management.base import BaseCommand, CommandError

from domain.math import engine_compat as ec


class Command(BaseCommand):
    help = "Check ilp_core v0.1.3 integrity, runtime and its own test suite on this machine."

    def handle(self, *args, **opts):
        rep = ec.write_report(ec.report(run_functional=True))
        rt, fn = rep["runtime"], rep["functional"] or {}
        self.stdout.write(f"Engine: {rep['engine']}")
        self.stdout.write(f"Integrity: {'ok' if not rep['integrity_problems'] else rep['integrity_problems']}")
        self.stdout.write(f"Runtime: {rt['observed']} (exact pin {rt['pin']['python']}/{rt['pin']['sqlite']}: "
                          f"{'matched' if rt['exact_pin'] else 'not matched'}; supported: {rt['supported']})")
        self.stdout.write(f"Engine test suite: {fn.get('ran', 0)} run, {fn.get('failures', 0)} failures, "
                          f"{fn.get('errors', 0)} errors, {fn.get('skipped', 0)} skipped")
        if rep["status"] not in ("exact", "compatible"):
            raise CommandError(f"Status: {rep['status']}")
        self.stdout.write(self.style.SUCCESS(f"Status: {rep['status']}"))
