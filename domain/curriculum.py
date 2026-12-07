"""Grade 1-6 curriculum: one scope-and-sequence across the five academies.

Each academy package exports units in the format described in
docs/CURRICULUM_CONTRACT.md. This module gathers them, validates references and
answers simple questions ("which units are in grade 4 maths?").
No Django imports: the website builds progress on top of this.
"""
from functools import lru_cache

ACADEMIES = ("math", "reading", "writing", "arabic", "chess")
GRADES = (1, 2, 3, 4, 5, 6)
# Writing also has an advanced track beyond Grade 6: Grades 7-12 and 13 = college.
GRADES_BY_ACADEMY = {"writing": tuple(range(1, 14))}
GRADE_NAMES = {13: "College"}


def grade_name(academy, grade):
    if academy == "chess":
        return f"Stage {grade}"
    return GRADE_NAMES.get(grade, f"Grade {grade}")
CHESS_STAGES = {1: "Pawn", 2: "Knight", 3: "Bishop", 4: "Rook", 5: "Queen", 6: "King"}


def _math_units():
    import importlib
    out = []
    for name, attr in (("skills_number", "NUMBER_CURRICULUM"), ("skills_space", "SPACE_CURRICULUM")):
        try:
            out += list(getattr(importlib.import_module(f"domain.math.{name}"), attr, []))
        except ImportError:
            pass
    return out


def _reading_units():
    from domain.reading import content
    return list(getattr(content, "CURRICULUM", []))


def _writing_units():
    from domain.writing import lessons
    return list(getattr(lessons, "CURRICULUM", []))


def _arabic_units():
    from domain.arabic import language_ext, texts_ext
    return list(getattr(texts_ext, "TEXT_CURRICULUM", [])) + list(getattr(language_ext, "LANGUAGE_CURRICULUM", []))


def _chess_units():
    from domain.chess import curriculum
    return list(getattr(curriculum, "CURRICULUM", []))


_LOADERS = {"math": _math_units, "reading": _reading_units, "writing": _writing_units,
            "arabic": _arabic_units, "chess": _chess_units}

# Strand display order per academy (anything else sorts after, alphabetically).
STRAND_ORDER = {
    "math": ("Number and place value", "Addition and subtraction", "Multiplication and division", "Fractions",
             "Decimals and percentages", "Ratio and proportion", "Measurement", "Time", "Geometry",
             "Area, perimeter and volume", "Statistics", "Algebra"),
    "arabic": ("الْحُرُوفُ وَالْحَرَكَاتُ", "الْقِرَاءَةُ", "الْقَوَاعِدُ", "الْإِمْلَاءُ", "الْكِتَابَةُ"),
}


@lru_cache(maxsize=None)
def units(academy):
    """All units for an academy, ordered by grade, then strand order, then unit id."""
    try:
        raw = _LOADERS[academy]()
    except ImportError:
        raw = []
    # Skip malformed units (e.g. content still being written); validate() reports them.
    raw = [u for u in raw if isinstance(u, dict) and {"id", "grade", "refs"} <= set(u)]
    order = STRAND_ORDER.get(academy, ())
    position = {id(u): i for i, u in enumerate(raw)}

    def key(u):
        # grade first; then the academy's strand order where one is defined; then the order the content gives
        s = u.get("strand", "")
        return (u["grade"], order.index(s) if s in order else len(order), position[id(u)])
    return tuple(sorted(raw, key=key))


def unit(academy, uid):
    for u in units(academy):
        if u["id"] == uid:
            return u
    raise KeyError(uid)


def by_grade(academy):
    """{grade: [unit, ...]} in teaching order, for grades that have units."""
    out = {}
    for u in units(academy):
        out.setdefault(u["grade"], []).append(u)
    return out


def refs_of_kind(u, kind):
    """IDs of one ref kind in a unit, in order: refs_of_kind(u, 'grammar') -> ['G21', ...]."""
    p = kind + ":"
    return [r[len(p):] for r in u["refs"] if r.startswith(p)]


def unit_for_ref(academy, ref):
    for u in units(academy):
        if ref in u["refs"]:
            return u
    return None


def counts():
    """Units and items per academy, for documentation and the parent view."""
    out = {}
    for a in ACADEMIES:
        us = units(a)
        out[a] = {"units": len(us), "refs": sum(len(u["refs"]) for u in us),
                  "grades": sorted({u["grade"] for u in us})}
    return out


def ref_exists(academy, ref):
    kind, _, rid = ref.partition(":")
    if academy == "math":
        from domain.math.skills import SKILLS
        return kind == "skill" and rid in SKILLS
    if academy == "reading":
        from domain import reading
        return kind == "passage" and any(p["id"] == rid for p in reading.PASSAGES)
    if academy == "writing":
        from domain import writing
        if kind == "lesson":
            return any(l["id"] == rid for l in writing.LESSONS)
        if kind == "drill":
            from domain.writing import drills
            return any(d["id"] == rid for d in drills.DRILLS)
        return False
    if academy == "arabic":
        from domain import arabic
        if kind == "text":
            return any(t["id"] == rid for t in arabic.TEXTS)
        if kind == "vocab":
            return any(v[1] == rid for v in arabic.VOCAB)
        if kind == "grammar":
            return any(g["id"] == rid for g in arabic.GRAMMAR)
        if kind == "order":
            return any(o["id"] == rid for o in arabic.WORD_ORDER)
        if kind == "write":
            return any(s["id"] == rid for s in arabic.SENTENCE_PROMPTS)
        if kind == "letter":
            return any(x["id"] == rid for x in tuple(getattr(arabic, "LETTERS", ())) + tuple(getattr(arabic, "HARAKAT_LESSONS", ())))
        return False
    if academy == "chess":
        import json
        from pathlib import Path
        data = json.loads((Path(__file__).parent / "chess" / "puzzles.json").read_text(encoding="utf-8"))
        pool = data["lessons"] if kind == "lesson" else data["puzzles"] if kind == "puzzle" else []
        return any(x["id"] == rid for x in pool)
    return False


def validate():
    """Structural problems across the whole curriculum (empty list = valid)."""
    problems = []
    for a in ACADEMIES:
        seen = set()
        for u in units(a):
            if u["id"] in seen:
                problems.append(f"{a}: duplicate unit {u['id']}")
            seen.add(u["id"])
            if u["grade"] not in GRADES_BY_ACADEMY.get(a, GRADES):
                problems.append(f"{a}: {u['id']} has grade {u['grade']}")
            if not u["refs"]:
                problems.append(f"{a}: {u['id']} is empty")
            for r in u["refs"]:
                if not ref_exists(a, r):
                    problems.append(f"{a}: {u['id']} refers to missing {r}")
    return problems
