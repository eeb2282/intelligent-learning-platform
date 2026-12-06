"""Learner home, shared review queue, own progress, and brief adaptive placement."""
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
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
# One brief adaptive check per academy (Charter §4): start at the school grade / parent estimate, ask PER_GRADE items
# drawn from that grade's curriculum, step up after all correct, step down after none correct, stop at a mixed
# result, a confirmed floor/ceiling or the item budget. The result is a provisional starting grade in OUR curriculum
# with its evidence (items, grades sampled) and a confidence label; it is not a school grade or a test score.
PLACEMENT_MAX = 8  # items per subject (about 4-5 minutes); four academies stay inside the 20-25 minute upper target
PER_GRADE = 2
ADAPTIVE = ("math", "reading", "arabic", "writing")
PLACEMENT_RULE = "ILP-PLACEMENT-provisional-1"


def _placement(learner, subject):
    p, _ = Placement.objects.get_or_create(learner=learner, subject=subject,
                                           defaults={"created_at": services.now(), "updated_at": services.now(), "state": {}})
    return p


def _school_grade(learner):
    """Digit from the school grade label ('Grade 5' -> 5), clamped to the curriculum's 1-6; None if absent."""
    import re
    m = re.search(r"\d+", learner.school_grade or "")
    return max(1, min(6, int(m.group()))) if m else None


def placement_start(learner, subject):
    """Grade to start the check at: the subject's own estimate, refined by the school grade within a band."""
    from ..curriculum_progress import GRADE_FIELDS, starting_grade, stored_grade
    est = starting_grade(learner, subject)
    school = _school_grade(learner)
    if stored_grade(learner, subject) or subject == "arabic" or school is None:
        return est
    if subject in ("math", "reading"):
        field, values = GRADE_FIELDS[subject]
        span = [g for g, v in values.items() if v == getattr(learner, field)] or [est]
        return min(span, key=lambda g: abs(g - school))  # the parent's subject band wins; school grade picks within it
    return school  # writing has no separate estimate


def placement_result(log):
    """(grade, confidence) from [[grade, correct, asked], ...]. Start at the first grade above the highest grade with
    every sampled item right; with none, at the lowest grade tried. Confidence is never 'high' for a brief screen."""
    if not log:
        return None, "none"
    secure = [g for g, c, n in log if c == n]
    visited = {g for g, _, _ in log}
    grade = min(max(secure) + 1, 6) if secure else min(visited)
    items = sum(n for _, _, n in log)
    boundary = (secure and (max(secure) == 6 or max(secure) + 1 in visited)) or (not secure and 1 in visited) or \
        any(0 < c < n for _, c, n in log)
    return grade, ("moderate" if items >= 4 and boundary else "low")


def _choice_item(learner, subject, grade, asked):
    """Next multiple-choice placement item at a grade (reading, Arabic, English grammar), or None if none left."""
    from domain.writing import drills
    from ..banks import BANKS
    if subject == "reading":
        seen = set(services.Activity.objects.filter(learner=learner, subject="reading").values_list("family", flat=True))
        used = {a.split(":")[1] for a in asked if a.startswith("R:")}
        passages = [p for p in reading.PASSAGES if p.get("grade") == grade and p["role"] == "practice"]
        # keep reading the passage already opened at this grade, else a passage this learner has not met
        current = [p for p in passages if p["id"] in used]
        for p in current + [p for p in passages if p["id"] not in used and not any(q["id"] in seen for q in p["questions"])]:
            for qi, q in enumerate(p["questions"][:3]):
                ref = f"R:{p['id']}:{qi}"
                if ref not in asked:
                    return _choice_from_ref(ref)
        return None
    if subject == "arabic":
        n_here = sum(1 for a in asked if a.split(":")[-1] == f"g{grade}")
        if n_here % 2 == 0:  # first item at a level: a comprehension question on a short text
            for t in arabic.TEXTS:
                if t["level"] == grade and not any(a.startswith(f"T:{t['id']}:") for a in asked):
                    return _choice_from_ref(f"T:{t['id']}:0:g{grade}")
        bank = BANKS["argrammar"]
        topics_used = {a.split(":")[2] for a in asked if a.startswith("G:")}
        for x in bank.items():
            if bank.level_of(x) == grade and bank.topic_id(x.get("topic", "")) not in topics_used:
                return _choice_from_ref(f"G:{x['id']}:{bank.topic_id(x.get('topic', ''))}:g{grade}")
        return None
    # writing: English grammar drills at the grade, from different topics
    topics_used = {a.split(":")[2] for a in asked if a.startswith("D:")}
    for d in drills.DRILLS:
        if d.get("grade") == grade and BANKS["drill"].topic_id(d.get("topic", "")) not in topics_used:
            return _choice_from_ref(f"D:{d['id']}:{BANKS['drill'].topic_id(d.get('topic', ''))}")
    return None


def _choice_from_ref(ref):
    """Rebuild a placement item (prompt, options, answer, recording info) from its ref; the answer stays server-side."""
    from ..banks import BANKS, topic_of_ref
    from domain import curriculum
    parts = ref.split(":")
    kind = parts[0]
    if kind == "R":
        p = reading.get(parts[1])
        q = p["questions"][int(parts[2])]
        unit = curriculum.unit_for_ref("reading", f"passage:{p['id']}")
        return {"ref": ref, "context": " ".join(s for _, s in reading.sentences(p)), "q": q["prompt"], "options": q["options"],
                "answer": q["answer"], "skill": q["skill"], "rtl": False, "item_ref": f"PL:{p['id']}:{q['id']}",
                "family": q["id"], "grade": p["grade"], "unit": unit["id"] if unit else None}
    if kind == "T":
        t = arabic.get_text(parts[1])
        qi = int(parts[2])
        q = t["questions"][qi]
        unit = curriculum.unit_for_ref("arabic", f"text:{t['id']}")
        return {"ref": ref, "context": " ".join(t["sentences"]), "q": q["q"], "options": q["options"], "answer": q["answer"],
                "skill": "comprehension", "rtl": True, "item_ref": f"PL:{t['id']}:{qi}", "family": f"{t['id']}:{qi}",
                "grade": t["level"], "unit": unit["id"] if unit else None}
    bank = BANKS["argrammar" if kind == "G" else "drill"]
    x = bank.find(parts[1])
    prompt, options, answer, _ = bank.text(x)
    academy = "arabic" if kind == "G" else "writing"
    ref_kind = "grammar" if kind == "G" else "drill"
    t = topic_of_ref(academy, f"{ref_kind}:{x['id']}")
    unit = curriculum.unit_for_ref(academy, f"{ref_kind}:{x['id']}")
    return {"ref": ref, "context": "", "q": prompt, "options": options, "answer": answer, "rtl": kind == "G",
            "skill": bank.skill(t[1], t[2]) if t else ("grammar" if kind == "G" else "grammar_warmup"),
            "item_ref": bank.item_ref(x), "family": bank.item_ref(x), "grade": bank.level_of(x),
            "unit": unit["id"] if unit else None}


def _math_item_code(learner, grade, asked):
    """A maths skill taught at this grade that the check has not used yet, spread across strands."""
    from domain import curriculum
    codes, strands = [], []
    for u in curriculum.by_grade("math").get(grade, []):
        for c in curriculum.refs_of_kind(u, "skill"):
            if c in dmath.SKILLS and c not in codes:
                codes.append(c)
                strands.append(u.get("strand"))
    if not codes:
        return None
    used_strands = {strands[codes.index(c)] for c in asked if c in codes}
    offset = learner.id.int % len(codes)  # siblings see different skills
    order = codes[offset:] + codes[:offset]
    fresh = [c for c in order if c not in asked]
    for c in fresh:
        if strands[codes.index(c)] not in used_strands:
            return c
    return fresh[0] if fresh else None


@learner_required
def placement(request, subject):
    learner = request.learner
    if subject not in ("math", "reading", "arabic", "writing", "chess"):
        raise Http404
    p = _placement(learner, subject)
    if request.GET.get("start") == "1" and p.status in ("deferred", "provisional"):
        p.status, p.state, p.items, p.correct = "in_progress", {}, 0, 0
        p.save()
    if request.method == "POST" and request.POST.get("action") == "defer":
        p.status, p.coverage, p.updated_at = "deferred", "Skipped for now; placement continues inside normal lessons.", services.now()
        p.save()
        return redirect("home")
    if subject == "chess":
        return _simple_placement(request, learner, p, subject)
    if p.status != "in_progress":
        return _placement_done(request, p, subject)
    return _adaptive_placement(request, learner, p, subject)


def _placement_done(request, p, subject, puzzles=()):
    st = p.state if isinstance(p.state, dict) else {}
    return render(request, "learning/placement_done.html", {
        "p": p, "a": ACADEMIES[subject], "subject": subject, "log": st.get("log", []), "grade": st.get("result"),
        "confidence": st.get("confidence"), "sampled": sorted({g for g, _, _ in st.get("log", [])}), "puzzles": puzzles,
        "curriculum_url": reverse("curriculum", args=[subject])})


def _adaptive_placement(request, learner, p, subject):
    st = p.state if isinstance(p.state, dict) else {}
    st.setdefault("grade", placement_start(learner, subject))
    st.setdefault("start", st["grade"])
    st.setdefault("asked", [])
    st.setdefault("cur", [])
    st.setdefault("log", [])
    st.setdefault("missed_units", [])
    if request.method == "POST":
        ok, unit = _score_placement_answer(request, learner, subject, st)
        if ok is not None:
            p.items += 1
            p.correct += int(ok)
            st["cur"].append(bool(ok))
            if not ok and unit and unit not in st["missed_units"]:
                st["missed_units"].append(unit)
            st.pop("current", None)
            if len(st["cur"]) >= PER_GRADE:
                _step(st, p.items)
    while not st.get("done") and not st.get("current"):
        if not _serve_next(request, learner, subject, st):
            if st["cur"]:  # out of items mid-grade: keep what was answered
                st["log"].append([st["grade"], sum(st["cur"]), len(st["cur"])])
                st["cur"] = []
            st["done"] = True
    if st.get("done"):
        return _finish_adaptive(request, learner, p, subject, st)
    p.state, p.updated_at = st, services.now()
    p.save()
    ctx = {"subject": subject, "a": ACADEMIES[subject], "p": p, "n": p.items + 1, "max": PLACEMENT_MAX}
    if subject == "math":
        act = services.get_activity(learner, st["current"])
        it = dmath.item(act.item_ref)
        ctx.update(item=it, act=act, skill=dmath.SKILLS[act.skill],
                   svg=mark_safe(visuals.render(it.visual, interactive=it.kind.startswith("numberline"))))
        return render(request, "learning/placement.html", ctx)
    ctx["it"] = _choice_from_ref(st["current"])
    return render(request, "learning/placement_choice.html", ctx)


def _score_placement_answer(request, learner, subject, st):
    """(correct, unit id of the item) for a valid answer to the item being shown, else (None, None)."""
    from domain import curriculum
    if not st.get("current"):
        return None, None
    if subject == "math":
        if request.POST.get("activity") != st["current"]:
            return None, None
        act = services.get_activity(learner, st["current"])
        if act is None or act.mode != "placement" or act.closed_at is not None:
            return None, None
        it = dmath.item(act.item_ref)
        r = dmath.check(it, math_views._response_from_post(request.POST))
        if r.status == "invalid":
            return None, None
        _, created = services.record_attempt(act, math_views._response_from_post(request.POST), r.status, r.correct,
                                             r.code or "", key=f"{act.id}:0", close=True)
        if not created:
            return None, None
        st["asked"].append(act.skill)
        unit = curriculum.unit_for_ref("math", f"skill:{act.skill}")
        return r.correct, unit["id"] if unit else None
    if request.POST.get("ref") != st["current"]:
        return None, None  # a double tap or an old page: never scored twice
    it = _choice_from_ref(st["current"])
    try:
        choice = int(request.POST.get("choice", ""))
    except ValueError:
        return None, None
    if not 0 <= choice < len(it["options"]):
        return None, None
    ok = choice == it["answer"]
    act = services.start_activity(learner, subject, it["skill"], "placement", it["item_ref"], it["family"],
                                  learning_session_id(request), "placement")
    services.record_attempt(act, {"choice": choice}, "correct" if ok else "incorrect", ok, close=True)
    st["asked"].append(st["current"])
    return ok, it["unit"]


def _step(st, items):
    """Close the current grade's pair and move up, down or stop."""
    grade, right, n = st["grade"], sum(st["cur"]), len(st["cur"])
    st["log"].append([grade, right, n])
    st["cur"] = []
    visited = {g for g, _, _ in st["log"]}
    nxt = None
    if right == n and grade < 6 and grade + 1 not in visited:
        nxt = grade + 1
    elif right == 0 and grade > 1 and grade - 1 not in visited:
        nxt = grade - 1
    if nxt is None or items + PER_GRADE > PLACEMENT_MAX:
        st["done"] = True
    else:
        st["grade"] = nxt


def _serve_next(request, learner, subject, st):
    """Pick and remember the next item at the current grade. False when this grade has nothing left to ask."""
    if subject == "math":
        code = _math_item_code(learner, st["grade"], st["asked"])
        if code is None:
            return False
        act = services.open_activity(learner, "math", code, "placement")
        if act is None:
            it = math_views._new_item(learner, code, "placement")
            if it is None:
                st["asked"].append(code)
                return True  # try another skill
            act = services.start_activity(learner, "math", code, "placement", it.id, it.family, learning_session_id(request),
                                          dmath.skills.CONTENT_VERSION)
        st["current"] = str(act.id)
        return True
    it = _choice_item(learner, subject, st["grade"], st["asked"])
    if it is None:
        return False
    st["current"] = it["ref"]
    return True


def _finish_adaptive(request, learner, p, subject, st):
    from ..curriculum_progress import set_start_grade
    grade, confidence = placement_result(st["log"])
    st.update(result=grade, confidence=confidence, rule=PLACEMENT_RULE)
    st.pop("current", None)
    if grade is None:  # nothing answered (no items available): leave the estimate alone
        p.status, p.coverage = "deferred", "No questions were available; starting from the parent estimate."
    else:
        set_start_grade(learner, subject, grade, "placement")
        sampled = sorted({g for g, _, _ in st["log"]})
        span = f"Grade {sampled[0]}" if len(sampled) == 1 else f"Grades {sampled[0]}-{sampled[-1]}"
        p.status, p.level = "provisional", f"Grade {grade} units"
        p.coverage = (f"Provisional, from {p.items} question{'s' if p.items != 1 else ''} ({p.correct} right); {span} sampled; "
                      f"confidence {confidence}. Refined during lessons.")[:200]
    p.state, p.updated_at = st, services.now()
    p.save()
    return _placement_done(request, p, subject)


def _chess_stage_puzzles():
    """First puzzle of Stages 1-3, offered (optional) after the chess self-report."""
    from domain import curriculum
    out = []
    for grade in (1, 2, 3):
        for u in curriculum.by_grade("chess").get(grade, []):
            ids = curriculum.refs_of_kind(u, "puzzle")
            if ids:
                out.append({"stage": curriculum.CHESS_STAGES[grade], "url": reverse("chess_puzzle", args=["puzzles", ids[0]])})
                break
    return out


def _simple_placement(request, learner, p, subject):
    """Chess: self-reported starting point plus a few optional stage puzzles (no assessment game required)."""
    if request.method == "POST":
        level = "beginner" if request.POST.get("level") == "beginner" else "knows_moves"
        p.status, p.level, p.updated_at = "provisional", level, services.now()
        p.coverage = "Self-reported starting point; no assessment game required. Optional stage puzzles refine it."
        p.save()
        return _placement_done(request, p, subject, puzzles=_chess_stage_puzzles() if level == "knows_moves" else ())
    if p.status == "provisional":
        return _placement_done(request, p, subject, puzzles=_chess_stage_puzzles() if p.level == "knows_moves" else ())
    return render(request, "learning/placement_simple.html", {"subject": subject, "a": ACADEMIES[subject], "p": p})
