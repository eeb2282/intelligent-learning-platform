"""English Reading Academy: passages, evidence-based questions, return-to-text retry,
and transfer passages answered independently."""
from django.http import Http404
from django.shortcuts import redirect, render

from accounts.access import learner_required, learning_session_id
from domain import reading

from .. import services


def _passage(pid):
    try:
        return reading.get(pid)
    except KeyError:
        raise Http404


@learner_required
def home(request):
    """Passages grouped by grade and unit, with how many questions this learner has answered."""
    from domain import curriculum
    from ..curriculum_progress import starting_grade
    learner = request.learner
    answered = {}
    for ref in services.Attempt.objects.filter(learner=learner, subject="reading").values_list("activity__item_ref", flat=True):
        answered.setdefault(ref.split(":")[0], set()).add(ref)
    by_id = {p["id"]: p for p in reading.PASSAGES}
    grades = []
    for grade, units in sorted(curriculum.by_grade("reading").items()):
        rows = []
        for u in units:
            ps = [by_id[r.split(":", 1)[1]] for r in u["refs"] if r.split(":", 1)[1] in by_id]
            items = [{"p": p, "answered": len(answered.get(p["id"], ())), "total": len(p["questions"])} for p in ps]
            rows.append({"unit": u, "items": items, "done": sum(1 for x in items if x["answered"] >= x["total"])})
        grades.append({"grade": grade, "units": rows, "count": sum(len(r["items"]) for r in rows)})
    proj = services.projections(learner, "reading", list(reading.SKILLS))
    return render(request, "learning/reading/home.html", {"grades": grades, "open_grade": starting_grade(learner, "reading"),
                                                           "proj": proj, "skills": reading.SKILLS, "status": reading.STATUS})


@learner_required
def passage(request, pid):
    learner = request.learner
    p = _passage(pid)
    mode = "practice" if p["role"] == "practice" else "transfer"
    try:
        qi = max(0, min(int(request.GET.get("q", request.POST.get("q", 0))), len(p["questions"]) - 1))
    except ValueError:
        qi = 0
    q = p["questions"][qi]
    ref = f"{pid}:{q['id']}"
    act = services.open_activity(learner, "reading", q["skill"], mode, item_ref=ref)
    if act is None:
        act = services.Activity.objects.filter(learner=learner, subject="reading", item_ref=ref).order_by("-created_at").first()
    if act is None:
        act = services.start_activity(learner, "reading", q["skill"], mode, ref, q["id"], learning_session_id(request), reading.CONTENT_VERSION)
    result = None
    selected = []
    if request.method == "POST" and act.closed_at is None:
        selected = request.POST.getlist("evidence")[:6]
        r = reading.check(p, q, request.POST.get("choice"), selected, mode=mode, tries_so_far=act.tries)
        result = r
        if r.status != "invalid":
            last = r.status == "correct" or r.show_explanation
            services.record_attempt(act, {"choice": request.POST.get("choice"), "evidence": selected}, r.status,
                                    r.status == "correct", "", key=f"{act.id}:{request.POST.get('try', act.tries)}", close=last)
            for word, definition in p.get("glossary", ()):
                services.ensure_card(learner, "reading", f"reading:vocab:{pid}:{word}")
        act.refresh_from_db()
    elif act.closed_at is not None:
        last = act.attempts.order_by("-created_at").first()
        if last:
            selected = [str(s) for s in last.response.get("evidence", [])]
            result = reading.check(p, q, last.response.get("choice"), last.response.get("evidence", []), mode="transfer")
    sents = reading.sentences(p)
    paragraphs = []
    for idx, (para, text) in enumerate(sents):
        while len(paragraphs) <= para:
            paragraphs.append([])
        paragraphs[para].append({"i": idx, "text": text, "selected": str(idx) in selected})
    return render(request, "learning/reading/passage.html", {
        "p": p, "q": q, "qi": qi, "act": act, "result": result, "paragraphs": paragraphs, "mode": mode,
        "reread": result.reread_paragraph if result else None, "closed": act.closed_at is not None,
        "next_q": qi + 1 if qi + 1 < len(p["questions"]) else None, "skill_label": reading.SKILLS[q["skill"]],
        "status": reading.STATUS})
