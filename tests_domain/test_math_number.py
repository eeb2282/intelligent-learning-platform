"""Tests for the Number and calculation strand (domain/math/skills_number.py).

Answer keys are re-derived independently from the prompt text wherever the
prompt is a plain calculation or a fixed question pattern (story prompts in
transfer mode are not parsed, but every other structural check applies).
"""
import re
import unittest
from fractions import Fraction as F
from math import gcd

import domain  # noqa: F401
from domain.math import skills as S
from domain.math import skills_number as N
from domain.math.answers import fmt, parse

NEW = {s.code: s for s in N.NUMBER_SKILLS}
ALL = {**S.SKILLS, **NEW}
CATALOGUE = {**S.MISCONCEPTIONS, **N.NUMBER_MISCONCEPTIONS}
MODES = ("lesson", "practice", "independent", "transfer")
SEEDS = range(40)
STRANDS = {"Number and place value", "Addition and subtraction", "Multiplication and division", "Fractions",
           "Decimals and percentages", "Ratio and proportion"}
EXISTING_NUMBER_SKILLS = ("M20-N1", "M20-N2", "M20-N3", "M20-N4A", "M20-N4S", "NB10", "PV3", "MUL", "DIV", "FR_EQ",
                          "FR_ADD_SAME", "FR_ADD_UNLIKE", "FR_SIMPLIFY", "FR_MUL", "DEC_ADD", "PCT", "RATIO", "ORD_OPS")
BAND_GRADES = {"early": (1, 2), "core": (3, 4), "advanced": (5, 6)}


def gen(code, mode, seed):
    iid = f"{code}|{mode}|{seed}"
    return NEW[code].generator(iid, code, mode, S._rng(iid))


# ----------------------------------------------------------- recomputation
_NUM = r"−?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_TOKEN = re.compile(rf"\s*(?:(?P<mixed>\d+ \d+/\d+)|(?P<frac>\d+/\d+)|(?P<num>{_NUM})|(?P<op>[+−×÷])|(?P<q>\?)|(?P<pow>[²³]))")


def num(text):
    text = text.strip().replace("−", "-").replace(",", "")
    v = parse(text)
    assert v is not None, text
    return v


def evaluate(expr, x=None):
    """Evaluate + − × ÷ (with ² ³) on exact fractions; ``?`` takes the value ``x``."""
    pos, vals, ops = 0, [], []
    expr = expr.strip()
    while pos < len(expr):
        m = _TOKEN.match(expr, pos)
        if not m or m.end() == pos:
            return None
        pos = m.end()
        if m.group("op"):
            ops.append(m.group("op"))
        elif m.group("pow"):
            vals[-1] = vals[-1] ** (2 if m.group("pow") == "²" else 3)
        elif m.group("q"):
            if x is None:
                return None
            vals.append(F(x))
        else:
            vals.append(num(m.group("mixed") or m.group("frac") or m.group("num")))
    if len(vals) != len(ops) + 1:
        return None
    # × and ÷ first, then + and − from left to right
    v2, o2 = [vals[0]], []
    for op, v in zip(ops, vals[1:]):
        if op == "×":
            v2[-1] *= v
        elif op == "÷":
            v2[-1] /= v
        else:
            o2.append(op)
            v2.append(v)
    total = v2[0]
    for op, v in zip(o2, v2[1:]):
        total = total + v if op == "+" else total - v
    return total


def solve(lhs, rhs):
    """Solve a linear equation with one ``?`` (on either side)."""
    if "?" in rhs:
        lhs, rhs = rhs, lhs
    r = evaluate(rhs)
    f0, f1 = evaluate(lhs, 0), evaluate(lhs, 1)
    if None in (r, f0, f1) or f1 == f0:
        return None
    return (r - f0) / (f1 - f0)


_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}


def words_to_int(text):
    total, cur = 0, 0
    for w in text.replace("-", " ").replace(" and ", " ").split():
        if w in _ONES:
            cur += _ONES.index(w)
        elif w in _TENS:
            cur += _TENS[w]
        elif w == "hundred":
            cur *= 100
        elif w == "thousand":
            total, cur = total + cur * 1000, 0
        elif w == "million":
            total, cur = total + cur * 1_000_000, 0
        else:
            raise ValueError(w)
    return total + cur


def round_half_up(x, step):
    return (F(x) / step + F(1, 2)).__floor__() * step


def digit_value(digit, number_text):
    """Value of a (unique) digit in a written number, e.g. ('4', '3.46') -> 4/10."""
    s = number_text.replace(",", "")
    whole, _, frac = s.partition(".")
    if digit in whole:
        assert whole.count(digit) == 1
        return F(int(digit) * 10 ** (len(whole) - 1 - whole.index(digit)))
    assert frac.count(digit) == 1
    return F(int(digit), 10 ** (frac.index(digit) + 1))


def factors(n):
    return [k for k in range(1, n + 1) if n % k == 0]


def is_prime(n):
    return n > 1 and all(n % p for p in range(2, n))


PLACE = {"ones": 1, "tens": 10, "hundreds": 100, "thousands": 1000}
ORD = {"1st": 0, "2nd": 1, "3rd": 2, "4th": 3}
COIN = re.compile(r"(one|two|three) (\d+)-piastre coins?")
PATTERNS = [
    (r"What number comes just after (\d+)\?", lambda m: int(m[1]) + 1),
    (r"What number comes just before (\d+)\?", lambda m: int(m[1]) - 1),
    (rf"What is ({_NUM}) (more|less) than ({_NUM})\?", lambda m: num(m[3]) + (num(m[1]) if m[2] == "more" else -num(m[1]))),
    (r"Count in (\d+)s: \d+, \d+, (\d+), \? What comes next\?", lambda m: int(m[2]) + int(m[1])),
    (r"Which number is between (\d+) and (\d+)\?", lambda m: (int(m[1]) + int(m[2])) // 2),
    (r"How many tens are in (\d+)\?", lambda m: int(m[1]) // 10),
    (r"(\d+) = \? tens and \? ones\. How many ones\?", lambda m: int(m[1]) % 10),
    (r"In (\d+), what is the tens digit worth\?", lambda m: int(m[1]) // 10 * 10),
    (r"(\d+) tens and (\d+) ones make what number\?", lambda m: 10 * int(m[1]) + int(m[2])),
    (r"Which (?:fraction |number )?is (?:the )?(larger|smaller|largest|smallest): (.+)\? Type it\.",
     lambda m: (max if m[1] in ("larger", "largest") else min)(num(v) for v in re.split(r", | or |; ", m[2]))),
    (r"Order (.+) from smallest to largest\. Which number is in the middle\?",
     lambda m: sorted(num(v) for v in m[1].split(", "))[1]),
    (r"Order these numbers from smallest to largest: (.+)\. Which number is (\d(?:st|nd|rd|th))\?",
     lambda m: sorted(num(v) for v in m[1].split("; "))[ORD[m[2]]]),
    (r"Double (\d+) = \?", lambda m: 2 * int(m[1])),
    (r"Half of (\d+) = \?", lambda m: F(int(m[1]), 2)),
    (r"(\d+) groups of (\d+): how many altogether\?", lambda m: int(m[1]) * int(m[2])),
    (r"A bar has (\d+) equal parts and (\d+) are shaded\. What fraction is shaded\?", lambda m: F(int(m[2]), int(m[1]))),
    (r"What is [a-z ]+ \(1/(\d+)\) of (\d+)\?", lambda m: F(int(m[2]), int(m[1]))),
    (r"What is (\d+)/(\d+) of (\d+)\?", lambda m: F(int(m[1]) * int(m[3]), int(m[2]))),
    (r"How many piastres altogether: (.+)\?",
     lambda m: sum((["one", "two", "three"].index(c) + 1) * int(v) for c, v in COIN.findall(m[1]))),
    (r"1 JD = 100 piastres\. 100 − (\d+) = \? piastres", lambda m: 100 - int(m[1])),
    (r"(\d+) JD(?: and (\d+) piastres)? = \? piastres", lambda m: 100 * int(m[1]) + int(m[2] or 0)),
    (r"(\d+) piastres \+ (\d+) piastres = \? piastres", lambda m: int(m[1]) + int(m[2])),
    (rf"What is the value of the digit (\d) in ({_NUM})\?", lambda m: digit_value(m[1], m[2])),
    (r"What is the digit (\d) worth in ([\d.]+)\?", lambda m: digit_value(m[1], m[2])),
    (r"Write the number: (.+)\.", lambda m: sum(int(d) * PLACE[p] for d, p in re.findall(r"(\d) (thousands|hundreds|tens|ones)", m[1]))),
    (rf"Round ({_NUM}) to the nearest ({_NUM}|whole|tenth|hundredth)\.",
     lambda m: round_half_up(num(m[1]), {"whole": 1, "tenth": F(1, 10), "hundredth": F(1, 100)}.get(m[2]) or num(m[2]))),
    (r"What is the remainder when (\d+) is divided by (\d+)\?", lambda m: int(m[1]) % int(m[2])),
    (r"(\d+) ÷ (\d+) = \? remainder (\d+)\. What is the missing number\?", lambda m: int(m[1]) // int(m[2])),
    (r"(\d+) ÷ (\d+): what is the remainder\?", lambda m: int(m[1]) % int(m[2])),
    (r"Write (\d+) ÷ (\d+) as a mixed number\.", lambda m: F(int(m[1]), int(m[2]))),
    (r"Work out (\d+) ÷ (\d+) as a decimal\.", lambda m: F(int(m[1]), int(m[2]))),
    (r"(\d+) ÷ (\d+) = \?  \(give your answer as a decimal\)", lambda m: F(int(m[1]), int(m[2]))),
    (rf"How many steps apart are ({_NUM}) and ({_NUM}) on a number line\?", lambda m: abs(num(m[1]) - num(m[2]))),
    (r"How many factors does (\d+) have\?", lambda m: len(factors(int(m[1])))),
    (r"What is the (\d+)(?:st|nd|rd|th) multiple of (\d+)\?", lambda m: int(m[1]) * int(m[2])),
    (r"(\d+) = (\d+) × \?\. What is the other factor\?", lambda m: F(int(m[1]), int(m[2]))),
    (r"What is the first multiple of (\d+) that is greater than (\d+)\?", lambda m: (int(m[2]) // int(m[1]) + 1) * int(m[1])),
    (r"Write (\d+)/(\d+) as a decimal\.", lambda m: F(int(m[1]), int(m[2]))),
    (r"Write as a decimal: (\d) ones, (\d) tenths and (\d) hundredths\.", lambda m: int(m[1]) + F(int(m[2]), 10) + F(int(m[3]), 100)),
    (r"Write in digits: (.+)\.", lambda m: words_to_int(m[1])),
    (r"What is the square root of (\d+)\?", lambda m: next(k for k in range(1, 100) if k * k == int(m[1]))),
    (r"What is the smallest prime number greater than (\d+)\?", lambda m: next(k for k in range(int(m[1]) + 1, 999) if is_prime(k))),
    (r"How many prime numbers are there between (\d+) and (\d+)\?", lambda m: sum(map(is_prime, range(int(m[1]) + 1, int(m[2]))))),
    (r"What is the highest common factor of (\d+) and (\d+)\?", lambda m: gcd(int(m[1]), int(m[2]))),
    (r"What is the lowest common multiple of (\d+) and (\d+)\?", lambda m: int(m[1]) * int(m[2]) // gcd(int(m[1]), int(m[2]))),
    (r"Write (\d+)/(\d+) as a mixed number\. How many whole ones are there\?", lambda m: int(m[1]) // int(m[2])),
    (r"(\d+)/(\d+) = (\d+) \?/\d+\. What is the missing number\?", lambda m: int(m[1]) - int(m[3]) * int(m[2])),
    (r"(\d+)/(\d+) = \?%  \(type the number only\)", lambda m: F(100 * int(m[1]), int(m[2]))),
    (r"([\d.]+) = \?%  \(type the number only\)", lambda m: num(m[1]) * 100),
    (r"Write (\d+)% as a decimal\.", lambda m: F(int(m[1]), 100)),
    (r"([\d.]+) = \?/(\d+)  \(simplest form\)", lambda m: num(m[1]) * int(m[2])),
    (r"(\d+)% = \?/(\d+)  \(simplest form\)", lambda m: F(int(m[1]), 100) * int(m[2])),
    (r"(Increase|Decrease) (\d+) JD by (\d+)%\.", lambda m: int(m[2]) * (100 + (1 if m[1] == "Increase" else -1) * int(m[3])) / F(100)),
    (r"(\d+) increases to (\d+)\. What is the percentage increase\? \(Type the number only\.\)",
     lambda m: F(int(m[2]) - int(m[1]), int(m[1])) * 100),
    (r"(\d+) pens cost ([\d.]+) JD\. What do (\d+) pens cost, in JD\?", lambda m: num(m[2]) / int(m[1]) * int(m[3])),
    (r"A recipe uses (\d+) g of rice for (\d+) people\. How much rice for (\d+) people, in grams\?",
     lambda m: F(int(m[1]), int(m[2])) * int(m[3])),
    (r"(\d+) : (\d+) = (\d+) : \?", lambda m: F(int(m[2]) * int(m[3]), int(m[1]))),
    (r"Using each of the digits (.+) once, make the (largest|smallest) 5-digit number\.",
     lambda m: _digits_number(m[1], m[2] == "largest")),
    (rf"Estimate ({_NUM}) ([+−]) ({_NUM}) by rounding each number to the nearest ({_NUM})\.",
     lambda m: evaluate(f"{round_half_up(num(m[1]), num(m[4]))} {m[2]} {round_half_up(num(m[3]), num(m[4]))}")),
    (r"Write (\d+) : (\d+) in its simplest form\. What is the (first|second) number\?",
     lambda m: int(m[1 if m[3] == "first" else 2]) // gcd(int(m[1]), int(m[2]))),
    (r"Things are shared in the ratio (\d+) : (\d+)\. What fraction of the whole is the first part\?",
     lambda m: F(int(m[1]), int(m[1]) + int(m[2]))),
    (r"Two amounts are in the ratio (\d+) : (\d+)\. The first amount is (\d+)\. What is the total of both amounts\?",
     lambda m: F(int(m[3]), int(m[1])) * (int(m[1]) + int(m[2]))),
    (r"In .+ there are (\d+) (.+) and (\d+) (.+)\. Write the ratio of (.+) to (.+) in its simplest form\. What is the (first|second) number\?",
     lambda m: _ratio_part(m)),
]


def _digits_number(cards, largest):
    ds = sorted(int(d) for d in cards.split(", "))
    if largest:
        return int("".join(map(str, reversed(ds))))
    first = min(d for d in ds if d)
    ds.remove(first)
    return int(str(first) + "".join(map(str, ds)))


def _ratio_part(m):
    amounts = {m[2]: int(m[1]), m[4]: int(m[3])}
    x, y = amounts[m[5]], amounts[m[6]]
    return (x if m[7] == "first" else y) // gcd(x, y)


def recompute(prompt):
    """Independent answer from the prompt text, or None if the prompt is not a known pattern."""
    for pat, fn in PATTERNS:
        m = re.fullmatch(pat, prompt)
        if m:
            return F(fn(m))
    m = re.fullmatch(r"(.+) = (.+?)(?: JD| piastres)?", prompt.replace(" JD ", " ").replace("?/", "? ÷ "))
    if m:
        lhs, rhs = m[1], m[2]
        if rhs == "?":
            return evaluate(lhs)
        if "?" in lhs or "?" in rhs:
            return solve(lhs, rhs)
    return None


class RecomputeHelpers(unittest.TestCase):
    def test_helpers(self):
        self.assertEqual(evaluate("2 + 3 × 4"), 14)
        self.assertEqual(evaluate("2 1/3 × 3"), 7)
        self.assertEqual(evaluate("−5 + 7"), 2)
        self.assertEqual(evaluate("1,250 − 0.75"), F(4997, 4))
        self.assertEqual(solve("? × 5", "35"), 7)
        self.assertEqual(solve("3/4", "? ÷ 12"), 9)
        self.assertEqual(words_to_int("four million thirty thousand and six"), 4_030_006)
        self.assertEqual(round_half_up(F(245), 10), 250)
        self.assertEqual(recompute("7.2 ÷ 3 = ?"), F(12, 5))
        self.assertEqual(recompute("14 JD − 4.450 JD = ? JD"), F(191, 20))


# ------------------------------------------------------------------ tests
class NumberSkills(unittest.TestCase):
    def test_codes_unique_and_new(self):
        codes = [s.code for s in N.NUMBER_SKILLS]
        self.assertEqual(len(codes), len(set(codes)))
        for c in codes:
            self.assertRegex(c, r"^[A-Z][A-Z0-9_]*$")
        # after integration skills.py merges NUMBER_SKILLS: each code maps to this module's skill (no clash)
        for sk in N.NUMBER_SKILLS:
            self.assertIs(S.SKILLS.get(sk.code, sk), sk)

    def test_skill_metadata(self):
        for s in N.NUMBER_SKILLS:
            self.assertIn(s.band, S.BANDS, s.code)
            self.assertTrue(s.title and s.summary and s.source, s.code)
            self.assertTrue(s.teach and all(s.teach), s.code)
            self.assertTrue(callable(s.generator), s.code)

    def test_prereqs_exist_and_no_cycles(self):
        for s in N.NUMBER_SKILLS:
            for p in s.prereqs:
                self.assertIn(p, ALL, (s.code, p))
                self.assertNotEqual(p, s.code)
        state = {}

        def visit(code, path):
            self.assertNotEqual(state.get(code), "open", f"cycle: {path + [code]}")
            if state.get(code) == "done":
                return
            state[code] = "open"
            for p in ALL[code].prereqs:
                visit(p, path + [code])
            state[code] = "done"

        for code in ALL:
            visit(code, [])

    def test_items_all_modes(self):
        for code in NEW:
            for mode in MODES:
                families = set()
                for seed in SEEDS:
                    it = gen(code, mode, seed)
                    where = (it.id, it.prompt)
                    self.assertEqual((it.skill, it.mode, it.kind), (code, mode, "number"), where)
                    self.assertTrue(it.prompt.strip(), where)
                    self.assertTrue(it.family, where)
                    families.add(it.family)
                    self.assertIsInstance(it.answer, F, where)
                    self.assertGreaterEqual(len(it.hints), 2, where)
                    self.assertTrue(all(h.strip() for h in it.hints), where)
                    self.assertTrue(it.solution and all(x.strip() for x in it.solution), where)
                    self.assertEqual(parse(fmt(it.answer)), it.answer, where)
                    if it.display is not None:
                        self.assertEqual(parse(it.display), it.answer, where)
                    seen = set()
                    for wrong, mcode in it.misconceptions:
                        self.assertIsInstance(wrong, F, where)
                        self.assertNotEqual(wrong, it.answer, where)
                        self.assertNotIn(wrong, seen, where)
                        seen.add(wrong)
                        self.assertIn(mcode, CATALOGUE, where)
                        self.assertEqual(parse(fmt(wrong)), wrong, (where, "misconception value cannot be typed"))
                    self.assertEqual(it, gen(code, mode, seed), "not deterministic")
                self.assertGreaterEqual(len(families), 20, (code, mode, len(families)))

    def test_at_least_30_families_per_skill(self):
        for code in NEW:
            fams = {gen(code, m, seed).family for m in MODES for seed in SEEDS}
            self.assertGreaterEqual(len(fams), 30, code)

    def test_answers_recomputed_independently(self):
        for code in NEW:
            checked = total = 0
            for mode in ("lesson", "practice", "independent"):
                for seed in SEEDS:
                    it = gen(code, mode, seed)
                    total += 1
                    expected = recompute(it.prompt)
                    if expected is None:
                        continue
                    checked += 1
                    self.assertEqual(expected, it.answer, (it.id, it.prompt))
            self.assertGreaterEqual(checked, total * 9 // 10, f"{code}: only {checked}/{total} prompts recomputed")

    def test_transfer_mode_tells_a_story(self):
        for code in NEW:
            stories = 0
            for seed in SEEDS:
                it = gen(code, "transfer", seed)
                self.assertNotRegex(it.prompt, r"^[\d\s.,/−+×÷?=²³]+$", it.id)
                stories += len(it.prompt.split()) >= 8
            self.assertGreaterEqual(stories, len(SEEDS) * 3 // 4, code)

    def test_checker_accepts_answer_and_detects_misconceptions(self):
        from domain.math import checker
        saved = dict(checker.MISCONCEPTIONS)
        checker.MISCONCEPTIONS.update(N.NUMBER_MISCONCEPTIONS)
        try:
            for code in NEW:
                for seed in range(10):
                    it = gen(code, "practice", seed)
                    self.assertTrue(checker.check(it, {"answer": fmt(it.answer)}).correct, it.id)
                    if it.display:
                        self.assertTrue(checker.check(it, {"answer": it.display}).correct, it.id)
                    for wrong, mcode in it.misconceptions:
                        r = checker.check(it, {"answer": fmt(wrong)})
                        self.assertEqual(r.code, mcode, it.id)
        finally:
            checker.MISCONCEPTIONS.clear()
            checker.MISCONCEPTIONS.update(saved)


class NumberMisconceptions(unittest.TestCase):
    def test_new_codes_only_and_valid_remediation(self):
        for code, (message, remediation) in N.NUMBER_MISCONCEPTIONS.items():
            self.assertRegex(code, r"^[A-Z][A-Z0-9_]*$")
            self.assertEqual(S.MISCONCEPTIONS.get(code, (message, remediation)), (message, remediation), code)
            self.assertTrue(message.strip(), code)
            if remediation is not None:
                self.assertIn(remediation, ALL, code)

    def test_every_new_code_is_used(self):
        used = {c for code in NEW for m in MODES for seed in SEEDS for _, c in gen(code, m, seed).misconceptions}
        self.assertEqual(set(N.NUMBER_MISCONCEPTIONS) - used, set())


class NumberCurriculum(unittest.TestCase):
    def test_unit_format(self):
        ids = [u["id"] for u in N.NUMBER_CURRICULUM]
        self.assertEqual(len(ids), len(set(ids)))
        for u in N.NUMBER_CURRICULUM:
            self.assertEqual(set(u), {"id", "grade", "strand", "title", "summary", "refs"}, u["id"])
            self.assertRegex(u["id"], rf"^MA-G{u['grade']}-N\d\d$")
            self.assertIn(u["grade"], range(1, 7))
            self.assertIn(u["strand"], STRANDS, u["id"])
            self.assertTrue(u["title"] and u["summary"] and u["refs"], u["id"])

    def test_refs_exist(self):
        for u in N.NUMBER_CURRICULUM:
            for ref in u["refs"]:
                kind, _, code = ref.partition(":")
                self.assertEqual(kind, "skill", ref)
                self.assertIn(code, ALL, (u["id"], ref))

    def test_coverage(self):
        placed = [r.partition(":")[2] for u in N.NUMBER_CURRICULUM for r in u["refs"]]
        self.assertEqual(len(placed), len(set(placed)), "a skill appears in two units")
        for code in list(NEW) + list(EXISTING_NUMBER_SKILLS):
            self.assertIn(code, placed, code)
        for g in range(1, 7):
            self.assertTrue(any(u["grade"] == g for u in N.NUMBER_CURRICULUM), g)

    def test_grade_matches_band_and_prereqs_come_first(self):
        order = {}
        for u in sorted(N.NUMBER_CURRICULUM, key=lambda u: (u["grade"], u["id"])):
            for r in u["refs"]:
                order[r.partition(":")[2]] = (u["grade"], len(order))
        for code, (grade, pos) in order.items():
            self.assertIn(grade, BAND_GRADES[ALL[code].band], code)
            for p in ALL[code].prereqs:
                if p in order:
                    self.assertLess(order[p][1], pos, (code, p))


if __name__ == "__main__":
    unittest.main()
