import unittest
from fractions import Fraction

import domain  # noqa: F401
from domain.math import SKILLS, item, make_id, fresh_item, check, answer_text, graph_errors, worked_example
from domain.math.answers import parse, fmt
from domain.math.skills import MODES, MISCONCEPTIONS
from domain.math import visuals


def correct_response(it):
    if it.kind == "choice":
        return {"choice": it.answer_choice}
    if it.kind == "numberline_tick":
        return {"tick": str(it.answer.numerator)}
    r = {"answer": fmt(it.answer)}
    if it.kind == "numberline_path":
        r["path"] = list(it.engine_item.key["path"])
    return r


class AnswerParsing(unittest.TestCase):
    def test_equivalent_forms(self):
        self.assertEqual(parse("1/2"), Fraction(1, 2))
        self.assertEqual(parse("2/4"), Fraction(1, 2))
        self.assertEqual(parse("0.5"), Fraction(1, 2))
        self.assertEqual(parse(".5"), Fraction(1, 2))
        self.assertEqual(parse("1 1/2"), Fraction(3, 2))
        self.assertEqual(parse("3/2"), Fraction(3, 2))
        self.assertEqual(parse("1,000"), 1000)
        self.assertEqual(parse("−3"), -3)
        self.assertEqual(parse("25%", allow_percent=True), Fraction(1, 4))

    def test_rejects_garbage_and_code(self):
        for bad in ("", "abc", "1/0", "__import__('os')", "2+2", "1e9", "9" * 40, None, "25%"):
            self.assertIsNone(parse(bad), bad)


class Items(unittest.TestCase):
    def test_graph_is_valid(self):
        self.assertEqual(graph_errors(), [])

    def test_every_skill_and_mode_generates_checkable_items(self):
        for code in SKILLS:
            for mode in MODES:
                for seed in range(25):
                    it = item(make_id(code, mode, seed))
                    self.assertEqual(it.skill, code)
                    self.assertTrue(it.prompt and it.family)
                    self.assertTrue(it.solution, (code, mode))
                    r = check(it, correct_response(it))
                    self.assertTrue(r.correct, (it.id, r, it.prompt))
                    self.assertTrue(answer_text(it))

    def test_deterministic_regeneration(self):
        a = item("FR_ADD_UNLIKE|practice|11")
        b = item("FR_ADD_UNLIKE|practice|11")
        self.assertEqual(a, b)

    def test_misconception_values_never_equal_the_answer(self):
        for code in SKILLS:
            for seed in range(40):
                it = item(make_id(code, "practice", seed))
                for wrong, mcode in it.misconceptions:
                    self.assertNotEqual(wrong, it.answer, it.id)
                    self.assertIn(mcode, MISCONCEPTIONS)

    def test_misconception_detection_fraction_add_across(self):
        it = item("FR_ADD_UNLIKE|practice|3")
        wrong = dict((c, v) for v, c in it.misconceptions).get("ADD_ACROSS")
        if wrong is not None:
            r = check(it, {"answer": f"{wrong.numerator}/{wrong.denominator}"})
            self.assertEqual(r.code, "ADD_ACROSS")
            self.assertEqual(r.remediation, "FR_EQ")

    def test_equivalent_unsimplified_fraction_is_correct_when_not_required(self):
        it = item("FR_ADD_SAME|practice|1")
        num, den = it.answer.numerator * 3, it.answer.denominator * 3
        self.assertTrue(check(it, {"answer": f"{num}/{den}"}).correct)

    def test_simplify_requires_lowest_terms_but_reports_equivalence(self):
        it = item("FR_SIMPLIFY|practice|2")
        r = check(it, {"answer": f"{it.answer.numerator * 2}/{it.answer.denominator * 2}"})
        self.assertEqual((r.status, r.code), ("partial", "NOT_SIMPLEST"))
        self.assertTrue(check(it, {"answer": fmt(it.answer)}).correct)

    def test_invalid_is_not_wrong(self):
        it = item("MUL|practice|0")
        self.assertEqual(check(it, {"answer": "seven"}).status, "invalid")

    def test_fresh_item_avoids_exposed_families(self):
        seen = set()
        for _ in range(10):
            it = fresh_item("MUL", "independent", seen)
            self.assertNotIn(it.family, seen)
            seen.add(it.family)

    def test_worked_examples_exist(self):
        for code in SKILLS:
            self.assertTrue(worked_example(code).solution)

    def test_visuals_render(self):
        for code in SKILLS:
            for seed in range(10):
                it = item(make_id(code, "practice", seed))
                svg = visuals.render(it.visual, interactive=it.kind.startswith("numberline"))
                if it.visual:
                    self.assertTrue(svg.startswith("<svg"), it.id)


class EngineBridge(unittest.TestCase):
    """Early-number items are validated and scored by the governed ilp_core engine."""

    def test_engine_items_carry_validated_engine_item(self):
        for node in ("M20-N1", "M20-N2", "M20-N3", "M20-N4A", "M20-N4S"):
            for seed in range(30):
                it = item(make_id(node, "practice", seed))
                self.assertIsNotNone(it.engine_item)
                self.assertEqual(it.engine_item.namespace, "ILP_DEMO")

    def test_independent_items_have_no_assistance_assets(self):
        for seed in range(30):
            it = item(make_id("M20-N4A", "independent", seed))
            self.assertEqual(it.engine_item.assets, ("NEUTRAL",))

    def test_path_direction_error_is_detected_by_engine(self):
        for seed in range(60):
            it = item(make_id("M20-N2", "practice", seed))
            if it.kind == "numberline_path":
                break
        a, b = it.engine_item.args
        backwards = list(range(a, a - b - 1, -1)) if a - b >= 0 else [a, a - 1]
        r = check(it, {"answer": str(a + b), "path": backwards})
        self.assertIn("ADD_DIRECTION", r.engine_violations)
        self.assertFalse(r.correct)

    def test_off_by_one_counting(self):
        it = item(make_id("M20-N4A", "practice", 4))
        r = check(it, {"answer": str(it.answer.numerator + 1)})
        self.assertEqual(r.code, "OFF_BY_ONE_COUNT")

    def test_subtraction_added_instead(self):
        it = item(make_id("M20-N4S", "practice", 5))
        a, b = it.engine_item.args
        self.assertEqual(check(it, {"answer": str(a + b)}).code, "ADDED_INSTEAD")


if __name__ == "__main__":
    unittest.main()
