import unittest
import domain  # noqa: F401
from domain.arabic import TEXTS, VOCAB, GRAMMAR, WORD_ORDER, SENTENCE_PROMPTS, UI, lint, coverage
from domain.arabic import check_order, check_sentence, check_vocab, normalize_answer, strip_harakat
from domain.arabic.text import lint_word


def all_strings():
    out = []
    for t in TEXTS:
        out += [t["title"]] + t["sentences"] + [q["q"] for q in t["questions"]] + [o for q in t["questions"] for o in q["options"]]
    for v in VOCAB:
        out += [v[0], v[2], v[3]]
    for g in GRAMMAR:
        out += [g["q"], g["explain"], g["topic"], *g["options"]]
    for o in WORD_ORDER:
        out += o["tiles"] + o["accept"]
    for s in SENTENCE_PROMPTS:
        out += [s["word"], s["prompt"]]
    return out + list(UI.values())


class ArabicContent(unittest.TestCase):
    def test_lint_clean(self):
        problems = [p for s in all_strings() for p in lint(s)]
        self.assertEqual(problems, [])

    def test_fully_vowelled(self):
        for s in all_strings():
            self.assertGreaterEqual(coverage(s), 0.9, s)

    def test_lint_catches_known_errors(self):
        self.assertTrue(lint_word("الشمس"))          # missing shadda on sun letter
        self.assertTrue(lint_word("الْقَمَرٌ"))       # tanween on a definite word
        self.assertTrue(lint_word("الْشَّمْسُ"))      # sukun on article lam before sun letter
        self.assertFalse(lint_word("الشَّمْسُ"))
        self.assertFalse(lint_word("الْقَمَرُ"))
        self.assertFalse(lint_word("لِلْأَجْيَالِ"))

    def test_questions_valid(self):
        for t in TEXTS:
            for q in t["questions"]:
                self.assertTrue(0 <= q["answer"] < len(q["options"]))
                self.assertTrue(0 <= q["evidence"] < len(t["sentences"]))
        for g in GRAMMAR:
            self.assertTrue(0 <= g["answer"] < len(g["options"]))

    def test_no_latin_in_learner_content(self):
        for s in all_strings():
            self.assertFalse(any("a" <= c.lower() <= "z" for c in s), s)


class ArabicChecks(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(strip_harakat("الْقِطَّةُ"), "القطة")
        self.assertEqual(normalize_answer("القِطَّة"), "قطة")
        self.assertNotEqual(normalize_answer("قطه"), normalize_answer("قطة"))  # taa marbuta not folded

    def test_word_order(self):
        o = WORD_ORDER[0]
        self.assertEqual(check_order(o, ["الْوَلَدُ", "يَلْعَبُ", "فِي", "الْحَدِيقَةِ"])["status"], "correct")
        self.assertEqual(check_order(o, ["فِي", "الْوَلَدُ", "الْحَدِيقَةِ", "يَلْعَبُ"])["status"], "incorrect")
        self.assertEqual(check_order(o, ["فِي"])["status"], "invalid")

    def test_vocab(self):
        card = VOCAB[0]
        self.assertEqual(check_vocab(card, "قطة")["status"], "correct")
        self.assertEqual(check_vocab(card, "القِطَّة")["status"], "correct")
        self.assertEqual(check_vocab(card, "كلب")["status"], "incorrect")

    def test_sentence_feedback_never_claims_grammar(self):
        r = check_sentence(SENTENCE_PROMPTS[1], "تُشْرِقُ الشَّمْسُ فِي الصَّبَاحِ.")
        self.assertEqual(r["status"], "met")
        self.assertEqual(r["observations"]["grammar"], "unsure")
        self.assertEqual(check_sentence(SENTENCE_PROMPTS[1], "الشمس")["status"], "not_yet")


if __name__ == "__main__":
    unittest.main()
