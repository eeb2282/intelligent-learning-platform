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

    def topic_state(self, bank_key, level, topic):
        from .banks import BANKS
        bank = BANKS[bank_key]
        key = (bank_key, level, topic)
        if key not in self._topics:
            p = services.projection(self.learner, bank.subject, bank.skill(level, topic))
            self._topics[key] = "done" if p.state in DONE_STATES else ("started" if p.state != "not_introduced" else "new")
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
                        "total": 1, "done": int(st == "done"), "state": st, "first_open": None,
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
            row = {"unit": u, "steps": st, "done": done, "total": total, "complete": done >= total,
                   "pct": round(100 * done / total) if total else 0}
            if next_unit is None and grade >= start and not row["complete"]:
                next_unit = row
            rows.append(row)
        g_done = sum(r["done"] for r in rows)
        g_total = sum(r["total"] for r in rows)
        grades.append({"grade": grade, "units": rows, "done": g_done, "total": g_total,
                       "pct": round(100 * g_done / g_total) if g_total else 0})
    next_url = None
    if next_unit:
        next_url = next((s["url"] for s in next_unit["steps"] if not s["complete"]), next_unit["steps"][0]["url"])
    return {"grades": grades, "next": next_unit, "next_url": next_url, "start": start}


def starting_grade(learner, academy):
    """First grade to suggest, from the learner's current estimates (provisional)."""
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


def maybe_promote(learner, academy, m=None):
    """Move the learner's level up once every unit of their current level is complete (units are complete only
    when their grammar topics are mastered and their activities done). Maths and reading levels span two grades,
    so both grades must be complete. Returns the new starting grade, or None if nothing changed."""
    if academy not in GRADE_FIELDS:
        return None
    field, values = GRADE_FIELDS[academy]
    current = getattr(learner, field)
    span = [g for g, v in values.items() if v == current]
    if not span or max(span) >= 6:
        return None
    m = m or academy_map(learner, academy)
    rows = [r for g in m["grades"] if g["grade"] in span for r in g["units"]]
    if not rows or not all(r["complete"] for r in rows):
        return None
    new_grade = max(span) + 1
    setattr(learner, field, values[new_grade])
    learner.save(update_fields=[field])
    return new_grade
