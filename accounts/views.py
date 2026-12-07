"""Parent area: profiles, child mode, dashboards, export and deletion (Charter §16, §17)."""
import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.http import HttpResponse, HttpResponseNotAllowed, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from learning import services
from learning.catalog import ACADEMIES, CHESS_MOTIFS
from learning.models import ChessGame, Placement, WritingSubmission
from domain.math.skills import MISCONCEPTIONS

from .access import (enter_child_mode, household_of, leave_child_mode, learner_for_parent, mark_reauth, parent_required,
                     recently_reauthenticated)
from .exporting import export_learner
from .forms import LearnerForm, PasswordConfirmForm
from . import ratelimit
from .models import LearnerProfile

MAX_LEARNERS = 6
PasswordConfirmFormScope = PasswordConfirmForm.SCOPE


def health(request):
    return JsonResponse({"status": "ok"})


@parent_required
def family(request):
    hh = household_of(request.user)
    learners = list(hh.learners.all())
    rows = []
    for learner in learners:
        rows.append({"l": learner, "due": len(services.due_cards(learner)),
                     "last": services.Attempt.objects.filter(learner=learner).order_by("-created_at").values_list("created_at", flat=True).first()})
    return render(request, "accounts/family.html", {"household": hh, "rows": rows, "can_add": len(learners) < MAX_LEARNERS})


@parent_required
def learner_new(request):
    hh = household_of(request.user)
    if hh.learners.count() >= MAX_LEARNERS:
        messages.error(request, "This household already has the maximum number of profiles.")
        return redirect("family")
    form = LearnerForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        learner = form.save(commit=False)
        learner.household = hh
        learner.is_synthetic = settings.SYNTHETIC_ONLY or learner.is_synthetic
        learner.save()
        messages.success(request, f"Profile '{learner.display_name}' created.")
        return redirect("family")
    return render(request, "accounts/learner_form.html", {"form": form, "title": "New learner profile"})


@parent_required
def learner_edit(request, lid):
    learner = learner_for_parent(request, lid)
    form = LearnerForm(request.POST or None, instance=learner)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("dashboard", lid=learner.id)
    return render(request, "accounts/learner_form.html", {"form": form, "title": f"Edit {learner.display_name}", "learner": learner})


@parent_required
@require_POST
def start(request, lid):
    learner = learner_for_parent(request, lid)
    enter_child_mode(request, learner)
    return redirect("home")


def unlock(request):
    """Leave child mode: requires the parent password (shared device protection)."""
    if not request.user.is_authenticated:
        return redirect(settings.LOGIN_URL)
    form = PasswordConfirmForm(request.user, request.POST or None, request=request)
    if request.method == "POST" and form.is_valid():
        leave_child_mode(request)
        mark_reauth(request)
        return redirect("family")
    return render(request, "accounts/unlock.html", {"form": form})


def _subject_report(learner, key):
    a = ACADEMIES[key]
    skills = list(a["skills"])
    proj = services.projections(learner, key, skills)
    rows = []
    for code in skills:
        p = proj[code]
        rows.append({"code": code, "title": a["skills"][code], "p": p, "c": p.counts})
    introduced = sum(1 for r in rows if r["p"].state != "not_introduced")
    independent = sum(1 for r in rows if r["p"].state in ("independent", "retained", "transferable"))
    return {"key": key, "a": a, "rows": rows, "introduced": introduced, "independent": independent, "total": len(skills)}


@parent_required
def dashboard(request, lid):
    learner = learner_for_parent(request, lid)
    reports = [_subject_report(learner, key) for key in services.SUBJECT_ORDER]
    placements = {p.subject: p for p in Placement.objects.filter(learner=learner)}
    cards = services.ReviewCard.objects.filter(learner=learner)
    mis = [(subject, code, n, MISCONCEPTIONS.get(code, (code, None))[0]) for (subject, code), n in services.recent_misconceptions(learner)[:8]]
    writing = WritingSubmission.objects.filter(learner=learner).prefetch_related("revisions").order_by("-created_at")[:10]
    games = list(ChessGame.objects.filter(learner=learner).order_by("-created_at")[:10])
    from learning.catalog import chess_opponent_name
    for g in games:
        g.bot_name = chess_opponent_name(g.bot)
    recent = services.Attempt.objects.filter(learner=learner).order_by("-created_at")[:25]
    from learning.curriculum_progress import academy_map
    curriculum_rows = []
    for key in services.SUBJECT_ORDER:
        m = academy_map(learner, key)
        curriculum_rows.append({"key": key, "a": ACADEMIES[key], "grades": m["grades"], "next": m["next"],
                                "started": any(g["done"] for g in m["grades"]),
                                "word": "Stage" if key == "chess" else "Grade"})
    return render(request, "accounts/dashboard.html", {
        "curriculum": curriculum_rows,
        "learner": learner, "reports": reports, "placements": placements,
        "review": {"total": cards.count(), "due": len(services.due_cards(learner)), "secure": cards.filter(stage__gte=2).count(),
                   "lapses": sum(cards.values_list("lapses", flat=True))},
        "misconceptions": mis, "writing": writing, "games": games, "recent": recent, "xp": services.xp_total(learner),
        "subjects": dict((k, v["title"]) for k, v in ACADEMIES.items())})


def _reauth_or_form(request, learner, action_label):
    if recently_reauthenticated(request) and request.method == "GET":
        return None
    form = PasswordConfirmForm(request.user, request.POST or None, request=request)
    if request.method == "POST" and form.is_valid():
        mark_reauth(request)
        return None
    return render(request, "accounts/confirm.html", {"form": form, "learner": learner, "action": action_label})


@parent_required
def export(request, lid):
    learner = learner_for_parent(request, lid)
    gate = _reauth_or_form(request, learner, "Export this learner's data")
    if gate is not None:
        return gate
    data = export_learner(learner)
    resp = HttpResponse(json.dumps(data, default=str, ensure_ascii=False, indent=1), content_type="application/json; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="learner-export-{learner.id}.json"'
    return resp


@parent_required
def delete(request, lid):
    learner = learner_for_parent(request, lid)
    if request.method not in ("GET", "POST"):
        return HttpResponseNotAllowed(["GET", "POST"])
    form = PasswordConfirmForm(request.user, request.POST or None, request=request)
    if request.method == "POST" and form.is_valid() and request.POST.get("confirm_name", "").strip() == learner.display_name:
        name = learner.display_name
        learner.delete()  # cascades to every learning record of this learner
        messages.success(request, f"'{name}' and all their learning records were deleted.")
        return redirect("family")
    return render(request, "accounts/delete.html", {"form": form, "learner": learner})


@parent_required
def password_change(request):
    """Parent password change: current password required, Django password validators enforced."""
    ip = ratelimit.client_ip(request)
    scope, who = PasswordConfirmFormScope, request.user.get_username()
    wait = ratelimit.retry_after(scope, who, ip)
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST":
        if wait:
            form.add_error(None, ratelimit.lock_message(wait))
        elif form.is_valid():
            form.save()
            update_session_auth_hash(request, form.user)
            mark_reauth(request)
            ratelimit.record_success(scope, who, ip)
            messages.success(request, "Your password was changed.")
            return redirect("family")
        elif "old_password" in form.errors:
            ratelimit.record_failure(scope, who, ip)
    return render(request, "accounts/password_change.html", {"form": form})
