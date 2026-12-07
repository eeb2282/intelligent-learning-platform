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
    BAND = {1: "A", 2: "A", 3: "B", 4: "B", 5: "C", 6: "C", **{g: "D" for g in range(7, 14)}}

    def test_every_lesson_has_grade_matching_band(self):
        for lesson in LESSONS:
            self.assertIn(lesson.get("grade"), range(1, 14), lesson["id"])
            self.assertEqual(self.BAND[lesson["grade"]], lesson["band"], lesson["id"])

    def test_six_lessons_per_grade(self):
        from collections import Counter
        counts = Counter(lesson["grade"] for lesson in LESSONS)
        for g in range(1, 7):
            self.assertEqual(counts[g], 6, (g, counts))

    def test_advanced_track_lessons(self):
        from collections import Counter
        counts = Counter(lesson["grade"] for lesson in LESSONS)
        self.assertEqual(counts[7], 7)
        for g in range(8, 14):
            self.assertEqual(counts[g], 6, (g, counts))
        adv = [lesson for lesson in LESSONS if lesson["grade"] >= 7]
        self.assertEqual([lesson["id"] for lesson in adv], [f"W{i}" for i in range(37, 80)])
        for lesson in adv:
            self.assertEqual(lesson["band"], "D", lesson["id"])
            self.assertGreaterEqual(len(lesson["prompts"]), 8, lesson["id"])
            self.assertGreaterEqual(len(lesson["independent"]), 6, lesson["id"])
            self.assertEqual(len(lesson["hints"]), 3, lesson["id"])
            for f in ("model", "after", "before"):
                self.assertLessEqual(len(lesson[f]), 1500, (lesson["id"], f))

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
            self.assertRegex(d["id"], r"^D(\d{3}|[1-9]\d{3}|1[0-3]\d{3})$")
            self.assertIn(d["grade"], range(1, 14), d["id"])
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
        for g in range(1, 14):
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
        self.assertEqual(CONTENT_VERSION, "ILP-WRITE-content-0.4")
        ids = [u["id"] for u in CURRICULUM]
        self.assertEqual(len(ids), len(set(ids)))
        lesson_ids = {lesson["id"]: lesson for lesson in LESSONS}
        drill_ids = {d["id"]: d for d in DRILLS}
        covered = set()
        for u in CURRICULUM:
            self.assertRegex(u["id"], rf"^WR-G{u['grade']}-[UG]\d\d$")
            self.assertIn(u["grade"], range(1, 14))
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
        for g in range(1, 14):
            self.assertTrue(2 <= per_grade[g] <= 5, (g, per_grade))

    def test_central_validator_accepts_writing(self):
        from domain import curriculum
        self.assertEqual([p for p in curriculum.validate() if p.startswith("writing")], [])


# ---- Advanced Writing track (content 0.4) ----
P = "\n\n"
ADV_CASES = {
"sentence_combining": (
  ["Although the bus was late, we reached the museum before it opened, and Layla was relieved.",
   "The camel, which can drink forty litres at once, crossed the dunes because the oasis lay ahead."],
  ["It was raining. We stayed inside. The match was cancelled.", "Hi.", ""]),
"appositive": (
  ["Amman, the capital of Jordan, is built on seven hills.",
   "We visited Petra, a famous city in southern Jordan.",
   "Ibn Sina, a physician and philosopher, wrote a famous medical encyclopedia."],
  ["Amman is built on seven hills and it is busy.", "When it rained, the children went inside, and the dog slept.", "The old man walked slowly to the market.", "x"]),
"participial_opening": (
  ["Racing down the wing, Karim spotted a gap in the defence.",
   "Exhausted by the long climb, the hikers rested at the summit.",
   "Built in the first century, the theatre still hosts concerts."],
  ["Karim raced down the wing and spotted a gap.", "During the storm, we stayed home.", "Morning came, and we left.", "x"]),
"absolute_phrase": (
  ["His heart pounding in his chest, Omar opened the door.",
   "Lina waited by the gate, her bag packed and her shoes by the door.",
   "The sun setting behind the hills, the shepherd led his flock home."],
  ["Omar opened the door and went inside.", "The old swimming pool, built in 1950, was closed.", "x"]),
"parallel_structure": (
  ["She loves hiking in the hills, swimming in the sea, and climbing the dunes.",
   "The coach told us to run faster, to pass sooner, and to shoot harder.",
   "He opened the door, switched on the light, and sat down.",
   "Not only the teachers but also the students enjoyed the trip."],
  ["She likes swimming, to run, and hiking.", "She likes to swim, hiking, and cooking.", "The cat sat on the mat.", "x"]),
"sentence_length_variety": (
  ["The wind dropped. For a long moment nothing moved across the pale sand except a single thread of dust that curled up from the ridge and vanished. Then the dogs began to bark."],
  ["I like dogs. I like cats. I like fish. I like birds.", "Hi there.", ""]),
"precise_subordination": (
  ["Although the museum is small, it holds a remarkable collection.", "The river will keep rising unless the dam is opened.", "Whereas the north receives snow, the south stays dry."],
  ["Although the museum is small.", "Because it was late.", "Although the museum was very small and quite old it held a remarkable collection of coins and pots.", "The dog barked.", "x"]),
"clean_sentences": (
  ["The farmers waited for the rain, and when it finally came, they ran into the fields to celebrate.",
   "When it rained, it was cold, so we stayed inside and drank hot tea together."],
  ["We went to the beach, it was fun and we swam all afternoon.", "Because it was raining outside.", "The dog barked, the cat ran away and the children laughed loudly in the garden.", "Hi.", "x"]),
"topic_sentence": (
  ["Olive trees are remarkably tough. They survive long dry summers because their roots reach deep for water. Some olive trees in the Mediterranean are over a thousand years old. Farmers value these trees for their strength."],
  ["Yesterday I ate an apple. The weather was warm and sunny. My cat is orange and fat. Football starts at six.", "Short text. Two.", "Why are olive trees tough? They survive long dry summers. Their roots reach deep. Farmers love them."]),
"evidence_example": (
  ["Many students lack sleep. For example, a survey of 200 pupils found that most slept under seven hours."],
  ["Many students lack sleep and it is bad.", "short"]),
"elaboration": (
  ["Many students lack sleep. For example, a survey of 200 pupils found that most slept under seven hours. This shows that early lessons start before young bodies are ready."],
  ["Many students lack sleep and I think it is a problem for them.", "Many students lack sleep. For example, a survey of 200 pupils found that most slept under seven hours. Football is nice.", "short"]),
"paragraph_conclusion": (
  ["Reading builds vocabulary. Every new book introduces words in context. Children who read often write more precisely. Overall, reading is the best way to grow a vocabulary."],
  ["Reading builds vocabulary. Every new book introduces words in context. Children who read often write more precisely. My cat is called Mimi.", "Short."]),
"transition_range": (
  ["First, the village built a dam. As a result, the fields stayed green. However, the river downstream dried up. For example, the old mill stopped working."],
  ["The village built a dam. The fields stayed green. The river dried up. The mill stopped working.", "Short."]),
"compare_contrast": (
  ["Both Petra and Jerash are ancient cities that attract many visitors. Petra, however, is carved into cliffs, whereas Jerash stands on open ground."],
  ["Petra is carved into cliffs and is very famous with visitors all over the world today.", "Short."]),
"cause_effect": (
  ["Because the river dried up, the farmers lost their crops. As a result, many families moved to the city."],
  ["The river dried up and the farmers were sad about it and many families lived in the city.", "Short."]),
"thesis_statement": (
  ["Schools should start later in the morning because teenagers need more sleep to concentrate.",
   "Although online lessons are convenient, schools should keep classroom teaching because students learn social skills there."],
  ["In this essay I will talk about school start times.", "School is a place where students go.", "", "Short."]),
"introduction": (
  ["Have you ever tried to learn with your eyes half closed? Many teenagers do so every morning. Studies of sleep show that young people need about nine hours. Schools should therefore start later because well-rested students learn more."],
  ["School starts early. I will write about it.", "Short."]),
"multi_paragraph": (
  ["One idea here. A second sentence follows." + P + "Another idea there. More about it." + P + "A final idea. A closing sentence."],
  ["Just one paragraph. It has two sentences.", "One. Two." + P + "Three. Four."]),
"transitions_between_paragraphs": (
  ["Trees give shade. They cool the street." + P + "In addition, trees clean the air. They absorb dust." + P + "Finally, trees give homes to birds. Many species nest there."],
  ["Trees give shade. They cool the street." + P + "Cars are loud. They crowd the road." + P + "Birds sing. Many species nest in gardens.", "One paragraph only."]),
"essay_conclusion": (
  ["Schools should start later because teenagers need sleep. Sleep matters for learning." + P + "Studies show sleep improves memory. Teenagers learn more when rested." + P + "In conclusion, later school starts help teenagers learn because they need sleep. If we care about learning, schools should act on this evidence now."],
  ["Schools should start later because teenagers need sleep. Sleep matters for learning." + P + "Studies show sleep improves memory. Teenagers learn more when rested." + P + "The end.", "One paragraph only."]),
"counterargument": (
  ["Some people argue that homework builds discipline. However, short daily tasks build discipline just as well without exhausting students."],
  ["Homework is bad for students because it is too long and stressful for everyone.", "Some people argue that homework builds discipline and that is what many teachers believe today.", "Short."]),
"quotation_attribution": (
  ["According to the museum guide, the theatre \"could seat six thousand people\" in Roman times.",
   "The author writes that the desert \"felt like an empty sea\" at dawn, and this image shows her wonder.",
   "Haddad (2020) argues that wells shaped early trade routes across the region, and she adds that caravans depended on them."],
  ["The desert \"felt like an empty sea\" at dawn, and the whole scene was very quiet.", "Short."]),
"source_synthesis": (
  ["Haddad argues that wells shaped early trade, while Nasser claims that roads mattered more. Both writers agree that water and travel were linked, but they differ on which came first."],
  ["Haddad argues that wells shaped early trade across the region and caravans depended on them for survival.", "Short."]),
"text_analysis": (
  ["The poet writes that the night \"pressed on the village like a hand\", which suggests that darkness is heavy and threatening in this poem."],
  ["The poet writes about the night in the village and it is a good poem about many things.", "Short."]),
"dialogue_craft": (
  ["\"Wait for me!\" shouted Rami, tugging at his bag. Sara stopped on the path. \"Hurry up,\" she said, glancing at the sky."],
  ["\"Wait for me\" said Rami. \"Hurry up\" said Sara.", "Rami said wait. Sara said hurry.", "\"Hello.\" He left."]),
"inner_thoughts": (
  ["I stood at the edge of the pool and wondered whether I could really jump. I felt my knees shake, and I realised that everyone was waiting for me to decide."],
  ["I stood at the edge of the pool and jumped into the water with a loud splash.", "Short."]),
"reflection": (
  ["Last year I used to hate reading aloud, and my voice shook whenever the teacher called my name. Then I joined the school debate club. Since then, I have learned that nerves shrink when I prepare carefully, and I now volunteer to speak first."],
  ["Last year I went to a debate club and it was fun and the teacher was kind and I made friends there.", "Short."]),
"concision": (
  ["Schools should start later because teenagers need more sleep, and rested students learn more."],
  ["Due to the fact that teenagers need sleep, schools should start later in order to help them.", "Short."]),
"active_voice": (
  ["The committee made the decision, and volunteers wrote the report in a week."],
  ["The decision was made by the committee, and the report was written by volunteers.", "Short."]),
"nominalisation": (
  ["The committee decided quickly and then discussed the plan with the teachers."],
  ["The committee made a decision and conducted an investigation of the problem.", "Short."]),
"academic_tone": (
  ["Water scarcity affects agriculture across the region. Farmers therefore adopt drip irrigation, which reduces consumption considerably."],
  ["Water scarcity is a huge deal and you can't ignore it. Farmers got really clever about it!", "Short."]),
"anaphora": (
  ["We will protect our water, we will protect our soil, and we will protect our children's future."],
  ["We should protect water and the soil is also important for our future.", "Short."]),
"rhetorical_question": (
  ["Why do we ignore the sea of plastic around us? Because it is easy to look away. But the fish cannot look away."],
  ["Plastic is a problem in the sea. It harms fish. We should clean it up.", "Why? Why? Why? Why? Who?", "Short."]),
"rhetorical_appeals": (
  ["As a doctor with twenty years of experience, I know that 80 percent of these illnesses are preventable. Imagine your children growing up healthy and strong."],
  ["Water is wet and it is nice to drink every day of the year in this country.", "Short."]),
"hedging_precision": (
  ["Evidence suggests that later start times may improve attendance, although results vary between schools."],
  ["Later start times always improve attendance and everyone agrees about it.", "Later start times improve attendance in schools of all sizes.", "Short."]),
"citation_format": (
  ["Wells shaped early trade routes (Haddad, 2020).", "Caravans depended on wells (Haddad and Nasser, 2019, p. 14)."],
  ["Wells shaped early trade routes (2020).", "Wells shaped early trade routes.", "Short."]),
}


class AdvancedChecks(unittest.TestCase):
    """Each Advanced Writing check: clearly good writing is met, clearly bad writing is not_yet."""

    def test_every_new_check_has_cases_and_labels(self):
        from domain.writing.analyzer import LABELS
        self.assertGreaterEqual(len(ADV_CASES), 36)
        for c in ADV_CASES:
            self.assertIn(c, A.CHECKS, c)
            self.assertIn(c, LABELS, c)

    def test_good_and_bad_examples(self):
        for c, (good, bad) in ADV_CASES.items():
            for t in good:
                o = A.run(c, t)
                self.assertEqual(o.status, "met", (c, t, o))
            for t in bad:
                o = A.run(c, t)
                self.assertEqual(o.status, "not_yet", (c, t, o))
                self.assertTrue(o.note, (c, t))

    def test_empty_text_never_crashes(self):
        for c in ADV_CASES:
            self.assertEqual(A.run(c, "").check, c)

    def test_advanced_models_pass_and_befores_fail(self):
        from domain.writing import feedback
        for lesson in LESSONS:
            if lesson["grade"] < 7:
                continue
            self.assertTrue(feedback.analyse(lesson, lesson["model"]).focus_met, lesson["id"])
            self.assertTrue(feedback.analyse(lesson, lesson["after"]).focus_met, lesson["id"])
            self.assertFalse(feedback.analyse(lesson, lesson["before"]).focus_met, lesson["id"])


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------
# Sentence-level feedback, creative strengths, dimensions, revision comparison.
# Calibration set: ORIGINAL illustrative child-like samples written for this
# test file (not authentic student work, no grade-level claim). The grade is
# only the age band the sample imitates.
# ---------------------------------------------------------------------------
import json  # noqa: E402

from domain.writing import sentences as S  # noqa: E402

STRONG_SAMPLES = [  # (grade, text, strengths that must be named)
    (1, "My cat sleeps on the warm rug. She purrs when I stroke her.", {"sensory"}),
    (1, "I have a red kite. It flies high in the sky.", {"sensory"}),
    (1, "On Friday, Omar and I fed the ducks.", {"specific_noun"}),
    (2, "Can we play in the garden? The grass is soft and green.", {"sensory"}),
    (2, "First, I wash my hands. Next, I eat my lunch. Finally, I play with my brother.", {"varied_openings"}),
    (2, "The puppy chased its tail. It spun round and round until it flopped down.", {"precise_verb"}),
    (3, "Every morning, the baker opens his shop. The smell of warm bread drifts down the street.", {"sensory", "strong_opening"}),
    (3, "The thunder rumbled across the valley. Lina hid under her blanket and held her breath.", {"sensory", "shown_feeling"}),
    (3, "\"Look at the rainbow!\" shouted Sami. We ran to the window.", {"dialogue"}),
    (4, "The moon hung in the sky like a silver coin. Owls hooted in the tall pine trees.", {"figurative", "sensory"}),
    (4, "Because the bus was late, we waited by the gate. Rami stamped his feet to keep warm.", {"shown_feeling"}),
    (4, "Our classroom hamster is called Pip. He stuffs seeds into his cheeks and scurries into his tunnel.", {"precise_verb", "specific_noun"}),
    (5, "As the sun rose, I dragged myself out of bed. After a quick breakfast, I grabbed my bag. Minutes later, I was racing to school.", {"varied_openings", "precise_verb"}),
    (5, "The market was a beehive of noise. Sellers shouted prices while the sweet smell of oranges filled the air. I clutched my coins tightly.", {"figurative", "sensory", "precise_verb"}),
    (5, "Huda tapped her pencil against the desk. She glanced at the clock for the third time. When the bell finally rang, she sprinted out.", {"shown_feeling", "precise_verb"}),
    (6, "Rain hammered against the window as thunder rumbled in the distance. Inside, the old house creaked and sighed.", {"sensory", "precise_verb"}),
    (6, "The desert stretched for miles, a golden carpet under a pale sky. Our camel plodded on, its bells jingling softly.", {"figurative", "sensory"}),
    (6, "“Are you sure?” whispered Maya. Her brother nodded, but his hands were trembling as he opened the creaking door.", {"dialogue", "shown_feeling"}),
]
WEAK_SAMPLES = [  # (grade, text, observations that must be raised)
    (1, "i like my dog", {"missing_capital", "small_i", "missing_end"}),
    (1, "my cat is fat. it is black.", {"missing_capital"}),
    (1, "The big brown dog.", {"fragment"}),
    (2, "we went to the park and we played and then we had ice cream and we went home", {"run_on", "missing_capital"}),
    (2, "Because it was raining.", {"sub_fragment"}),
    (3, "We went to the beach, it was fun.", {"comma_splice", "common_verb"}),
    (3, "I went to the shop. I got some milk. I went home.", {"common_verb", "repeated_starter"}),
    (4, "\"Come here\" said Mum.", {"speech_punct"}),
    (4, "on monday sara and i went to amman", {"missing_capital", "small_i", "lower_name", "missing_end"}),
    (5, "The game was good, we won. Then we went home.", {"comma_splice", "common_verb"}),
    (5, "When I grow up.", {"sub_fragment"}),
    (6, "Omar was sad. He was very sad. He was sad all day.", {"told_feeling", "repeated_starter"}),
]


def _codes(text):
    p = S.annotate(text)["profile"]
    return set(p["problems"]) | set(p["suggestions"])


class Calibration(unittest.TestCase):
    def test_set_size_and_spread(self):
        self.assertGreaterEqual(len(STRONG_SAMPLES) + len(WEAK_SAMPLES), 30)
        self.assertEqual({g for g, *_ in STRONG_SAMPLES}, set(range(1, 7)))
        self.assertEqual({g for g, *_ in WEAK_SAMPLES}, set(range(1, 7)))

    def test_no_false_problem_on_strong_samples(self):
        for g, text, _ in STRONG_SAMPLES:
            p = S.annotate(text)["profile"]
            self.assertEqual(p["problems"], {}, (g, text))
            self.assertEqual(S.track(p)["grammar"]["status"], "met", (g, text))

    def test_strengths_named_on_strong_samples(self):
        for g, text, expected in STRONG_SAMPLES:
            got = {s["code"] for s in S.strengths(S.annotate(text)["profile"])}
            self.assertTrue(expected <= got, (g, text, expected - got))

    def test_expected_observations_on_weak_samples(self):
        for g, text, expected in WEAK_SAMPLES:
            got = _codes(text)
            self.assertTrue(expected <= got, (g, text, expected - got))

    def test_lesson_examples_raise_no_problem(self):
        for lesson in LESSONS:
            for key in ("after", "model"):
                if "..." in lesson[key]:
                    continue  # W10's model is a fill-in template
                p = S.annotate(lesson[key], lesson["focus"])["profile"]
                self.assertEqual(p["problems"], {}, (lesson["id"], key))


class SentenceAnnotations(unittest.TestCase):
    def test_offsets_point_at_the_childs_own_words(self):
        for text in ["i went home. Then I ate", "Dear Grandma,\nThank you!\nLove from,\nYusuf",
                     "“Help!” she cried. Mr. Saleh ran over.", "1. Wash your hands.\n2. Mix the flour"]:
            ann = S.annotate(text)
            for s in ann["sentences"]:
                self.assertEqual(text[s["start"]:s["end"]], s["text"])
            self.assertEqual("".join(s["text"] for s in ann["sentences"]).replace(" ", ""),
                             "".join(text.split()))  # nothing added, removed or rewritten

    def test_dialogue_tag_and_abbreviation_do_not_split(self):
        self.assertEqual(len(S.split('"Help!" she cried. Mr. Saleh ran.')), 2)
        self.assertEqual(len(S.split('"Come here. Look!" said Mum.')), 1)

    def test_letter_lines_are_not_flagged(self):
        p = S.annotate("Dear Grandma,\nThank you for the lovely scarf. It is soft and warm.\nLove from,\nYusuf")["profile"]
        self.assertEqual(p["problems"], {})

    def test_said_once_is_fine_said_often_is_an_idea(self):
        self.assertNotIn("said_often", _codes('"Hello," said Omar.'))
        self.assertIn("said_often", _codes('"Hello," said Omar. "Hi," said Sara. "Bye," said Omar.'))

    def test_style_ideas_only_for_the_focus(self):
        text = "We went to the beach."
        off = S.annotate(text, ("capital_start",))["sentences"][0]["notes"]
        on = S.annotate(text, ("precise_verbs",))["sentences"][0]["notes"]
        self.assertFalse(any(n["code"] == "common_verb" for n in off))
        self.assertTrue(any(n["code"] == "common_verb" and n["focus"] for n in on))

    def test_uncertain_patterns_use_notice_wording(self):
        for s in S.annotate("We went to the beach, it was fun. Because it was late.")["sentences"]:
            for n in s["notes"]:
                if n["code"] in S.POSSIBLE:
                    self.assertEqual(n["tone"], "notice")
                    self.assertTrue(n["text"].startswith("Notice:"))


class CreativeFeedback(unittest.TestCase):
    def test_technique_example_is_on_a_different_topic(self):
        t = S.technique("sensory_detail", "My bike went down the hill.")
        joined = " ".join(st["text"].lower() for st in t["steps"])
        self.assertNotIn("bike", joined)
        self.assertTrue(t["how"] and t["why"] and len(t["steps"]) >= 2)
        self.assertTrue(all(st["changed"] for st in t["steps"][1:]))  # explains what changed at each step

    def test_one_next_step_with_technique(self):
        fb = analyse(get("W4"), "The boy went home.", "Improve this sentence")
        self.assertIn("general verb", fb.next_step)
        self.assertEqual(fb.technique["name"], "Swap a general verb for a precise one")
        self.assertTrue(fb.sentences and fb.tracking)

    def test_stretch_stays_on_focus_when_met(self):
        fb = analyse(get("W5"), "The sizzling onions smelled sweet in the kitchen.")
        self.assertTrue(fb.focus_met)
        self.assertIn("Challenge", fb.next_step)
        self.assertTrue(fb.technique.get("stretch"))

    def test_feedback_is_json_and_has_no_grade(self):
        fb = analyse(get("W8"), "Lina was excited. She bounced on her toes.")
        json.dumps(fb.__dict__)
        self.assertEqual({k for k, _ in S.DIMENSIONS}, set(fb.tracking))
        for row in fb.tracking.values():
            self.assertIn(row["status"], ("met", "not_yet", "unsure"))
            self.assertTrue(all(isinstance(e, str) for e in row["evidence"]))
        self.assertIn("Overall: Imagery", fb.dimensions)  # mirrored for the parent dashboard
        self.assertIn("Overall: Imagery", A.LABELS)


class RevisionComparison(unittest.TestCase):
    def rows(self, a, b, *met):
        return S.compare(a, b, *met)

    def test_verb_swap_and_sensory_gain(self):
        rows = self.rows("The boy went down the street.", "The boy raced down the noisy street.", False, True)
        text = " | ".join(r["change"] for r in rows)
        self.assertIn("verb 'went' → 'raced'", text)
        self.assertIn("+1 sense detail", text)
        self.assertIn("not yet → met", text)

    def test_fixes_are_reported(self):
        rows = self.rows("i like my dog", "I like my dog.")
        text = " | ".join(r["change"] for r in rows)
        self.assertIn("fixed: missing capital", text)
        self.assertIn("fixed: missing end mark", text)

    def test_no_change_is_said_kindly(self):
        self.assertEqual(self.rows("The dog ran.", "The dog ran.")[0]["kind"], "same")
        rows = self.rows("The dog ran.", "The dog ran fast.")
        self.assertFalse(any(r["kind"] == "better" for r in rows))
        self.assertTrue(any("couldn't find a change" in r["change"] for r in rows))

    def test_new_problem_is_honest(self):
        rows = self.rows("We played.", "we played")
        self.assertTrue(any(r["kind"] == "check" for r in rows))
