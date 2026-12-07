"""Where a learner is in the Grade 1-6 curriculum, built from their own records.

A unit is shown as a short list of steps. Consecutive refs of the same "bulk" kind
(vocabulary, grammar questions, puzzles, drills...) are grouped into one step so a
unit reads like "Read the story → 8 new words → 10 grammar questions".
"""
from urllib.parse import urlencode

from django.urls import reverse

from domain import curriculum

from . import services
from .models import Attempt, ReviewCard

DONE_STATES = {"independent", "retained", "transferable"}
TOPIC_TESTOUT_ITEMS = 4  # fresh, unassisted, one-try items in a row needed to test out of a mastery-gated topic
TESTOUT_PREFIX = "TO:"   # Activity.content_version of unit test-out items: "TO:<unit id>:<run>:<items in run>"
CHALLENGE_PREFIX = "CH:"  # maths challenge sets: "CH:<unit id>:<run>:<items in run>"
BULK_KINDS = {"vocab", "grammar", "order", "write", "drill", "puzzle"}
SUBJECT = {"math": "math", "reading": "reading", "writing": "writing", "arabic": "arabic", "chess": "chess"}


class Records:
    """One pass over a learner's attempts for one academy."""

    def __init__(self, learner, academy):
        self.learner, self.academy = learner, academy
        self.correct, self.started = set(), set()
        self.correct_skills, self.started_skills = set(), set()
        for item_ref, skill, ok in Attempt.objects.filter(learner=learner, subject=SUBJECT[academy]).exclude(
                status="invalid").values_list("activity__item_ref", "skill", "correct"):
            self.started.add(item_ref)
            self.started_skills.add(skill)
            if ok:
                self.correct.add(item_ref)
                self.correct_skills.add(skill)
        self._topics = {}
        self.cards = set()
        if academy == "arabic":
            self.cards = set(ReviewCard.objects.filter(learner=learner, key__startswith="arabic:vocab:").values_list("key", flat=True))
        self.proj = {}
        if academy == "math":
            from domain.math.skills import SKILLS
            self.proj = services.projections(learner, "math", list(SKILLS))
        self.passed_units, self.failed_units = testout_runs(learner, academy)
        self.tested_out = {uid for uid in self.passed_units if self._credit_holds(uid)}

    def _credit_holds(self, uid):
        """A unit test-out stays credited while later independent evidence agrees: every maths skill / mastery-gated
        topic in the unit is independently demonstrated or still has an unbroken run of clean independent answers."""
        try:
            u = curriculum.unit(self.academy, uid)
        except KeyError:
            return False
        from .banks import topic_of_ref
        for ref in u["refs"]:
            kind, _, rid = ref.partition(":")
            if self.academy == "math" and kind == "skill":
                p = self.proj.get(rid)
                if p is None or not (p.state in DONE_STATES or p.clean_correct > 0):
                    return False
            t = topic_of_ref(self.academy, ref)
            if t and self.topic_state(*t) not in ("done", "tested"):
                return False
        return True

    def topic_state(self, bank_key, level, topic):
        from .banks import BANKS
        bank = BANKS[bank_key]
        key = (bank_key, level, topic)
        if key not in self._topics:
            p = services.projection(self.learner, bank.subject, bank.skill(level, topic))
            if p.state in DONE_STATES:
                self._topics[key] = "done"
            elif p.clean_correct >= TOPIC_TESTOUT_ITEMS:  # tested out (provisional): waits for a delayed check
                self._topics[key] = "tested"
            else:
                self._topics[key] = "started" if p.state != "not_introduced" else "new"
        return self._topics[key]

    def _prefix_count(self, prefix):
        return sum(1 for r in self.correct if r.startswith(prefix)), any(r.startswith(prefix) for r in self.started)

    def state(self, ref):
        """'done', 'started' or 'new' for one ref (unknown refs, e.g. content still being merged, count as 'new')."""
        try:
            return self._state(ref)
        except (KeyError, LookupError):
            return "new"

    def _state(self, ref):
        kind, _, rid = ref.partition(":")
        a = self.academy
        if a == "math":
            p = self.proj.get(rid)
            st = getattr(p, "state", "not_introduced")
            return "done" if st in DONE_STATES else ("started" if st != "not_introduced" else "new")
        if a == "reading":
            from domain import reading
            n, began = self._prefix_count(rid + ":")
            total = len(reading.get(rid)["questions"])
            return "done" if n >= total else ("started" if began else "new")
        if a == "writing":
            if kind == "lesson":
                return "done" if rid in self.correct_skills else ("started" if rid in self.started_skills else "new")
            key = f"D:{rid}"
        elif a == "chess":
            key = rid
        else:  # arabic
            if kind == "text":
                from domain import arabic
                n, began = self._prefix_count(rid + ":")
                total = len(arabic.get_text(rid)["questions"])
                return "done" if n >= total else ("started" if began else "new")
            if kind == "vocab":
                from domain import arabic
                idx = next((i for i, v in enumerate(arabic.VOCAB) if v[1] == rid), None)
                return "done" if f"arabic:vocab:{idx}" in self.cards else "new"
            key = {"grammar": "G:", "order": "O:", "write": "S:", "letter": "L:"}.get(kind, "?") + rid
            if kind == "letter":
                return "done" if key in self.started else "new"
        return "done" if key in self.correct else ("started" if key in self.started else "new")


def _label(academy, ref):
    kind, _, rid = ref.partition(":")
    try:
        if academy == "math":
            from domain.math.skills import SKILLS
            return SKILLS[rid].title
        if academy == "reading":
            from domain import reading
            return reading.get(rid)["title"]
        if academy == "writing":
            from domain import writing
            return writing.get(rid)["title"] if kind == "lesson" else rid
        if academy == "arabic":
            from domain import arabic
            if kind == "text":
                return arabic.get_text(rid)["title"]
            if kind == "letter":
                x = next(x for x in arabic.LETTERS if x["id"] == rid)
                return f"{x.get('letter', '')} {x.get('name', '')}".strip()
            return rid
        if academy == "chess":
            from .catalog import chess_item
            item = chess_item("lessons" if kind == "lesson" else "puzzles", rid)
            return item["title"] if item else rid
    except (KeyError, StopIteration, LookupError):
        pass
    return rid


BULK_NAMES = {
    "vocab": ("new words", "كَلِمَاتٌ جَدِيدَةٌ"), "grammar": ("grammar questions", "أَسْئِلَةُ قَوَاعِدَ"),
    "order": ("sentence puzzles", "تَرْتِيبُ جُمَلٍ"), "write": ("sentences to write", "جُمَلٌ لِلْكِتَابَةِ"),
    "drill": ("warm-up questions", ""), "puzzle": ("puzzles", ""),
}


def _url(academy, kind, rid, uid):
    q = "?" + urlencode({"unit": uid})
    if academy == "math":
        return reverse("math_lesson", args=[rid])
    if academy == "reading":
        return reverse("reading_passage", args=[rid])
    if academy == "writing":
        return reverse("writing_lesson", args=[rid]) if kind == "lesson" else reverse("writing_drill_item") + q + "&" + urlencode({"id": rid})
    if academy == "chess":
        return reverse("chess_puzzle", args=["lessons" if kind == "lesson" else "puzzles", rid]) + q
    # arabic
    if kind == "text":
        return reverse("arabic_text", args=[rid])
    if kind == "letter":
        return reverse("arabic_letter", args=[rid])
    if kind == "vocab":
        return reverse("arabic_vocab") + q
    name = {"grammar": "arabic_grammar", "order": "arabic_order", "write": "arabic_write"}[kind]
    return reverse(name) + q + "&" + urlencode({"id": rid})


def steps(academy, unit, records):
    """Group a unit's refs into display steps with progress."""
    from .banks import topic_of_ref
    from .views.practice import practice_url
    out = []
    for ref in unit["refs"]:
        t = topic_of_ref(academy, ref)
        if t:  # grammar drills / Arabic grammar: one step per topic, done only when the topic is mastered
            if out and out[-1].get("topic_key") == t:
                out[-1]["items"] += 1
                continue
            bank_key, level, topic = t
            st = records.topic_state(bank_key, level, topic)
            out.append({"kind": "topic", "bulk": False, "label": topic, "topic_key": t, "items": 1, "names": None,
                        "total": 1, "done": int(st in ("done", "tested")), "state": st, "first_open": None,
                        "url": practice_url(bank_key, level, topic, unit["id"])})
            continue
        kind, _, rid = ref.partition(":")
        st = records.state(ref)
        if kind in BULK_KINDS and out and out[-1]["kind"] == kind and out[-1]["bulk"]:
            s = out[-1]
            s["total"] += 1
            s["done"] += st == "done"
            if s["first_open"] is None and st != "done":
                s["first_open"] = rid
                s["url"] = _url(academy, kind, rid, unit["id"])
            continue
        bulk = kind in BULK_KINDS
        out.append({"kind": kind, "bulk": bulk, "label": None if bulk else _label(academy, ref),
                    "names": BULK_NAMES.get(kind), "total": 1, "done": int(st == "done"), "state": st,
                    "first_open": None if st == "done" else rid, "url": _url(academy, kind, rid, unit["id"])})
    for s in out:
        s["complete"] = s["done"] >= s["total"]
        if s["bulk"]:
            s["state"] = "done" if s["complete"] else ("started" if s["done"] else "new")
    return out


def academy_map(learner, academy):
    """Units by grade with progress, plus the learner's suggested next unit."""
    records = Records(learner, academy)
    grades, next_unit = [], None
    start = starting_grade(learner, academy)
    for grade, us in sorted(curriculum.by_grade(academy).items()):
        rows = []
        for u in us:
            st = steps(academy, u, records)
            done = sum(s["done"] for s in st)
            total = sum(s["total"] for s in st)
            tested = u["id"] in records.tested_out
            row = {"unit": u, "steps": st, "done": done, "total": total, "complete": done >= total or tested,
                   "tested_out": tested and done < total, "pct": round(100 * done / total) if total else 0}
            if next_unit is None and grade >= start and not row["complete"]:
                next_unit = row
            rows.append(row)
        g_done = sum(r["done"] for r in rows)
        g_total = sum(r["total"] for r in rows)
        grades.append({"grade": grade, "units": rows, "done": g_done, "total": g_total,
                       "pct": round(100 * g_done / g_total) if g_total else 0})
    by_id = {r["unit"]["id"]: r for g in grades for r in g["units"]}
    prereq = _prerequisite_row(learner, academy, records, by_id, start)
    if prereq:  # a missing foundation comes first (Charter §7: teach the prerequisite, then return)
        next_unit = prereq["row"]
    next_url = None
    if next_unit:
        next_url = next((s["url"] for s in next_unit["steps"] if not s["complete"]), next_unit["steps"][0]["url"])
    return {"grades": grades, "next": next_unit, "next_url": next_url, "start": start, "prereq": prereq,
            "tested_out": records.tested_out}


def stored_grade(learner, academy):
    """Grade from learner.start_grades (placement, level-up or parent move-up), or None. A maths/reading entry is
    ignored once the parent has changed that subject's band in the profile form (the parent's estimate wins)."""
    entry = (getattr(learner, "start_grades", None) or {}).get(academy)
    if not isinstance(entry, dict) or not isinstance(entry.get("grade"), int) or not 1 <= entry["grade"] <= top_grade(academy):
        return None
    if academy in ("math", "reading") and getattr(learner, GRADE_FIELDS[academy][0]) != entry.get("band"):
        return None
    return entry["grade"]


def starting_grade(learner, academy):
    """First grade to suggest, from the learner's current estimates (provisional)."""
    stored = stored_grade(learner, academy)
    if stored:
        return stored
    if academy == "math":
        return {"early": 1, "core": 3, "advanced": 5}.get(learner.math_band, 1)
    if academy == "reading":
        return {"A": 1, "B": 3, "C": 5}.get(learner.reading_band, 1)
    if academy == "arabic":
        return max(1, min(6, learner.arabic_level))
    if academy == "writing":
        return 1 if learner.age < 8 else (3 if learner.age < 10 else 5)
    if academy == "chess":
        return 1
    return 1


def top_grade(academy):
    """Highest grade an academy offers (writing continues past Grade 6 to 13 = College)."""
    return max(curriculum.GRADES_BY_ACADEMY.get(academy, curriculum.GRADES))


def set_start_grade(learner, academy, grade, by):
    """Record a new provisional starting grade for one academy (subjects stay independent of each other)."""
    from django.utils import timezone
    grade = max(1, min(top_grade(academy), int(grade)))
    if academy == "arabic":
        learner.arabic_level = grade
        learner.save(update_fields=["arabic_level"])
        return grade
    entry = {"grade": grade, "by": by, "at": timezone.now().date().isoformat()}
    fields = ["start_grades"]
    if academy in ("math", "reading"):
        field, values = GRADE_FIELDS[academy]
        setattr(learner, field, values[grade])
        entry["band"] = values[grade]
        fields.append(field)
    grades = dict(learner.start_grades or {})
    grades[academy] = entry
    learner.start_grades = grades
    learner.save(update_fields=fields)
    return grade


def summary(learner, academy):
    """Small summary for dashboards: next unit and grade-level progress."""
    m = academy_map(learner, academy)
    return {"next": m["next"], "grades": [{"grade": g["grade"], "pct": g["pct"]} for g in m["grades"]]}


def unit_sequence(academy, uid, kind):
    """IDs of one kind inside a unit (for 'next' buttons). Empty list if the unit is unknown."""
    try:
        return curriculum.refs_of_kind(curriculum.unit(academy, uid), kind)
    except KeyError:
        return []



GRADE_FIELDS = {
    "math": ("math_band", {1: "early", 2: "early", 3: "core", 4: "core", 5: "advanced", 6: "advanced"}),
    "reading": ("reading_band", {1: "A", 2: "A", 3: "B", 4: "B", 5: "C", 6: "C"}),
    "arabic": ("arabic_level", {g: g for g in range(1, 7)}),
}
PROMOTABLE = ("math", "reading", "arabic", "writing")


def maybe_promote(learner, academy, m=None):
    """Move the learner's level up once every unit of their current level is complete (units are complete only
    when their grammar topics are mastered and their activities done, or the unit was passed in a test-out).
    With a per-grade starting point (placement, earlier level-up) the level is one grade; otherwise maths and
    reading levels span two grades, so both grades must be complete. Returns the new starting grade, or None."""
    if academy not in PROMOTABLE:
        return None
    stored = stored_grade(learner, academy) if academy != "arabic" else None
    if stored:
        span = [stored]
    elif academy == "writing":
        span = [starting_grade(learner, academy)]
    else:
        field, values = GRADE_FIELDS[academy]
        current = getattr(learner, field)
        span = [g for g, v in values.items() if v == current]
    if not span or max(span) >= top_grade(academy):
        return None
    m = m or academy_map(learner, academy)
    rows = [r for g in m["grades"] if g["grade"] in span for r in g["units"]]
    if not rows or not all(r["complete"] for r in rows):
        return None
    new_grade = max(span) + 1
    if stored or academy == "writing":
        return set_start_grade(learner, academy, new_grade, "level_up")
    field, values = GRADE_FIELDS[academy]
    setattr(learner, field, values[new_grade])
    learner.save(update_fields=[field])
    return new_grade


def move_up_early(learner, academy):
    """Parent-approved move up one grade before every unit is complete. Lower units stay open and are never
    marked complete; a later miss on a lower-grade foundation is recommended first (prerequisite safety)."""
    if academy not in PROMOTABLE:
        return None
    g = starting_grade(learner, academy)
    if g >= top_grade(academy):
        return None
    return set_start_grade(learner, academy, g + 1, "parent")


# ------------------------------------------------------------ test-out, challenges, prerequisites
def _runs(learner, academy, prefix):
    """{unit id: [(finished_at, correct, total), ...]} for finished runs (all planned items answered)."""
    rows = {}
    for cv, ok, at in Attempt.objects.filter(learner=learner, subject=SUBJECT.get(academy, academy),
                                             activity__content_version__startswith=prefix).exclude(status="invalid") \
            .values_list("activity__content_version", "correct", "created_at"):
        rows.setdefault(cv, []).append((at, ok))
    out = {}
    for cv, answers in rows.items():
        parts = cv.split(":")
        if len(parts) != 4 or not parts[3].isdigit():
            continue
        n = int(parts[3])
        if len(answers) < n:
            continue  # unfinished run
        out.setdefault(parts[1], []).append((max(a for a, _ in answers), sum(1 for _, ok in answers if ok), n))
    return out


def testout_runs(learner, academy):
    """(passed, failed) unit ids, judged by each unit's most recent finished test-out run."""
    passed, failed = set(), set()
    for uid, runs in _runs(learner, academy, TESTOUT_PREFIX).items():
        _, right, n = max(runs)
        (passed if right == n else failed).add(uid)
    return passed, failed


def challenge_bests(learner):
    """Maths challenge personal bests: {unit id: {"best": k, "of": n, "runs": r}} (kept apart from XP)."""
    out = {}
    for uid, runs in _runs(learner, "math", CHALLENGE_PREFIX).items():
        best = max(runs, key=lambda r: (r[1] / r[2], r[1]))
        out[uid] = {"best": best[1], "of": best[2], "runs": len(runs)}
    return out


def math_skill_grade(code):
    """Curriculum grade of a maths skill (first unit that teaches it)."""
    return _math_skill_grades().get(code)


def _math_skill_grades():
    if not hasattr(_math_skill_grades, "cache"):
        grades = {}
        for u in curriculum.units("math"):
            for c in curriculum.refs_of_kind(u, "skill"):
                grades.setdefault(c, u["grade"])
        _math_skill_grades.cache = grades
    return _math_skill_grades.cache


def math_gaps(learner, proj=None):
    """Missing foundations for a learner placed above Grade 1 (Charter §7 prerequisite diagnosis).

    A gap is a lower-grade skill (below the maths starting grade, so only assumed known) that is not independently
    demonstrated, and that is either a prerequisite of a skill whose latest unassisted check (placement,
    independent, test-out or challenge) was wrong, or was itself missed in such a check.
    Returns [(gap skill code, missed skill code), ...] in the order found."""
    from domain.math.skills import SKILLS
    start = starting_grade(learner, "math")
    if start <= 1:
        return []
    proj = proj or services.projections(learner, "math", list(SKILLS))
    latest = {}
    for skill, ok in Attempt.objects.filter(learner=learner, subject="math", assisted=False,
                                            mode__in=("placement", "independent", "transfer")
                                            ).exclude(status="invalid").order_by("created_at").values_list("skill", "correct"):
        latest[skill] = ok
    grade = _math_skill_grades()
    out = []
    for code, ok in latest.items():
        if ok or code not in SKILLS or proj[code].state in DONE_STATES:
            continue
        for p in SKILLS[code].prereqs + ((code,) if grade.get(code, 1) < start else ()):
            if (p in SKILLS and grade.get(p, 1) < start and proj[p].state not in DONE_STATES and latest.get(p) is not True
                    and (p, code) not in out):
                out.append((p, code))
    return out


def previous_unit(academy, u):
    """The same strand's unit in the nearest lower grade (the foundation for u), or None."""
    lower = [x for x in curriculum.units(academy) if x["grade"] < u["grade"] and x.get("strand") == u.get("strand")]
    if not lower:
        return None
    top = max(x["grade"] for x in lower)
    return [x for x in lower if x["grade"] == top][-1]


def _prerequisite_row(learner, academy, records, by_id, start):
    """First unfinished lower-grade foundation unit to recommend, with the reason, or None."""
    if start <= 1 or academy == "chess":
        return None
    candidates = []  # (foundation unit id, why)
    if academy == "math":
        from domain.math.skills import SKILLS
        for gap, missed in math_gaps(learner, records.proj):
            u = curriculum.unit_for_ref("math", f"skill:{gap}")
            if u:
                candidates.append((u["id"], SKILLS[missed].title))
    else:
        from .models import Placement
        missed = list(sorted(records.failed_units))
        pl = Placement.objects.filter(learner=learner, subject=academy).first()
        if pl and isinstance(pl.state, dict):
            missed += [m for m in pl.state.get("missed_units", []) if m not in missed]
        for uid in missed:
            try:
                u = curriculum.unit(academy, uid)
            except KeyError:
                continue
            prev = previous_unit(academy, u)
            if prev and prev["grade"] < start:
                candidates.append((prev["id"], u.get("title_en") or u["title"]))
    for uid, why in candidates:
        row = by_id.get(uid)
        if row and not row["complete"]:
            return {"row": row, "because": why}
    return None
