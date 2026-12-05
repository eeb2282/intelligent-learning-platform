from django.conf import settings

from .access import current_learner


def learner_context(request):
    learner = current_learner(request) if getattr(request, "user", None) and request.user.is_authenticated else None
    return {"active_learner": learner, "SYNTHETIC_ONLY": settings.SYNTHETIC_ONLY}
