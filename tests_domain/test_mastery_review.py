import unittest
from datetime import datetime, timedelta, timezone
import domain  # noqa: F401
from domain.mastery import Evidence, project, summary_counts
from domain.review import new_card, after_recall, due_queue, can_reveal, STAGES

T0 = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)


def ev(day, mode, correct=True, assisted=False, session=None, fam=None, fresh=True):
    return Evidence(T0 + timedelta(days=day), mode, correct, assisted, session or f"s{day}", fam or f"f{day}{mode}{correct}", fresh)


class Mastery(unittest.TestCase):
    def test_nothing(self):
        self.assertEqual(project([]).state, "not_introduced")

    def test_practice_only_never_independent(self):
        p = project([ev(i, "practice") for i in range(10)])
        self.assertEqual(p.state, "with_help")

    def test_assisted_independent_answers_do_not_count(self):
        p = project([ev(0, "independent", assisted=True), ev(1, "independent", assisted=True), ev(2, "independent", assisted=True)])
        self.assertNotIn(p.state, ("independent", "retained", "transferable"))

    def test_repeated_family_does_not_count(self):
        p = project([ev(0, "independent", fam="x"), ev(1, "independent", fam="x", fresh=False), ev(2, "independent", fam="x", fresh=False)])
        self.assertNotEqual(p.state, "independent")

    def test_three_clean_over_two_sessions(self):
        evs = [ev(0, "independent", session="a"), ev(0.01, "independent", session="a"), ev(1, "independent", session="b")]
        self.assertEqual(project(evs).state, "independent")

    def test_one_session_is_not_enough(self):
        evs = [ev(0, "independent", session="a", fam=str(i)) for i in range(5)]
        self.assertNotEqual(project(evs).state, "independent")

    def test_error_restarts_run(self):
        evs = [ev(0, "independent", session="a"), ev(1, "independent", session="b"), ev(2, "independent", correct=False),
               ev(3, "independent", session="c")]
        self.assertNotEqual(project(evs).state, "independent")

    def test_retained_and_transfer_and_regression(self):
        base = [ev(0, "independent", session="a"), ev(0.1, "independent", session="a"), ev(1, "independent", session="b")]
        self.assertEqual(project(base + [ev(3, "delayed")]).state, "independent")  # too soon
        self.assertEqual(project(base + [ev(9, "delayed")]).state, "retained")
        self.assertEqual(project(base + [ev(9, "delayed"), ev(10, "transfer")]).state, "transferable")
        self.assertEqual(project(base + [ev(9, "delayed", correct=False)]).state, "developing")

    def test_counts(self):
        c = summary_counts([ev(0, "independent"), ev(1, "practice", assisted=True), ev(2, "independent", correct=False)])
        self.assertEqual(c, {"independent_correct": 1, "independent_total": 2, "assisted_total": 1, "practice_total": 0})


class Review(unittest.TestCase):
    def test_success_vs_failure_schedule_differently(self):
        c = new_card("k", T0)
        ok = after_recall(c, T0, True)
        bad = after_recall(c, T0, False)
        self.assertGreater(after_recall(ok, T0, True).due, ok.due)
        self.assertEqual(bad.lapses, 1)
        self.assertEqual((bad.due - T0.replace(hour=0)).days, 1)
        helped = after_recall(ok, T0, True, assisted=True)
        self.assertEqual(helped.stage, ok.stage)

    def test_stages_progress_and_cap(self):
        c = new_card("k", T0)
        for i in range(10):
            c = after_recall(c, T0, True)
        self.assertEqual(c.stage, len(STAGES) - 1)

    def test_bounded_queue_and_due_only(self):
        cards = [new_card(str(i), T0 - timedelta(days=40)) for i in range(30)] + [new_card("future", T0 + timedelta(days=5))]
        q = due_queue(cards, T0)
        self.assertEqual(len(q), 8)
        self.assertNotIn("future", [c.key for c in q])

    def test_reveal_requires_attempt(self):
        self.assertFalse(can_reveal(False))
        self.assertTrue(can_reveal(True))


if __name__ == "__main__":
    unittest.main()
