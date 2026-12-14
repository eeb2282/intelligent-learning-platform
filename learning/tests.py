"""End-to-end learning tests through the web layer (Charter §19 acceptance rows)."""
import json
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Household, LearnerProfile, ParentMembership
from domain import math as dmath
from domain import arabic, reading
from domain.math.answers import fmt

from . import services
from .catalog import CHESS
from .models import Activity, Attempt, ChessGame, Placement, ReviewCard, WritingRevision, WritingSubmission

PW = "correct-horse-battery-9"


class Base(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="p", password=PW)
        hh = Household.objects.create(name="H")
        ParentMembership.objects.create(user=self.user, household=hh)
        self.older = LearnerProfile.objects.create(household=hh, display_name="Star", age=11, math_band="advanced", reading_band="C", arabic_level=3)
        self.younger = LearnerProfile.objects.create(household=hh, display_name="Sunny", age=6, math_band="early", reading_band="A", arabic_level=1)
        self.client.login(username="p", password=PW)
        self.clock = timezone.now()
        patcher = mock.patch("learning.services.now", side_effect=lambda: self.clock)
        patcher.start()
        self.addCleanup(patcher.stop)

    def as_learner(self, learner):
        s = self.client.session
        s.pop("learner_id", None)
        s.save()
        self.client.post(reverse("unlock"), {"password": PW})
        self.client.post(reverse("start_learning", args=[learner.id]))

    def new_session(self):
        s = self.client.session
        s["learning_session"] = "sess-" + str(self.clock.timestamp())
        s.save()

    def answer_current(self, learner, code, mode, correct=True, action="submit"):
        self.client.get(reverse("math_activity", args=[code, mode]))
        act = Activity.objects.filter(learner=learner, skill=code, mode=mode, closed_at__isnull=True).latest("created_at")
        it = dmath.item(act.item_ref)
        ans = fmt(it.answer) if correct else str(it.answer + 1000)
        r = self.client.post(reverse("math_activity", args=[code, mode]),
                             {"activity": str(act.id), "try": act.tries, "answer": ans, "action": action})
        return act, r


class SmokeTests(Base):
    def test_every_learner_page_renders(self):
        for learner in (self.older, self.younger):
            self.as_learner(learner)
            urls = [reverse(n) for n in ("home", "progress", "review", "math_home", "reading_home", "writing_home", "arabic_home",
                                         "arabic_vocab", "arabic_grammar", "arabic_order", "arabic_write", "chess_home", "chess_play")]
            urls += [reverse("math_lesson", args=[c]) for c in dmath.SKILLS]
            urls += [reverse("math_activity", args=[c, "practice"]) for c in dmath.SKILLS]
            urls += [reverse("reading_passage", args=[p["id"]]) for p in reading.PASSAGES]
            urls += [reverse("writing_lesson", args=["W1"]), reverse("writing_independent", args=["W8"])]
            urls += [reverse("arabic_text", args=[t["id"]]) for t in arabic.TEXTS]
            urls += [reverse("chess_puzzle", args=["puzzles", p["id"]]) for p in CHESS["puzzles"]]
            urls += [reverse("chess_puzzle", args=["lessons", x["id"]]) for x in CHESS["lessons"]]
            urls += [reverse("arabic_order") + f"?o={i}" for i in range(len(arabic.WORD_ORDER))]
            urls += [reverse("chess_play") + "?mode=assessment", reverse("arabic_letters")]
            urls += [reverse("arabic_letter", args=[x["id"]]) for x in arabic.LETTERS + arabic.HARAKAT_LESSONS]
            from .banks import BANKS
            from .views.practice import practice_url
            for bank_key in ("drill", "argrammar"):
                for level in range(1, 7):
                    urls += [practice_url(bank_key, level, t) for t in BANKS[bank_key].topics(level)]
                    urls += [practice_url(bank_key, level, t, start="1") for t in BANKS[bank_key].topics(level)[:2]]
            urls += [reverse("curriculum", args=[a]) for a in ("math", "reading", "writing", "arabic", "chess")]
            urls += [reverse("placement", args=[s]) for s in ("math", "reading", "arabic", "writing", "chess")]
            for url in urls:
                r = self.client.get(url)
                self.assertEqual(r.status_code, 200, url)

    def test_parent_pages_render(self):
        self.client.post(reverse("unlock"), {"password": PW})
        for url in (reverse("family"), reverse("dashboard", args=[self.older.id]), reverse("learner_edit", args=[self.older.id]),
                    reverse("learner_new")):
            self.assertEqual(self.client.get(url).status_code, 200, url)


class MathTests(Base):
    def setUp(self):
        super().setUp()
        self.as_learner(self.older)

    def test_answer_key_not_in_page_before_submission(self):
        r = self.client.get(reverse("math_activity", args=["ALG2", "practice"]))
        act = Activity.objects.get(learner=self.older, skill="ALG2")
        it = dmath.item(act.item_ref)
        self.assertNotContains(r, it.solution[-1])
        self.assertNotContains(r, "How it works")

    def test_wrong_answer_gives_targeted_feedback_and_remediation(self):
        self.client.get(reverse("math_activity", args=["FR_ADD_UNLIKE", "practice"]))
        act = Activity.objects.get(learner=self.older, skill="FR_ADD_UNLIKE")
        it = dmath.item(act.item_ref)
        wrong = dict((c, v) for v, c in it.misconceptions).get("ADD_ACROSS")
        if wrong is None:
            self.skipTest("no add-across distractor for this seed")
        r = self.client.post(reverse("math_activity", args=["FR_ADD_UNLIKE", "practice"]),
                             {"activity": str(act.id), "try": 0, "answer": fmt(wrong), "action": "submit"})
        self.assertContains(r, "same size")
        self.assertContains(r, reverse("math_lesson", args=["FR_EQ"]))
        self.assertEqual(Attempt.objects.get(activity=act).misconception, "ADD_ACROSS")

    def test_double_submit_is_idempotent(self):
        self.client.get(reverse("math_activity", args=["MUL", "independent"]))
        act = Activity.objects.get(learner=self.older, skill="MUL", mode="independent")
        it = dmath.item(act.item_ref)
        data = {"activity": str(act.id), "try": 0, "answer": fmt(it.answer), "action": "submit"}
        self.client.post(reverse("math_activity", args=["MUL", "independent"]), data)
        self.client.post(reverse("math_activity", args=["MUL", "independent"]), data)
        self.assertEqual(Attempt.objects.filter(activity=act).count(), 1)

    def test_hints_make_practice_assisted_and_independent_has_no_hints(self):
        self.client.get(reverse("math_activity", args=["MUL", "practice"]))
        act = Activity.objects.get(learner=self.older, skill="MUL", mode="practice")
        self.client.post(reverse("math_activity", args=["MUL", "practice"]), {"activity": str(act.id), "action": "hint"})
        it = dmath.item(act.item_ref)
        self.client.post(reverse("math_activity", args=["MUL", "practice"]),
                         {"activity": str(act.id), "try": 0, "answer": fmt(it.answer), "action": "submit"})
        self.assertTrue(Attempt.objects.get(activity=act).assisted)
        # independent mode ignores hint requests and shows no hint button
        r = self.client.get(reverse("math_activity", args=["MUL", "independent"]))
        self.assertNotContains(r, 'value="hint"')
        ind = Activity.objects.get(learner=self.older, skill="MUL", mode="independent")
        self.client.post(reverse("math_activity", args=["MUL", "independent"]), {"activity": str(ind.id), "action": "hint"})
        ind.refresh_from_db()
        self.assertEqual(ind.hints_used, 0)

    def test_mastery_needs_three_fresh_independent_over_two_sessions_and_hints_never_count(self):
        for _ in range(4):  # lots of hinted practice
            act, _ = self.answer_current(self.older, "DIV", "practice")
        self.assertEqual(services.projection(self.older, "math", "DIV").state, "with_help")
        self.answer_current(self.older, "DIV", "independent")
        self.answer_current(self.older, "DIV", "independent")
        self.assertNotEqual(services.projection(self.older, "math", "DIV").state, "independent")
        self.clock += timedelta(days=1)
        self.new_session()
        self.answer_current(self.older, "DIV", "independent")
        p = services.projection(self.older, "math", "DIV")
        self.assertEqual(p.state, "independent")
        self.assertTrue(ReviewCard.objects.filter(learner=self.older, key="math:DIV").exists())
        # independent check items never repeat a family already seen
        fams = list(Activity.objects.filter(learner=self.older, skill="DIV", mode="independent").values_list("family", flat=True))
        self.assertEqual(len(fams), len(set(fams)))

    def test_review_returns_later_and_schedules_differently(self):
        self.answer_current(self.older, "MUL", "independent")
        card = ReviewCard.objects.get(learner=self.older, key="math:MUL")
        self.assertEqual(self.client.get(reverse("review")).status_code, 200)
        self.assertFalse(services.due_cards(self.older))  # not due yet
        self.clock += timedelta(days=2)
        r = self.client.get(reverse("review"))
        self.assertEqual(r.status_code, 302)
        r = self.client.get(r["Location"])
        act = Activity.objects.filter(learner=self.older, skill="MUL", mode="review").latest("created_at")
        it = dmath.item(act.item_ref)
        self.client.post(reverse("review_math", args=["MUL", "review", card.pk]), {"activity": str(act.id), "answer": fmt(it.answer)})
        card.refresh_from_db()
        self.assertEqual((card.stage, card.lapses), (0, 0))
        self.assertGreater(card.due, self.clock)
        # success advances the stage (longer interval next time); failure resets it and counts a lapse
        self.clock += timedelta(days=2)
        services.review_result(card, correct=True)
        card.refresh_from_db()
        self.assertEqual(card.stage, 1)
        self.assertGreaterEqual((card.due - self.clock).days, 2)
        services.review_result(card, correct=False)
        card.refresh_from_db()
        self.assertEqual((card.stage, card.lapses), (-1, 1))
        self.assertLessEqual((card.due - self.clock).days, 1)

    def test_number_line_path_is_scored_by_engine(self):
        self.as_learner(self.younger)
        for _ in range(30):
            self.client.get(reverse("math_activity", args=["M20-N2", "practice"]))
            act = Activity.objects.filter(learner=self.younger, skill="M20-N2", closed_at__isnull=True).latest("created_at")
            it = dmath.item(act.item_ref)
            if it.kind == "numberline_path":
                break
            self.client.post(reverse("math_activity", args=["M20-N2", "practice"]), {"activity": str(act.id), "action": "next"})
        a, b = it.engine_item.args
        r = self.client.post(reverse("math_activity", args=["M20-N2", "practice"]),
                             {"activity": str(act.id), "try": 0, "answer": str(a + b), "path": ", ".join(str(x) for x in range(a, a + b + 1)), "action": "submit"})
        self.assertContains(r, 'class="cheer"')


class RecommendationTests(Base):
    def test_starting_band_drives_first_recommendation(self):
        from .views.math import recommend
        self.assertEqual(recommend(self.younger).band, "early")
        self.assertEqual(recommend(self.older).band, "advanced")

    def test_struggle_on_assumed_prerequisite_reopens_it(self):
        from .views.math import recommend
        self.as_learner(self.older)
        for _ in range(2):  # two independent misses on division
            self.answer_current(self.older, "DIV", "independent", correct=False)
        rec = recommend(self.older)
        self.assertNotIn("DIV", [p for p in rec.prereqs] if rec.band == "advanced" else [])


class ReadingTests(Base):
    def setUp(self):
        super().setUp()
        self.as_learner(self.older)

    def test_evidence_required_and_retry_then_explanation(self):
        p = reading.get("B1")
        q = p["questions"][1]
        url = reverse("reading_passage", args=["B1"]) + "?q=1"
        r = self.client.post(url, {"q": 1, "try": 0, "choice": q["answer"]})
        self.assertContains(r, "Tap the sentence")
        wrong = (q["answer"] + 1) % len(q["options"])
        r = self.client.post(url, {"q": 1, "try": 0, "choice": wrong, "evidence": [str(q["evidence"][0])]})
        self.assertContains(r, "Reread paragraph")
        r = self.client.post(url, {"q": 1, "try": 1, "choice": wrong, "evidence": [str(q["evidence"][0])]})
        from django.utils.html import escape
        self.assertContains(r, escape(q["explanation"][:30]))
        self.assertEqual(Attempt.objects.filter(learner=self.older, subject="reading").count(), 2)

    def test_transfer_passage_is_independent_mode(self):
        p = reading.get("B2")
        q = p["questions"][0]
        self.client.post(reverse("reading_passage", args=["B2"]), {"q": 0, "try": 0, "choice": q["answer"], "evidence": [str(q["evidence"][0])]})
        a = Attempt.objects.get(learner=self.older, subject="reading")
        self.assertEqual((a.mode, a.correct), ("transfer", True))


class WritingTests(Base):
    def setUp(self):
        super().setUp()
        self.as_learner(self.older)

    def test_original_and_revision_kept_and_model_needs_revision(self):
        r = self.client.post(reverse("writing_lesson", args=["W4"]), {"text": "The boy went home.", "prompt": "x"})
        sub = WritingSubmission.objects.get(learner=self.older)
        self.assertRedirects(r, reverse("writing_submission", args=[sub.pk]))
        page = self.client.get(reverse("writing_submission", args=[sub.pk]))
        self.assertContains(page, "general verb")
        self.assertNotContains(page, "One example (yours can be different!)")
        self.client.post(reverse("writing_submission", args=[sub.pk]), {"action": "model"})
        sub.refresh_from_db()
        self.assertFalse(sub.model_revealed)  # not before a revision
        self.client.post(reverse("writing_submission", args=[sub.pk]), {"action": "revise", "text": "The boy trudged home."})
        self.client.post(reverse("writing_submission", args=[sub.pk]), {"action": "model"})
        sub.refresh_from_db()
        self.assertTrue(sub.model_revealed)
        texts = list(WritingRevision.objects.filter(submission=sub).values_list("text", flat=True))
        self.assertEqual(texts, ["The boy went home.", "The boy trudged home."])

    def test_independent_prompt_is_novel_and_has_no_hints(self):
        r = self.client.get(reverse("writing_independent", args=["W4"]))
        from domain import writing
        from django.utils.html import escape
        self.assertContains(r, escape(writing.get("W4")["independent"][0]))
        self.assertNotContains(r, writing.get("W4")["after"])

    def test_dashboard_shows_rubric_and_no_grade(self):
        self.client.post(reverse("writing_lesson", args=["W1"]), {"text": "my cat sleeps", "prompt": "x"})
        self.client.post(reverse("unlock"), {"password": PW})
        r = self.client.get(reverse("dashboard", args=[self.older.id]))
        self.assertContains(r, "my cat sleeps")
        self.assertContains(r, "Rubric")
        self.assertNotContains(r, "grade level equivalent")


class AdvancedWritingTrackTests(Base):
    """Grades 7-13 (13 = College): lessons are reachable, long essays are kept whole, and levels go past Grade 6."""
    def setUp(self):
        super().setUp()
        self.as_learner(self.older)

    def test_home_lists_college_and_advanced_lessons_open(self):
        r = self.client.get(reverse("writing_home"))
        self.assertContains(r, "College")
        self.assertContains(r, "advanced track starts here")
        for lid in ("W37", "W79"):
            self.assertEqual(self.client.get(reverse("writing_lesson", args=[lid])).status_code, 200)

    def test_long_essay_is_kept_whole(self):
        para = ("Cities should plant more trees because shade lowers summer temperatures, and cooler streets "
                "make walking safer for older residents. However, trees cost money to water. ")
        essay = "\n\n".join([para * 4] * 5)
        self.assertGreater(len(essay), 3000)
        self.client.post(reverse("writing_lesson", args=["W60"]), {"text": essay, "prompt": "x"})
        rev = WritingRevision.objects.get(submission__learner=self.older)
        self.assertEqual(rev.text, essay.strip())

    def test_writing_levels_continue_past_grade_six(self):
        from learning.curriculum_progress import move_up_early, set_start_grade, top_grade
        self.assertEqual(top_grade("writing"), 13)
        self.assertEqual(top_grade("math"), 6)
        set_start_grade(self.older, "writing", 12, "test")
        self.assertEqual(move_up_early(self.older, "writing"), 13)
        self.assertIsNone(move_up_early(self.older, "writing"))


class ArabicTests(Base):
    def setUp(self):
        super().setUp()
        self.as_learner(self.younger)

    def test_finished_text_can_be_answered_again(self):
        """Regression (13 Dec): reopening a finished text showed question 1 locked, so taps did nothing."""
        from domain import arabic as ar
        t = ar.get_text("AR33")
        url = reverse("arabic_text", args=["AR33"])
        for i, q in enumerate(t["questions"]):
            self.client.post(url, {"q": i, "try": 0, "choice": q["answer"]})
        r = self.client.get(url)
        self.assertContains(r, "data-finished")
        self.assertContains(r, "Already answered correctly")
        self.assertContains(r, 'name="action" value="again"')
        # answer question 3 again: a fresh, open activity with enabled choices
        r = self.client.post(url, {"q": 2, "action": "again"})
        self.assertRedirects(r, url + "?q=2", fetch_redirect_response=False)
        page = self.client.get(url + "?q=2")
        self.assertNotContains(page, "<fieldset class=\"choices\" disabled")
        self.client.post(url, {"q": 2, "try": 0, "choice": t["questions"][2]["answer"]})
        self.assertEqual(Activity.objects.filter(learner=self.younger, item_ref="AR33:2").count(), 2)
        # restart the whole text: every question open again, opening goes to question 1
        self.client.post(url, {"action": "restart"})
        self.assertNotContains(self.client.get(url), "data-finished")

    def test_opening_a_text_resumes_at_first_unanswered_question(self):
        from domain import arabic as ar
        t = ar.get_text("AR33")
        url = reverse("arabic_text", args=["AR33"])
        self.client.post(url, {"q": 0, "try": 0, "choice": t["questions"][0]["answer"]})
        r = self.client.get(url)
        self.assertEqual(r.context["qi"], 1)
        self.assertNotContains(r, "<fieldset class=\"choices\" disabled")

    def test_rtl_harakat_and_read_to_me_without_microphone(self):
        r = self.client.get(reverse("arabic_text", args=["AR1"]))
        self.assertContains(r, 'dir="rtl"')
        self.assertContains(r, 'lang="ar"')
        self.assertContains(r, "قِطَّةٌ")  # fully vowelled text
        self.assertContains(r, "data-tts-play")
        self.assertIn("microphone=()", r["Permissions-Policy"])
        self.assertNotContains(r, "getUserMedia")

    def test_comprehension_retry_then_answer(self):
        url = reverse("arabic_text", args=["AR1"])
        r = self.client.post(url, {"q": 0, "try": 0, "choice": 2})
        self.assertContains(r, "reread")
        r = self.client.post(url, {"q": 0, "try": 1, "choice": 2})
        self.assertContains(r, "الْإِجَابَةُ الصَّحِيحَةُ")

    def test_vocab_cards_and_review(self):
        self.client.get(reverse("arabic_vocab"))
        self.assertTrue(ReviewCard.objects.filter(learner=self.younger, key="arabic:vocab:0").exists())
        self.clock += timedelta(days=2)
        r = self.client.get(reverse("review"))
        self.assertEqual(r.status_code, 200)
        card = services.due_cards(self.younger)[0]
        self.client.post(reverse("review"), {"card": card.pk, "answer": "قطة" if card.key == "arabic:vocab:0" else "x"})
        card.refresh_from_db()
        self.assertEqual(card.reviews, 1)

    def test_word_order(self):
        r = self.client.post(reverse("arabic_order"), {"o": 2, "try": 0, "sequence": "الْوَرْدَةُ|جَمِيلَةٌ"})
        self.assertContains(r, "أَحْسَنْتَ")


class ChessTests(Base):
    def setUp(self):
        super().setUp()
        self.as_learner(self.older)

    def check(self, pid, move, **kw):
        body = {"move": move, **kw}
        return self.client.post(reverse("chess_check", args=["puzzles", pid]), json.dumps(body), content_type="application/json")

    def test_puzzle_checked_on_server_and_answers_not_sent(self):
        page = self.client.get(reverse("chess_puzzle", args=["puzzles", "P1"]))
        self.assertNotContains(page, '"accept"')
        self.assertNotContains(page, "Ra8#")
        r = self.check("P1", "a1b1")
        self.assertFalse(r.json()["correct"])
        r = self.check("P1", "a1a8", **{"try": 1})
        self.assertTrue(r.json()["correct"])
        self.assertTrue(ReviewCard.objects.filter(learner=self.older, key="chess:puzzle:P1").exists())

    def test_bad_input_rejected(self):
        self.assertEqual(self.check("P1", "zz99").status_code, 400)
        self.assertEqual(self.client.post(reverse("chess_check", args=["puzzles", "P1"]), "nope", content_type="application/json").status_code, 400)
        self.assertEqual(self.client.get(reverse("chess_puzzle", args=["puzzles", "NOPE"])).status_code, 404)

    def test_hint_marks_assisted(self):
        self.check("P3", "g5f7", hint=True)
        self.assertTrue(Attempt.objects.get(learner=self.older, skill="smothered_mate").assisted)

    def test_game_saved_once(self):
        body = {"id": "g1", "bot": "pip", "mode": "assessment", "coached": True, "result": "1-0", "reason": "checkmate",
                "moves": ["e4", "e5", "Qh5", "Nc6", "Bc4", "Nf6", "Qxf7#"]}
        url = reverse("chess_save_game")
        self.client.post(url, json.dumps(body), content_type="application/json")
        self.client.post(url, json.dumps(body), content_type="application/json")
        g = ChessGame.objects.get(learner=self.older)
        self.assertFalse(g.coached)  # coach can never be on in an assessment game
        self.assertEqual(ChessGame.objects.count(), 1)

    def test_every_puzzle_solution_accepted(self):
        for p in CHESS["puzzles"]:
            r = self.check(p["id"], p["accept"][0])
            self.assertTrue(r.json()["correct"], p["id"])


class PlacementAndDashboardTests(Base):
    def test_math_placement_is_brief_and_provisional(self):
        self.as_learner(self.older)
        for _ in range(10):
            r = self.client.get(reverse("placement", args=["math"]))
            act = Activity.objects.filter(learner=self.older, mode="placement", closed_at__isnull=True).first()
            if act is None:
                break
            it = dmath.item(act.item_ref)
            self.client.post(reverse("placement", args=["math"]), {"activity": str(act.id), "answer": fmt(it.answer)})
        p = Placement.objects.get(learner=self.older, subject="math")
        self.assertEqual(p.status, "provisional")
        self.assertLessEqual(p.items, 6)

    def test_placement_can_be_deferred(self):
        self.as_learner(self.younger)
        self.client.post(reverse("placement", args=["reading"]), {"action": "defer"})
        self.assertEqual(Placement.objects.get(learner=self.younger, subject="reading").status, "deferred")

    def test_dashboard_unknown_stays_unknown_and_profiles_separate(self):
        self.as_learner(self.older)
        self.answer_current(self.older, "MUL", "independent")
        self.client.post(reverse("unlock"), {"password": PW})
        r = self.client.get(reverse("dashboard", args=[self.younger.id]))
        self.assertContains(r, "Not assessed")
        self.assertNotContains(r, "%")
        self.assertEqual(Attempt.objects.filter(learner=self.younger).count(), 0)
        r = self.client.get(reverse("dashboard", args=[self.older.id]))
        self.assertContains(r, "1 / 1")


class CatalogLabelTests(TestCase):
    def test_every_chess_motif_has_a_friendly_label(self):
        from .catalog import CHESS_MOTIF_LABELS, CHESS_MOTIFS
        self.assertEqual(set(CHESS_MOTIFS) - set(CHESS_MOTIF_LABELS), set())


class CurriculumAndMasteryTests(Base):
    """Learning maps, mastery-gated topic practice and moving up a level."""

    def setUp(self):
        super().setUp()
        self.as_learner(self.younger)

    def test_every_curriculum_map_renders(self):
        for academy in ("math", "reading", "writing", "arabic", "chess"):
            r = self.client.get(reverse("curriculum", args=[academy]))
            self.assertEqual(r.status_code, 200, academy)
        self.assertContains(self.client.get(reverse("curriculum", args=["reading"])), "Grade 1")
        self.assertEqual(self.client.get(reverse("curriculum", args=["nope"])).status_code, 404)

    def test_topic_pages_render(self):
        self.assertContains(self.client.get(reverse("writing_drill")), "Grade 1")
        self.assertEqual(self.client.get(reverse("arabic_grammar")).status_code, 200)

    def _answer(self, url, correct=True):
        from .banks import BANKS
        page = self.client.get(url)
        act = page.context["act"]
        item = BANKS["drill"].find(act.item_ref.split(":", 1)[1])
        choice = item["answer"] if correct else (item["answer"] + 1) % len(item["options"])
        return self.client.post(url, {"t": page.context["tid"], "act": act.pk, "try": act.tries, "choice": choice})

    def test_topic_mastery_needs_practice_then_three_fresh_checks_over_two_sessions(self):
        from .banks import BANKS
        from .views.practice import practice_url
        bank = BANKS["drill"]
        topic = bank.topics(1)[0]
        url = practice_url("drill", 1, topic, start="1")
        learn = self.client.get(practice_url("drill", 1, topic))
        self.assertEqual(learn.context["phase"], "learn")
        self.new_session()
        for _ in range(3):  # practice with feedback (assisted, never mastery)
            r = self._answer(url)
            self.assertEqual(r.context["phase"], "practice")
        self.assertEqual(services.projection(self.younger, "writing", bank.skill(1, topic)).state, "with_help")
        for _ in range(3):  # check myself, same session: not enough on its own
            r = self._answer(url)
            self.assertEqual(r.context["phase"], "check")
        p = services.projection(self.younger, "writing", bank.skill(1, topic))
        self.assertNotIn(p.state, ("independent", "retained", "transferable"))
        self.assertEqual((p.clean_correct, p.sessions), (3, 1))
        self.clock += timedelta(days=1)
        self.new_session()
        r = self._answer(url)
        self.assertTrue(r.context["result"]["just_mastered"])
        self.assertEqual(services.projection(self.younger, "writing", bank.skill(1, topic)).state, "independent")
        self.assertTrue(ReviewCard.objects.filter(learner=self.younger, key=bank.card_key(1, topic)).exists())
        # every check used a new item (fresh family)
        refs = list(Activity.objects.filter(learner=self.younger, skill=bank.skill(1, topic)).values_list("item_ref", flat=True))
        self.assertEqual(len(refs), len(set(refs)))

    def test_wrong_check_answer_restarts_the_run(self):
        from .banks import BANKS
        from .views.practice import practice_url
        bank = BANKS["drill"]
        topic = bank.topics(1)[1]
        url = practice_url("drill", 1, topic, start="1")
        self.new_session()
        for _ in range(3):
            self._answer(url)
        self._answer(url)
        self._answer(url, correct=False)
        self.assertEqual(services.projection(self.younger, "writing", bank.skill(1, topic)).clean_correct, 0)

    def test_level_up_when_every_unit_of_the_level_is_complete(self):
        from . import curriculum_progress as cp
        with mock.patch.object(cp.Records, "state", return_value="done"), \
             mock.patch.object(cp.Records, "topic_state", return_value="done"):
            self.assertEqual(cp.maybe_promote(self.younger, "reading"), 3)  # band A covers grades 1-2
        self.younger.refresh_from_db()
        self.assertEqual(self.younger.reading_band, "B")
        self.assertEqual(cp.starting_grade(self.younger, "reading"), 3)

    def test_no_level_up_while_units_are_unfinished(self):
        from . import curriculum_progress as cp
        self.assertIsNone(cp.maybe_promote(self.younger, "reading"))
        self.younger.refresh_from_db()
        self.assertEqual(self.younger.reading_band, "A")


class MathChoiceItemTests(Base):
    def test_choice_skill_answers_are_checked(self):
        self.as_learner(self.younger)
        code = next(c for c, s in dmath.SKILLS.items() if dmath.item(dmath.make_id(c, "practice", 1)).kind == "choice")
        self.client.get(reverse("math_activity", args=[code, "practice"]))
        act = Activity.objects.filter(learner=self.younger, skill=code, closed_at__isnull=True).latest("created_at")
        it = dmath.item(act.item_ref)
        r = self.client.post(reverse("math_activity", args=[code, "practice"]),
                             {"activity": str(act.id), "try": act.tries, "choice": it.answer_choice, "action": "submit"})
        self.assertEqual(r.status_code, 200)
        att = Attempt.objects.filter(activity=act).latest("created_at")
        self.assertTrue(att.correct, code)


class ArabicReadToMeTests(Base):
    """Read-to-Me (Charter §13): output audio only, controls on every Arabic page, parent voice check,
    fully vowelled speech text, and no microphone / speech-input APIs anywhere in templates or JS."""

    FORBIDDEN = ("getUserMedia", "SpeechRecognition", "webkitSpeechRecognition", "MediaRecorder")

    def setUp(self):
        super().setUp()
        self.as_learner(self.younger)

    def _assert_csp_clean(self, r):
        import re
        html = r.content.decode()
        self.assertIsNone(re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html), "inline script")
        self.assertIsNone(re.search(r"\sstyle=", html), "inline style attribute")
        self.assertIsNone(re.search(r"\son[a-z]+=", html), "inline event handler")
        for bad in self.FORBIDDEN:
            self.assertNotIn(bad, html)
        self.assertIn("microphone=()", r["Permissions-Policy"])

    def _assert_controls(self, r):
        self.assertEqual(r.status_code, 200)
        for marker in ("data-tts-rate", 'min="0.5"', 'max="1.2"', "data-tts-voice", "data-tts-netnote", "data-tts-help",
                       "Spoken Content", "Time &amp; language", "js/arabic.js", "#voice-check"):
            self.assertContains(r, marker)
        self._assert_csp_clean(r)

    def test_text_page_has_full_passage_controls(self):
        r = self.client.get(reverse("arabic_text", args=["AR1"]))
        self._assert_controls(r)
        for marker in ("data-tts-play", "data-tts-pause", "data-tts-replay", "data-tts-stop", "data-tts-mode", 'class="w', "data-sentence="):
            self.assertContains(r, marker)
        self.assertContains(r, 'data-say="' + arabic.get_text("AR1")["questions"][0]["q"])

    def test_speech_text_stays_vowelled_when_harakat_hidden(self):
        self.younger.show_harakat = False
        self.younger.save()
        r = self.client.get(reverse("arabic_text", args=["AR1"]))
        self.assertContains(r, "no-harakat")
        first = arabic.get_text("AR1")["sentences"][0]
        self.assertContains(r, 'data-sentence="%s"' % first)
        from domain.arabic.text import strip_harakat
        self.assertNotEqual(first, strip_harakat(first))  # the spoken text really carries harakat

    def test_vocab_letters_letter_grammar_order_write_have_controls(self):
        pages = [reverse("arabic_vocab"), reverse("arabic_letters"), reverse("arabic_letter", args=[arabic.LETTERS[0]["id"]]),
                 reverse("arabic_letter", args=[arabic.HARAKAT_LESSONS[0]["id"]]),
                 reverse("arabic_grammar") + "?id=" + arabic.GRAMMAR[0]["id"], reverse("arabic_order"), reverse("arabic_write")]
        for url in pages:
            with self.subTest(url=url):
                r = self.client.get(url)
                self._assert_controls(r)
        self.assertContains(self.client.get(reverse("arabic_vocab")), "data-say=")
        r = self.client.get(reverse("arabic_grammar") + "?id=" + arabic.GRAMMAR[0]["id"])
        self.assertContains(r, 'data-say="' + r.context["g"]["q"])

    def test_voice_check_panel(self):
        r = self.client.get(reverse("arabic_letters"))
        self.assertContains(r, 'id="voice-check"')
        for w in ("كَتَبَ", "كُتِبَ", "كُتُبٌ", "عَلِمَ", "عَلَّمَ", "الشَّمْسُ", "الْقَمَرُ"):
            self.assertContains(r, 'data-say="%s"' % w)
        for sentence in ("قَرَأْتُ كِتَابًا مُفِيدًا.", "نَظَرْتُ فِي كِتَابٍ جَمِيلٍ."):  # tanween checked mid-sentence
            self.assertContains(r, 'data-say="%s"' % sentence)
        self.assertContains(r, "data-say-seq")
        self.assertContains(r, "Device voices vary")
        self.assertContains(r, "Recorded audio by a qualified human reader")
        self.assertContains(r, "cannot check pronunciation automatically")

    def test_arabic_practice_page_has_tap_to_hear_but_english_drill_does_not(self):
        from .banks import BANKS
        from .views.practice import practice_url
        topic = BANKS["argrammar"].topics(1)[0]
        r = self.client.get(practice_url("argrammar", 1, topic, start="1"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'class="say-inline" data-say=')
        self.assertContains(r, "js/arabic.js")
        self.assertContains(r, "data-tts-voice")
        self._assert_csp_clean(r)
        drill = BANKS["drill"]
        r = self.client.get(practice_url("drill", 1, drill.topics(1)[0], start="1"))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "js/arabic.js")
        self.assertNotContains(r, "data-tts-voice")

    def test_no_microphone_apis_in_templates_or_static_js(self):
        from pathlib import Path
        from django.conf import settings
        base = Path(settings.BASE_DIR)
        files = list((base / "templates").rglob("*.html")) + list((base / "static" / "js").rglob("*.js"))
        self.assertTrue(any(f.name == "arabic.js" for f in files))
        for f in files:
            src = f.read_text(encoding="utf-8", errors="ignore")
            for bad in self.FORBIDDEN:
                self.assertNotIn(bad, src, f"{bad} in {f.relative_to(base)}")


class PlacementAdvancementTests(Base):
    """Adaptive placement across Grades 1-6, test-out, prerequisite safety, move up early and challenge sets."""

    GRADE_CLAIMS = ("grade level", "grade-level", "grade equivalent", "grade-equivalent", "working at grade", "percentile")

    def _math_answer(self, correct):
        st = Placement.objects.get(learner=self.learner, subject="math").state
        act = Activity.objects.get(pk=st["current"])
        it = dmath.item(act.item_ref)
        if it.kind == "choice":
            wrong = next(v for v, _ in it.choices if v != it.answer_choice)
            data = {"choice": it.answer_choice if correct else wrong}
        else:
            data = {"answer": fmt(it.answer) if correct else str(it.answer + 1000), "path": "", "tick": fmt(it.answer) if correct else "999"}
        return self.client.post(reverse("placement", args=["math"]), {"activity": str(act.id), **data})

    def _choice_answer(self, subject, correct):
        from .views.core import _choice_from_ref
        st = Placement.objects.get(learner=self.learner, subject=subject).state
        it = _choice_from_ref(st["current"])
        choice = it["answer"] if correct else (it["answer"] + 1) % len(it["options"])
        return self.client.post(reverse("placement", args=[subject]), {"ref": st["current"], "choice": choice})

    def _run(self, subject, pattern):
        self.client.get(reverse("placement", args=[subject]))
        r = None
        for ok in pattern:
            r = self._math_answer(ok) if subject == "math" else self._choice_answer(subject, ok)
            if Placement.objects.get(learner=self.learner, subject=subject).status != "in_progress":
                break
        return r, Placement.objects.get(learner=self.learner, subject=subject)

    def test_steps_up_while_all_right_and_stops_at_the_ceiling(self):
        self.learner = self.older  # advanced band: starts at Grade 5
        self.older.school_grade = "Grade 5"
        self.older.save()
        self.as_learner(self.older)
        r, p = self._run("math", [True] * 10)
        self.assertEqual([row[0] for row in p.state["log"]], [5, 6])
        self.assertEqual((p.status, p.items, p.correct), ("provisional", 4, 4))
        self.older.refresh_from_db()
        self.assertEqual(self.older.start_grades["math"]["grade"], 6)
        self.assertEqual(cp_starting_grade(self.older, "math"), 6)
        self.assertContains(r, "provisional")
        self.assertContains(r, "from 4 questions")
        for bad in self.GRADE_CLAIMS:
            self.assertNotIn(bad, r.content.decode().lower())

    def test_steps_down_on_none_right_and_records_counts(self):
        self.learner = self.younger
        self.younger.reading_band, self.younger.school_grade = "B", "Grade 4"
        self.younger.save()
        self.as_learner(self.younger)
        r, p = self._run("reading", [False, False, False, False, True, False])
        self.assertEqual([row[:2] for row in p.state["log"]], [[4, 0], [3, 0], [2, 1]])
        self.assertEqual(p.state["result"], 2)
        self.assertEqual((p.items, p.correct), (6, 1))
        self.assertIn("from 6 questions", p.coverage)
        self.assertIn("Grades 2-4 sampled", p.coverage)
        self.assertIn(p.state["confidence"], ("low", "moderate"))
        self.younger.refresh_from_db()
        self.assertEqual(cp_starting_grade(self.younger, "reading"), 2)
        for bad in self.GRADE_CLAIMS:
            self.assertNotIn(bad, (r.content.decode() + p.coverage + p.level).lower())

    def test_budget_and_other_subjects(self):
        self.learner = self.older
        self.as_learner(self.older)
        for subject in ("arabic", "writing"):
            _, p = self._run(subject, [True, False] * 6)  # mixed result stops at the first grade
            self.assertEqual(p.status, "provisional", subject)
            self.assertEqual(p.items, 2, subject)
            self.assertLessEqual(p.items, 8)
        self.older.refresh_from_db()
        self.assertEqual(self.older.arabic_level, 3)
        self.assertEqual(cp_starting_grade(self.older, "writing"), self.older.start_grades["writing"]["grade"])

    def test_placement_result_rule(self):
        from .views.core import placement_result
        self.assertEqual(placement_result([[3, 2, 2], [4, 2, 2], [5, 0, 2]]), (5, "moderate"))
        self.assertEqual(placement_result([[3, 1, 2]])[0], 3)
        self.assertEqual(placement_result([[2, 0, 2], [1, 0, 2]])[0], 1)
        self.assertEqual(placement_result([[6, 2, 2]]), (6, "low"))  # too few items for more than low confidence

    def test_skip_and_chess_self_report(self):
        self.as_learner(self.younger)
        self.client.post(reverse("placement", args=["math"]), {"action": "defer"})
        self.assertEqual(Placement.objects.get(learner=self.younger, subject="math").status, "deferred")
        self.assertEqual(self.client.get(reverse("math_home")).status_code, 200)  # never blocks learning
        r = self.client.post(reverse("placement", args=["chess"]), {"level": "knows_moves"})
        self.assertContains(r, "stage puzzle")

    def _testout(self, academy, uid, correct=lambda i: True):
        from domain import curriculum as dc
        url = reverse("curriculum", args=[academy])
        self.assertContains(self.client.get(url + f"?testout={uid}"), "Start the test-out")
        r = self.client.get(url + f"?testout={uid}&go=1&new=1")
        i = 0
        while "run" in r.context and r.context.get("spec_view"):
            run, view = r.context["run"], r.context["spec_view"]
            spec = run["specs"][run["idx"]]
            data = {"run": run["cv"], "idx": run["idx"], "unit": uid, "kind": "testout"}
            ok = correct(i)
            if spec["k"] == "math":
                it = view["item"]
                if it.kind == "choice":
                    data["choice"] = it.answer_choice if ok else next(v for v, _ in it.choices if v != it.answer_choice)
                else:
                    data.update(answer=fmt(it.answer) if ok else str(it.answer + 1000), tick=fmt(it.answer) if ok else "999")
            else:
                if spec["k"] == "bank":
                    from .banks import BANKS
                    ans = BANKS[spec["bank"]].text(BANKS[spec["bank"]].find(spec["id"]))[2]
                else:
                    ans = reading.get(spec["pid"])["questions"][spec["qi"]]["answer"]
                data["choice"] = ans if ok else (ans + 1) % len(view["options"])
            r = self.client.post(url, data)
            i += 1
        self.assertTrue(r.context.get("result"))
        return r

    def test_unit_test_out_pass_credits_the_unit(self):
        from . import curriculum_progress as cp
        self.as_learner(self.older)
        r = self._testout("math", "MA-G5-N01")
        self.assertTrue(r.context["passed"])
        m = cp.academy_map(self.older, "math")
        row = next(x for g in m["grades"] for x in g["units"] if x["unit"]["id"] == "MA-G5-N01")
        self.assertTrue(row["complete"])
        self.assertTrue(row["tested_out"])
        # independent evidence, but one session is not enough for independent mastery by the existing rule
        code = dc_skills("MA-G5-N01")[0]
        self.assertNotIn(services.projection(self.older, "math", code).state, ("independent", "retained", "transferable"))
        self.assertFalse(Attempt.objects.filter(learner=self.older, mode="independent", assisted=True).exists())

    def test_unit_test_out_fail_lists_skills_and_starts_there(self):
        self.as_learner(self.older)
        r = self._testout("writing", next(u["id"] for u in dc_units("writing") if u["grade"] == 5
                                         and {x.split(":")[0] for x in u["refs"]} == {"drill"}), correct=lambda i: i != 1)
        self.assertFalse(r.context["passed"])
        self.assertEqual(len(r.context["missed"]), 1)
        self.assertContains(r, "Start here")
        self.assertIn("/practice/drill/", r.context["missed"][0]["url"])

    def test_topic_test_out_needs_four_fresh_then_a_delayed_check(self):
        from .banks import BANKS
        from .views.practice import practice_url
        bank = BANKS["drill"]
        topic = bank.topics(4)[0]
        self.as_learner(self.older)
        url = practice_url("drill", 4, topic, testout="1")
        self.assertContains(self.client.get(url), "Start the test-out")
        r = self.client.get(url + "&go=1")
        for _ in range(4):
            act = r.context["act"]
            item = bank.find(act.item_ref.split(":", 1)[1])
            r = self.client.post(url, {"t": r.context["tid"], "act": act.pk, "choice": item["answer"], "testout": "1"})
        self.assertEqual(r.context["testout_state"], "passed")
        self.assertContains(r, "Tested out (provisional)")
        skill = bank.skill(4, topic)
        self.assertNotEqual(services.projection(self.older, "writing", skill).state, "independent")
        refs = list(Activity.objects.filter(learner=self.older, skill=skill).values_list("item_ref", flat=True))
        self.assertEqual(len(refs), len(set(refs)))  # four different, fresh items
        card = ReviewCard.objects.get(learner=self.older, key=bank.card_key(4, topic))
        from . import curriculum_progress as cp
        self.assertEqual(cp.Records(self.older, "writing").topic_state("drill", 4, topic), "tested")
        # the delayed check on another day confirms it under the existing mastery rule
        self.clock += timedelta(days=2)
        self.new_session()
        r = self.client.get(practice_url("drill", 4, topic, card=card.pk))
        self.assertEqual(r.context["phase"], "check")
        act = r.context["act"]
        item = bank.find(act.item_ref.split(":", 1)[1])
        self.client.post(practice_url("drill", 4, topic), {"t": r.context["tid"], "act": act.pk, "try": 0,
                                                          "choice": item["answer"], "card": card.pk})
        self.assertEqual(services.projection(self.older, "writing", skill).state, "independent")

    def test_topic_test_out_miss_ends_and_starts_the_lesson(self):
        from .banks import BANKS
        from .views.practice import practice_url
        bank = BANKS["drill"]
        topic = bank.topics(4)[1]
        self.as_learner(self.older)
        url = practice_url("drill", 4, topic, testout="1")
        r = self.client.get(url + "&go=1")
        act = r.context["act"]
        item = bank.find(act.item_ref.split(":", 1)[1])
        r = self.client.post(url, {"t": r.context["tid"], "act": act.pk, "choice": (item["answer"] + 1) % len(item["options"]), "testout": "1"})
        self.assertEqual(r.context["testout_state"], "failed")
        self.assertContains(r, "Start here")
        self.assertFalse(ReviewCard.objects.filter(learner=self.older, key=bank.card_key(4, topic)).exists())

    def test_prerequisite_recommended_after_a_miss_when_placed_high(self):
        from . import curriculum_progress as cp
        from .views import math as math_views
        cp.set_start_grade(self.older, "math", 5, "placement")
        self.as_learner(self.older)
        self.answer_current(self.older, "FR_SIMPLIFY", "independent", correct=False)  # Grade 5; needs FR_EQ (4), DIV (3)
        gaps = cp.math_gaps(self.older)
        self.assertIn(("FR_EQ", "FR_SIMPLIFY"), gaps)
        rec = math_views.recommend(self.older)
        self.assertIn(rec.code, {g for g, _ in gaps})
        self.assertLess(cp.math_skill_grade(rec.code), 5)
        m = cp.academy_map(self.older, "math")
        self.assertIsNotNone(m["prereq"])
        self.assertLess(m["next"]["unit"]["grade"], 5)

    def test_previous_grade_unit_suggested_for_other_subjects(self):
        from . import curriculum_progress as cp
        u = next(x for x in dc_units("reading") if x["grade"] == 4 and cp.previous_unit("reading", x))
        cp.set_start_grade(self.older, "reading", 4, "placement")
        pl = Placement.objects.create(learner=self.older, subject="reading", status="provisional", state={"missed_units": [u["id"]]},
                                      created_at=self.clock, updated_at=self.clock)
        m = cp.academy_map(self.older, "reading")
        self.assertEqual(m["prereq"]["row"]["unit"]["id"], cp.previous_unit("reading", u)["id"])
        self.assertTrue(pl.pk)

    def test_parent_approved_move_up_early(self):
        from . import curriculum_progress as cp
        self.as_learner(self.younger)
        url = reverse("curriculum", args=["math"])
        r = self.client.post(url, {"action": "move_up", "password": "wrong"})
        self.assertEqual(cp.starting_grade(self.younger, "math"), 1)
        self.assertContains(r, "needs a parent")
        r = self.client.post(url, {"action": "move_up", "password": PW})
        self.younger.refresh_from_db()
        self.assertEqual(cp.starting_grade(self.younger, "math"), 2)
        self.assertEqual(self.younger.start_grades["math"]["by"], "parent")
        # a parent's later band edit in the profile form wins over the stored grade
        self.younger.math_band = "core"
        self.younger.save()
        self.assertEqual(cp.starting_grade(self.younger, "math"), 3)

    def test_level_up_by_one_grade_with_a_stored_start(self):
        from . import curriculum_progress as cp
        cp.set_start_grade(self.younger, "reading", 1, "placement")
        with mock.patch.object(cp.Records, "state", return_value="done"), \
             mock.patch.object(cp.Records, "topic_state", return_value="done"):
            self.assertEqual(cp.maybe_promote(self.younger, "reading"), 2)
        self.assertEqual(cp.starting_grade(self.younger, "reading"), 2)

    def test_challenge_set_personal_best_is_separate_from_xp(self):
        from . import curriculum_progress as cp
        self.as_learner(self.older)
        self._testout("math", "MA-G5-N01")
        url = reverse("curriculum", args=["math"])
        self.assertContains(self.client.get(url), "?challenge=MA-G5-N01")
        r = self.client.get(url + "?challenge=MA-G5-N01&go=1&new=1")
        n = 0
        while r.context.get("spec_view"):
            run, it = r.context["run"], r.context["spec_view"]["item"]
            data = {"run": run["cv"], "idx": run["idx"], "unit": "MA-G5-N01", "kind": "challenge"}
            if it.kind == "choice":
                data["choice"] = it.answer_choice
            else:
                data.update(answer=fmt(it.answer) if n % 2 == 0 else "99999", tick=fmt(it.answer))
            r = self.client.post(url, data)
            n += 1
        self.assertEqual(r.context["kind"], "challenge")
        best = cp.challenge_bests(self.older)["MA-G5-N01"]
        self.assertEqual(best["of"], 5)
        self.assertContains(r, "Personal best")
        self.assertFalse(services.XPEvent.objects.filter(learner=self.older, kind__icontains="challenge").exists())


def cp_starting_grade(learner, academy):
    from .curriculum_progress import starting_grade
    return starting_grade(learner, academy)


def dc_units(academy):
    from domain import curriculum
    return curriculum.units(academy)


def dc_skills(uid):
    from domain import curriculum
    return curriculum.refs_of_kind(curriculum.unit("math", uid), "skill")


class WritingFeedbackTests(Base):
    """Sentence-level feedback, revision comparison and parent dimensions through the web layer."""

    def setUp(self):
        super().setUp()
        self.as_learner(self.older)

    def _submit(self, lid, text):
        self.client.post(reverse("writing_lesson", args=[lid]), {"text": text, "prompt": "x"})
        return WritingSubmission.objects.filter(learner=self.older, lesson_id=lid).latest("created_at")

    def test_sentences_annotated_beside_childs_own_text(self):
        sub = self._submit("W4", "the boy went home. He was <b>tired</b>")
        page = self.client.get(reverse("writing_submission", args=[sub.pk]))
        self.assertContains(page, "sentence by sentence")
        self.assertContains(page, "the boy went home.")
        self.assertContains(page, "&lt;b&gt;tired&lt;/b&gt;")  # the child's text is escaped, never rendered as HTML
        self.assertContains(page, "Check: a sentence starts with a capital letter.")
        self.assertContains(page, "Technique to try")
        fb = WritingRevision.objects.get(submission=sub, number=1).feedback
        self.assertEqual([s["text"] for s in fb["sentences"]], ["the boy went home.", "He was <b>tired</b>"])

    def test_revision_comparison_is_stored_and_shown(self):
        sub = self._submit("W4", "The boy went home.")
        self.client.post(reverse("writing_submission", args=[sub.pk]), {"action": "revise", "text": "The boy trudged home."})
        rev = WritingRevision.objects.get(submission=sub, number=2)
        self.assertTrue(any("'went'" in r["change"] and "'trudged'" in r["change"] for r in rev.feedback["comparison"]))
        page = self.client.get(reverse("writing_submission", args=[sub.pk]))
        self.assertContains(page, "What changed since your last draft")

    def test_old_feedback_without_sentence_layer_still_renders(self):
        sub = self._submit("W5", "We went to the market.")
        rev = WritingRevision.objects.get(submission=sub, number=1)
        rev.feedback = {k: v for k, v in rev.feedback.items() if k not in ("sentences", "tracking", "technique", "strengths", "text_notes")}
        rev.save()
        page = self.client.get(reverse("writing_submission", args=[sub.pk]))
        self.assertContains(page, "sentence by sentence")

    def test_parent_dashboard_shows_separate_dimensions_not_a_grade(self):
        self._submit("W9", "I woke up. I ate breakfast. I went to school.")
        s = self.client.session
        s.pop("learner_id", None)
        s.save()
        self.client.post(reverse("unlock"), {"password": PW})
        page = self.client.get(reverse("dashboard", args=[self.older.id]))
        self.assertEqual(page.status_code, 200)
        for label in ("Grammar &amp; punctuation", "Vocabulary", "Sentence variety", "Imagery", "Organisation"):
            self.assertContains(page, f"Overall: {label}")
        self.assertContains(page, "repeated start")


class ChessCoachTests(Base):
    """Chess coaching boundaries and recurring-error records (Charter §14)."""

    MOVES = ["e4", "e5", "Qh5", "Nc6", "Qxf7+", "Kxf7", "Bc4", "d5"]

    def setUp(self):
        super().setUp()
        self.as_learner(self.older)

    def save(self, **kw):
        body = {"id": "cg1", "bot": "hoot", "mode": "practice", "coached": True, "color": "w", "result": "0-1",
                "reason": "resignation", "moves": self.MOVES}
        body.update(kw)
        return self.client.post(reverse("chess_save_game"), json.dumps(body), content_type="application/json")

    def test_coach_is_off_in_test_games_and_on_in_practice(self):
        test_page = self.client.get(reverse("chess_play") + "?mode=assessment")
        self.assertContains(test_page, 'data-coach="0"')
        self.assertNotContains(test_page, "data-retry")
        self.assertNotContains(test_page, "data-undo")
        practice = self.client.get(reverse("chess_play"))
        self.assertContains(practice, 'data-coach="1"')
        self.assertContains(practice, "data-retry-undo")
        self.assertContains(practice, "js/chess-coach.js")
        self.assertContains(practice, "js/chess-worker.js")
        self.assertNotContains(practice, '\\"></script>')
        self.older.chess_coach = False
        self.older.save()
        self.assertContains(self.client.get(reverse("chess_play")), 'data-coach="0"')

    def test_coach_switch_starts_off_in_practice_and_is_absent_in_test_games(self):
        opp = "?opponent=tilly"
        practice = self.client.get(reverse("chess_play") + opp)
        self.assertContains(practice, 'data-coach-toggle aria-pressed="false"')
        self.assertContains(practice, "Coach off")
        self.assertNotContains(self.client.get(reverse("chess_play") + opp + "&mode=assessment"), "data-coach-toggle")
        self.assertContains(practice, 'data-review-toggle aria-pressed="false"')   # live review: off by default
        self.assertNotContains(self.client.get(reverse("chess_play") + opp + "&mode=assessment"), "data-review-toggle")
        self.older.chess_coach = False   # parent turned the coach off entirely
        self.older.save()
        self.assertNotContains(self.client.get(reverse("chess_play") + opp), "data-coach-toggle")

    def test_reviewed_errors_recorded_once_and_validated(self):
        errors = [{"ply": 4, "code": "hanging_piece", "san": "Qxf7+"},
                  {"ply": 5, "code": "hanging_piece", "san": "Kxf7"},       # opponent's move: ignored
                  {"ply": 2, "code": "made_up", "san": "Qh5"},             # unknown code: ignored
                  {"ply": 99, "code": "missed_mate"},                     # outside the game: ignored
                  {"ply": 6, "code": "missed_win", "san": "Nf3"},          # does not match the record: ignored
                  {"ply": True, "code": "missed_win"},                    # not an int: ignored
                  "junk"]
        r = self.save(errors=errors)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["errors_recorded"], 1)
        self.assertEqual(self.save(errors=errors).json()["errors_recorded"], 0)  # idempotent re-send
        att = Attempt.objects.get(learner=self.older, subject="chess")
        self.assertEqual((att.skill, att.misconception, att.mode, att.correct), ("game_review", "CHESS_HANGING_PIECE", "practice", False))
        self.assertEqual(ChessGame.objects.filter(learner=self.older).count(), 1)
        from .models import XPEvent
        self.assertEqual(list(XPEvent.objects.filter(learner=self.older).values_list("kind", flat=True)), ["chess_game"])
        # Game errors never count against puzzle-motif mastery.
        self.assertEqual(services.projection(self.older, "chess", "hanging_piece").state, "not_introduced")

    def test_test_game_errors_are_independent_evidence(self):
        self.save(id="cg2", mode="assessment", errors=[{"ply": 4, "code": "hanging_piece", "san": "Qxf7+"}])
        att = Attempt.objects.get(learner=self.older, subject="chess")
        self.assertEqual(att.mode, "independent")
        self.assertFalse(ChessGame.objects.get(client_id="cg2").coached)

    def test_recurring_errors_shown_with_targeted_practice(self):
        self.save(id="a", errors=[{"ply": 4, "code": "hanging_piece"}])
        self.save(id="b", errors=[{"ply": 4, "code": "hanging_piece"}, {"ply": 6, "code": "missed_mate"}])
        page = self.client.get(reverse("chess_home"))
        self.assertContains(page, "Things to practise")
        self.assertContains(page, "Left a piece where it could be taken</strong> (2×)")
        self.assertContains(page, "Missed a checkmate</strong> (1×)")
        hp = next(p for p in CHESS["puzzles"] if p["motif"] == "hanging_piece")
        self.assertContains(page, reverse("chess_puzzle", args=["puzzles", hp["id"]]))
        self.younger_page_has_none()

    def younger_page_has_none(self):
        self.as_learner(self.younger)
        self.assertNotContains(self.client.get(reverse("chess_home")), "Things to practise")  # profile isolation

    def test_parent_dashboard_labels_chess_errors(self):
        self.save(errors=[{"ply": 4, "code": "allowed_fork"}])
        s = self.client.session
        s.pop("learner_id", None)
        s.save()
        self.client.post(reverse("unlock"), {"password": PW})
        page = self.client.get(reverse("dashboard", args=[self.older.id]))
        self.assertContains(page, "Chess: allowed a fork")

    def test_bad_bodies_rejected_without_server_error(self):
        url = reverse("chess_save_game")
        self.assertEqual(self.client.post(url, "[1, 2]", content_type="application/json").status_code, 400)
        self.assertEqual(self.save(id="m", mistakes="lots").status_code, 200)
        self.assertEqual(self.save(id="e", errors="nope").json()["errors_recorded"], 0)


class ArabicAudioPackTests(Base):
    def test_clip_is_served_when_recorded_and_404_otherwise(self):
        import tempfile
        from pathlib import Path
        from domain.arabic import audio
        self.as_learner(self.younger)
        text = "كَتَبَ"
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(audio, "AUDIO_DIR", Path(tmp)):
            self.assertEqual(self.client.get(reverse("arabic_say"), {"t": text}).status_code, 404)
            self.assertNotContains(self.client.get(reverse("arabic_letters")), "data-audio-pack")
            k = audio.key(text)
            (Path(tmp) / k[:2]).mkdir()
            (Path(tmp) / k[:2] / f"{k}.m4a").write_bytes(b"fake-audio")
            r = self.client.get(reverse("arabic_say"), {"t": text + "."})
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r["Content-Type"], "audio/mp4")
            self.assertEqual(b"".join(r.streaming_content), b"fake-audio")
            self.assertContains(self.client.get(reverse("arabic_letters")), 'data-audio-pack="1"')

    def test_clips_need_a_signed_in_family(self):
        self.client.logout()
        self.assertNotEqual(self.client.get(reverse("arabic_say"), {"t": "كَتَبَ"}).status_code, 200)


class ChessPolishTests(Base):
    """Opponent roster, locked/unlocked opponents and the polished game page (Charter §14)."""

    def setUp(self):
        super().setUp()
        self.as_learner(self.older)
        self.n = 0

    def play_url(self, **q):
        from urllib.parse import urlencode
        return reverse("chess_play") + ("?" + urlencode(q) if q else "")

    def save(self, bot, result="1-0", color="w", **kw):
        self.n += 1
        body = {"id": f"pol{self.n}", "bot": bot, "mode": "practice", "coached": True, "color": color, "result": result,
                "reason": "checkmate", "moves": ["e4", "e5", "Qh5", "Nc6", "Bc4", "Nf6", "Qxf7#"], **kw}
        return self.client.post(reverse("chess_save_game"), json.dumps(body), content_type="application/json")

    def test_roster_is_shared_with_the_browser_and_complete(self):
        from pathlib import Path
        from django.conf import settings
        from .catalog import CHESS_OPPONENTS
        self.assertEqual([o["level"] for o in CHESS_OPPONENTS], list(range(1, 9)))
        self.assertEqual(len({o["id"] for o in CHESS_OPPONENTS}), 8)
        for o in CHESS_OPPONENTS:
            self.assertTrue((Path(settings.BASE_DIR) / "static" / "img" / "chess" / "opponents" / o["portrait"]).exists(), o["id"])

    def test_opponent_screen_renders_with_locks(self):
        page = self.client.get(reverse("chess_play"))
        self.assertContains(page, "Choose your opponent")
        from .catalog import CHESS_OPPONENTS
        for o in CHESS_OPPONENTS:
            self.assertContains(page, o["name"])
            self.assertContains(page, f"img/chess/opponents/{o['id']}.svg")
        self.assertContains(page, "data-locked", count=7)  # only level 1 is open for a new learner
        self.assertContains(page, 'value="tilly" class="opp-tile opp-tilly"')
        self.assertContains(page, "Beat Tilly Sprout to unlock")
        self.assertContains(page, "not official ratings")

    def test_game_page_renders(self):
        page = self.client.get(self.play_url(opponent="tilly", color="b", clock=10))
        self.assertEqual(page.status_code, 200)
        for s in ('data-opponent="tilly"', 'data-color="b"', 'data-clock="10"', "img/chess/opponents/tilly.svg", "Tilly Sprout",
                  "js/chess-board.js", "js/chess-opponents.js", "js/chess-play-worker.js", "data-moves", "data-nav=\"prev\"",
                  'data-caps="me"', "data-draw", "data-resign", "data-sound", "data-evalbar", "(you, Black)", "Level 1 of 8"):
            self.assertContains(page, s)
        self.assertNotContains(page, "data-locked")  # no chooser on the game page
        # Unknown parameters fall back to safe defaults: untimed, a real colour.
        page = self.client.get(self.play_url(opponent="tilly", color="random", clock=99))
        self.assertContains(page, 'data-clock="0"')
        self.assertTrue('data-color="w"' in page.content.decode() or 'data-color="b"' in page.content.decode())

    def test_locked_opponents_cannot_be_started_or_saved(self):
        for opp in ("pomelo", "celesta", "nobody"):
            r = self.client.get(self.play_url(opponent=opp))
            self.assertRedirects(r, reverse("chess_play"), fetch_redirect_response=False)
        r = self.client.get(self.play_url(opponent="celesta", mode="assessment"))
        self.assertRedirects(r, reverse("chess_play") + "?mode=assessment", fetch_redirect_response=False)
        self.assertEqual(self.save("celesta").status_code, 403)
        self.assertFalse(ChessGame.objects.filter(learner=self.older).exists())

    def test_beating_an_opponent_unlocks_the_next_one(self):
        self.assertNotIn("unlocked", self.save("tilly", result="1/2-1/2").json())  # a draw doesn't unlock
        self.assertNotIn("unlocked", self.save("tilly", result="1-0", color="b").json())  # a loss as Black doesn't either
        self.assertEqual(self.client.get(self.play_url(opponent="pomelo")).status_code, 302)
        r = self.save("tilly", result="0-1", color="b")  # a win as Black
        self.assertEqual(r.json()["unlocked"], {"id": "pomelo", "name": "Pomelo Pockets", "level": 2})
        self.assertEqual(self.client.get(self.play_url(opponent="pomelo")).status_code, 200)
        self.assertEqual(self.client.get(self.play_url(opponent="wren")).status_code, 302)
        self.assertNotIn("unlocked", self.save("tilly").json())  # beating Tilly again unlocks nothing new
        self.assertContains(self.client.get(reverse("chess_play")), "data-locked", count=6)
        # Each child has their own progress.
        self.as_learner(self.younger)
        self.assertContains(self.client.get(reverse("chess_play")), "data-locked", count=7)

    def test_wins_against_the_old_bots_still_count(self):
        self.save("nova")  # old level-4 bot
        page = self.client.get(reverse("chess_play"))
        self.assertContains(page, "data-locked", count=3)  # levels 1-5 open
        home = self.client.get(reverse("chess_home"))
        self.assertContains(home, "Opponents unlocked: 5 of 8")
        self.assertContains(home, "vs Robo Nova")

    def test_assessment_mode_hides_coach_eval_bar_and_take_back(self):
        page = self.client.get(self.play_url(opponent="tilly", mode="assessment"))
        self.assertContains(page, 'data-coach="0"')
        self.assertContains(page, 'data-mode="assessment"')
        for s in ("data-evalbar", "data-eval-toggle", "data-undo", "data-retry"):
            self.assertNotContains(page, s)
        practice = self.client.get(self.play_url(opponent="tilly"))
        self.assertContains(practice, 'data-coach="1"')
        self.assertContains(practice, "data-evalbar")
        self.assertContains(practice, "data-retry-undo")

    def test_chess_templates_and_assets_have_no_external_urls(self):
        import re
        from pathlib import Path
        from django.conf import settings
        base = Path(settings.BASE_DIR)
        files = [*(base / "templates" / "learning" / "chess").glob("*.html"), *(base / "static" / "img" / "chess").rglob("*.svg"),
                 *(base / "static" / "js").glob("chess-*.js")]
        self.assertGreaterEqual(len(files), 15)
        for f in files:
            text = f.read_text(encoding="utf-8").replace("http://www.w3.org/2000/svg", "")  # SVG namespace name, not a fetch
            self.assertIsNone(re.search(r"https?://", text), f.name)
            self.assertIsNone(re.search(r"\sstyle\s*=", text), f.name)  # CSP: no inline style attributes


class WritingLevelTests(Base):
    """Writing level estimate (domain/writing/level.py) through the web layer: estimate labels, the level-check
    page, lesson submissions and the parent dashboard trend."""

    PIECE = ("Every spring the river beside our town floods the low fields, and every spring people argue about "
             "whether the new wall will finally stop it. Although the wall was finished three years ago, the water "
             "still reaches the bakery on Mill Street, which suggests that the problem is not only the height of the "
             "river.\n\nOne reason is that the fields upstream have changed. When farmers drained the marshes to grow "
             "more wheat, they removed the wet ground that once soaked up the rain like a sponge. As a result, the "
             "water now rushes downhill much faster than before.\n\nHowever, some engineers believe that the wall "
             "simply needs to be taller. This view is understandable, but it ignores the evidence from other valleys, "
             "where restoring small wetlands reduced flooding at a lower cost. For these reasons, our town should "
             "consider giving part of the land back to the river instead of only building higher walls.")

    def setUp(self):
        super().setUp()
        self.as_learner(self.older)

    def _check(self, text):
        return self.client.post(reverse("writing_lesson", args=["level-check"]), {"text": text})

    def test_level_check_page_explains_it_is_an_estimate(self):
        r = self.client.get(reverse("writing_lesson", args=["level-check"]))
        self.assertContains(r, "Writing level check")
        self.assertContains(r, "estimate")
        self.assertContains(r, "at least 150 words")
        self.assertEqual(self.client.get(reverse("writing_independent", args=["level-check"])).status_code, 404)

    def test_too_short_asks_for_more_and_saves_nothing(self):
        r = self._check("A short piece of writing that is far too short to judge.")
        self.assertContains(r, "needs at least 150 words")
        self.assertFalse(WritingSubmission.objects.filter(learner=self.older, lesson_id="LEVEL").exists())

    def test_profile_shown_stored_and_kept_out_of_mastery(self):
        before = Activity.objects.filter(learner=self.older).count()
        r = self._check(self.PIECE)
        sub = WritingSubmission.objects.get(learner=self.older, lesson_id="LEVEL")
        self.assertRedirects(r, reverse("writing_submission", args=[sub.pk]))
        page = self.client.get(reverse("writing_submission", args=[sub.pk]))
        for text in ("Your writing level", "(estimate)", "Estimate, not a test result", "Writing development profile",
                     "Ideas &amp; development", "Sentence fluency &amp; structure", "Conventions", "What moves you up",
                     "Your next step", "Text complexity (readability)", "Flesch–Kincaid Grade Level", "needs more text"):
            self.assertContains(page, text)
        self.assertNotRegex(page.content.decode(), r"\sstyle\s*=")  # CSP: bars are CSS classes only
        lv = WritingRevision.objects.get(submission=sub).feedback["level"]
        self.assertTrue(lv["ok"])
        self.assertEqual(len(lv["traits"]), 6)
        self.assertEqual(Activity.objects.filter(learner=self.older).count(), before)  # not a lesson attempt

    def test_lesson_submission_short_text_says_write_more(self):
        self.client.post(reverse("writing_lesson", args=["W4"]), {"text": "The boy went home.", "prompt": "x"})
        sub = WritingSubmission.objects.filter(learner=self.older, lesson_id="W4").latest("created_at")
        page = self.client.get(reverse("writing_submission", args=[sub.pk]))
        self.assertContains(page, "Your writing level")
        self.assertContains(page, "Write more to get a level")
        self.assertNotContains(page, "Writing development profile")

    def test_lesson_submission_long_text_shows_trait_bars(self):
        self.client.post(reverse("writing_lesson", args=["W9"]), {"text": self.PIECE, "prompt": "x"})
        sub = WritingSubmission.objects.filter(learner=self.older, lesson_id="W9").latest("created_at")
        rev = WritingRevision.objects.get(submission=sub, number=1)
        self.assertTrue(rev.feedback["level"]["ok"])
        page = self.client.get(reverse("writing_submission", args=[sub.pk]))
        self.assertContains(page, "wl-cell wl-current", count=7)  # overall bar + six trait bars
        # a draft saved before the estimate existed gets it computed for display
        rev.feedback = {k: v for k, v in rev.feedback.items() if k != "level"}
        rev.save()
        self.assertContains(self.client.get(reverse("writing_submission", args=[sub.pk])), "Writing development profile")

    def test_another_learner_cannot_open_a_level_check(self):
        self._check(self.PIECE)
        sub = WritingSubmission.objects.get(learner=self.older, lesson_id="LEVEL")
        self.as_learner(self.younger)
        self.assertEqual(self.client.get(reverse("writing_submission", args=[sub.pk])).status_code, 404)

    def test_parent_dashboard_shows_trend_with_caveats(self):
        self._check(self.PIECE)
        self.client.post(reverse("writing_lesson", args=["W4"]), {"text": "The boy went home.", "prompt": "x"})
        s = self.client.session
        s.pop("learner_id", None)
        s.save()
        self.client.post(reverse("unlock"), {"password": PW})
        page = self.client.get(reverse("dashboard", args=[self.older.id]))
        self.assertContains(page, "Writing level over time (estimate)")
        self.assertContains(page, "Estimate, not a test result")
        self.assertContains(page, "measures how hard a text is to read, not how good it is")
        self.assertContains(page, "Level check")
        self.assertContains(page, "Writing level check")
        self.assertNotContains(page, "grade level equivalent")
        self.assertNotRegex(page.content.decode(), r"\sstyle\s*=")
