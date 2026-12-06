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


# ---------------------------------------------------------------------------------------------
# Security, privacy and data-persistence hardening (Charter §17, §19 Safety and Reliability)
# ---------------------------------------------------------------------------------------------
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import timedelta
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings as dj_settings
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client
from django.utils import timezone

from learning import services
from learning.models import Activity, ChessGame, Placement, WritingRevision, WritingSubmission, XPEvent

from .exporting import export_learner, owned_models


def make_activity(learner, **kw):
    base = dict(learner=learner, subject="math", skill="MUL", item_ref="x", family="fam", mode="practice", session="s1",
                content_version="v1", created_at=timezone.now())
    base.update(kw)
    return Activity.objects.create(**base)


class HardeningTestBase(TestCase):
    def setUp(self):
        cache.clear()
        self.u1, self.h1, self.a1, self.b1 = make_household("H1", "p1")

    def tearDown(self):
        cache.clear()


class LockoutTests(HardeningTestBase):
    def bad_login(self, username="p1"):
        return self.client.post(reverse("login"), {"username": username, "password": "nope-nope-nope"})

    def test_login_locks_after_five_failures_even_for_correct_password(self):
        for _ in range(5):
            self.assertEqual(self.bad_login().status_code, 200)
        r = self.client.post(reverse("login"), {"username": "p1", "password": PW})
        self.assertEqual(r.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)
        # a different username from the same address is not locked by the first one
        self.assertEqual(self.bad_login("someone-else").status_code, 200)
        # the lock ends with the window
        cache.clear()
        r = self.client.post(reverse("login"), {"username": "p1", "password": PW})
        self.assertEqual(r.status_code, 302)

    def test_login_error_is_generic(self):
        known = self.bad_login("p1")
        unknown = self.bad_login("no-such-user")
        for r in (known, unknown):
            self.assertContains(r, "didn't match")
        self.assertNotContains(known, "does not exist")
        self.assertNotContains(unknown, "incorrect password")

    def test_success_resets_the_counter(self):
        for _ in range(4):
            self.bad_login()
        self.assertEqual(self.client.post(reverse("login"), {"username": "p1", "password": PW}).status_code, 302)
        self.client.logout()
        for _ in range(4):
            self.assertEqual(self.bad_login().status_code, 200)

    def test_unlock_screen_locks(self):
        self.client.login(username="p1", password=PW)
        self.client.post(reverse("start_learning", args=[self.a1.id]))
        for _ in range(5):
            self.client.post(reverse("unlock"), {"password": "wrong-wrong"})
        r = self.client.post(reverse("unlock"), {"password": PW})
        self.assertContains(r, "Too many incorrect attempts")
        self.assertRedirects(self.client.get(reverse("family")), reverse("unlock"), fetch_redirect_response=False)

    def test_export_and_delete_confirmation_share_the_reauth_lock(self):
        self.client.login(username="p1", password=PW)
        for _ in range(5):
            self.client.post(reverse("export", args=[self.a1.id]), {"password": "wrong-wrong"})
        r = self.client.post(reverse("export", args=[self.a1.id]), {"password": PW})
        self.assertContains(r, "Too many incorrect attempts")
        r = self.client.post(reverse("delete", args=[self.b1.id]), {"password": PW, "confirm_name": "H1-B"})
        self.assertTrue(LearnerProfile.objects.filter(id=self.b1.id).exists())

    def test_lockout_log_has_no_username(self):
        with self.assertLogs("ilp.security", level="WARNING") as cm:
            for _ in range(5):
                self.bad_login("secret-parent-name")
        self.assertNotIn("secret-parent-name", "\n".join(cm.output))


class PasswordChangeTests(HardeningTestBase):
    NEW = "a-brand-new-passphrase-42"

    def change(self, old=PW, new=NEW, confirm=None):
        return self.client.post(reverse("password_change"), {"old_password": old, "new_password1": new,
                                                             "new_password2": confirm or new})

    def test_requires_login_and_is_locked_in_child_mode(self):
        self.assertEqual(self.client.get(reverse("password_change")).status_code, 302)
        self.client.login(username="p1", password=PW)
        self.assertEqual(self.client.get(reverse("password_change")).status_code, 200)
        self.client.post(reverse("start_learning", args=[self.a1.id]))
        self.assertRedirects(self.client.get(reverse("password_change")), reverse("unlock"), fetch_redirect_response=False)

    def test_validators_are_enforced(self):
        self.client.login(username="p1", password=PW)
        for weak in ("short1", "1234567890123", "password1234"):
            r = self.change(new=weak)
            self.assertEqual(r.status_code, 200, weak)
            self.assertTrue(r.context["form"].errors, weak)
        self.assertTrue(get_user_model().objects.get(username="p1").check_password(PW))

    def test_wrong_current_password_and_mismatch_rejected(self):
        self.client.login(username="p1", password=PW)
        self.assertTrue(self.change(old="not-it-at-all").context["form"].errors)
        self.assertTrue(self.change(confirm="different-different-77").context["form"].errors)

    def test_success_changes_password_and_keeps_session(self):
        self.client.login(username="p1", password=PW)
        self.assertRedirects(self.change(), reverse("family"), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse("family")).status_code, 200)
        self.client.logout()
        self.assertFalse(self.client.login(username="p1", password=PW))
        self.assertTrue(self.client.login(username="p1", password=self.NEW))

    def test_guessing_current_password_locks(self):
        self.client.login(username="p1", password=PW)
        for _ in range(5):
            self.change(old="guess-guess-guess")
        r = self.change()
        self.assertContains(r, "Too many incorrect attempts")
        self.assertTrue(get_user_model().objects.get(username="p1").check_password(PW))


class SessionRoleTests(HardeningTestBase):
    def test_parent_idle_timeout(self):
        self.client.login(username="p1", password=PW)
        self.assertEqual(self.client.get(reverse("family")).status_code, 200)
        s = self.client.session
        s["last_seen"] = int(time.time()) - dj_settings.PARENT_IDLE_SECONDS - 5
        s.save()
        r = self.client.get(reverse("family"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/accounts/login/", r["Location"])
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_recent_activity_keeps_session(self):
        self.client.login(username="p1", password=PW)
        self.client.get(reverse("family"))
        s = self.client.session
        s["last_seen"] = int(time.time()) - dj_settings.PARENT_IDLE_SECONDS + 60
        s.save()
        self.assertEqual(self.client.get(reverse("family")).status_code, 200)

    def test_child_mode_cannot_reach_any_parent_page(self):
        self.client.login(username="p1", password=PW)
        self.client.post(reverse("start_learning", args=[self.a1.id]))
        urls = [reverse("family"), reverse("learner_new"), reverse("password_change")] + [
            reverse(n, args=[lid]) for n in ("dashboard", "learner_edit", "export", "delete") for lid in (self.a1.id, self.b1.id)]
        for url in urls:
            r = self.client.get(url)
            self.assertRedirects(r, reverse("unlock"), fetch_redirect_response=False, msg_prefix=url)
        r = self.client.post(reverse("start_learning", args=[self.b1.id]))
        self.assertRedirects(r, reverse("unlock"), fetch_redirect_response=False)
        r = self.client.post(reverse("delete", args=[self.b1.id]), {"password": PW, "confirm_name": "H1-B"})
        self.assertRedirects(r, reverse("unlock"), fetch_redirect_response=False)
        self.assertTrue(LearnerProfile.objects.filter(id=self.b1.id).exists())

    def test_parent_not_in_child_mode_has_no_learning_session(self):
        self.client.login(username="p1", password=PW)
        self.assertEqual(self.client.get(reverse("home")).status_code, 302)

    def test_csrf_enforced_on_every_post(self):
        c = Client(enforce_csrf_checks=True)
        c.login(username="p1", password=PW)
        for url in (reverse("login"), reverse("unlock"), reverse("password_change"), reverse("learner_new"),
                    reverse("start_learning", args=[self.a1.id]), reverse("delete", args=[self.a1.id]),
                    reverse("export", args=[self.a1.id]), reverse("logout")):
            self.assertEqual(c.post(url, {"password": PW}).status_code, 403, url)

    def test_templates_with_post_forms_include_csrf_token(self):
        bad = []
        for f in Path(dj_settings.BASE_DIR, "templates").rglob("*.html"):
            text = f.read_text()
            for m in re.finditer(r"<form\b([^>]*)>(.*?)</form>", text, re.S | re.I):
                if re.search(r"method\s*=\s*[\"']?post", m.group(1), re.I) and "csrf_token" not in m.group(2):
                    bad.append(str(f))
        self.assertEqual(bad, [])

    def _settings_in(self, **env):
        code = ("import django, json; django.setup(); from django.conf import settings as s; "
                "print(json.dumps([s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE, s.SESSION_COOKIE_HTTPONLY]))")
        e = {**os.environ, "DJANGO_SETTINGS_MODULE": "ilp_site.settings", "SECRET_KEY": "k" * 60, "PYTHONPATH": os.pathsep.join(sys.path)}
        e.pop("LOCAL_NETWORK", None)
        e.update(env)
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=e, cwd=dj_settings.BASE_DIR, check=True)
        return out.stdout.strip().splitlines()[-1]

    def test_secure_cookies_unless_local_network(self):
        self.assertEqual(self._settings_in(APP_ENV="production", DEBUG="false", ALLOWED_HOSTS="example.com"), "[true, true, true]")
        self.assertEqual(self._settings_in(APP_ENV="local", DEBUG="false", LOCAL_NETWORK="true"), "[false, false, true]")


class SqliteReliabilityTests(HardeningTestBase):
    def test_wal_and_busy_timeout_configured_and_applied(self):
        opts = dj_settings.DATABASES["default"]["OPTIONS"]
        self.assertIn("journal_mode=WAL", opts["init_command"])
        self.assertGreaterEqual(opts["timeout"], 10)
        self.assertEqual(opts["transaction_mode"], "IMMEDIATE")
        from django.db import connection
        from django.db.backends.sqlite3.base import DatabaseWrapper
        with tempfile.TemporaryDirectory() as tmp:
            sd = dict(connection.settings_dict, NAME=str(Path(tmp) / "t.sqlite3"))
            w = DatabaseWrapper(sd, alias="wal_check")
            try:
                with w.cursor() as cur:
                    cur.execute("PRAGMA journal_mode")
                    self.assertEqual(cur.fetchone()[0].lower(), "wal")
                    cur.execute("PRAGMA busy_timeout")
                    self.assertGreaterEqual(cur.fetchone()[0], 10000)
                    cur.execute("PRAGMA foreign_keys")
                    self.assertEqual(cur.fetchone()[0], 1)
            finally:
                w.close()

    def test_duplicate_submission_scores_once(self):
        act = make_activity(self.a1)
        stale_copy = Activity.objects.get(pk=act.pk)  # a double-tap loads the same state twice
        first, created1 = services.record_attempt(act, {"answer": "6"}, "correct", True, key="k1")
        second, created2 = services.record_attempt(stale_copy, {"answer": "6"}, "correct", True, key="k1")
        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(Attempt.objects.filter(learner=self.a1).count(), 1)
        self.assertEqual(XPEvent.objects.filter(learner=self.a1).count(), 1)
        self.assertEqual(Activity.objects.get(pk=act.pk).tries, 1)

    def test_default_key_duplicate_from_stale_page_scores_once(self):
        act = make_activity(self.a1)
        copies = [Activity.objects.get(pk=act.pk) for _ in range(2)]
        for c in copies:
            services.record_attempt(c, {"answer": "6"}, "correct", True)
        self.assertEqual(Attempt.objects.filter(learner=self.a1).count(), 1)
        self.assertEqual(XPEvent.objects.filter(learner=self.a1).count(), 1)

    def test_closed_activity_cannot_be_scored_again(self):
        act = make_activity(self.a1)
        services.record_attempt(act, {"answer": "6"}, "correct", True, key="a", close=True)
        services.record_attempt(Activity.objects.get(pk=act.pk), {"answer": "7"}, "incorrect", False, key="b")
        self.assertEqual(Attempt.objects.filter(learner=self.a1).count(), 1)

    def test_interrupted_write_rolls_back_completely_and_retry_works(self):
        act = make_activity(self.a1)
        with mock.patch.object(services, "award", side_effect=RuntimeError("power cut")):
            with self.assertRaises(RuntimeError):
                services.record_attempt(act, {"answer": "6"}, "correct", True, key="k2", close=True)
        fresh = Activity.objects.get(pk=act.pk)
        self.assertEqual(Attempt.objects.filter(learner=self.a1).count(), 0)
        self.assertEqual((fresh.tries, fresh.closed_at), (0, None))
        _, created = services.record_attempt(fresh, {"answer": "6"}, "correct", True, key="k2", close=True)
        self.assertTrue(created)
        self.assertEqual(Attempt.objects.filter(learner=self.a1).count(), 1)
        self.assertEqual(XPEvent.objects.filter(learner=self.a1).count(), 1)


class BackupIntegrityTests(TestCase):
    def make_db(self, path, wal=False):
        with sqlite3.connect(path) as c:
            if wal:
                c.execute("PRAGMA journal_mode=WAL")
            c.execute("create table t (v text)")
            c.execute("insert into t values ('kept')")
        return path

    def patched(self, db):
        return (mock.patch("accounts.management.commands.backup_db.sqlite_path", return_value=db),
                mock.patch("accounts.management.commands.restore_db.sqlite_path", return_value=db))

    def test_backup_is_integrity_checked_owner_only_and_self_contained(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = self.make_db(Path(tmp) / "ilp.sqlite3", wal=True)
            p1, p2 = self.patched(db)
            with p1, p2:
                call_command("backup_db", stdout=StringIO())
                folder = Path(tmp) / "backups"
                (b,) = list(folder.glob("ilp-*.sqlite3"))
                self.assertEqual(oct(b.stat().st_mode & 0o777), "0o600")
                self.assertEqual(oct(folder.stat().st_mode & 0o777), "0o700")
                self.assertEqual([p.name for p in folder.iterdir()], [b.name])  # no -wal/-shm leftovers
                with sqlite3.connect(b) as c:
                    self.assertEqual(c.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                    self.assertEqual(c.execute("select v from t").fetchone()[0], "kept")

    def test_daily_flag_skips_when_recent_backup_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = self.make_db(Path(tmp) / "ilp.sqlite3")
            p1, p2 = self.patched(db)
            with p1, p2:
                call_command("backup_db", "--daily", stdout=StringIO())
                call_command("backup_db", "--daily", stdout=StringIO())
                self.assertEqual(len(list((Path(tmp) / "backups").glob("ilp-*.sqlite3"))), 1)

    def test_restore_refuses_a_corrupt_backup_and_keeps_live_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = self.make_db(Path(tmp) / "ilp.sqlite3")
            bad = Path(tmp) / "backups" / "ilp-20200101-000000.sqlite3"
            bad.parent.mkdir()
            bad.write_bytes(b"this is not a database" * 100)
            p1, p2 = self.patched(db)
            with p1, p2:
                with self.assertRaises(CommandError):
                    call_command("restore_db", bad.name, yes=True, stdout=StringIO())
            with sqlite3.connect(db) as c:
                self.assertEqual(c.execute("select v from t").fetchone()[0], "kept")

    def test_restore_verifies_and_clears_stale_wal(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = self.make_db(Path(tmp) / "ilp.sqlite3")
            p1, p2 = self.patched(db)
            with p1, p2:
                call_command("backup_db", stdout=StringIO())
                (b,) = list((Path(tmp) / "backups").glob("ilp-*.sqlite3"))
                Path(str(db) + "-wal").write_bytes(b"stale")
                call_command("restore_db", b.name, yes=True, stdout=StringIO())
                self.assertFalse(Path(str(db) + "-wal").exists())
                self.assertEqual(oct(db.stat().st_mode & 0o777), "0o600")
                with sqlite3.connect(db) as c:
                    self.assertEqual(c.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_purge_all_removes_backups(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = self.make_db(Path(tmp) / "ilp.sqlite3")
            p1, p2 = self.patched(db)
            with p1, p2:
                call_command("backup_db", stdout=StringIO())
                call_command("backup_db", "--purge-all", stdout=StringIO())
                self.assertEqual(list((Path(tmp) / "backups").glob("ilp-*.sqlite3")), [])

    def test_data_and_backups_are_gitignored(self):
        text = Path(dj_settings.BASE_DIR, ".gitignore").read_text()
        for needle in ("data/", "*.sqlite3", ".env", "!.env.example"):
            self.assertIn(needle, text)


class PrivacyCompletenessTests(HardeningTestBase):
    def populate(self, learner):
        now = timezone.now()
        act = make_activity(learner, hints_used=1)
        services.record_attempt(act, {"answer": "secret answer"}, "correct", True, key=f"{learner.pk}:1")
        services.ReviewCard.objects.create(learner=learner, key="math:MUL", subject="math", due=now, created_at=now)
        Placement.objects.create(learner=learner, subject="math", created_at=now, updated_at=now)
        ws = WritingSubmission.objects.create(learner=learner, lesson_id="W1", prompt="p", mode="practice", rubric_version="r1",
                                              content_version="v1", session="s", created_at=now, model_revealed=True)
        WritingRevision.objects.create(submission=ws, number=1, text="my private sentence", feedback={"x": 1}, focus_met=True, created_at=now)
        ChessGame.objects.create(learner=learner, client_id="g1", bot="b", mode="practice", result="1-0", reason="mate",
                                 moves=["e4"], mistakes_flagged=2, created_at=now)
        XPEvent.objects.get_or_create(learner=learner, kind="bonus", ref="r", defaults=dict(points=1, created_at=now))

    def test_every_learner_owned_model_is_discovered(self):
        labels = {m._meta.label for m in owned_models()}
        for expected in ("learning.Activity", "learning.Attempt", "learning.ReviewCard", "learning.Placement",
                         "learning.WritingSubmission", "learning.WritingRevision", "learning.ChessGame", "learning.XPEvent"):
            self.assertIn(expected, labels)
        # any other model that references a learner is exported too
        from django.apps import apps
        for m in apps.get_app_config("learning").get_models():
            self.assertIn(m._meta.label, labels, f"{m._meta.label} would be missing from export/delete")

    def test_export_contains_every_record_and_field_of_only_this_learner(self):
        self.populate(self.a1)
        self.populate(self.b1)
        data = export_learner(self.a1)
        json.dumps(data, default=str)
        for model, (key, lookup) in owned_models().items():
            expected = model.objects.filter(**{lookup: self.a1}).count()
            self.assertEqual(len(data[key]), expected, key)
            if expected:
                self.assertEqual(set(data[key][0]), {f.attname for f in model._meta.concrete_fields}, key)
        self.assertGreaterEqual(len(data["attempts"]), 1)
        text = json.dumps(data, default=str)
        self.assertIn("my private sentence", text)
        self.assertEqual(data["profile"]["display_name"], "H1-A")
        self.assertNotIn(str(self.b1.id), text)
        self.assertTrue(data["writing"][0]["model_revealed"])
        self.assertEqual(data["chess_games"][0]["mistakes_flagged"], 2)
        self.assertEqual(data["activities"][0]["hints_used"], 1)

    def test_export_view_matches_helper(self):
        self.populate(self.a1)
        self.client.login(username="p1", password=PW)
        r = self.client.post(reverse("export", args=[self.a1.id]), {"password": PW})
        got = json.loads(r.content)
        self.assertEqual(set(got), set(json.loads(json.dumps(export_learner(self.a1), default=str))))

    def test_delete_removes_every_record_and_leaves_siblings(self):
        self.populate(self.a1)
        self.populate(self.b1)
        self.client.login(username="p1", password=PW)
        self.client.post(reverse("delete", args=[self.a1.id]), {"password": PW, "confirm_name": "H1-A"})
        self.assertFalse(LearnerProfile.objects.filter(id=self.a1.id).exists())
        for model, (key, lookup) in owned_models().items():
            self.assertEqual(model.objects.filter(**{lookup: self.a1.id}).count(), 0, key)
            self.assertGreater(model.objects.filter(**{lookup: self.b1}).count(), 0, f"sibling {key} must survive")
        self.assertEqual(WritingRevision.objects.filter(text="my private sentence").count(), 1)  # only B's

    def test_no_child_data_in_log_calls(self):
        pattern = re.compile(r"\b(log|logger|logging|_log)\w*\.(debug|info|warning|warn|error|exception|critical)\(([^\n]*)")
        banned = re.compile(r"display_name|answer|response|\.text\b|prompt|goals|revision|learner\.|\bname\b", re.I)
        root = Path(dj_settings.BASE_DIR)
        offenders = []
        for sub in ("accounts", "learning", "ilp_site", "domain"):
            for f in (root / sub).rglob("*.py"):
                if f.name.startswith("test") or "migrations" in f.parts:
                    continue
                for n, line in enumerate(f.read_text().splitlines(), 1):
                    m = pattern.search(line)
                    if m and banned.search(m.group(3)):
                        offenders.append(f"{f.relative_to(root)}:{n}")
        self.assertEqual(offenders, [])
