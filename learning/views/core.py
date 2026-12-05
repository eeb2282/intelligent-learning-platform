"""Learner home, shared review queue, own progress, and brief adaptive placement."""
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.safestring import mark_safe

from accounts.access import learner_required, learning_session_id
from domain import arabic, math as dmath, reading
from domain.math import visuals

from .. import services
from ..catalog import ACADEMIES, CHESS_MOTIFS
from ..models import Placement, WritingSubmission
from . import math as math_views


def badges(learner):
    """Truthful milestones derived from records (no streaks, no rankings)."""
    out = []
    att = services.Attempt.objects.filter(learner=learner)
    if att.filter(mode="independent", correct=True, assisted=False).exists():
        out.append(("🎯", "First independent success"))
    for subject in ("math", "reading", "writing", "arabic", "chess"):
        skills = list(ACADEMIES[subject]["skills"])
        if any(p.state in ("independent", "retained", "transferable") for p in services.projections(learner, subject, skills).values()):
            out.append(("🏅", f"Skill independently demonstrated in {ACADEMIES[subject]['title']}"))
    revised = WritingSubmission.objects.filter(learner=learner, revisions__number__gte=2).distinct().count()
    if revised >= 3:
        out.append(("✍️", f"Revised {revised} pieces of writing"))
    remembered = services.ReviewCard.objects.filter(learner=learner, stage__gte=2).count()
    if remembered >= 5:
        out.append(("🧠", f"{remembered} things remembered over a week or more"))
    return out


RING = 2 * 3.14159 * 34  # circumference of the progress ring (r=34)
SHORT_NAMES = {"math": "Maths", "reading": "Reading", "writing": "Writing", "arabic": "العربية", "chess": "Chess"}


def _greeting():
    from django.utils import timezone
    h = timezone.localtime().hour
    return "Good morning" if h < 12 else ("Good afternoon" if h < 18 else "Good evening")


def _next_unit(learner, key):
    from ..curriculum_progress import academy_map
    m = academy_map(learner, key)
    return {"title": m["next"]["unit"]["title"], "url": m["next_url"]} if m["next"] else None


@learner_required
def home(request):
    learner = request.learner
    due = services.due_cards(learner)
    placements = {p.subject: p for p in Placement.objects.filter(learner=learner)}
    cards = []
    for key in services.SUBJECT_ORDER:
        a = ACADEMIES[key]
        proj = services.projections(learner, key, list(a["skills"]))
        total = len(proj)
        started = sum(1 for p in proj.values() if p.state != "not_introduced")
        mastered = sum(1 for p in proj.values() if p.state in ("independent", "retained", "transferable"))
        cards.append({"key": key, "a": a, "name": SHORT_NAMES[key], "placement": placements.get(key),
                      "total": total, "started": started, "mastered": mastered,
                      "started_len": round(RING * started / total, 1) if total else 0,
                      "mastered_len": round(RING * mastered / total, 1) if total else 0,
                      "next_unit": _next_unit(learner, key)})
    rec = math_views.recommend(learner)
    return render(request, "learning/home.html", {"cards": cards, "due": len(due), "xp": services.xp_total(learner),
                                                  "math_rec": rec, "badges": badges(learner)[:4], "greeting": _greeting()})


@learner_required
def progress(request):
    learner = request.learner
    subjects = []
    for key in services.SUBJECT_ORDER:
        a = ACADEMIES[key]
        proj = services.projections(learner, key, list(a["skills"]))
        rows = [(code, title, proj[code]) for code, title in a["skills"].items() if proj[code].state != "not_introduced"]
        subjects.append({"a": a, "rows": rows, "total": len(a["skills"])})
    return render(request, "learning/progress.html", {"subjects": subjects, "badges": badges(learner), "xp": services.xp_total(learner)})


# ------------------------------------------------------------------ review
def _vocab_card(key):
    parts = key.split(":")
    if parts[:2] == ["arabic", "vocab"]:
        i = int(parts[2])
        if 0 <= i < len(arabic.VOCAB):
            w, bare, d, ex = arabic.VOCAB[i]
            blank = " ".join("____" if arabic.normalize_answer(tok) == bare else tok for tok in ex.split())
            return {"type": "arabic_vocab", "word": w, "bare": bare, "definition": d, "example": ex, "blank": blank}
    if parts[:2] == ["reading", "vocab"] and len(parts) == 4:
        try:
            p = reading.get(parts[2])
        except KeyError:
            return None
        for word, definition in p.get("glossary", ()):
            if word == parts[3]:
                sent = next((s for _, s in reading.sentences(p) if word.lower() in s.lower()), "")
                return {"type": "english_vocab", "word": word, "definition": definition,
                        "blank": sent.replace(word, "____") if word in sent else ""}
    return None


@learner_required
def review_queue(request):
    learner = request.learner
    queue = services.due_cards(learner)
    if not queue:
        return render(request, "learning/review/empty.html", {})
    card = queue[0]
    if request.method == "POST" and request.POST.get("card") == str(card.pk):
        typed = request.POST.get("answer", "")[:60]
        info = _vocab_card(card.key)
        if info:
            if info["type"] == "arabic_vocab":
                ok = arabic.check_vocab((info["word"], info["bare"]), typed)["status"] == "correct"
            else:
                ok = typed.strip().lower() == info["word"].lower()
            if typed.strip():
                services.review_result(card, ok)
                return render(request, "learning/review/result.html", {"ok": ok, "info": info, "remaining": len(queue) - 1})
    if card.key.startswith("math:"):
        code = card.key.split(":", 1)[1]
        if code not in dmath.SKILLS:
            services.review_result(card, True)
            return redirect("review")
        proj = services.projection(learner, "math", code)
        days = (services.now() - proj.independent_at).days if proj.independent_at else 0
        mode = "delayed" if proj.independent_at and days >= 7 else "review"
        return redirect("review_math", code=code, mode=mode, card=card.pk)
    if card.key.startswith("bank:"):
        return redirect("review_bank", card=card.pk)
    if card.key.startswith("chess:puzzle:"):
        return redirect(f"/learn/chess/puzzles/{card.key.split(':')[2]}/?review=1")
    info = _vocab_card(card.key)
    if not info:
        services.review_result(card, True)
        return redirect("review")
    return render(request, "learning/review/card.html", {"card": card, "info": info, "remaining": len(queue)})


@learner_required
def review_math(request, code, mode, card):
    """A fresh item for a due maths skill; the result updates the review card."""
    learner = request.learner
    if code not in dmath.SKILLS or mode not in ("review", "delayed"):
        raise Http404
    rc = services.ReviewCard.objects.filter(pk=card, learner=learner).first()
    if rc is None:
        return redirect("review")
    act = services.open_activity(learner, "math", code, mode)
    if act is None:
        it = math_views._new_item(learner, code, mode)
        if it is None:
            services.review_result(rc, True)
            return redirect("review")
        act = services.start_activity(learner, "math", code, mode, it.id, it.family, learning_session_id(request), dmath.skills.CONTENT_VERSION)
    it = dmath.item(act.item_ref)
    if request.method == "POST" and request.POST.get("activity") == str(act.id):
        result = dmath.check(it, math_views._response_from_post(request.POST))
        if result.status != "invalid":
            services.record_attempt(act, math_views._response_from_post(request.POST), result.status, result.correct,
                                    result.code or "", key=f"{act.id}:0", close=True)
            services.review_result(rc, result.correct)
            return render(request, "learning/review/result.html", {"ok": result.correct, "math": True, "message": result.message,
                                                                   "answer": dmath.answer_text(it), "solution": it.solution,
                                                                   "remaining": len(services.due_cards(learner))})
    return render(request, "learning/review/math.html", {"item": it, "act": act, "skill": dmath.SKILLS[code], "mode": mode,
                                                         "svg": mark_safe(visuals.render(it.visual, interactive=it.kind.startswith("numberline")))})


# --------------------------------------------------------------- placement
PLACEMENT_MAX = 6


def _placement(learner, subject):
    p, _ = Placement.objects.get_or_create(learner=learner, subject=subject,
                                           defaults={"created_at": services.now(), "updated_at": services.now(), "state": {}})
    return p


def _math_next(learner, p):
    band = p.state.get("band", learner.math_band)
    asked = set(p.state.get("asked", []))
    for s in dmath.SKILLS.values():
        if s.band == band and s.code not in asked:
            return s.code
    return None


@learner_required
def placement(request, subject):
    learner = request.learner
    if subject not in ("math", "reading", "arabic", "writing", "chess"):
        raise Http404
    p = _placement(learner, subject)
    if request.GET.get("start") == "1" and p.status == "deferred":
        p.status, p.state, p.items, p.correct = "in_progress", {}, 0, 0
        p.save()
    if request.method == "POST" and request.POST.get("action") == "defer":
        p.status, p.coverage, p.updated_at = "deferred", "Skipped for now; placement continues inside normal lessons.", services.now()
        p.save()
        return redirect("home")
    if subject in ("writing", "chess"):
        return _simple_placement(request, learner, p, subject)
    if p.status != "in_progress":
        return render(request, "learning/placement_done.html", {"p": p, "a": ACADEMIES[subject]})
    if subject == "math":
        return _math_placement(request, learner, p)
    return _choice_placement(request, learner, p, subject)


def _finish(p, level, coverage):
    p.status, p.level, p.coverage, p.updated_at = "provisional", level, coverage, services.now()
    p.save()


def _math_placement(request, learner, p):
    st = p.state
    st.setdefault("band", learner.math_band)
    st.setdefault("asked", [])
    st.setdefault("run", 0)
    if request.method == "POST" and request.POST.get("activity"):
        act = services.get_activity(learner, request.POST["activity"])
        if act and act.mode == "placement" and act.closed_at is None:
            it = dmath.item(act.item_ref)
            r = dmath.check(it, math_views._response_from_post(request.POST))
            if r.status != "invalid":
                services.record_attempt(act, math_views._response_from_post(request.POST), r.status, r.correct, r.code or "",
                                        key=f"{act.id}:0", close=True)
                p.items += 1
                p.correct += int(r.correct)
                st["asked"].append(act.skill)
                st["run"] = st["run"] + 1 if r.correct else (st["run"] - 1 if st["run"] <= 0 else -1)
                bands = list(dmath.BANDS)
                bi = bands.index(st["band"])
                if st["run"] >= 2 and bi + 1 < len(bands):
                    st["band"], st["run"] = bands[bi + 1], 0
                elif st["run"] <= -2 and bi > 0:
                    st["band"], st["run"] = bands[bi - 1], 0
                p.state, p.updated_at = st, services.now()
                p.save()
    code = _math_next(learner, p)
    if p.items >= PLACEMENT_MAX or code is None:
        learner.math_band = st["band"]
        learner.save(update_fields=["math_band"])
        _finish(p, st["band"], f"{p.items} maths questions across {len(set(st['asked']))} skills; provisional, refined during lessons.")
        return render(request, "learning/placement_done.html", {"p": p, "a": ACADEMIES["math"]})
    act = services.open_activity(learner, "math", code, "placement")
    if act is None:
        it = math_views._new_item(learner, code, "placement")
        act = services.start_activity(learner, "math", code, "placement", it.id, it.family, learning_session_id(request), dmath.skills.CONTENT_VERSION)
    it = dmath.item(act.item_ref)
    return render(request, "learning/placement.html", {"subject": "math", "a": ACADEMIES["math"], "p": p, "item": it, "act": act,
                                                       "n": p.items + 1, "max": PLACEMENT_MAX,
                                                       "svg": mark_safe(visuals.render(it.visual, interactive=it.kind.startswith("numberline")))})


def _choice_items(subject, level):
    """Multiple-choice placement questions for a reading band or Arabic level."""
    if subject == "reading":
        for p in reading.PASSAGES:
            if p["band"] == level and p["role"] == "practice":
                return [{"ref": f"{p['id']}:{q['id']}", "context": " ".join(s for _, s in reading.sentences(p)), "q": q["prompt"],
                         "options": q["options"], "answer": q["answer"], "skill": q["skill"], "rtl": False} for q in p["questions"][:3]]
    else:
        for t in arabic.TEXTS:
            if t["level"] == int(level):
                return [{"ref": f"{t['id']}:{i}", "context": " ".join(t["sentences"]), "q": q["q"], "options": q["options"],
                         "answer": q["answer"], "skill": "comprehension", "rtl": True} for i, q in enumerate(t["questions"][:2])]
    return []


def _choice_placement(request, learner, p, subject):
    st = p.state
    levels = ["A", "B", "C"] if subject == "reading" else ["1", "2", "3", "4", "5", "6"]
    st.setdefault("level", learner.reading_band if subject == "reading" else str(learner.arabic_level))
    st.setdefault("idx", 0)
    st.setdefault("score", 0)
    st.setdefault("visited", [])
    items = _choice_items(subject, st["level"])
    if request.method == "POST" and "choice" in request.POST and st["idx"] < len(items):
        it = items[st["idx"]]
        try:
            ok = int(request.POST["choice"]) == it["answer"]
        except ValueError:
            ok = None
        if ok is not None:
            act = services.start_activity(learner, subject, it["skill"], "placement", "PL:" + it["ref"], "PL:" + it["ref"],
                                          learning_session_id(request), "placement")
            services.record_attempt(act, {"choice": request.POST["choice"]}, "correct" if ok else "incorrect", ok, close=True)
            p.items += 1
            p.correct += int(ok)
            st["idx"] += 1
            st["score"] += int(ok)
    if st["idx"] >= len(items):
        li = levels.index(st["level"])
        st["visited"].append(st["level"])
        all_right = st["score"] == len(items)
        nxt = None
        if all_right and li + 1 < len(levels) and levels[li + 1] not in st["visited"] and p.items < PLACEMENT_MAX:
            nxt = levels[li + 1]
        elif st["score"] == 0 and li > 0 and levels[li - 1] not in st["visited"] and p.items < PLACEMENT_MAX:
            nxt = levels[li - 1]
        if nxt:
            st.update(level=nxt, idx=0, score=0)
            items = _choice_items(subject, nxt)
        else:
            final = st["level"] if st["score"] > 0 or li == 0 else levels[li - 1]
            if subject == "reading":
                learner.reading_band = final
                learner.save(update_fields=["reading_band"])
            else:
                learner.arabic_level = int(final)
                learner.save(update_fields=["arabic_level"])
            p.state = st
            _finish(p, final, f"{p.items} comprehension questions; provisional starting point, not a grade level.")
            return render(request, "learning/placement_done.html", {"p": p, "a": ACADEMIES[subject]})
    p.state, p.updated_at = st, services.now()
    p.save()
    return render(request, "learning/placement_choice.html", {"subject": subject, "a": ACADEMIES[subject], "p": p, "it": items[st["idx"]],
                                                              "n": p.items + 1, "max": PLACEMENT_MAX})


def _simple_placement(request, learner, p, subject):
    """Writing: one sentence sample with conventions checks. Chess: self-reported starting point."""
    from domain import writing
    if request.method == "POST":
        if subject == "writing":
            text = request.POST.get("text", "")[:600]
            fb = writing.analyse(writing.get("W2"), text)
            met = [writing.LABELS[k] for k, v in fb.dimensions.items() if v["status"] == "met"]
            p.state = {"dimensions": fb.dimensions}
            _finish(p, "sample", f"One sentence sample. Met: {', '.join(met) or 'none yet'}. Not a grade level.")
        else:
            level = "beginner" if request.POST.get("level") == "beginner" else "knows_moves"
            _finish(p, level, "Self-reported starting point; no assessment game required.")
        return redirect(ACADEMIES[subject]["url"])
    return render(request, "learning/placement_simple.html", {"subject": subject, "a": ACADEMIES[subject], "p": p})
