"""Tests for the measurement / geometry / statistics / algebra strands (skills_space)."""
import random
import re
import unittest
from fractions import Fraction as F
from math import cos, radians, sin

import domain  # noqa: F401
from domain.math.answers import fmt, parse
from domain.math.skills import MISCONCEPTIONS, SKILLS
from domain.math import skills_space as sp
from domain.math import visuals_space as vs
from domain.math.checker import answer_text, check

MODES = ("lesson", "practice", "independent", "transfer")
SEEDS = range(40)
NEW = {s.code: s for s in sp.SPACE_SKILLS}
ALL_SKILLS = {**SKILLS, **NEW}
CATALOGUE = {**MISCONCEPTIONS, **sp.SPACE_MISCONCEPTIONS}


def gen(code, mode, seed):
    iid = f"{code}|{mode}|{seed}"
    return NEW[code].generator(iid, code, mode, random.Random(iid))


def items():
    for code in NEW:
        for mode in MODES:
            for seed in SEEDS:
                yield code, mode, seed, gen(code, mode, seed)


def ints(text):
    return [int(x) for x in re.findall(r"\d+", text)]


# ---------------------------------------------------------------- independent recomputation
def _reflect(p, seg):
    x1, y1, x2, y2 = seg
    dx, dy = x2 - x1, y2 - y1
    t = ((p[0] - x1) * dx + (p[1] - y1) * dy) / (dx * dx + dy * dy)
    fx, fy = x1 + t * dx, y1 + t * dy
    return 2 * fx - p[0], 2 * fy - p[1]


def _is_mirror(pts, seg):
    return all(any(abs(q[0] - r[0]) < 1e-6 and abs(q[1] - r[1]) < 1e-6 for r in pts) for q in (_reflect(p, seg) for p in pts))


def _circle_pts():
    return [(130 + 80 * cos(radians(a)), 120 + 80 * sin(radians(a))) for a in range(0, 360, 5)]


def _sym_count(pts):
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    n = 0
    for tenth in range(0, 1800):
        a = radians(tenth / 10)
        if _is_mirror(pts, (cx, cy, cx + cos(a), cy + sin(a))):
            n += 1
    return n


def _grid_perimeter(cells):
    s = {tuple(c) for c in cells}
    return sum(1 for r, c in s for nb in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)) if nb not in s)


def expected(code, mode, it):
    """Recompute the key without using the generator's arithmetic. None = not checked for this item."""
    v, p = it.visual or {}, it.prompt
    t = v.get("type")
    if code == "LEN_MEASURE":
        if t == "ruler":
            return F(v["end"] - v["start"])
        a, b = re.findall(r"(\d+) cm", p)
        return F(int(a) - int(b))
    if code == "MEAS_SCALE":
        return F(v["value"]) if (v["value"] // v["step"]) % v["label_every"] else None
    if code == "MONEY_JOD":
        if t == "coins":
            return F(sum(v["coins"]))
        price = int(re.search(r"(\d+) piastres", p).group(1))
        return F((50 if "half-dinar" in p else 100) - price)
    if code in ("MEAS_CONVERT", "MEAS_CONVERT_DEC"):
        size = {"millimetres": F(1, 1000), "centimetres": F(1, 100), "metres": F(1), "kilometres": F(1000),
                "grams": F(1), "kilograms": F(1000), "millilitres": F(1), "litres": F(1000)}
        names = {"km": "kilometres", "kg": "kilograms", "cm": "centimetres", "mm": "millimetres", "ml": "millilitres",
                 "m": "metres", "g": "grams", "l": "litres", "metre": "metres", "kilometre": "kilometres",
                 "kilogram": "kilograms", "litre": "litres", "centimetre": "centimetres",
                 "millimetre": "millimetres", "gram": "grams", "millilitre": "millilitres"}
        target = re.search(r"How many (\w+)", p).group(1)
        total = F(0)
        for num, unit in re.findall(r"(\d+(?:\.\d+)?) (\w+)", p):
            unit = names.get(unit, unit)
            if unit in size:
                total += F(num) * size[unit]
        return total / size[target]
    if code == "TIME_HOUR":
        h, m = v["times"][0]
        if "one hour later" in p:
            h = h % 12 + 1
        elif "one hour earlier" in p:
            h = (h - 2) % 12 + 1
        elif "later" in p or "earlier" in p:
            return None
        return f"{h}:{m:02d}"
    if code == "TIME_5MIN":
        h, m = v["times"][0]
        return F(m) if it.kind == "number" else f"{h}:{m:02d}"
    if code == "TIME_DURATION":
        (h0, m0) = v["times"][0]
        if it.kind == "number":
            h1, m1 = v["times"][1]
            return F(((h1 * 60 + m1) - (h0 * 60 + m0)) % 720)
        d = int(re.search(r"(\d+) minutes", p).group(1))
        tot = h0 * 60 + m0 + d
        hh = (tot // 60) % 12 or 12
        return f"{hh}:{tot % 60:02d}"
    if code == "TIME_24H":
        if it.kind == "number":
            h, m = map(int, re.search(r"(\d+):(\d\d) (am|pm)", p).groups()[:2])
            pm = re.search(r"\d+:\d\d (am|pm)", p).group(1) == "pm"
            return F((h + 12 * pm) * 100 + m)
        h, m = map(int, re.search(r"(\d\d):(\d\d)", p).groups())
        return f"{h - 12 if h > 12 else h}:{m:02d} {'pm' if h > 12 else 'am'}"
    if code == "SHAPE_2D":
        pts = vs.shape2d_points(v["shape"], v["rot"], v["size"], v["kind"], v["aspect"])
        if it.kind == "number":
            return F(len(pts))
        if pts is None:
            return "circle"
        n = len(pts)
        if n != 4:
            return {3: "triangle", 5: "pentagon", 6: "hexagon"}[n]
        d = [((pts[i][0] - pts[i - 1][0]) ** 2 + (pts[i][1] - pts[i - 1][1]) ** 2) ** 0.5 for i in range(4)]
        return "square" if abs(d[0] - d[1]) < 1e-6 else "rectangle"
    if code == "SYMMETRY" and t == "symmetry_shape":
        pts, seg = vs.symmetry_figure(v["shape"], v.get("line"))
        if it.kind == "number":
            return F(_sym_count(pts))
        return "yes" if _is_mirror(pts if pts else _circle_pts(), seg) else "no"
    if code == "ANGLE_TYPE":
        deg = v["deg"] if t == "angle" else (ints(p)[0] if t != "clock" else None)
        if deg is None:
            h = v["times"][0][0]
            deg = min(h, 12 - h) * 30
        return "acute" if deg < 90 else "right" if deg == 90 else "obtuse"
    if code == "LINES_PP" and t == "line_pair":
        (a, b, c, d), (e, f, g, h) = v["lines"]
        u, w = (c - a, d - b), (g - e, h - f)
        cross = u[0] * w[1] - u[1] * w[0]
        dot = u[0] * w[0] + u[1] * w[1]
        nu = (u[0] ** 2 + u[1] ** 2) ** 0.5 * (w[0] ** 2 + w[1] ** 2) ** 0.5
        return "parallel" if abs(cross) / nu < 1e-3 else "perpendicular" if abs(dot) / nu < 1e-3 else "neither"
    if code == "ANGLE_MEASURE":
        return F(v["deg"])
    if code == "ANGLE_CALC":
        total = {"line": 180, "point": 360, "triangle": 180, "right": 90}[v["kind"]]
        known = [a for i, a in enumerate(v["angles"]) if i != v["unknown"]]
        if mode == "transfer":
            known = ints(p)[: len(known)]
        return F(total - sum(known))
    if code == "COORD_READ":
        if it.kind == "number":
            x, y, _ = v["points"][0]
            return F(x if "x-coordinate" in p else y)
        if "Which" in p or "which letter" in p:
            x, y = map(int, re.search(r"\((\d+), (\d+)\)", p).groups())
            return next(lab for px, py, lab in v["points"] if (px, py) == (x, y))
        x, y, _ = v["points"][0]
        return f"{x},{y}"
    if code == "TRANSLATE":
        if "rectangle" in p or "rectangular" in p:
            xs = ints(p)
            return f"{xs[0]},{xs[-1]}"
        if it.kind == "number":
            (x0, y0, _), (x1, y1, _) = v["points"]
            return F(abs(x1 - x0) if ("right" in p or "left" in p) else abs(y1 - y0))
        x, y = map(int, re.search(r"\((\d+), (\d+)\)", p).groups())
        for n, word in re.findall(r"(\d+) squares? (right|left|up|down)", p):
            n = int(n)
            x += n if word == "right" else -n if word == "left" else 0
            y += n if word == "up" else -n if word == "down" else 0
        return f"{x},{y}"
    if code == "AREA_COUNT":
        return F(len(v["cells"])) if "area" in p else F(_grid_perimeter(v["cells"]))
    if code == "AREA_COMPOUND":
        if "area" in p or "carpet" in p:
            return F(v["W"] * v["H"] - v["cw"] * v["ch"])
        return F(2 * (v["W"] + v["H"]))
    if code == "AREA_TRIANGLE":
        a = F(v["base"] * v["height"])
        assert v["offset"] ** 2 + v["height"] ** 2 == v["slant"] ** 2
        return a / 2 if v["shape"] == "triangle" else a
    if code == "VOLUME_CUBOID":
        if t == "cuboid":
            return F(v["l"] * v["w"] * v["h"])
        V, l, w = ints(p)[:3]
        return F(V, l * w)
    if code == "STAT_TALLY":
        rows = dict((a, b) for a, b in v["rows"])
        if "most" in p:
            return max(rows, key=rows.get)
        named = [lab for lab in rows if re.search(rf"\b{re.escape(lab)}", p.split("?")[0].split(". ")[-1])]
        if "more" in p and len(named) == 2:
            return F(abs(rows[named[0]] - rows[named[1]]))
        if len(named) == 1:
            return F(rows[named[0]])
        return None
    if code in ("STAT_PICTO", "STAT_BAR"):
        rows = dict((a, b) for a, b in (v["rows"] if t == "pictogram" else v["bars"]))
        if "smallest" in p:
            return min(rows, key=rows.get)
        q = p.split(". ")[-1]
        named = [lab for lab in rows if re.search(rf"\b{re.escape(lab)}\b", q)]
        if "more" in q and len(named) == 2:
            return F(abs(rows[named[0]] - rows[named[1]]))
        return F(rows[named[0]]) if len(named) == 1 else None
    if code == "STAT_LINE":
        pts = dict((a, b) for a, b in v["points"])
        q = p.split(". ")[-1]
        if "highest" in q:
            return max(pts, key=pts.get)
        named = [lab for lab in pts if re.search(rf"\b{re.escape(lab)}\b", q)]
        if len(named) == 2:
            return F(abs(pts[named[0]] - pts[named[1]]))
        return F(pts[named[0]]) if len(named) == 1 else None
    if code == "STAT_AVG":
        data = [int(x) for x in re.search(r":\s*([\d, ]+)\.", p).group(1).split(",")]
        s = sorted(data)
        if "mean" in p:
            return F(sum(data), len(data))
        if "median" in p:
            n = len(s)
            return F(s[n // 2]) if n % 2 else F(s[n // 2 - 1] + s[n // 2], 2)
        if "range" in p:
            return F(s[-1] - s[0])
        if "mode" in p:
            return F(max(set(data), key=data.count))
    if code == "PROB_LANG":
        if t == "spinner":
            total, want = len(v["sectors"]), None
            colours = v["sectors"]
        else:
            colours = [c for c, n in v["counts"] for _ in range(n)]
            total = len(colours)
        target = re.search(r"(?:on|be) (\w+)\?", p).group(1)
        want = colours.count(target)
        r = F(want, total)
        return "impossible" if r == 0 else "certain" if r == 1 else "even" if r == F(1, 2) else "unlikely" if r < F(1, 2) else "likely"
    if code == "PATTERN_REPEAT":
        items_ = v["items"]
        for k in range(1, len(items_)):
            if all(items_[i] == items_[i % k] for i in range(len(items_))):
                break
        if v.get("blanks"):
            return items_[len(items_) % k]
        n = int(re.search(r"(\d+)(?:st|nd|rd|th)", p).group(1))
        return items_[(n - 1) % k]
    if code == "SEQ_STEP":
        seq = re.search(r"((?:\d+|\?)(?:, (?:\d+|\?))+)", p).group(1).split(", ")
        idx = seq.index("?")
        known = [(i, int(x)) for i, x in enumerate(seq) if x != "?"]
        (i0, a0), (i1, a1) = known[0], known[1]
        d = F(a1 - a0, i1 - i0)
        return a0 + d * (idx - i0)
    if code == "MISSING_NUM" and mode != "transfer":
        eq = p.split("? ")[1]
        for x in range(1, 1000):
            lhs, rhs = eq.replace("□", str(x)).replace("×", "*").replace("÷", "/").replace("−", "-").split("=")
            if F(eval(lhs)) == F(eval(rhs)):  # noqa: S307  (test-only, generated digits and operators)
                return F(x)
    if code == "SEQ_NTH":
        if mode == "transfer":
            a, d, n = ints(p.replace("Pattern 1", "Pattern"))[:3]
        else:
            seq = [int(x) for x in re.search(r"sequence ([\d, ]+), \.\.\.", p).group(1).split(", ")]
            a, d = seq[0], seq[1] - seq[0]
            n = ints(p.split("...")[1])[0]
        if "Which" in p:
            return F(n - a, d) + 1
        return F(a + (n - 1) * d)
    if code == "EXPR_SUB":
        m = re.search(r"a = (\d+) and b = (\d+)", p)
        if m:
            a, b = map(int, m.groups())
            expr = re.search(r"value of (.+)\?", p).group(1)
            expr = re.sub(r"(\d)([ab(])", r"\1*\2", expr).replace("ab", "a*b").replace("−", "-")
            return F(eval(expr, {"a": a, "b": b}))  # noqa: S307
        return None
    if code == "POSITION":
        if t == "compass":
            order = ["north", "east", "south", "west"]
            q = {"quarter turn clockwise": 1, "quarter turn anticlockwise": 3, "half turn": 2,
                 "three-quarter turn clockwise": 3}
            turn = next(k for k in sorted(q, key=len, reverse=True) if k in p)
            return order[(order.index(v["facing"]) + q[turn]) % 4]
        rows = v["rows"]
        target = re.search(r"(?:of|above|below) the (\w+)[,?]", p).group(1)
        r = next(i for i, row in enumerate(rows) if target in row)
        c = rows[r].index(target)
        if "left" in p:
            return rows[r][c - 1]
        if "right" in p:
            return rows[r][c + 1]
        return rows[r - 1][c] if "above" in p else rows[r + 1][c]
    if code == "CALENDAR":
        days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        lengths = {"January": 31, "February": 28, "March": 31, "April": 30, "May": 31, "June": 30, "July": 31,
                   "August": 31, "September": 30, "October": 31, "November": 30, "December": 31}
        if it.kind == "choice":
            start = next(d for d in days if f"Today is {d}" in p)
            n = int(re.search(r"in (\d+) days", p).group(1))
            return days[(days.index(start) + n) % 7]
        dates = re.findall(r"(\d+) (January|February|March|April|May|June|July|August|September|October|November|December)", p)
        if len(dates) == 2:
            (d1, m1), (d2, m2) = dates
            return F(int(d2) - int(d1)) if m1 == m2 else F(lengths[m1] - int(d1) + int(d2))
        month = next(m for m in lengths if m in p)
        return F(lengths[month])
    if code == "SHAPE_3D":
        fev = {"cube": (6, 12, 8), "cuboid": (6, 12, 8), "square-based pyramid": (5, 8, 5), "triangular prism": (5, 9, 6)}
        if it.kind == "number":
            name = re.search(r"does a (.+) have", p).group(1)
            idx = 0 if "faces" in p else 1 if "edges" in p else 2
            return F(fev[name][idx])
        objects = {"dice": "cube", "sugar cube": "cube", "building block": "cube", "cereal box": "cuboid", "brick": "cuboid",
                   "shoe box": "cuboid", "tin": "cylinder", "drum": "cylinder", "glue stick": "cylinder",
                   "ice-cream cone": "cone", "party hat": "cone", "traffic cone": "cone", "football": "sphere",
                   "orange": "sphere", "marble": "sphere", "Pyramid of Giza": "pyramid", "square floor": "pyramid",
                   "square base": "pyramid", "triangle-shaped ends": "prism", "door wedge": "prism", "triangle ends": "prism"}
        if t == "solid3d":
            return v["shape"]
        return next(s for k, s in objects.items() if k in p)
    if code == "MONEY_CHANGE":
        nums = ints(p)
        if "change" in p:
            price = int(re.search(r"(\d+) fils", p).group(1))
            pay = int(re.search(r"a (\d+)-dinar", p).group(1))
            return F(pay * 1000 - price)
        dinars = sum(int(d) for d in re.findall(r"(\d+) dinars?", p))
        fils = sum(int(f) for f in re.findall(r"(\d+) fils", p))
        del nums
        return F(dinars * 1000 + fils)
    if code == "TIME_UNITS":
        secs = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800, "month": 1, "year": 12}
        target = re.search(r"How many (\w+?)s? ", p).group(1)
        total = 0
        for n, unit in re.findall(r"(\d+) (second|minute|hour|day|week|month|year)s?", p):
            total += int(n) * secs[unit]
        if target in ("month",) or "years" in p or "months" in p:
            return F(int(re.search(r"(\d+) years?", p).group(1)) * 12)
        return F(total, secs[target])
    return None


class SpaceSkillGraph(unittest.TestCase):
    def test_codes_are_new_and_unique(self):
        codes = [s.code for s in sp.SPACE_SKILLS]
        self.assertEqual(len(codes), len(set(codes)))
        # after integration skills.py merges SPACE_SKILLS: each code must map to the space skill itself (no clash)
        for s in sp.SPACE_SKILLS if hasattr(sp, "SPACE_SKILLS") else ():
            self.assertIs(SKILLS.get(s.code, s), s)
        self.assertGreaterEqual(len(codes), 30)
        for c in codes:
            self.assertRegex(c, r"^[A-Z][A-Z0-9_]*$")

    def test_prereqs_exist_and_no_cycles(self):
        for s in sp.SPACE_SKILLS:
            self.assertIn(s.band, ("early", "core", "advanced"))
            self.assertTrue(s.title and s.summary and s.teach and s.source)
            for p in s.prereqs:
                self.assertIn(p, ALL_SKILLS, (s.code, p))
                self.assertNotEqual(p, s.code)
        state = {}

        def visit(c):
            self.assertNotEqual(state.get(c), "open", f"cycle at {c}")
            if state.get(c) == "done":
                return
            state[c] = "open"
            for p in ALL_SKILLS[c].prereqs:
                visit(p)
            state[c] = "done"

        for c in ALL_SKILLS:
            visit(c)

    def test_misconception_catalogue(self):
        for k, v in sp.SPACE_MISCONCEPTIONS.items():  # merged into MISCONCEPTIONS without overriding core codes
            self.assertEqual(MISCONCEPTIONS.get(k, v), v, k)
        for code, (msg, rem) in sp.SPACE_MISCONCEPTIONS.items():
            self.assertTrue(msg)
            self.assertTrue(rem is None or rem in ALL_SKILLS, code)


class SpaceCurriculum(unittest.TestCase):
    def test_units_follow_contract(self):
        ids = set()
        covered = set()
        for u in sp.SPACE_CURRICULUM:
            self.assertRegex(u["id"], r"^MA-G[1-6]-S\d\d$")
            self.assertNotIn(u["id"], ids)
            ids.add(u["id"])
            self.assertEqual(int(u["id"][4]), u["grade"])
            self.assertIn(u["strand"], ("Measurement", "Time", "Geometry", "Area, perimeter and volume", "Statistics", "Algebra"))
            self.assertTrue(u["title"] and u["summary"] and u["refs"])
            for r in u["refs"]:
                kind, _, code = r.partition(":")
                self.assertEqual(kind, "skill")
                self.assertIn(code, ALL_SKILLS, r)
                covered.add(code)
        self.assertTrue(set(NEW) | {"AREA", "ALG1", "ALG2"} <= covered)
        self.assertEqual({u["grade"] for u in sp.SPACE_CURRICULUM}, set(range(1, 7)))

    def test_bands_match_grades(self):
        band = {1: "early", 2: "early", 3: "core", 4: "core", 5: "advanced", 6: "advanced"}
        for u in sp.SPACE_CURRICULUM:
            for r in u["refs"]:
                self.assertEqual(ALL_SKILLS[r[6:]].band, band[u["grade"]], (u["id"], r))

    def test_prereqs_taught_no_later(self):
        grade = {}
        for u in sp.SPACE_CURRICULUM:
            for r in u["refs"]:
                grade.setdefault(r[6:], u["grade"])
        for code, g in grade.items():
            for p in ALL_SKILLS[code].prereqs:
                if p in grade:
                    self.assertLessEqual(grade[p], g, (code, p))


class SpaceItems(unittest.TestCase):
    def test_items_are_well_formed(self):
        for code, mode, seed, it in items():
            with self.subTest(item=it.id):
                self.assertEqual((it.skill, it.mode), (code, mode))
                self.assertTrue(it.prompt.strip())
                self.assertTrue(it.family)
                self.assertGreaterEqual(len(it.hints), 2)
                self.assertTrue(all(h.strip() for h in it.hints))
                self.assertTrue(it.solution and all(s.strip() for s in it.solution))
                self.assertTrue(answer_text(it))
                if it.kind == "choice":
                    values = [v for v, _ in it.choices]
                    self.assertEqual(len(values), len(set(values)))
                    self.assertEqual(len({lab for _, lab in it.choices}), len(values))
                    self.assertIn(it.answer_choice, values)
                    self.assertGreaterEqual(len(values), 2)
                    self.assertTrue(all(len(v) <= 16 for v in values))  # view truncates the posted choice to 16
                    for wrong, mcode in it.misconceptions:
                        self.assertNotEqual(wrong, it.answer_choice)
                        self.assertIn(wrong, values)
                        self.assertIn(mcode, CATALOGUE)
                else:
                    self.assertEqual(it.kind, "number")
                    self.assertIsInstance(it.answer, F)
                    self.assertGreaterEqual(it.answer, 0)
                    self.assertEqual(len({w for w, _ in it.misconceptions}), len(it.misconceptions))
                    for wrong, mcode in it.misconceptions:
                        self.assertNotEqual(wrong, it.answer)
                        self.assertIn(mcode, CATALOGUE)

    def test_answers_recomputed_independently(self):
        checked = {}
        for code, mode, seed, it in items():
            exp = expected(code, mode, it)
            if exp is None:
                continue
            checked[code] = checked.get(code, 0) + 1
            got = it.answer_choice if it.kind == "choice" else it.answer
            self.assertEqual(got, exp, (it.id, it.prompt))
        # every skill has an independent check for a good share of its items
        for code in NEW:
            self.assertGreaterEqual(checked.get(code, 0), 40, code)

    def test_answers_check_correct_and_misconceptions_detected(self):
        for code, mode, seed, it in items():
            if it.kind == "choice":
                self.assertTrue(sp.check_choice(it, {"choice": it.answer_choice}).correct, it.id)
                self.assertEqual(sp.check_choice(it, {"choice": "zzz"}).status, "invalid")
                for wrong, mcode in it.misconceptions:
                    r = sp.check_choice(it, {"choice": wrong})
                    self.assertEqual((r.status, r.code), ("incorrect", mcode), it.id)
                    self.assertEqual(r.message, CATALOGUE[mcode][0])
            else:
                self.assertTrue(check(it, {"answer": fmt(it.answer)}).correct, it.id)
                if it.display:
                    self.assertEqual(parse(it.display), it.answer, it.id)
                for wrong, mcode in it.misconceptions:
                    self.assertEqual(check(it, {"answer": fmt(wrong)}).code, mcode, it.id)

    def test_family_variety(self):
        for code in NEW:
            for mode in MODES:
                fams = {gen(code, mode, s).family for s in SEEDS}
                self.assertGreaterEqual(len(fams), 20, (code, mode, len(fams)))
            total = {gen(code, m, s).family for m in MODES for s in range(100)}
            self.assertGreaterEqual(len(total), 30, code)

    def test_deterministic(self):
        for code in NEW:
            self.assertEqual(gen(code, "practice", 5), gen(code, "practice", 5))

    def test_units_stated_in_number_prompts(self):
        unitless = {"SHAPE_2D", "SHAPE_3D", "SYMMETRY", "COORD_READ", "TRANSLATE", "STAT_AVG", "SEQ_STEP", "MISSING_NUM",
                    "SEQ_NTH", "EXPR_SUB", "CALENDAR", "TIME_24H", "STAT_TALLY", "PATTERN_REPEAT", "ANGLE_TYPE", "POSITION"}
        words = ("centimetre", "metre", "gram", "kilogram", "litre", "millilitre", "piastre", "fils", "minute", "second",
                 "hour", "day", "month", "degree", "cm³", "°C", "books", "children", "visitors", "cups", "bottles", "birds",
                 "kilometre", "square", "unit", "tiles", "cm", "kg", "ml")
        for code, mode, seed, it in items():
            if it.kind == "number" and code not in unitless:
                self.assertTrue(any(w in it.prompt for w in words), (it.id, it.prompt))


class SpaceVisuals(unittest.TestCase):
    def test_every_visual_renders_safely(self):
        seen_types = set()
        for code, mode, seed, it in items():
            if not it.visual:
                continue
            seen_types.add(it.visual["type"])
            self.assertIn(it.visual["type"], vs.SPACE_VISUAL_TYPES)
            svg = vs.render(it.visual)
            self.assertTrue(svg.startswith("<svg"), it.id)
            low = svg.lower()
            for bad in ("<script", " style=", "<style", "href", "javascript:", "onload", "onclick", "<foreignobject"):
                self.assertNotIn(bad, low, (it.id, bad))
        self.assertEqual(seen_types, set(vs.SPACE_VISUAL_TYPES))

    def test_answer_not_printed_in_visual(self):
        for code, mode, seed, it in items():
            if not it.visual:
                continue
            text = re.findall(r">([^<]+)</text>", vs.render(it.visual))
            if code in ("TIME_HOUR", "TIME_5MIN", "TIME_DURATION") and it.kind == "choice":
                self.assertNotIn(it.answer_choice, " ".join(text), it.id)
            if code == "ANGLE_CALC":
                known = [f"{fmt(a)}°" for i, a in enumerate(it.visual["angles"]) if i != it.visual["unknown"]]
                self.assertEqual(sorted(text), sorted(known + ["?"]), it.id)
            if it.visual["type"] == "data_table":
                continue  # reading the number from a table is the task itself
            if code in ("AREA_COUNT", "STAT_TALLY", "STAT_PICTO", "ANGLE_TYPE", "SHAPE_2D", "SYMMETRY", "VOLUME_CUBOID",
                        "AREA_COMPOUND", "AREA_TRIANGLE") and it.kind == "number":
                self.assertNotIn(fmt(it.answer), [t.split(" ")[0] for t in text], it.id)
            if code in ("SHAPE_2D", "SHAPE_3D", "ANGLE_TYPE", "LINES_PP", "SYMMETRY", "PROB_LANG") and it.kind == "choice":
                self.assertNotIn(it.answer_choice, text, it.id)

    def test_text_is_escaped(self):
        svg = vs.data_table(["<b>", "x"], [["<script>alert(1)</script>", "&"]], title='"t"')
        self.assertNotIn("<script", svg)
        self.assertIn("&lt;script&gt;", svg)
        self.assertEqual(vs.render(None), "")
        self.assertEqual(vs.render({"type": "unknown"}), "")


if __name__ == "__main__":
    unittest.main()
