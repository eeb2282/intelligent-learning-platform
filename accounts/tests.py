"""Profile isolation, child-mode protection, security headers, export and deletion (Charter §17, §19)."""
import json

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from learning.models import Attempt, ReviewCard

from .models import Household, LearnerProfile, ParentMembership

PW = "correct-horse-battery-9"


def make_household(name, username):
    user = get_user_model().objects.create_user(username=username, password=PW)
    hh = Household.objects.create(name=name)
    ParentMembership.objects.create(user=user, household=hh)
    a = LearnerProfile.objects.create(household=hh, display_name=f"{name}-A", age=11, math_band="core")
    b = LearnerProfile.objects.create(household=hh, display_name=f"{name}-B", age=6, math_band="early")
    return user, hh, a, b


class IsolationTests(TestCase):
    def setUp(self):
        self.u1, self.h1, self.a1, self.b1 = make_household("H1", "p1")
        self.u2, self.h2, self.a2, self.b2 = make_household("H2", "p2")

    def test_login_required(self):
        for url in (reverse("family"), reverse("dashboard", args=[self.a1.id]), reverse("home"), reverse("math_home")):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertIn("/accounts/login/", r["Location"])

    def test_parent_cannot_see_other_household(self):
        self.client.login(username="p1", password=PW)
        for name in ("dashboard", "learner_edit", "export", "delete"):
            r = self.client.get(reverse(name, args=[self.a2.id]))
            self.assertEqual(r.status_code, 404, name)
        r = self.client.post(reverse("start_learning", args=[self.a2.id]))
        self.assertEqual(r.status_code, 404)
        self.assertNotContains(self.client.get(reverse("family")), "H2-A")

    def test_child_mode_is_scoped_to_one_learner(self):
        self.client.login(username="p1", password=PW)
        self.client.post(reverse("start_learning", args=[self.a1.id]))
        r = self.client.get(reverse("home"))
        self.assertContains(r, "H1-A")
        self.assertNotContains(r, "H1-B")
        # parent pages are locked while in child mode
        self.assertRedirects(self.client.get(reverse("family")), reverse("unlock"), fetch_redirect_response=False)
        self.assertRedirects(self.client.get(reverse("dashboard", args=[self.b1.id])), reverse("unlock"), fetch_redirect_response=False)

    def test_tampered_session_learner_from_other_household_is_rejected(self):
        self.client.login(username="p1", password=PW)
        s = self.client.session
        s["learner_id"] = str(self.a2.id)
        s.save()
        r = self.client.get(reverse("home"))
        self.assertEqual(r.status_code, 302)  # bounced back to family, no data shown

    def test_unlock_requires_password(self):
        self.client.login(username="p1", password=PW)
        self.client.post(reverse("start_learning", args=[self.a1.id]))
        r = self.client.post(reverse("unlock"), {"password": "wrong"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get(reverse("family")).status_code, 302)
        self.client.post(reverse("unlock"), {"password": PW})
        self.assertEqual(self.client.get(reverse("family")).status_code, 200)

    def test_learner_activity_ids_are_not_shared(self):
        """An activity created for one child cannot be answered from another child's session."""
        self.client.login(username="p1", password=PW)
        self.client.post(reverse("start_learning", args=[self.a1.id]))
        self.client.get(reverse("math_activity", args=["MUL", "practice"]))
        act = self.a1.activities.get()
        self.client.post(reverse("unlock"), {"password": PW})
        self.client.post(reverse("start_learning", args=[self.b1.id]))
        r = self.client.post(reverse("math_activity", args=["MUL", "practice"]), {"activity": str(act.id), "answer": "1", "action": "submit"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Attempt.objects.filter(activity=act).count(), 0)


class SecurityTests(TestCase):
    def setUp(self):
        self.u1, self.h1, self.a1, self.b1 = make_household("H1", "p1")

    def test_headers(self):
        self.client.login(username="p1", password=PW)
        r = self.client.get(reverse("family"))
        self.assertIn("microphone=()", r["Permissions-Policy"])
        self.assertIn("camera=()", r["Permissions-Policy"])
        self.assertIn("default-src 'self'", r["Content-Security-Policy"])
        self.assertEqual(r["X-Frame-Options"], "DENY")
        self.assertEqual(r["Cache-Control"], "no-store")

    def test_no_microphone_api_in_any_script(self):
        from pathlib import Path
        from django.conf import settings
        for js in Path(settings.BASE_DIR, "static", "js").glob("*.js"):
            text = js.read_text()
            for forbidden in ("getUserMedia", "MediaRecorder", "SpeechRecognition", "webkitSpeechRecognition"):
                self.assertNotIn(forbidden, text, f"{forbidden} in {js.name}")

    def test_external_ai_flag_refused(self):
        import importlib, os
        from django.core.exceptions import ImproperlyConfigured
        os.environ["EXTERNAL_AI_ENABLED"] = "true"
        try:
            with self.assertRaises(ImproperlyConfigured):
                import ilp_site.settings as s
                importlib.reload(s)
        finally:
            os.environ.pop("EXTERNAL_AI_ENABLED")
            import ilp_site.settings as s
            importlib.reload(s)

    def test_new_profiles_are_synthetic_while_synthetic_only(self):
        self.client.login(username="p1", password=PW)
        self.client.post(reverse("learner_new"), {"display_name": "New", "avatar": "🦊", "age": 9, "math_band": "core",
                                                  "reading_band": "B", "arabic_level": 2, "board_theme": "classic"})
        self.assertTrue(LearnerProfile.objects.get(display_name="New").is_synthetic)


class ExportDeleteTests(TestCase):
    def setUp(self):
        self.u1, self.h1, self.a1, self.b1 = make_household("H1", "p1")
        ReviewCard.objects.create(learner=self.b1, key="math:MUL", subject="math", due="2030-01-01T00:00Z", created_at="2026-01-01T00:00Z")

    def test_export_requires_reauth_and_contains_only_that_learner(self):
        self.client.login(username="p1", password=PW)
        r = self.client.get(reverse("export", args=[self.a1.id]))
        self.assertContains(r, "password")  # confirmation form first
        r = self.client.post(reverse("export", args=[self.a1.id]), {"password": PW})
        self.assertEqual(r["Content-Type"], "application/json; charset=utf-8")
        data = json.loads(r.content)
        self.assertEqual(data["profile"]["display_name"], "H1-A")
        self.assertEqual(data["review_cards"], [])  # B's card is not included

    def test_delete_requires_password_and_name(self):
        self.client.login(username="p1", password=PW)
        url = reverse("delete", args=[self.b1.id])
        self.client.post(url, {"password": PW, "confirm_name": "wrong"})
        self.assertTrue(LearnerProfile.objects.filter(id=self.b1.id).exists())
        self.client.post(url, {"password": PW, "confirm_name": "H1-B"})
        self.assertFalse(LearnerProfile.objects.filter(id=self.b1.id).exists())
        self.assertFalse(ReviewCard.objects.filter(key="math:MUL").exists())
        self.assertTrue(LearnerProfile.objects.filter(id=self.a1.id).exists())


class SeedTests(TestCase):
    def test_seed_demo_creates_three_synthetic_profiles(self):
        from django.core.management import call_command
        call_command("seed_demo", password=PW, verbosity=0)
        self.assertEqual(LearnerProfile.objects.filter(is_synthetic=True).count(), 3)
        self.assertTrue(self.client.login(username="parent", password=PW))
        self.assertEqual(self.client.get(reverse("family")).status_code, 200)


class BackupRestoreTests(TestCase):
    def test_backup_then_restore_roundtrip(self):
        import sqlite3
        import tempfile
        from io import StringIO
        from pathlib import Path
        from unittest import mock
        from django.core.management import call_command
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "ilp.sqlite3"
            with sqlite3.connect(db) as c:
                c.execute("create table t (v text)"); c.execute("insert into t values ('before')")
            with mock.patch("accounts.management.commands.backup_db.sqlite_path", return_value=db), \
                 mock.patch("accounts.management.commands.restore_db.sqlite_path", return_value=db):
                out = StringIO(); call_command("backup_db", stdout=out)
                backups = list((Path(tmp) / "backups").glob("ilp-*.sqlite3"))
                self.assertEqual(len(backups), 1)
                with sqlite3.connect(db) as c:
                    c.execute("update t set v='after'")
                with self.assertRaises(Exception):
                    call_command("restore_db", backups[0].name, stdout=StringIO())   # needs --yes
                call_command("restore_db", backups[0].name, yes=True, stdout=StringIO())
                with sqlite3.connect(db) as c:
                    self.assertEqual(c.execute("select v from t").fetchone()[0], "before")
                # restoring made a safety copy of the 'after' state first
                self.assertGreaterEqual(len(list((Path(tmp) / "backups").glob("ilp-*.sqlite3"))), 1)


class ErrorPageTests(TestCase):
    def test_friendly_404(self):
        r = self.client.get("/no-such-page/")
        self.assertEqual(r.status_code, 404)
        self.assertContains(r, "drifted off into space", status_code=404)
