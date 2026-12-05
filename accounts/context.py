from pathlib import Path

from django.conf import settings

_STATIC = Path(settings.BASE_DIR) / "static"
# Changes whenever any CSS/JS file changes, so browsers fetch the new version after an update.
ASSET_VERSION = str(int(max((p.stat().st_mtime for p in _STATIC.rglob("*") if p.is_file()), default=0)))

from .access import current_learner


def learner_context(request):
    learner = current_learner(request) if getattr(request, "user", None) and request.user.is_authenticated else None
    return {"active_learner": learner, "SYNTHETIC_ONLY": settings.SYNTHETIC_ONLY, "ASSET_VERSION": ASSET_VERSION}
