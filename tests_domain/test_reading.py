import unittest
import domain  # noqa: F401
from domain.reading import PASSAGES, SKILLS, sentences, check, get
from domain.reading.content import CURRICULUM, CONTENT_VERSION

BAND_FOR_GRADE = {1: "A", 2: "A", 3: "B", 4: "B", 5: "C", 6: "C"}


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
        p = get("B1"); q = p["questions"][0]
        wrong = (q["answer"] + 1) % len(q["options"])
        r1 = check(p, q, wrong, q["evidence"], tries_so_far=0)
        self.assertEqual(r1.status, "incorrect")
        self.assertFalse(r1.show_explanation)
        self.assertIsNotNone(r1.reread_paragraph)
        r2 = check(p, q, wrong, q["evidence"], tries_so_far=1)
        self.assertTrue(r2.show_explanation)

    def test_right_answer_wrong_evidence_is_partial(self):
        p = get("B1"); q = p["questions"][2]
        n = len(sentences(p))
        far = [i for i in range(n) if i not in q["evidence"]][:2]
        r = check(p, q, q["answer"], far)
        self.assertEqual(r.status, "partial")

    def test_evidence_required_in_bands_b_c(self):
        p = get("B1"); q = p["questions"][1]
        self.assertEqual(check(p, q, q["answer"], []).status, "invalid")

    def test_independent_mode_single_try(self):
        p = get("B2"); q = p["questions"][0]
        r = check(p, q, (q["answer"] + 1) % 3, q["evidence"], mode="transfer")
        self.assertTrue(r.show_explanation)

    def test_bad_input(self):
        p = get("A1"); q = p["questions"][0]
        self.assertEqual(check(p, q, "x").status, "invalid")
        self.assertEqual(check(p, q, 9).status, "invalid")
        self.assertEqual(check(p, q, 0, [999]).status, "invalid")


class ReadingProgramme(unittest.TestCase):
    """Grade 1-6 programme structure (docs/CURRICULUM_CONTRACT.md)."""

    def test_content_version(self):
        self.assertEqual(CONTENT_VERSION, "ILP-READ-content-0.3")

    def test_every_passage_has_grade_consistent_with_band(self):
        for p in PASSAGES:
            self.assertIn(p.get("grade"), range(1, 7), p["id"])
            self.assertEqual(BAND_FOR_GRADE[p["grade"]], p["band"], p["id"])
            self.assertTrue(p["id"].startswith(p["band"]) or p["id"].startswith(f"R{p['grade']}"), p["id"])

    def test_six_core_passages_per_grade_and_bank_within_target(self):
        core = [p for p in PASSAGES if not p["id"].startswith("R")]
        for g in range(1, 7):
            self.assertEqual(sum(1 for p in core if p["grade"] == g), 6, f"grade {g}")
            self.assertLessEqual(sum(1 for p in PASSAGES if p["grade"] == g), 100, f"grade {g}")
        self.assertEqual(len(core), 36)

    def test_bank_modules_pass_checker(self):
        import io, contextlib, sys
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(root / "scripts"))
        import reading_bank_check
        mods = sorted(p.stem for p in (root / "domain" / "reading" / "bank").glob("g[1-6][a-z].py"))
        problems = []
        with contextlib.redirect_stdout(io.StringIO()):
            for m in mods:
                problems += reading_bank_check.check_module(m)
        self.assertEqual(problems, [])

    def test_each_grade_has_practice_and_transfer(self):
        for g in range(1, 7):
            roles = [p["role"] for p in PASSAGES if p["grade"] == g]
            self.assertGreaterEqual(roles.count("practice"), 2, f"grade {g}")
            self.assertGreaterEqual(roles.count("transfer"), 2, f"grade {g}")

    def test_original_passages_unchanged_ids(self):
        ids = {p["id"] for p in PASSAGES}
        for band in "ABC":
            for n in range(1, 6):
                self.assertIn(f"{band}{n}", ids)

    def test_questions_well_formed(self):
        qids = set()
        for p in PASSAGES:
            n = len(sentences(p))
            self.assertTrue(3 <= len(p["questions"]) <= 6, p["id"])
            self.assertTrue(p["glossary"], p["id"])
            for q in p["questions"]:
                self.assertNotIn(q["id"], qids); qids.add(q["id"])
                self.assertTrue(q["id"].startswith(p["id"] + "q"), q["id"])
                self.assertIn(q["skill"], SKILLS, q["id"])
                max_opts = 4 if p["grade"] >= 3 else 3
                self.assertTrue(3 <= len(q["options"]) <= max_opts, q["id"])
                self.assertEqual(len(set(q["options"])), len(q["options"]), q["id"])
                self.assertTrue(0 <= q["answer"] < len(q["options"]), q["id"])
                self.assertTrue(q["evidence"], q["id"])
                self.assertTrue(all(0 <= i < n for i in q["evidence"]), q["id"])
                self.assertEqual(len(set(q["evidence"])), len(q["evidence"]), q["id"])
                if p["grade"] <= 2:
                    self.assertFalse(q["need_evidence"], q["id"])
                if p["grade"] >= 3 and p["id"] not in {f"{b}{i}" for b in "ABC" for i in range(1, 6)}:
                    self.assertTrue(q["need_evidence"], q["id"])

    def test_all_skills_used(self):
        used = {q["skill"] for p in PASSAGES for q in p["questions"]}
        self.assertEqual(set(SKILLS) - used, set())

    def test_curriculum_units(self):
        ids = [u["id"] for u in CURRICULUM]
        self.assertEqual(len(ids), len(set(ids)))
        by_id = {p["id"]: p for p in PASSAGES}
        seen = []
        for u in CURRICULUM:
            self.assertEqual(set(u), {"id", "grade", "strand", "title", "summary", "refs"}, u["id"])
            self.assertEqual(u["id"][:6], f"RE-G{u['grade']}-", u["id"])
            self.assertRegex(u["id"], r"^RE-G[1-6]-[A-Z]\d{2}$")
            self.assertTrue(u["strand"] and u["title"] and u["summary"], u["id"])
            self.assertTrue(1 <= len(u["refs"]) <= (3 if "-U" in u["id"] else 8), u["id"])
            for ref in u["refs"]:
                kind, _, pid = ref.partition(":")
                self.assertEqual(kind, "passage", ref)
                self.assertIn(pid, by_id, ref)
                self.assertEqual(by_id[pid]["grade"], u["grade"], ref)
                seen.append(pid)
        self.assertEqual(sorted(seen), sorted(by_id), "every passage in exactly one unit")

    def test_units_per_grade_in_order(self):
        for g in range(1, 7):
            units = [u for u in CURRICULUM if u["grade"] == g and "-U" in u["id"]]
            self.assertTrue(3 <= len(units) <= 4, f"grade {g}")
            self.assertEqual([u["id"] for u in units], [f"RE-G{g}-U{i:02d}" for i in range(1, len(units) + 1)])
        grades = [u["grade"] for u in CURRICULUM if "-U" in u["id"]]
        self.assertEqual(grades, sorted(grades))

    def test_practice_before_transfer_within_unit(self):
        by_id = {p["id"]: p for p in PASSAGES}
        for u in CURRICULUM:
            roles = [by_id[r.split(":")[1]]["role"] for r in u["refs"]]
            self.assertEqual(roles, sorted(roles), u["id"])  # "practice" < "transfer"

if __name__ == "__main__":
    unittest.main()
