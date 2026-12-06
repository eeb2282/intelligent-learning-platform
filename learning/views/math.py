"""Mathematics Academy views.

Cycle per skill (Charter §7/§10): teaching points + worked example -> guided
practice with progressive hints (assisted) -> independent check (no hints, one
try, fresh item family) -> targeted remediation on errors -> story/transfer item
once independent. Reviews of independent skills are scheduled automatically.
"""
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.safestring import mark_safe

from accounts.access import learner_required, learning_session_id
from domain import math as dmath
from domain.math import visuals
from domain.math.skills import CONTENT_VERSION

from .. import services

CHEERS = ("Brilliant!", "You got it!", "Spot on!", "Great thinking!", "Nailed it!", "Super!")
MODES = {"practice": "Practice", "independent": "Check myself", "transfer": "Story problem", "review": "Review", "delayed": "Memory check"}
PRACTICE_TRIES = 2


def _skill(code):
    s = dmath.SKILLS.get(code)
    if not s:
        raise Http404
    return s


def _status_for(learner):
    return services.projections(learner, "math", list(dmath.SKILLS))


MASTERED = ("independent", "retained", "transferable")


def _assumed(code, learner):
    """A skill below the learner's starting grade is assumed known (provisionally) until evidence says otherwise."""
    if learner is None:
        return False
    from ..curriculum_progress import math_skill_grade, starting_grade
    grade = math_skill_grade(code)
    if grade is None:  # not in the curriculum: fall back to band order
        bands = list(dmath.BANDS)
        start = bands.index(learner.math_band) if learner.math_band in bands else 0
        return bands.index(dmath.SKILLS[code].band) < start
    return grade < starting_grade(learner, "math")


def _ready(skill, proj, learner=None):
    for p in skill.prereqs:
        state = proj[p].state
        if state in MASTERED:
            continue
        # assumed-known prerequisites stay assumed unless the child has struggled with them
        if _assumed(p, learner) and state in ("not_introduced", "introduced", "with_help"):
            continue
        return False
    return True


@learner_required
def home(request):
    learner = request.learner
    proj = _status_for(learner)
    bands = []
    for band in dmath.BANDS:
        skills = [(s, proj[s.code], _ready(s, proj, learner)) for s in dmath.SKILLS.values() if s.band == band]
        bands.append((band, skills))
    nxt = recommend(learner, proj)
    return render(request, "learning/math/home.html", {"bands": bands, "recommended": nxt, "start_band": learner.math_band})


def recommend(learner, proj=None):
    """Next skill: a missing lower-grade foundation first (prerequisite safety for learners placed high), then the
    first not-yet-independent skill with prerequisites met, following the curriculum from the learner's starting
    grade and skipping units passed in a test-out (falls back to band order if the curriculum is unavailable)."""
    proj = proj or _status_for(learner)
    from domain import curriculum
    from ..curriculum_progress import Records, math_gaps, starting_grade
    for gap, _missed in math_gaps(learner, proj):
        return dmath.SKILLS[gap]
    start_grade = starting_grade(learner, "math")
    units = curriculum.units("math")
    tested = Records(learner, "math").tested_out if learner is not None else set()
    for u in [u for u in units if u["grade"] >= start_grade] + [u for u in units if u["grade"] < start_grade]:
        if u["id"] in tested:
            continue
        for code in curriculum.refs_of_kind(u, "skill"):
            s = dmath.SKILLS.get(code)
            if s and proj[code].state not in MASTERED and _ready(s, proj, learner):
                return s
    order = list(dmath.BANDS)
    start = order.index(learner.math_band) if learner.math_band in order else 0
    for band in order[start:] + order[:start]:
        for s in dmath.SKILLS.values():
            if s.band == band and proj[s.code].state not in MASTERED and _ready(s, proj, learner):
                return s
    return None


@learner_required
def lesson(request, code):
    skill = _skill(code)
    ex = dmath.worked_example(code)
    proj = services.projection(request.learner, "math", code)
    prereqs = [dmath.SKILLS[p] for p in skill.prereqs]
    return render(request, "learning/math/lesson.html", {
        "skill": skill, "example": ex, "example_svg": mark_safe(visuals.render(ex.visual)),
        "example_answer": dmath.answer_text(ex), "proj": proj, "prereqs": prereqs,
        "can_transfer": proj.state in ("independent", "retained", "transferable")})


def _new_item(learner, code, mode):
    seen = services.exposed_families(learner, "math", code)
    start = {"practice": 0, "lesson": 0, "review": 3000, "delayed": 4000, "independent": 1000, "transfer": 2000, "placement": 5000}[mode]
    return dmath.fresh_item(code, mode, seen, start_seed=start)


def _response_from_post(post):
    resp = {"answer": post.get("answer", "")[:32], "choice": post.get("choice", "")[:16], "tick": post.get("tick", "")[:4]}
    path = post.get("path", "").strip()
    if path:
        parts = [p.strip() for p in path.replace(" ", ",").split(",") if p.strip()]
        resp["path"] = parts[:21]
    return resp


def _prev_response(request):
    """Echo the child's own last answer back into the form so a retry is an edit, not a restart."""
    return {"answer": request.POST.get("answer", "")[:32], "path": request.POST.get("path", "")[:80]}


@learner_required
def activity(request, code, mode):
    if mode not in MODES:
        raise Http404
    skill = _skill(code)
    learner = request.learner
    session = learning_session_id(request)
    act = services.open_activity(learner, "math", code, mode)
    feedback = None
    hint_texts = []
    if request.method == "POST":
        act = services.get_activity(learner, request.POST.get("activity", ""))
        if act is None or act.skill != code or act.mode != mode:
            return redirect("math_activity", code=code, mode=mode)
        it = dmath.item(act.item_ref)
        action = request.POST.get("action", "submit")
        if action == "next":
            services.close(act)
            return redirect("math_activity", code=code, mode=mode)
        if act.closed_at is None and action == "hint" and mode == "practice":
            if act.hints_used < len(it.hints):
                services.use_hint(act)
        elif act.closed_at is None and action == "solution" and mode == "practice" and act.tries > 0:
            services.show_solution(act)
        elif act.closed_at is None and action == "submit":
            result = dmath.check(it, _response_from_post(request.POST))
            if result.status == "invalid":
                feedback = {"status": "invalid", "message": result.message}
            else:
                last = mode != "practice" or result.correct or act.tries + 1 >= PRACTICE_TRIES
                services.record_attempt(act, _response_from_post(request.POST), result.status, result.correct,
                                        result.code or "", key=f"{act.id}:{request.POST.get('try', act.tries)}", close=last)
                if result.correct and mode in ("independent", "transfer"):
                    services.ensure_card(learner, "math", f"math:{code}")
                feedback = {"status": result.status, "message": result.message, "code": result.code,
                            "remediation": dmath.SKILLS.get(result.remediation) if result.remediation and result.remediation != code else None}
        act.refresh_from_db()
        if feedback is None and act.closed_at and act.attempts.exists():
            last_attempt = act.attempts.order_by("-created_at").first()
            r = dmath.check(it, last_attempt.response)
            feedback = {"status": last_attempt.status, "message": r.message, "code": r.code,
                        "remediation": dmath.SKILLS.get(r.remediation) if r.remediation and r.remediation != code else None}
    if act is None:
        it = _new_item(learner, code, mode)
        if it is None:
            return render(request, "learning/math/exhausted.html", {"skill": skill})
        act = services.start_activity(learner, "math", code, mode, it.id, it.family, session, CONTENT_VERSION)
    it = dmath.item(act.item_ref)
    hint_texts = list(it.hints[:act.hints_used]) if mode == "practice" else []
    closed = act.closed_at is not None
    proj = services.projection(learner, "math", code)
    return render(request, "learning/math/activity.html", {
        "skill": skill, "mode": mode, "mode_label": MODES[mode], "act": act, "item": it,
        "svg": mark_safe(visuals.render(it.visual, interactive=it.kind.startswith("numberline") and not closed)),
        "feedback": feedback, "hints": hint_texts, "more_hints": mode == "practice" and act.hints_used < len(it.hints) and not closed,
        "closed": closed, "show_solution": closed and (mode != "practice" or act.solution_shown or act.tries > 0),
        "answer_text": dmath.answer_text(it) if closed else None, "proj": proj,
        "can_show_solution": mode == "practice" and act.tries > 0 and not closed,
        "lesson_url": reverse("math_lesson", args=[code]),
        "prev": _prev_response(request) if feedback and not closed else {},
        "cheer": CHEERS[act.id.int % len(CHEERS)]})
