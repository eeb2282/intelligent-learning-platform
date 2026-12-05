"""Server-side authorisation helpers. Every learner record is reached through one
of these functions, which always filter by the signed-in parent's household.

Child mode: a parent starts a learner session on a shared device. The learner ID
then lives only in the server-side session (never in URLs), so a child cannot
reach a sibling's records by editing an address. Leaving child mode, viewing the
parent area, exporting or deleting requires the parent's password again.
"""
import time
import uuid
from functools import wraps

from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.http import Http404
from django.shortcuts import redirect

from .models import LearnerProfile

SESSION_LEARNER = "learner_id"
SESSION_LEARNING = "learning_session"
SESSION_REAUTH = "reauth_at"


def household_of(user):
    membership = getattr(user, "parent", None)
    return membership.household if membership else None


def learner_for_parent(request, learner_id):
    """Fetch a learner that belongs to the signed-in parent's household, else 404."""
    hh = household_of(request.user)
    if hh is None:
        raise Http404
    try:
        return LearnerProfile.objects.get(id=learner_id, household=hh)
    except (LearnerProfile.DoesNotExist, ValueError, TypeError):
        raise Http404


def current_learner(request):
    """The learner in child mode, re-verified against the household on every request."""
    lid = request.session.get(SESSION_LEARNER)
    if not lid or not request.user.is_authenticated:
        return None
    hh = household_of(request.user)
    if hh is None:
        return None
    return LearnerProfile.objects.filter(id=lid, household=hh).first()


def enter_child_mode(request, learner):
    request.session[SESSION_LEARNER] = str(learner.id)
    request.session[SESSION_LEARNING] = uuid.uuid4().hex[:16]
    request.session.pop(SESSION_REAUTH, None)


def leave_child_mode(request):
    request.session.pop(SESSION_LEARNER, None)
    request.session.pop(SESSION_LEARNING, None)


def learning_session_id(request):
    sid = request.session.get(SESSION_LEARNING)
    if not sid:
        sid = request.session[SESSION_LEARNING] = uuid.uuid4().hex[:16]
    return sid


def mark_reauth(request):
    request.session[SESSION_REAUTH] = int(time.time())


def recently_reauthenticated(request):
    t = request.session.get(SESSION_REAUTH)
    return bool(t and time.time() - t < settings.REAUTH_SECONDS)


def parent_required(view):
    """Parent area: signed in, has a household, and NOT currently in child mode."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if household_of(request.user) is None:
            raise Http404
        if request.session.get(SESSION_LEARNER):
            return redirect("unlock")
        return view(request, *args, **kwargs)
    return wrapper


def learner_required(view):
    """Learning area: only for the learner in child mode."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        learner = current_learner(request)
        if learner is None:
            leave_child_mode(request)
            return redirect("family")
        request.learner = learner
        return view(request, *args, **kwargs)
    return wrapper
