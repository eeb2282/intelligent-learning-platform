"""Grammar & Creative Writing Academy: one-skill micro-lessons with focused
feedback, required revision before the model, and independent novel prompts."""
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from accounts.access import learner_required, learning_session_id
from domain import writing
from domain.writing import feedback as writing_feedback
from domain.writing import level as wlevel
from domain.writing import sentences as wsent

from .. import services
from ..models import Activity, WritingRevision, WritingSubmission

MAX_REVISIONS = 5
LEVEL_SLUG = "level-check"        # /writing/level-check/ (served through the lesson route; no lesson has this id)
LEVEL_LESSON_ID = "LEVEL"         # WritingSubmission.lesson_id for level-check pieces
LEVEL_MAX_CHARS = 6000


def _lesson(lid):
    try:
        return writing.get(lid)
    except KeyError:
        raise Http404


@learner_required
def home(request):
    learner = request.learner
    proj = services.projections(learner, "writing", [lesson["id"] for lesson in writing.LESSONS])
    band = "A" if learner.age < 8 else ("B" if learner.age < 11 else "C")
    lessons = sorted(writing.LESSONS, key=lambda lesson: (lesson.get("grade", 1), int(lesson["id"][1:])))
    from ..curriculum_progress import starting_grade
    return render(request, "learning/writing/home.html", {"lessons": lessons, "open_grade": starting_grade(learner, "writing"), "proj": proj, "band": band,
                                                           "status": writing.STATUS})


def _record(sub, rev, learner, session):
    """Each submitted draft is an attempt on the lesson skill (assisted if hints were used)."""
    mode = sub.mode
    act, _ = Activity.objects.get_or_create(
        learner=learner, subject="writing", skill=sub.lesson_id, item_ref=f"W:{sub.pk}", mode=mode,
        defaults={"family": f"{sub.lesson_id}:{sub.prompt[:60]}", "session": session, "content_version": writing.CONTENT_VERSION,
                  "created_at": services.now(), "fresh": True})
    if sub.hints_used and act.hints_used < sub.hints_used:
        Activity.objects.filter(pk=act.pk).update(hints_used=sub.hints_used)
        act.hints_used = sub.hints_used
    if sub.model_revealed:
        Activity.objects.filter(pk=act.pk).update(solution_shown=True)
        act.solution_shown = True
    services.record_attempt(act, {"revision": rev.number}, "met" if rev.focus_met else "not_yet", rev.focus_met,
                            key=f"W:{sub.pk}:{rev.number}", close=(mode == "independent"))
    if rev.number > 1:
        services.award(learner, "revision", 2, f"W:{sub.pk}:{rev.number}")


@learner_required
def lesson(request, lid, mode="practice"):
    if lid == LEVEL_SLUG:
        if mode != "practice":
            raise Http404
        return level_check(request)
    learner = request.learner
    lesson = _lesson(lid)
    if mode not in ("practice", "independent"):
        raise Http404
    prompts = lesson["prompts"] if mode == "practice" else lesson["independent"]
    count = WritingSubmission.objects.filter(learner=learner, lesson_id=lid, mode=mode).count()
    prompt = prompts[count % len(prompts)]
    if request.method == "POST":
        text = request.POST.get("text", "").strip()[:writing_feedback.MAX_CHARS]
        if text:
            fb = writing.analyse(lesson, text, request.POST.get("prompt", prompt)[:300])
            with transaction.atomic():
                sub = WritingSubmission.objects.create(learner=learner, lesson_id=lid, prompt=request.POST.get("prompt", prompt)[:300],
                                                       mode=mode, rubric_version=writing.RUBRIC_VERSION,
                                                       content_version=writing.CONTENT_VERSION, session=learning_session_id(request),
                                                       created_at=services.now())
                rev = WritingRevision.objects.create(submission=sub, number=1, text=text, feedback=fb.__dict__,
                                                     focus_met=fb.focus_met, created_at=services.now())
                _record(sub, rev, learner, sub.session)
            return redirect("writing_submission", sid=sub.pk)
    return render(request, "learning/writing/lesson.html", {"lesson": lesson, "mode": mode, "prompt": prompt,
                                                             "labels": writing.LABELS, "status": writing.STATUS})


@learner_required
def submission(request, sid):
    learner = request.learner
    sub = get_object_or_404(WritingSubmission, pk=sid, learner=learner)
    if sub.lesson_id == LEVEL_LESSON_ID:
        return _level_result(request, sub)
    lesson = _lesson(sub.lesson_id)
    if request.method == "POST" and sub.mode == "practice":
        action = request.POST.get("action")
        if action == "hint" and sub.hints_used < len(lesson["hints"]):
            WritingSubmission.objects.filter(pk=sub.pk).update(hints_used=sub.hints_used + 1)
        elif action == "revise":
            text = request.POST.get("text", "").strip()[:writing_feedback.MAX_CHARS]
            n = sub.revisions.count() + 1
            if text and n <= MAX_REVISIONS:
                fb = writing.analyse(lesson, text, sub.prompt)
                prev = sub.revisions.order_by("-number").first()
                if prev is not None:
                    fb.comparison = wsent.compare(prev.text, text, prev.focus_met, fb.focus_met)
                with transaction.atomic():
                    rev, created = WritingRevision.objects.get_or_create(
                        submission=sub, number=n, defaults={"text": text, "feedback": fb.__dict__, "focus_met": fb.focus_met,
                                                            "created_at": services.now()})
                    if created:
                        _record(sub, rev, learner, sub.session)
        elif action == "model" and sub.revisions.count() >= 2:
            WritingSubmission.objects.filter(pk=sub.pk).update(model_revealed=True)
        return redirect("writing_submission", sid=sub.pk)
    revisions = list(sub.revisions.all())
    latest = revisions[-1]
    return render(request, "learning/writing/submission.html", {
        "sub": sub, "lesson": lesson, "revisions": revisions, "latest": latest, "fb": _display_feedback(lesson, sub, revisions),
        "hints": lesson["hints"][:sub.hints_used], "more_hints": sub.mode == "practice" and sub.hints_used < len(lesson["hints"]),
        "can_model": sub.mode == "practice" and len(revisions) >= 2, "can_revise": sub.mode == "practice" and len(revisions) < MAX_REVISIONS,
        "labels": writing.LABELS})


_SENTENCE_LAYER = ("sentences", "text_notes", "strengths", "technique", "tracking")


def _display_feedback(lesson, sub, revisions):
    """Stored feedback of the latest draft; drafts saved before the sentence layer existed get it
    recomputed for display only (deterministic, so the result is the same as if it had been stored)."""
    latest = revisions[-1]
    fb = dict(latest.feedback or {})
    if "sentences" not in fb:
        fresh = writing.analyse(lesson, latest.text, sub.prompt).__dict__
        fb.update({k: fresh[k] for k in _SENTENCE_LAYER})
    if not fb.get("level"):
        fb["level"] = wlevel.estimate(latest.text)  # drafts saved before the level estimate existed
    if len(revisions) >= 2 and not fb.get("comparison"):
        prev = revisions[-2]
        fb["comparison"] = wsent.compare(prev.text, latest.text, prev.focus_met, latest.focus_met)
    return fb


# --- Writing level check (domain/writing/level.py): a longer piece, an estimate, never a test score ---------

def _recent_checks(learner):
    subs = (WritingSubmission.objects.filter(learner=learner, lesson_id=LEVEL_LESSON_ID)
            .prefetch_related("revisions").order_by("-created_at")[:5])
    out = []
    for s in subs:
        rev = next(iter(s.revisions.all()), None)
        lv = (rev.feedback or {}).get("level") if rev else None
        if lv and lv.get("ok"):
            out.append({"sub": s, "level": lv})
    return out


@learner_required
def level_check(request):
    learner = request.learner
    text, error = "", None
    if request.method == "POST":
        text = request.POST.get("text", "").strip()[:LEVEL_MAX_CHARS]
        result = wlevel.estimate(text, min_words=wlevel.CHECK_MIN_WORDS)
        if not result["ok"]:
            error = (f"The level check needs at least {wlevel.CHECK_MIN_WORDS} words so the estimate means something "
                     f"(you have {result['words']}). Keep going!")
        else:
            with transaction.atomic():
                sub = WritingSubmission.objects.create(
                    learner=learner, lesson_id=LEVEL_LESSON_ID, prompt="Writing level check", mode="independent",
                    rubric_version=wlevel.VERSION, content_version=writing.CONTENT_VERSION,
                    session=learning_session_id(request), created_at=services.now())
                WritingRevision.objects.create(submission=sub, number=1, text=text,
                                               feedback={"level": result, "dimensions": {}}, focus_met=False,
                                               created_at=services.now())
            return redirect("writing_submission", sid=sub.pk)
    return render(request, "learning/writing/level_check.html", {
        "text": text, "error": error, "min_words": wlevel.CHECK_MIN_WORDS, "max_chars": LEVEL_MAX_CHARS,
        "recent": _recent_checks(learner), "level": None})


def _level_result(request, sub):
    if request.method == "POST":
        return redirect("writing_lesson", lid=LEVEL_SLUG)
    rev = sub.revisions.order_by("-number").first()
    if rev is None:
        raise Http404
    level = (rev.feedback or {}).get("level") or wlevel.estimate(rev.text, min_words=wlevel.CHECK_MIN_WORDS)
    return render(request, "learning/writing/level_check.html", {
        "text": "", "error": None, "min_words": wlevel.CHECK_MIN_WORDS, "max_chars": LEVEL_MAX_CHARS,
        "recent": _recent_checks(request.learner), "level": level, "piece": rev, "sub": sub})


@learner_required
def drill(request):
    """Grammar topics by grade, each practised to mastery (learning/views/practice.py)."""
    from ..banks import BANKS
    from ..curriculum_progress import starting_grade
    from .practice import practice_url
    learner = request.learner
    bank = BANKS["drill"]
    grades = []
    for g in range(1, 14):
        rows = []
        for topic in bank.topics(g):
            p = services.projection(learner, "writing", bank.skill(g, topic))
            rows.append({"topic": topic, "proj": p, "count": len(bank.pool(g, topic)), "url": practice_url("drill", g, topic)})
        if rows:
            grades.append({"grade": g, "topics": rows})
    return render(request, "learning/topics.html", {"grades": grades, "open_grade": starting_grade(learner, "writing"),
                                                     "title": "Grammar topics", "grade_word": "Grade", "rtl": False,
                                                     "back": ("writing_home", "✏️ Grammar & Creative Writing")})


@learner_required
def drill_item(request):
    """One warm-up drill (from a topic too small to practise to mastery), in unit order."""
    from urllib.parse import urlencode
    from django.urls import reverse
    from domain.writing import drills
    from ..curriculum_progress import unit_sequence
    learner = request.learner
    data = request.POST if request.method == "POST" else request.GET
    by_id = {d["id"]: d for d in drills.DRILLS}
    uid = data.get("unit", "")
    ids = [i for i in unit_sequence("writing", uid, "drill") if i in by_id] if uid else []
    cur = data.get("id")
    if cur not in by_id:
        raise Http404
    if cur not in ids:
        ids, uid = [cur], ""
    i = ids.index(cur)
    d = by_id[cur]
    act = Activity.objects.filter(learner=learner, subject="writing", item_ref=f"D:{cur}").order_by("-created_at").first()
    if act is None:
        act = services.start_activity(learner, "writing", "grammar_warmup", "practice", f"D:{cur}", f"D:{cur}",
                                      learning_session_id(request), writing.CONTENT_VERSION)
    if request.method == "POST" and act.closed_at is None:
        try:
            choice = int(request.POST.get("choice", ""))
        except ValueError:
            choice = -1
        if 0 <= choice < len(d["options"]):
            ok = choice == d["answer"]
            services.record_attempt(act, {"choice": choice}, "correct" if ok else "incorrect", ok,
                                    key=f"{act.id}:{request.POST.get('try', act.tries)}", close=True)
        act.refresh_from_db()
    result = None
    if act.closed_at is not None:
        last = act.attempts.order_by("-created_at").first()
        if last:
            result = {"ok": last.correct, "choice": last.response.get("choice")}
    next_url = None
    if i + 1 < len(ids):
        next_url = reverse("writing_drill_item") + "?" + urlencode({"unit": uid, "id": ids[i + 1]})
    done_url = reverse("curriculum", args=["writing"])
    return render(request, "learning/writing/drill.html", {"d": d, "i": i, "total": len(ids), "unit": uid, "act": act,
                                                            "result": result, "next_url": next_url, "done_url": done_url})
