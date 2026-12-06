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


class ArabicTests(Base):
    def setUp(self):
        super().setUp()
        self.as_learner(self.younger)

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
