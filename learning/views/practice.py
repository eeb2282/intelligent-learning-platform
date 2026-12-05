"""Topic practice with mastery gates for item banks (English grammar drills, Arabic grammar and spelling).

learn -> practice (feedback, assisted) -> check myself (new items, one try) -> mastered -> memory check later.
See learning/banks.py for the rules.
"""
from urllib.parse import urlencode

from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.access import learner_required, learning_session_id

from .. import services
from ..banks import BANKS, PRACTICE_CORRECT_BEFORE_CHECK
from ..models import Activity, ReviewCard

DONE = ("independent", "retained", "transferable")


def practice_url(bank_key, level, topic, unit="", **extra):
    q = {"t": BANKS[bank_key].topic_id(topic)}
    if unit:
        q["unit"] = unit
    q.update(extra)
    return reverse("practice", args=[bank_key, level]) + "?" + urlencode(q)


def _phase(learner, bank, level, topic, proj):
    """Which phase the learner is in for this topic."""
    if proj.state in DONE:
        return "mastered"
    skill = bank.skill(level, topic)
    practice_ok = services.Attempt.objects.filter(learner=learner, subject=bank.subject, skill=skill, mode="practice",
                                                  correct=True).count()
    checked = services.Attempt.objects.filter(learner=learner, subject=bank.subject, skill=skill, mode="independent").exists()
    if practice_ok >= PRACTICE_CORRECT_BEFORE_CHECK or checked:
        return "check"
    if not services.Attempt.objects.filter(learner=learner, subject=bank.subject, skill=skill).exists():
        return "learn"
    return "practice"


def _pick(learner, bank, level, topic, prefer_fresh=True):
    """First item of the topic this learner has never seen (fresh), else the least recently seen one."""
    pool = bank.pool(level, topic)
    seen = {}
    for ref, at in Activity.objects.filter(learner=learner, subject=bank.subject, item_ref__in=[bank.item_ref(x) for x in pool]
                                           ).values_list("item_ref", "created_at"):
        seen[ref] = max(at, seen.get(ref, at))
    fresh = [x for x in pool if bank.item_ref(x) not in seen]
    if fresh:
        return fresh[0], True
    if not pool:
        return None, False
    return min(pool, key=lambda x: seen[bank.item_ref(x)]), False


@learner_required
def practice(request, bank_key, level):
    bank = BANKS.get(bank_key)
    if not bank:
        raise Http404
    learner = request.learner
    data = request.POST if request.method == "POST" else request.GET
    topic = bank.topic_from_id(level, data.get("t", ""))
    if topic is None:
        raise Http404
    unit = data.get("unit", "")
    skill = bank.skill(level, topic)
    proj = services.projection(learner, bank.subject, skill)
    card = None
    if data.get("card"):
        card = get_object_or_404(ReviewCard, pk=data.get("card"), learner=learner, key=bank.card_key(level, topic))
    phase = _phase(learner, bank, level, topic, proj)
    if card is not None:
        phase = "delayed" if proj.independent_at and (services.now() - proj.independent_at).days >= 7 else "review"
    if phase == "learn" and data.get("start") != "1" and request.method != "POST":
        return render(request, "learning/practice.html", _ctx(bank, level, topic, unit, phase="learn", proj=proj,
                                                               notes=bank.notes(level, topic)))
    if phase == "learn":
        phase = "practice"
    mode = {"practice": "practice", "check": "independent", "mastered": "practice", "review": "review",
            "delayed": "delayed"}[phase]

    # The open activity (one item at a time) or a new one
    act = None
    if request.method == "POST":
        act = Activity.objects.filter(pk=request.POST.get("act"), learner=learner, subject=bank.subject, skill=skill).first()
    if act is None:
        act = Activity.objects.filter(learner=learner, subject=bank.subject, skill=skill, mode=mode, closed_at__isnull=True
                                      ).order_by("-created_at").first()
    if act is None:
        item, fresh = _pick(learner, bank, level, topic)
        if item is None:
            raise Http404
        act = services.start_activity(learner, bank.subject, skill, mode, bank.item_ref(item), bank.item_ref(item),
                                      learning_session_id(request), "bank")
    item = bank.find(act.item_ref.split(":", 1)[1])
    prompt, options, answer, explain = bank.text(item)
    result = None
    if request.method == "POST" and act.closed_at is None:
        try:
            choice = int(request.POST.get("choice", ""))
        except ValueError:
            choice = -1
        if 0 <= choice < len(options):
            ok = choice == answer
            services.record_attempt(act, {"choice": choice}, "correct" if ok else "incorrect", ok,
                                    key=f"{act.id}:{request.POST.get('try', act.tries)}", close=True)
            act.refresh_from_db()
            before = proj.state
            proj = services.projection(learner, bank.subject, skill)
            if proj.state in DONE and before not in DONE:
                services.ensure_card(learner, bank.subject, bank.card_key(level, topic))
                services.award(learner, "mastery", 5, f"{skill}")
            if card is not None:
                services.review_result(card, ok)
            result = {"ok": ok, "choice": choice, "just_mastered": proj.state in DONE and before not in DONE}
    next_phase = _phase(learner, bank, level, topic, proj)
    pool_size = len(bank.pool(level, topic))
    return render(request, "learning/practice.html", _ctx(
        bank, level, topic, unit, phase=phase, proj=proj, act=act, item=item, prompt=prompt, options=options,
        answer=answer, explain=explain, result=result, next_phase=next_phase, pool_size=pool_size,
        card=card, closed=act.closed_at is not None,
        next_url=practice_url(bank_key, level, topic, unit, start="1"),
        back_url=reverse("curriculum", args=["writing" if bank_key == "drill" else "arabic"])))


def _ctx(bank, level, topic, unit, **kw):
    kw.update(bank=bank, level=level, topic=topic, unit=unit, rtl=bank.rtl, tid=bank.topic_id(topic),
              start_url=practice_url(bank.key, level, topic, unit, start="1"))
    return kw


@learner_required
def review_bank(request, card):
    """Review-queue entry point for a mastered topic: a memory check on a new item."""
    c = get_object_or_404(ReviewCard, pk=card, learner=request.learner, key__startswith="bank:")
    _, bank_key, level, tid = c.key.split(":", 3)
    bank = BANKS.get(bank_key)
    topic = bank.topic_from_id(int(level), tid) if bank else None
    if topic is None:
        services.review_result(c, True)
        return redirect("review")
    return redirect(practice_url(bank_key, int(level), topic, card=c.pk))
