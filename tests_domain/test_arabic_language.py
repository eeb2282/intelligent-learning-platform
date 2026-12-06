"""Structural and lint checks for the Arabic language strand (domain/arabic/language_ext.py).

These tests check answer keys, ids, coverage of the curriculum and the automated diacritics lint.
They do not judge the correctness of Arabic grammar; that needs a qualified MSA reviewer.
"""
import re
import unittest
from collections import Counter, defaultdict

import domain  # noqa: F401
from domain.arabic import content
from domain.arabic import language_ext as L
from domain.arabic.checker import check_order, check_sentence
from domain.arabic.text import coverage, lint, normalize_answer

STRANDS = ("الْحُرُوفُ وَالْحَرَكَاتُ", "الْقَوَاعِدُ", "الْإِمْلَاءُ", "الْكِتَابَةُ")


def all_grammar():
    """content.GRAMMAR (with levels from GRAMMAR_LEVELS) plus GRAMMAR_EXT, as (item, level)."""
    return [(g, L.GRAMMAR_LEVELS[g["id"]]) for g in content.GRAMMAR] + [(g, g["level"]) for g in L.GRAMMAR_EXT]


def topic_counts():
    c = Counter()
    for g, level in all_grammar():
        c[(level, g["topic"])] += 1
    return c


class Ids(unittest.TestCase):
    def test_grammar_ids_unique_and_new(self):
        ids = [g["id"] for g in L.GRAMMAR_EXT]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertFalse(set(ids) & {g["id"] for g in content.GRAMMAR})
        for gid in ids:
            self.assertRegex(gid, r"^G\d+$")
            self.assertGreater(int(gid[1:]), 20)

    def test_order_and_prompt_ids_unique_and_new(self):
        for ext, old, prefix, first in ((L.WORD_ORDER_EXT, content.WORD_ORDER, "O", 13),
                                        (L.SENTENCE_PROMPTS_EXT, content.SENTENCE_PROMPTS, "S", 9)):
            ids = [x["id"] for x in ext]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertFalse(set(ids) & {x["id"] for x in old})
            self.assertTrue(all(re.match(r"^%s\d+$" % prefix, i) and int(i[1:]) >= first for i in ids))
        self.assertIs(L.PROMPTS_EXT, L.SENTENCE_PROMPTS_EXT)

    def test_letter_and_lesson_ids_unique(self):
        ids = [x["id"] for x in L.LETTERS] + [h["id"] for h in L.HARAKAT_LESSONS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_existing_items_have_levels(self):
        self.assertEqual(set(L.GRAMMAR_LEVELS), {g["id"] for g in content.GRAMMAR})
        self.assertEqual(set(L.WORD_ORDER_LEVELS), {o["id"] for o in content.WORD_ORDER})
        self.assertEqual(set(L.PROMPT_LEVELS), {s["id"] for s in content.SENTENCE_PROMPTS})
        for d in (L.GRAMMAR_LEVELS, L.WORD_ORDER_LEVELS, L.PROMPT_LEVELS):
            self.assertTrue(all(v in range(1, 7) for v in d.values()))


class Grammar(unittest.TestCase):
    def test_format_answers_and_options(self):
        for g in L.GRAMMAR_EXT:
            for k in ("id", "topic", "q", "options", "answer", "explain", "level"):
                self.assertIn(k, g, g.get("id"))
            self.assertIn(g["level"], range(1, 7), g["id"])
            self.assertGreaterEqual(len(g["options"]), 2, g["id"])
            self.assertTrue(0 <= g["answer"] < len(g["options"]), g["id"])
            # options may differ only in vowel marks (case endings are the skill), but never repeat exactly
            self.assertEqual(len(g["options"]), len(set(g["options"])), g["id"])

    def test_no_duplicate_items(self):
        seen = Counter((g["q"], tuple(g["options"])) for g in L.GRAMMAR_EXT)
        self.assertEqual([k for k, v in seen.items() if v > 1], [])

    def test_answer_positions_vary(self):
        three = [g["answer"] for g in L.GRAMMAR_EXT if len(g["options"]) == 3]
        c = Counter(three)
        for pos in range(3):
            self.assertGreater(c[pos], len(three) // 6, c)

    def test_levels_have_enough_items_and_topics(self):
        per_level = Counter()
        topics = defaultdict(set)
        for (level, topic), n in topic_counts().items():
            per_level[level] += n
            topics[level].add(topic)
            self.assertGreaterEqual(n, 10, (level, topic))
        for level in range(1, 7):
            self.assertGreaterEqual(per_level[level], 90, level)
            self.assertTrue(8 <= len(topics[level]) <= 10, (level, len(topics[level])))

    def test_every_topic_has_notes(self):
        self.assertEqual(set(L.GRAMMAR_NOTES), set(topic_counts()))
        for key, note in L.GRAMMAR_NOTES.items():
            self.assertTrue(note["rule"], key)
            self.assertEqual(len(note["examples"]), 3, key)

    def test_lesson_links(self):
        lessons = {h["id"] for h in L.HARAKAT_LESSONS}
        grammar = {g["id"] for g, _ in all_grammar()}
        for g in L.GRAMMAR_EXT:
            if "lesson" in g:
                self.assertIn(g["lesson"], lessons, g["id"])
        for h in L.HARAKAT_LESSONS:
            self.assertTrue(set(h["questions"]) <= grammar, h["id"])


class LettersAndLessons(unittest.TestCase):
    def test_28_letters(self):
        main = [x for x in L.LETTERS if x["level"] == 1]
        self.assertEqual(len(main), 28)
        self.assertEqual("".join(x["letter"] for x in main), "ابتثجحخدذرزسشصضطظعغفقكلمنهوي")
        for x in L.LETTERS:
            for k in ("isolated", "initial", "medial", "final"):
                self.assertTrue(x["forms"][k], x["id"])
            self.assertTrue(x["name"])
        for x in main:
            self.assertEqual(len(x["harakat"]), 4, x["id"])
            self.assertEqual(len(x["long"]), 3, x["id"])
            self.assertEqual(len(x["words"]), 3, x["id"])

    def test_letter_appears_in_its_words(self):
        for x in L.LETTERS:
            for w in x["words"]:
                bare = normalize_answer(w, strip_article=False)
                seats = {"ا": "اأإآ", "ء": "ءأإآؤئ"}.get(x["letter"], x["letter"])  # alif and hamza have seat forms
                self.assertTrue(re.search("[%s]" % seats, bare), (x["id"], w))

    def test_harakat_lessons_cover_required_topics(self):
        topics = {h["topic"] for h in L._LESSONS}
        for t in (L.T_TANWEEN, L.T_SHADDA, L.T_SUKUN, L.T_MADD, L.T_LAM, L.T_TAA, L.T_HAMZA):
            self.assertIn(t, topics)
        for h in L.HARAKAT_LESSONS:
            for k in ("id", "title", "explain", "examples", "level"):
                self.assertTrue(h[k], (h["id"], k))


class WritingTasks(unittest.TestCase):
    def test_word_order_accepts_are_permutations(self):
        for o in L.WORD_ORDER_EXT:
            self.assertIn(o["level"], range(1, 7))
            self.assertEqual(len(o["accept"]), len(set(o["accept"])), o["id"])
            for a in o["accept"]:
                self.assertEqual(sorted(a.split()), sorted(o["tiles"]), (o["id"], a))
                self.assertEqual(check_order(o, a.split())["status"], "correct", o["id"])
            backwards = " ".join(reversed(o["accept"][0].split()))
            if backwards not in o["accept"]:
                self.assertEqual(check_order(o, backwards.split())["status"], "incorrect", o["id"])

    def test_word_order_counts_and_length(self):
        self.assertGreaterEqual(len(L.WORD_ORDER_EXT), 30)
        by = defaultdict(list)
        for o in L.WORD_ORDER_EXT:
            by[o["level"]].append(len(o["tiles"]))
        self.assertEqual(set(by), set(range(1, 7)))
        avg = {lv: sum(v) / len(v) for lv, v in by.items()}
        self.assertLess(avg[1], avg[3])
        self.assertLess(avg[3], avg[6])

    def test_prompts(self):
        self.assertEqual(Counter(s["level"] for s in L.SENTENCE_PROMPTS_EXT), {lv: 4 for lv in range(1, 7)})
        for s in L.SENTENCE_PROMPTS_EXT:
            self.assertIn(s["bare"], normalize_answer(s["word"], strip_article=False), s["id"])
            r = check_sentence(s, "")
            self.assertEqual(r["status"], "not_yet")


class Lint(unittest.TestCase):
    def test_lint_clean_with_coverage(self):
        problems, low = [], []
        for where, text, needs_coverage in L.learner_strings():
            problems += [(where, p) for p in lint(text)]
            if needs_coverage and coverage(text) < 0.9:
                low.append((where, text))
        self.assertEqual(problems, [])
        self.assertEqual(low, [])

    def test_exemptions_are_rare_and_documented(self):
        exempt = [g for g in L.GRAMMAR_EXT if g.get("lint_exempt_options")]
        self.assertLessEqual(len(exempt), len(L.GRAMMAR_EXT) // 50)

    def test_no_latin_in_learner_strings(self):
        for where, text, _ in L.learner_strings():
            self.assertFalse(re.search(r"[A-Za-z]", text), where)


class Curriculum(unittest.TestCase):
    def setUp(self):
        self.units = L.LANGUAGE_CURRICULUM

    def test_unit_format(self):
        ids = [u["id"] for u in self.units]
        self.assertEqual(len(ids), len(set(ids)))
        for u in self.units:
            self.assertRegex(u["id"], r"^AR-G[1-6]-L\d\d$")
            self.assertEqual(int(u["id"][4]), u["grade"])
            self.assertIn(u["strand"], STRANDS)
            self.assertTrue(u["title"] and u["title_en"] and u["summary"] and u["refs"], u["id"])
            self.assertTrue(re.search(r"[A-Za-z]", u["summary"]), u["id"])
        for level in range(1, 7):
            strands = {u["strand"] for u in self.units if u["grade"] == level}
            self.assertTrue({"الْقَوَاعِدُ", "الْإِمْلَاءُ", "الْكِتَابَةُ"} <= strands, level)

    def test_refs_exist(self):
        known = {"letter:" + x["id"] for x in L.LETTERS} | {"letter:" + h["id"] for h in L.HARAKAT_LESSONS}
        known |= {"grammar:" + g["id"] for g, _ in all_grammar()}
        known |= {"order:" + o["id"] for o in content.WORD_ORDER + L.WORD_ORDER_EXT}
        known |= {"write:" + s["id"] for s in content.SENTENCE_PROMPTS + L.SENTENCE_PROMPTS_EXT}
        refs = [r for u in self.units for r in u["refs"]]
        self.assertEqual([r for r in refs if r not in known], [])
        self.assertEqual(set(refs), known, "every item appears in some unit")
        self.assertEqual(len(refs), len(set(refs)), "no item appears in two units")

    def test_one_unit_per_topic(self):
        level_topic = {}
        grammar = {g["id"]: (level, g["topic"]) for g, level in all_grammar()}
        for u in self.units:
            keys = {grammar[r.split(":")[1]] for r in u["refs"] if r.startswith("grammar:")}
            self.assertLessEqual(len(keys), 1, u["id"])
            for k in keys:
                self.assertNotIn(k, level_topic, (u["id"], k))
                level_topic[k] = u["id"]
                self.assertEqual(k[0], u["grade"], u["id"])
        self.assertEqual(set(level_topic), set(topic_counts()))

    def test_levels_match_units(self):
        lv = {"order:" + o["id"]: o["level"] for o in L.WORD_ORDER_EXT}
        lv.update({"order:" + k: v for k, v in L.WORD_ORDER_LEVELS.items()})
        lv.update({"write:" + s["id"]: s["level"] for s in L.SENTENCE_PROMPTS_EXT})
        lv.update({"write:" + k: v for k, v in L.PROMPT_LEVELS.items()})
        for u in self.units:
            for r in u["refs"]:
                if r in lv:
                    self.assertEqual(lv[r], u["grade"], (u["id"], r))


if __name__ == "__main__":
    unittest.main()
