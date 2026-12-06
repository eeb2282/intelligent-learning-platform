from django.apps import AppConfig
from django.core import checks


class LearningConfig(AppConfig):
    name = "learning"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        checks.register(engine_compatibility_check, "ilp_engine")


def engine_compatibility_check(app_configs=None, **kwargs):
    """ilp_core v0.1.3 compatibility (domain/math/engine_compat.py). Runs on runserver, migrate and check:
    an Error stops the site from starting. The full engine suite runs once per runtime and is cached."""
    import json

    from domain.math import engine_compat as ec
    problems = ec.integrity()
    rt = ec.runtime()
    if problems:
        return [checks.Error("The maths engine files fail their integrity check: " + "; ".join(problems[:5]),
                             hint="Restore engine/ from the repository.", id="ilp.E001")]
    if not rt["supported"]:
        return [checks.Error(f"Unsupported runtime for the maths engine: {rt['observed']}",
                             hint="Use Python 3.10+ with SQLite 3.31+.", id="ilp.E002")]
    cached = None
    try:
        cached = json.loads(ec.REPORT_PATH.read_text())
    except (OSError, ValueError):
        pass
    if not cached or cached.get("runtime", {}).get("observed") != rt["observed"] or cached.get("status") == "unchecked":
        cached = ec.write_report(ec.report(run_functional=True))
    if cached.get("status") == "incompatible":
        fn = cached.get("functional") or {}
        return [checks.Error(f"The maths engine's own test suite fails on this machine ({fn}).",
                             hint="Run: python3 manage.py check_engine", id="ilp.E003")]
    return []
