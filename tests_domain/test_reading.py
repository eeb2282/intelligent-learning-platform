import unittest
import domain  # noqa: F401
from domain.reading import PASSAGES, SKILLS, sentences, check


class ReadingContent(unittest.TestCase):
    def test_structure_and_keys(self):
        ids = set()
        for p in PASSAGES:
            self.assertNotIn(p["id"], ids); ids.add(p["id"])
            n = len(sentences(p))
            self.assertIn(p["role"], ("practice", "transfer"))
            for q in p["questions"]:
                self.assertIn(q["skill"], SKILLS)
                self.assertTrue(0 <= q["answer"] < len(q["options"]))
                self.assertEqual(len(set(q["options"])), len(q["options"]))
                self.assertTrue(q["evidence"] and all(0 <= i < n for i in q["evidence"]), q["id"])

    def test_each_band_has_practice_and_transfer(self):
        for band in "ABC":
            roles = {p["role"] for p in PASSAGES if p["band"] == band}
            self.assertEqual(roles, {"practice", "transfer"})

    def test_correct_answer_with_evidence(self):
        for p in PASSAGES:
            for q in p["questions"]:
                r = check(p, q, q["answer"], q["evidence"][:1])
                self.assertEqual(r.status, "correct", q["id"])

    def test_wrong_answer_returns_to_paragraph_then_explains(self):
        p = PASSAGES[2]; q = p["questions"][0]
        wrong = (q["answer"] + 1) % len(q["options"])
        r1 = check(p, q, wrong, q["evidence"], tries_so_far=0)
        self.assertEqual(r1.status, "incorrect")
        self.assertFalse(r1.show_explanation)
        self.assertIsNotNone(r1.reread_paragraph)
        r2 = check(p, q, wrong, q["evidence"], tries_so_far=1)
        self.assertTrue(r2.show_explanation)

    def test_right_answer_wrong_evidence_is_partial(self):
        p = PASSAGES[2]; q = p["questions"][2]
        n = len(sentences(p))
        far = [i for i in range(n) if i not in q["evidence"]][:2]
        r = check(p, q, q["answer"], far)
        self.assertEqual(r.status, "partial")

    def test_evidence_required_in_bands_b_c(self):
        p = PASSAGES[2]; q = p["questions"][1]
        self.assertEqual(check(p, q, q["answer"], []).status, "invalid")

    def test_independent_mode_single_try(self):
        p = PASSAGES[3]; q = p["questions"][0]
        r = check(p, q, (q["answer"] + 1) % 3, q["evidence"], mode="transfer")
        self.assertTrue(r.show_explanation)

    def test_bad_input(self):
        p = PASSAGES[0]; q = p["questions"][0]
        self.assertEqual(check(p, q, "x").status, "invalid")
        self.assertEqual(check(p, q, 9).status, "invalid")
        self.assertEqual(check(p, q, 0, [999]).status, "invalid")


if __name__ == "__main__":
    unittest.main()
