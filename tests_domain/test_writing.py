import unittest
import domain  # noqa: F401
from domain.writing import LESSONS, get, analyse
from domain.writing import analyzer as A


class Analyzer(unittest.TestCase):
    def test_conventions(self):
        self.assertEqual(A.check_capital_start("my cat sleeps.").status, "not_yet")
        self.assertEqual(A.check_capital_start("Then i ran.").status, "not_yet")
        self.assertEqual(A.check_capital_start("My cat sleeps.").status, "met")
        self.assertEqual(A.check_end_punctuation("My cat sleeps").status, "not_yet")
        self.assertEqual(A.check_end_punctuation("Does it sleep?").status, "met")

    def test_complete_sentence(self):
        self.assertEqual(A.check_has_verb("The big brown dog.").status, "not_yet")
        self.assertEqual(A.check_has_verb("The big brown dog chased the ball.").status, "met")

    def test_precise_verbs(self):
        self.assertEqual(A.check_precise_verbs("The boy went across the road.").status, "not_yet")
        self.assertEqual(A.check_precise_verbs("The boy dashed across the road.").status, "met")

    def test_sensory_and_simile(self):
        self.assertEqual(A.check_sensory("Salty wind stung our faces.").status, "met")
        self.assertEqual(A.check_sensory("We were at the beach.").status, "not_yet")
        self.assertEqual(A.check_simile("The moon hung like a silver coin.").status, "met")
        self.assertEqual(A.check_simile("The snow was as white as paper.").status, "met")
        self.assertEqual(A.check_simile("The snow was white.").status, "not_yet")

    def test_combining_and_show(self):
        self.assertEqual(A.check_conjunction("Because it was raining, we stayed inside.").status, "met")
        self.assertEqual(A.check_conjunction("It was raining. We stayed inside.").status, "not_yet")
        self.assertEqual(A.check_show_not_tell("Sam was nervous.").status, "not_yet")
        self.assertEqual(A.check_show_not_tell("Sam tapped his pencil and glanced at the clock again.").status, "met")

    def test_openings_transitions_paragraph(self):
        self.assertEqual(A.check_varied_openings("I woke. I ate. I left.").status, "not_yet")
        self.assertEqual(A.check_varied_openings("As the sun rose, I woke. After breakfast, I ate. Later, we left.").status, "met")
        self.assertEqual(A.check_transitions("First we ate. Then we left.").status, "met")
        self.assertEqual(A.check_paragraph("One. Two. Three. Four.").status, "met")


class Lessons(unittest.TestCase):
    def test_lesson_structure(self):
        for lesson in LESSONS:
            self.assertTrue(lesson["focus"] and lesson["prompts"] and lesson["independent"])
            self.assertEqual(len(lesson["hints"]), 3)
            for c in lesson["focus"]:
                self.assertIn(c, A.CHECKS)

    def test_models_meet_their_own_focus(self):
        """The 'after' example of each lesson must satisfy the lesson's own checks."""
        for lesson in LESSONS:
            fb = analyse(lesson, lesson["after"])
            self.assertTrue(fb.focus_met, (lesson["id"], fb.dimensions))

    def test_befores_do_not_meet_focus(self):
        for lesson in LESSONS:
            fb = analyse(lesson, lesson["before"])
            self.assertFalse(fb.focus_met, lesson["id"])
            self.assertTrue(fb.next_step and fb.goal, lesson["id"])

    def test_feedback_is_focused(self):
        fb = analyse(get("W5"), "we went to the market")
        self.assertLessEqual(len(fb.works), 2)
        self.assertIn("smell", fb.goal.lower())  # next step stays on the lesson focus

    def test_no_numeric_grade(self):
        fb = analyse(get("W4"), "The cat scrambled up the wall.")
        for v in fb.dimensions.values():
            self.assertIn(v["status"], ("met", "not_yet", "unsure"))
        self.assertFalse(hasattr(fb, "score"))

    def test_handles_empty_and_huge_input(self):
        analyse(get("W1"), "")
        analyse(get("W10"), "Word. " * 5000)


class NewChecks(unittest.TestCase):
    """Each check added in content 0.3: clearly good writing is met, clearly bad writing is not."""

    def assertStatus(self, check, text, status):
        o = A.run(check, text)
        self.assertEqual(o.status, status, (check, text, o))
        self.assertIsInstance(o, A.Observation)
        self.assertEqual(o.check, check)
        self.assertIsInstance(o.evidence, list)
        if status == "not_yet":
            self.assertTrue(o.note, (check, text))

    def good(self, check, *texts):
        for t in texts:
            self.assertStatus(check, t, "met")

    def bad(self, check, *texts):
        for t in texts:
            self.assertStatus(check, t, "not_yet")

    def test_capital_names_I(self):
        self.good("capital_names_I", "On Friday, Sara and I went to the park.", "My friend Omar lives in Amman.", "I'm ready.")
        self.bad("capital_names_I", "on friday sara and i went to the park.", "My friend omar is kind.", "Then i ran home.")
        self.assertStatus("capital_names_I", "The dog barked.", "unsure")

    def test_question_mark(self):
        self.good("question_mark", "Where is my red pencil?", "Can we go to the beach?", "\"Are you ready?\" asked Dad.")
        self.bad("question_mark", "Where is my red pencil.", "Do you like dates.", "The cat sleeps.")
        self.good("question_mark", "Do your best. Can you help me?")  # 'Do your best.' is a command, not a question

    def test_and_join(self):
        self.good("and_join", "I have a cat and a fish.", "We ate bread and drank tea.")
        self.bad("and_join", "I have a cat. I have a fish.", "And.")

    def test_adjectives(self):
        self.good("adjectives", "The fluffy cat sat on the soft mat.", "A tall green tree grew there.")
        self.bad("adjectives", "The cat sat on the mat.", "The big dog ran.")

    def test_plurals(self):
        self.good("plurals", "I saw two cats and three boxes.", "The babies and the children played.", "Many birds sang.")
        self.bad("plurals", "I saw two cat.", "We washed the dishs.", "The babys slept.", "Three childs ran.")

    def test_past_tense(self):
        self.good("past_tense", "Yesterday I played football and kicked the ball.", "We went to Aqaba and swam in the sea.")
        self.bad("past_tense", "Yesterday I play football and I kick the ball.", "I goed home and played.", "We tryed hard and won.")

    def test_commas_in_list(self):
        self.good("commas_in_list", "We packed bread, olives, cheese and grapes.", "I like red, blue, and green.")
        self.bad("commas_in_list", "I have a pencil and a ruler and a book.", "I have a pencil, a ruler, a book.", "I like dates.")

    def test_exclamation(self):
        self.good("exclamation", "What a huge wave!", "\"Watch out!\" shouted Ali.")
        self.bad("exclamation", "What a huge wave.", "Wow!!")

    def test_sequence_words(self):
        self.good("sequence_words", "First, I woke up. Next, I ate. Then I left.")
        self.bad("sequence_words", "I woke up. I ate breakfast. I went to school.", "First, I ate. Then I left.")

    def test_conjunction_range(self):
        self.good("conjunction_range", "We stayed in because it was hot. When it was cool, we went out.",
                  "If it rains, we will read, although we would rather play.")
        self.bad("conjunction_range", "We stayed in. It was hot.", "We stayed in because it was hot.")

    def test_paragraph_count(self):
        self.good("paragraph_count", "We went out. It was sunny.\n\nLater, we ate. It was tasty.",
                  "We went out. It was sunny.\nLater, we ate. It was tasty.")
        self.bad("paragraph_count", "We went out. It was sunny. Later, we ate.", "We went out.\n\nWe ate. It was good.")

    def test_story_structure(self):
        self.good("story_structure", "One day, Sami lost his goat. Suddenly, he heard a bleat. In the end, he found it.")
        self.bad("story_structure", "There was a goat. It ate a hat.",
                 "One day, Sami lost his goat. Suddenly, he heard a bleat. He looked behind the wall.")
        self.assertStatus("story_structure", "Sami had a goat. It was white. It liked carrots.", "unsure")

    def test_speech_marks(self):
        self.good("speech_marks", "\"Come and eat,\" said Mum.", "“Are you ready?” asked Dad.", "'Look out!' shouted Omar.")
        self.bad("speech_marks", "Mum said come and eat.", "\"Come and eat\" said Mum.", "\"Come and eat\", said Mum.",
                 "\"Come and eat, said Mum.")

    def test_apostrophes(self):
        self.good("apostrophes", "I can't find Omar's ball.", "It’s raining.", "The girls' bags were wet.")
        self.bad("apostrophes", "I cant find it.", "We did'nt go.", "The cat is asleep.")

    def test_possessive_apostrophe(self):
        self.good("possessive_apostrophe", "This is Sara's bag.", "The girls' coats were wet.")
        self.bad("possessive_apostrophe", "It's raining and I can't go.", "Saras bag is red.")

    def test_adverbs(self):
        self.good("adverbs", "The cat climbed carefully.", "We left early.")
        self.bad("adverbs", "The cat climbed.", "The lovely, friendly dog barked.")

    def test_prepositional_phrases(self):
        self.good("prepositional_phrases", "The cat climbed onto the wall.", "We met after the storm.")
        self.bad("prepositional_phrases", "The cat climbed.")

    def test_instruction_imperatives(self):
        self.good("instruction_imperatives", "1. Take the bread.\n2. Spread the cheese.\n3. Add the cucumber.",
                  "First, wash your hands. Next, mix the flour. Finally, bake the bread.")
        self.bad("instruction_imperatives", "You get some bread. You put cheese on it. You eat it.", "Take the bread.",
                 "First, you mix the flour. Then you add water. Then you wait.")

    def test_relative_clause(self):
        self.good("relative_clause", "My aunt, who lives in Irbid, grows figs.", "The bike which I ride is blue.",
                  "This is the boy whose kite flew away.")
        self.bad("relative_clause", "My aunt lives in Irbid. She grows figs.")
        self.good("relative_clause", "The cake that we baked was sweet.")
        self.bad("relative_clause", "Who is at the door?")

    def test_letter_format(self):
        self.good("letter_format", "Dear Grandma,\nThank you for the scarf. It is warm.\nLove from,\nHuda")
        self.bad("letter_format", "Thank you for the scarf. It is warm.", "Dear Grandma,\nThank you for the scarf. It is warm.",
                 "Dear Grandma,\nThank you.\nBest wishes")

    def test_formal_register(self):
        self.good("formal_register", "Dear Sir, I am writing to request more books. I would be grateful for your help.")
        self.bad("formal_register", "Hi Mr Saleh, can't we get more books? That'd be awesome!", "Hey, I'm writing about stuff.")
        self.assertStatus("formal_register", "The library has many books.", "unsure")
        self.assertStatus("formal_register", "Dear Sir, the school's library is small. Please consider more books.", "met")

    def test_persuasive(self):
        self.good("persuasive", "I believe we should plant trees. Firstly, they give shade. Furthermore, they clean the air.")
        self.bad("persuasive", "Trees are nice.", "We should plant trees because they are nice.")

    def test_figurative(self):
        self.good("figurative", "The desert was an oven, and the wind whispered across the dunes.",
                  "The moon hung like a silver coin while the stars winked.")
        self.bad("figurative", "The desert was hot. The wind was strong.")
        self.assertStatus("figurative", "The snow was as white as paper.", "unsure")
        self.assertStatus("figurative", "I like apples. The wind whispered.", "unsure")  # 'I like' is not a simile
        self.good("figurative", "Voices buzzed like bees in the market, which was a beehive of noise.")

    def test_report_features(self):
        self.good("report_features", "Camels are desert animals. They have wide feet. They can carry heavy loads. Their humps store fat.")
        self.bad("report_features", "I think owls are cool. I saw one once.",
                 "Owls are birds. I like them. My owl has big eyes. They hunt at night.")

    def test_passive_voice(self):
        self.good("passive_voice", "The bread was baked by Huda.", "The window was broken.", "Olives are picked in autumn.")
        self.bad("passive_voice", "Huda baked the bread.", "The boy was tired.")

    def test_paragraph_links(self):
        self.good("paragraph_links", "Camels are strong. They carry loads.\n\nIn addition, they need little water. They store fat.")
        self.bad("paragraph_links", "Camels are strong. They carry loads.\n\nThey need little water. They store fat.",
                 "Camels are strong. However, they are slow.")

    def test_homophones(self):
        self.good("homophones", "They're putting their coats over there.", "It's cold, and the dog wagged its tail.")
        self.bad("homophones", "Their is a cat.", "The dog wagged it's tail.", "I could of won.", "Its raining.",
                 "She is taller then me.", "The children lost there coats.")

    def test_every_new_check_is_labelled_and_worded(self):
        from domain.writing import feedback
        for c in A.CHECKS:
            self.assertIn(c, A.LABELS)
            self.assertIn(c, feedback.PRAISE)
            self.assertIn(c, feedback.GOALS)

    def test_curly_quotes_and_empty_input(self):
        for c in A.CHECKS:
            o = A.run(c, "")
            self.assertIn(o.status, ("met", "not_yet", "unsure"), c)
            A.run(c, "“Don’t go!” said Ali.\n\n" * 3)


class Grades(unittest.TestCase):
    BAND = {1: "A", 2: "A", 3: "B", 4: "B", 5: "C", 6: "C"}

    def test_every_lesson_has_grade_matching_band(self):
        for lesson in LESSONS:
            self.assertIn(lesson.get("grade"), range(1, 7), lesson["id"])
            self.assertEqual(self.BAND[lesson["grade"]], lesson["band"], lesson["id"])

    def test_six_lessons_per_grade(self):
        from collections import Counter
        counts = Counter(lesson["grade"] for lesson in LESSONS)
        for g in range(1, 7):
            self.assertEqual(counts[g], 6, (g, counts))

    def test_ids_unique_and_originals_kept(self):
        ids = [lesson["id"] for lesson in LESSONS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids[:10], [f"W{i}" for i in range(1, 11)])
        self.assertEqual(get("W1")["title"], "Capital letters and full stops")
        self.assertEqual(get("W8")["band"], "C")

    def test_enough_distinct_prompts(self):
        for lesson in LESSONS:
            self.assertGreaterEqual(len(lesson["prompts"]), 8, lesson["id"])
            self.assertGreaterEqual(len(lesson["independent"]), 6, lesson["id"])
            allp = list(lesson["prompts"]) + list(lesson["independent"])
            self.assertEqual(len(allp), len(set(p.strip().lower() for p in allp)), lesson["id"])

    def test_new_lesson_shape(self):
        for lesson in LESSONS[10:]:
            self.assertGreaterEqual(len(lesson["prompts"]), 8, lesson["id"])
            self.assertGreaterEqual(len(lesson["independent"]), 6, lesson["id"])
            self.assertEqual(len(lesson["hints"]), 3, lesson["id"])
            for f in ("goal", "before", "after", "why", "model"):
                self.assertTrue(lesson[f], (lesson["id"], f))
                self.assertLessEqual(len(lesson[f]), 1500, (lesson["id"], f))

    def test_model_answers_meet_their_own_focus(self):
        for lesson in LESSONS:
            fb = analyse(lesson, lesson["model"])
            if lesson["id"] in {f"W{i}" for i in range(1, 11)}:
                # v0.1 models: never a clear "not yet" (W4's verb is outside the original word list -> unsure)
                self.assertFalse(any(d["status"] == "not_yet" for c, d in fb.dimensions.items() if c in lesson["focus"]),
                                 (lesson["id"], fb.dimensions))
            else:
                self.assertTrue(fb.focus_met, (lesson["id"], fb.dimensions))

    def test_feedback_runs_for_every_lesson(self):
        for lesson in LESSONS:
            for text in (lesson["before"], lesson["after"], lesson["model"], "", "x"):
                fb = analyse(lesson, text)
                self.assertTrue(fb.works)
                if text and lesson["id"] not in {f"W{i}" for i in range(1, 11)}:  # the site never submits empty text
                    self.assertTrue(fb.next_step, (lesson["id"], text))
                    if not fb.focus_met:
                        self.assertTrue(fb.goal, (lesson["id"], text))


class Drills(unittest.TestCase):
    def test_drills_are_valid(self):
        from collections import Counter
        from domain.writing.drills import DRILLS, TOPICS, get_drill
        ids = [d["id"] for d in DRILLS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(DRILLS), 50)
        for d in DRILLS:
            self.assertEqual(set(d), {"id", "grade", "topic", "prompt", "options", "answer", "explain"}, d["id"])
            self.assertRegex(d["id"], r"^D(\d{3}|[1-6]\d{3})$")
            self.assertIn(d["grade"], range(1, 7), d["id"])
            from domain.writing.drills import TOPIC_NOTES
            self.assertTrue(d["topic"] in TOPICS or (d["grade"], d["topic"]) in TOPIC_NOTES, d["id"])
            self.assertGreaterEqual(len(d["options"]), 2, d["id"])
            self.assertEqual(len(d["options"]), len(set(d["options"])), d["id"])
            self.assertIsInstance(d["answer"], int)
            self.assertIn(d["answer"], range(len(d["options"])), d["id"])
            self.assertTrue(d["prompt"] and d["explain"].rstrip().endswith((".", "!", "?")), d["id"])
            self.assertIs(get_drill(d["id"]), d)
        core = Counter(d["grade"] for d in DRILLS if len(d["id"]) == 4)
        everything = Counter(d["grade"] for d in DRILLS)
        for g in range(1, 7):
            self.assertTrue(8 <= core[g] <= 12, (g, core))
            self.assertLessEqual(everything[g], 110, (g, everything))
        with self.assertRaises(KeyError):
            get_drill("D999")

    def test_answer_positions_vary(self):
        from domain.writing.drills import DRILLS
        self.assertGreater(len({d["answer"] for d in DRILLS}), 2)


class Curriculum(unittest.TestCase):
    def test_units_follow_contract(self):
        from collections import Counter
        from domain.writing.lessons import CURRICULUM, CONTENT_VERSION
        from domain.writing.drills import DRILLS
        self.assertEqual(CONTENT_VERSION, "ILP-WRITE-content-0.3")
        ids = [u["id"] for u in CURRICULUM]
        self.assertEqual(len(ids), len(set(ids)))
        lesson_ids = {lesson["id"]: lesson for lesson in LESSONS}
        drill_ids = {d["id"]: d for d in DRILLS}
        covered = set()
        for u in CURRICULUM:
            self.assertRegex(u["id"], rf"^WR-G{u['grade']}-[UG]\d\d$")
            self.assertIn(u["grade"], range(1, 7))
            self.assertTrue(u["strand"] and u["title"] and u["summary"] and u["refs"], u["id"])
            for r in u["refs"]:
                kind, _, rid = r.partition(":")
                self.assertIn(kind, ("lesson", "drill"), r)
                item = (lesson_ids if kind == "lesson" else drill_ids).get(rid)
                self.assertIsNotNone(item, r)
                self.assertEqual(item["grade"], u["grade"], (u["id"], r))
                covered.add(r)
        self.assertEqual(covered, {f"lesson:{i}" for i in lesson_ids} | {f"drill:{i}" for i in drill_ids})
        per_grade = Counter(u["grade"] for u in CURRICULUM if "-U" in u["id"])  # core units; bank units are WR-G<g>-G<nn>
        for g in range(1, 7):
            self.assertTrue(3 <= per_grade[g] <= 5, (g, per_grade))

    def test_central_validator_accepts_writing(self):
        from domain import curriculum
        self.assertEqual([p for p in curriculum.validate() if p.startswith("writing")], [])


if __name__ == "__main__":
    unittest.main()
