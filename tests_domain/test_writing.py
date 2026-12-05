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


if __name__ == "__main__":
    unittest.main()
