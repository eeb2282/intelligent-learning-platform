from pathlib import Path

from django.conf import settings

_STATIC = Path(settings.BASE_DIR) / "static"
# Changes whenever any CSS/JS file changes, so browsers fetch the new version after an update.
ASSET_VERSION = str(int(max((p.stat().st_mtime for p in _STATIC.rglob("*") if p.is_file()), default=0)))

from .access import current_learner


ACADEMY_KEYS = ("math", "reading", "writing", "arabic", "chess", "review")


def academy_of(path):
    parts = path.strip("/").split("/")
    if len(parts) >= 2 and parts[0] == "learn" and parts[1] in ACADEMY_KEYS:
        return parts[1]
    if len(parts) >= 3 and parts[:2] == ["learn", "curriculum"] and parts[2] in ACADEMY_KEYS:
        return parts[2]
    return "home" if parts[:1] == ["learn"] else "parent"


def learner_context(request):
    learner = current_learner(request) if getattr(request, "user", None) and request.user.is_authenticated else None
    from domain.arabic import audio
    return {"active_learner": learner, "SYNTHETIC_ONLY": settings.SYNTHETIC_ONLY, "ASSET_VERSION": ASSET_VERSION,
            "THEME": academy_of(getattr(request, "path", "/")),
            "AR_AUDIO_PACK": bool(learner) and audio.available()}
