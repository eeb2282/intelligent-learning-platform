"""Curriculum map: every academy's Grade 1-6 units with the learner's own progress.

Also on this page (Charter §4, §5, §7, §10, §15):
* Test out of a unit: an independent check (no hints, one try each) on NEW items covering the unit's skills or
  topics. Passing credits the unit as complete for moving up (provisional: later independent evidence can undo it,
  and mastery-gated topics still need their delayed check). Failing lists the skills to learn and starts there.
* Maths challenge sets: optional, untimed, story/transfer items per unit; the score is kept as a personal best,
  separate from XP.
* Move up early: a parent-approved step up one grade (parent password), without marking lower units complete.
"""
import math as pymath
import uuid

from django.contrib.auth import authenticate
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.safestring import mark_safe

from accounts.access import learner_required, learning_session_id
from domain import curriculum

from .. import services
from ..catalog import ACADEMIES
from ..curriculum_progress import (CHALLENGE_PREFIX, PROMOTABLE, TESTOUT_PREFIX, TOPIC_TESTOUT_ITEMS, academy_map,
                                   challenge_bests, maybe_promote, move_up_early, previous_unit, starting_grade)

GRADE_WORD = {"chess": "Stage"}
SESSION_RUN = "ilp_unit_run"      # the test-out or challenge in progress (server-side session)
MAX_TESTOUT_ITEMS = 12
CHALLENGE_ITEMS = 5


@learner_required
def academy(request, academy):
    if academy not in curriculum.ACADEMIES:
        raise Http404
    learner = request.learner
    if request.GET.get("testout") or request.GET.get("challenge") or request.POST.get("run"):
        return _unit_run(request, learner, academy)
    moved, move_error = None, None
    if request.method == "POST" and request.POST.get("action") == "move_up":
        moved, move_error = _move_up(request, learner, academy)
    m = academy_map(learner, academy)
    promoted = maybe_promote(learner, academy, m)
    if promoted or moved:
        m = academy_map(learner, academy)
    return render(request, "learning/curriculum.html", {
        "academy": academy, "a": ACADEMIES[academy], "map": m, "grade_word": GRADE_WORD.get(academy, "Grade"),
        "stage_names": curriculum.CHESS_STAGES if academy == "chess" else {}, "rtl": academy == "arabic",
        "promoted": promoted, "moved": moved, "move_error": move_error,
        "can_move_up": academy in PROMOTABLE and starting_grade(learner, academy) < 6,
        "testable": {r["unit"]["id"] for g in m["grades"] for r in g["units"] if _plan_kinds(academy, r["unit"])},
        "bests": challenge_bests(learner) if academy == "math" else {}})


# ------------------------------------------------------------------ move up early (parent approval)
def _move_up(request, learner, academy):
    """Parent approval = the parent's password, typed on this device. Uses the same failed-password lockout as
    every other re-authentication (accounts.ratelimit, scope 'reauth'). Returns (new grade or None, error or None)."""
    from accounts import ratelimit
    user, ip = request.user, ratelimit.client_ip(request)
    wait = ratelimit.retry_after("reauth", user.get_username(), ip)
    if wait:
        return None, ratelimit.lock_message(wait)
    if not authenticate(request, username=user.get_username(), password=request.POST.get("password", "")):
        ratelimit.record_failure("reauth", user.get_username(), ip)
        return None, "That password is not correct. Moving up early needs a parent."
    ratelimit.record_success("reauth", user.get_username(), ip)
    return move_up_early(learner, academy), None


# ------------------------------------------------------------------ test-out and challenge runs
def _plan_kinds(academy, unit):
    """Whether a unit can be tested out: every ref must be objectively checkable with fresh items."""
    from ..banks import topic_of_ref
    kinds = {r.partition(":")[0] for r in unit["refs"]}
    if academy == "math":
        return kinds == {"skill"}
    if academy == "reading":
        return kinds == {"passage"}
    if academy == "writing":
        return kinds == {"drill"} and any(topic_of_ref(academy, r) for r in unit["refs"])
    if academy == "arabic":
        return kinds == {"grammar"} and any(topic_of_ref(academy, r) for r in unit["refs"])
    return False


def _topics(academy, unit):
    from ..banks import topic_of_ref
    out = []
    for r in unit["refs"]:
        t = topic_of_ref(academy, r)
        if t and t not in out:
            out.append(t)
    return out


def _fresh_bank_items(learner, bank, level, topic, n):
    """n items of a topic this learner has never been shown (by item and by family), or None if too few."""
    pool = bank.pool(level, topic)
    seen = set(services.Activity.objects.filter(learner=learner, subject=bank.subject).filter(
        item_ref__in=[bank.item_ref(x) for x in pool]).values_list("item_ref", flat=True))
    fresh = [x for x in pool if bank.item_ref(x) not in seen]
    return fresh[:n] if len(fresh) >= n else None


def _fresh_passage(learner, unit):
    """A same-grade passage outside this unit that the learner has not met (story/transfer passages first)."""
    from domain import reading
    in_unit = set(curriculum.refs_of_kind(unit, "passage"))
    families = set(services.Activity.objects.filter(learner=learner, subject="reading").values_list("family", flat=True))
    pool = [p for p in reading.PASSAGES if p.get("grade") == unit["grade"] and p["id"] not in in_unit
            and not any(q["id"] in families for q in p["questions"]) and len(p["questions"]) >= 3]
    pool.sort(key=lambda p: (p["role"] != "transfer", p["id"]))
    return pool[0] if pool else None


def _plan(learner, academy, unit, kind):
    """Item specs for a run, or (None, reason)."""
    if kind == "challenge":
        codes = curriculum.refs_of_kind(unit, "skill")
        return [{"k": "math", "skill": codes[i % len(codes)], "mode": "transfer"} for i in range(CHALLENGE_ITEMS)], None
    if not _plan_kinds(academy, unit):
        return None, "This unit can't be tested out (it includes writing or other work that needs a person to look at it)."
    if academy == "math":
        codes = curriculum.refs_of_kind(unit, "skill")
        per = max(2, pymath.ceil(4 / len(codes)))
        specs = [{"k": "math", "skill": c, "mode": "independent"} for _ in range(per) for c in codes]
        return specs[:MAX_TESTOUT_ITEMS], None
    if academy == "reading":
        p = _fresh_passage(learner, unit)
        if p is None:
            return None, "There isn't a new passage left at this grade to test with. Work through the unit instead."
        return [{"k": "reading", "pid": p["id"], "qi": i} for i in range(min(5, len(p["questions"])))], None
    from ..banks import BANKS
    bank_key = "drill" if academy == "writing" else "argrammar"
    specs = []
    for _, level, topic in _topics(academy, unit)[:MAX_TESTOUT_ITEMS // TOPIC_TESTOUT_ITEMS]:
        items = _fresh_bank_items(learner, BANKS[bank_key], level, topic, TOPIC_TESTOUT_ITEMS)
        if items is None:
            return None, f"Not enough new questions left for “{topic}”. Practise it on the map instead."
        specs += [{"k": "bank", "bank": bank_key, "level": level, "topic": topic, "id": x["id"]} for x in items]
    return specs, None


def _item_view(learner, spec):
    """What to show for a spec (never includes the answer)."""
    if spec["k"] == "math":
        from domain import math as dmath
        from domain.math import visuals
        act = services.get_activity(learner, spec.get("act"))
        it = dmath.item(act.item_ref)
        return {"math": True, "item": it, "act": act, "skill": dmath.SKILLS[spec["skill"]],
                "svg": mark_safe(visuals.render(it.visual, interactive=it.kind.startswith("numberline")))}
    if spec["k"] == "reading":
        from domain import reading
        p = reading.get(spec["pid"])
        q = p["questions"][spec["qi"]]
        return {"context": [s for _, s in reading.sentences(p)], "title": p["title"], "prompt": q["prompt"], "options": q["options"]}
    from ..banks import BANKS
    bank = BANKS[spec["bank"]]
    prompt, options, _, _ = bank.text(bank.find(spec["id"]))
    return {"prompt": prompt, "options": options, "rtl": bank.rtl}


def _start_activity(request, learner, academy, spec, cv):
    """Create the Activity for one spec when it is shown (fresh item, independent or transfer mode)."""
    if spec["k"] == "math":
        from domain import math as dmath
        from . import math as math_views
        it = math_views._new_item(learner, spec["skill"], spec["mode"])
        if it is None:
            return False
        act = services.start_activity(learner, "math", spec["skill"], spec["mode"], it.id, it.family,
                                      learning_session_id(request), cv)
    elif spec["k"] == "reading":
        from domain import reading
        p = reading.get(spec["pid"])
        q = p["questions"][spec["qi"]]
        act = services.start_activity(learner, "reading", q["skill"], "independent", f"{p['id']}:{q['id']}", q["id"],
                                      learning_session_id(request), cv)
    else:
        from ..banks import BANKS
        bank = BANKS[spec["bank"]]
        x = bank.find(spec["id"])
        act = services.start_activity(learner, bank.subject, bank.skill(spec["level"], spec["topic"]), "independent",
                                      bank.item_ref(x), bank.item_ref(x), learning_session_id(request), cv)
    spec["act"] = str(act.id)
    return True


def _score(learner, spec, post):
    """(correct, answer text) for a submitted answer, or (None, None) if invalid."""
    act = services.get_activity(learner, spec.get("act"))
    if act is None or act.closed_at is not None:
        return None, None
    if spec["k"] == "math":
        from domain import math as dmath
        from . import math as math_views
        it = dmath.item(act.item_ref)
        r = dmath.check(it, math_views._response_from_post(post))
        if r.status == "invalid":
            return None, None
        _, created = services.record_attempt(act, math_views._response_from_post(post), r.status, r.correct, r.code or "",
                                             key=f"{act.id}:0", close=True)
        return (r.correct, dmath.answer_text(it)) if created else (None, None)
    try:
        choice = int(post.get("choice", ""))
    except ValueError:
        return None, None
    if spec["k"] == "reading":
        from domain import reading
        q = reading.get(spec["pid"])["questions"][spec["qi"]]
        options, answer = q["options"], q["answer"]
    else:
        from ..banks import BANKS
        bank = BANKS[spec["bank"]]
        _, options, answer, _ = bank.text(bank.find(spec["id"]))
    if not 0 <= choice < len(options):
        return None, None
    ok = choice == answer
    _, created = services.record_attempt(act, {"choice": choice}, "correct" if ok else "incorrect", ok, key=f"{act.id}:0", close=True)
    return (ok, options[answer]) if created else (None, None)


def _skill_label(academy, spec, unit):
    """(label, url) of the skill an item checks: where to start learning if it was missed."""
    if spec["k"] == "math":
        from domain import math as dmath
        return dmath.SKILLS[spec["skill"]].title, reverse("math_lesson", args=[spec["skill"]])
    if spec["k"] == "reading":
        from domain import reading
        skill = reading.get(spec["pid"])["questions"][spec["qi"]]["skill"]
        first = curriculum.refs_of_kind(unit, "passage")
        return reading.SKILLS.get(skill, skill), reverse("reading_passage", args=[first[0]]) if first else reverse("reading_home")
    from .practice import practice_url
    return spec["topic"], practice_url(spec["bank"], spec["level"], spec["topic"], unit["id"])


def _close_open_runs(learner):
    """Abandoned run items must never be picked up later as ordinary checks."""
    for prefix in (TESTOUT_PREFIX, CHALLENGE_PREFIX):
        for act in services.Activity.objects.filter(learner=learner, closed_at__isnull=True, content_version__startswith=prefix):
            services.close(act)


def _unit_run(request, learner, academy):
    kind = "challenge" if (request.GET.get("challenge") or request.POST.get("kind") == "challenge") else "testout"
    uid = request.GET.get("challenge") or request.GET.get("testout") or request.POST.get("unit", "")
    try:
        unit = curriculum.unit(academy, uid)
    except KeyError:
        raise Http404
    if kind == "challenge" and academy != "math":
        raise Http404
    run = request.session.get(SESSION_RUN)
    if request.method == "GET" and (not run or run.get("unit") != uid or run.get("kind") != kind or run.get("done")
                                    or request.GET.get("new") == "1"):
        if request.GET.get("go") != "1":  # intro page first: nothing is recorded until the learner starts
            specs, reason = _plan(learner, academy, unit, kind)
            return _render_run(request, academy, unit, kind, {"intro": True, "n": len(specs or ()), "reason": reason})
        specs, reason = _plan(learner, academy, unit, kind)
        if specs is None:
            return _render_run(request, academy, unit, kind, {"intro": True, "n": 0, "reason": reason})
        _close_open_runs(learner)
        run = {"unit": uid, "kind": kind, "academy": academy, "specs": specs, "idx": 0, "results": [],
               "cv": f"{CHALLENGE_PREFIX if kind == 'challenge' else TESTOUT_PREFIX}{uid}:{uuid.uuid4().hex[:6]}:{len(specs)}"}
    if run is None or run.get("unit") != uid or run.get("academy") != academy:
        return redirect(reverse("curriculum", args=[academy]))
    feedback = None
    if request.method == "POST" and not run.get("done") and request.POST.get("run") == run["cv"] \
            and request.POST.get("idx") == str(run["idx"]) and run["idx"] < len(run["specs"]):
        spec = run["specs"][run["idx"]]
        ok, answer = _score(learner, spec, request.POST)
        if ok is not None:
            run["results"].append(bool(ok))
            feedback = {"ok": ok, "answer": answer if kind == "challenge" else None}
            run["idx"] += 1
    # serve the next item (skip any spec whose fresh items have run out)
    while not run.get("done") and run["idx"] < len(run["specs"]) and not run["specs"][run["idx"]].get("act"):
        if _start_activity(request, learner, academy, run["specs"][run["idx"]], run["cv"]):
            break
        run["specs"].pop(run["idx"])
    if run["idx"] >= len(run["specs"]) and not run.get("done"):
        run["done"] = True
        _finish_run(learner, academy, unit, run)
    request.session[SESSION_RUN] = run
    if run.get("done"):
        return _render_run(request, academy, unit, kind, _result_ctx(learner, academy, unit, run))
    ctx = {"run": run, "spec_view": _item_view(learner, run["specs"][run["idx"]]), "n": run["idx"] + 1,
           "total": len(run["specs"]), "feedback": feedback}
    return _render_run(request, academy, unit, kind, ctx)


def _finish_run(learner, academy, unit, run):
    if run["kind"] == "challenge" or not all(run["results"]):
        return
    from ..banks import BANKS
    for spec in run["specs"]:  # mastery-gated topics: a delayed check from the review queue confirms the test-out
        if spec["k"] == "bank":
            bank = BANKS[spec["bank"]]
            services.ensure_card(learner, bank.subject, bank.card_key(spec["level"], spec["topic"]))


def _result_ctx(learner, academy, unit, run):
    right, n = sum(run["results"]), len(run["results"])
    ctx = {"result": True, "right": right, "of": n, "passed": n > 0 and right == n}
    if run["kind"] == "challenge":
        ctx["best"] = challenge_bests(learner).get(unit["id"])
        return ctx
    missed, seen = [], set()
    for spec, ok in zip(run["specs"], run["results"]):
        if not ok:
            label, url = _skill_label(academy, spec, unit)
            if label not in seen:
                seen.add(label)
                missed.append({"label": label, "url": url})
    ctx["missed"] = missed
    if missed:
        prev = previous_unit(academy, unit)
        if prev and prev["grade"] < starting_grade(learner, academy):
            ctx["foundation"] = prev
    if ctx["passed"] and any(s["k"] in ("bank", "math") for s in run["specs"]):
        ctx["confirm_later"] = True
    return ctx


def _render_run(request, academy, unit, kind, ctx):
    ctx.update(academy=academy, a=ACADEMIES[academy], unit=unit, kind=kind, rtl=academy == "arabic",
               grade_word=GRADE_WORD.get(academy, "Grade"), run_page=True,
               map_url=reverse("curriculum", args=[academy]),
               go_url=reverse("curriculum", args=[academy]) + f"?{'challenge' if kind == 'challenge' else 'testout'}={unit['id']}&go=1&new=1")
    return render(request, "learning/curriculum.html", ctx)
