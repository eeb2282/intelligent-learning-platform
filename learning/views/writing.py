"""Grammar & Creative Writing Academy: one-skill micro-lessons with focused
feedback, required revision before the model, and independent novel prompts."""
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from accounts.access import learner_required, learning_session_id
from domain import writing

from .. import services
from ..models import Activity, WritingRevision, WritingSubmission

MAX_REVISIONS = 5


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
    return render(request, "learning/writing/home.html", {"lessons": writing.LESSONS, "proj": proj, "band": band,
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
    learner = request.learner
    lesson = _lesson(lid)
    if mode not in ("practice", "independent"):
        raise Http404
    prompts = lesson["prompts"] if mode == "practice" else lesson["independent"]
    count = WritingSubmission.objects.filter(learner=learner, lesson_id=lid, mode=mode).count()
    prompt = prompts[count % len(prompts)]
    if request.method == "POST":
        text = request.POST.get("text", "").strip()[:1500]
        if text:
            fb = writing.analyse(lesson, text)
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
    lesson = _lesson(sub.lesson_id)
    if request.method == "POST" and sub.mode == "practice":
        action = request.POST.get("action")
        if action == "hint" and sub.hints_used < len(lesson["hints"]):
            WritingSubmission.objects.filter(pk=sub.pk).update(hints_used=sub.hints_used + 1)
        elif action == "revise":
            text = request.POST.get("text", "").strip()[:1500]
            n = sub.revisions.count() + 1
            if text and n <= MAX_REVISIONS:
                fb = writing.analyse(lesson, text)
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
        "sub": sub, "lesson": lesson, "revisions": revisions, "latest": latest, "fb": latest.feedback,
        "hints": lesson["hints"][:sub.hints_used], "more_hints": sub.mode == "practice" and sub.hints_used < len(lesson["hints"]),
        "can_model": sub.mode == "practice" and len(revisions) >= 2, "can_revise": sub.mode == "practice" and len(revisions) < MAX_REVISIONS,
        "labels": writing.LABELS})
