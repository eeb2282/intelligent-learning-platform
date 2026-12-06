"""Checks for the Arabic reading strand (levels 1-6) in domain/arabic/texts_ext.py."""
import unittest
from collections import Counter

import domain  # noqa: F401
from domain.arabic.content import TEXTS, VOCAB
from domain.arabic.text import coverage, lint
from domain.arabic.texts_ext import TEXT_CURRICULUM, TEXTS_EXT, VOCAB_EXT

ALL_TEXTS = TEXTS + TEXTS_EXT
ALL_VOCAB = VOCAB + VOCAB_EXT
TEXTS_PER_LEVEL = 12


def text_strings(t):
    out = [t["title"], t["kind"]] + list(t["sentences"])
    for q in t["questions"]:
        out += [q["q"]] + list(q["options"])
    return out


class ArabicTexts(unittest.TestCase):
    def test_twelve_texts_per_level(self):
        counts = Counter(t["level"] for t in ALL_TEXTS)
        self.assertEqual(sorted(counts), [1, 2, 3, 4, 5, 6])
        for level in range(1, 7):
            self.assertEqual(counts[level], TEXTS_PER_LEVEL, f"level {level}")

    def test_ids_unique_and_format(self):
        ids = [t["id"] for t in ALL_TEXTS]
        self.assertEqual(len(ids), len(set(ids)))
        for t in TEXTS_EXT:
            self.assertTrue(t["id"].startswith("AR") and int(t["id"][2:]) >= 11, t["id"])
            self.assertEqual(set(t), {"id", "level", "title", "kind", "sentences", "questions"}, t["id"])

    def test_question_counts_and_lengths(self):
        for t in TEXTS_EXT:
            n = len(t["questions"])
            if t["level"] <= 2:
                self.assertEqual(n, 3, t["id"])
            else:
                self.assertTrue(4 <= n <= 5, t["id"])
            if t["level"] == 1:
                self.assertTrue(4 <= len(t["sentences"]) <= 5, t["id"])
            if t["level"] == 6:
                self.assertTrue(9 <= len(t["sentences"]) <= 12, t["id"])

    def test_answers_and_evidence_in_range(self):
        for t in ALL_TEXTS:
            for q in t["questions"]:
                self.assertEqual(len(q["options"]), 3, (t["id"], q["q"]))
                self.assertEqual(len(set(q["options"])), 3, (t["id"], q["q"]))
                self.assertTrue(0 <= q["answer"] < len(q["options"]), (t["id"], q["q"]))
                self.assertTrue(0 <= q["evidence"] < len(t["sentences"]), (t["id"], q["q"]))

    def test_answer_positions_vary(self):
        positions = Counter(q["answer"] for t in TEXTS_EXT for q in t["questions"])
        total = sum(positions.values())
        for pos in range(3):
            self.assertGreater(positions[pos], total // 5, positions)

    def test_lint_clean_and_vowelled(self):
        strings = [s for t in TEXTS_EXT for s in text_strings(t)]
        strings += [s for v in VOCAB_EXT for s in (v[0], v[2], v[3])]
        strings += [u["title"] for u in TEXT_CURRICULUM] + [u["strand"] for u in TEXT_CURRICULUM]
        problems = [p for s in strings for p in lint(s)]
        self.assertEqual(problems, [])
        for s in strings:
            self.assertGreaterEqual(coverage(s), 0.9, s)
            self.assertFalse(any("a" <= c.lower() <= "z" for c in s), s)

    def test_vocab_format_and_unique_bare_forms(self):
        for v in VOCAB_EXT:
            self.assertEqual(len(v), 4, v)
        bare = [v[1] for v in ALL_VOCAB]
        dups = [b for b, c in Counter(bare).items() if c > 1]
        self.assertEqual(dups, [])

    def test_curriculum_units(self):
        ids = [u["id"] for u in TEXT_CURRICULUM]
        self.assertEqual(len(ids), len(set(ids)))
        per_grade = Counter(u["grade"] for u in TEXT_CURRICULUM)
        for grade in range(1, 7):
            self.assertTrue(3 <= per_grade[grade] <= 4, f"grade {grade}")
        for u in TEXT_CURRICULUM:
            self.assertRegex(u["id"], r"^AR-G[1-6]-T\d\d$")
            self.assertTrue(u["id"].startswith(f"AR-G{u['grade']}-"))
            self.assertEqual(u["strand"], "الْقِرَاءَةُ")
            for key in ("title", "title_en", "summary"):
                self.assertTrue(u[key].strip(), (u["id"], key))
            self.assertTrue(u["refs"][0].startswith("text:"), u["id"])

    def test_curriculum_refs_exist_and_cover_everything(self):
        text_ids = {t["id"]: t for t in ALL_TEXTS}
        bare = {v[1] for v in ALL_VOCAB}
        used_texts, used_vocab = set(), set()
        for u in TEXT_CURRICULUM:
            for ref in u["refs"]:
                kind, _, rid = ref.partition(":")
                if kind == "text":
                    self.assertIn(rid, text_ids, ref)
                    self.assertEqual(text_ids[rid]["level"], u["grade"], (u["id"], ref))
                    used_texts.add(rid)
                elif kind == "vocab":
                    self.assertIn(rid, bare, ref)
                    used_vocab.add(rid)
                else:
                    self.fail(f"unexpected ref kind {ref}")
        self.assertEqual(used_texts, set(text_ids))
        self.assertEqual(used_vocab, bare)


if __name__ == "__main__":
    unittest.main()
