"""Create a synthetic demo household with three independent learner profiles.

Usage: python manage.py seed_demo [--username parent] [--password ...]
If no password is given, DEMO_PARENT_PASSWORD is used, otherwise a random one is
generated and printed once. Profiles are pseudonymous and flagged synthetic.
"""
import os
import secrets

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Household, LearnerProfile, ParentMembership

LEARNERS = [
    # display name, avatar, age, grade label, math band, reading band, arabic level (parent estimates, provisional)
    ("Star", "🌟", 11, "Grade 6", "advanced", "C", 3),
    ("River", "🐬", 10, "Grade 5", "core", "B", 3),
    ("Sunny", "🦊", 6, "Grade 1", "early", "A", 1),
]


class Command(BaseCommand):
    help = "Create a synthetic demo household (safe sample data)."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="parent")
        parser.add_argument("--password", default=None)

    @transaction.atomic
    def handle(self, *args, username, password, **opts):
        User = get_user_model()
        password = password or os.environ.get("DEMO_PARENT_PASSWORD")
        generated = False
        if not password:
            password, generated = secrets.token_urlsafe(12), True
        user, created = User.objects.get_or_create(username=username)
        user.set_password(password)
        user.save()
        if created or not hasattr(user, "parent"):
            hh = Household.objects.create(name="Demo Family (synthetic)")
            ParentMembership.objects.create(user=user, household=hh)
        hh = user.parent.household
        for name, avatar, age, grade, mb, rb, al in LEARNERS:
            LearnerProfile.objects.get_or_create(household=hh, display_name=name, defaults=dict(
                avatar=avatar, age=age, school_grade=grade, math_band=mb, reading_band=rb, arabic_level=al, is_synthetic=True))
        self.stdout.write(self.style.SUCCESS(f"Demo household ready. Parent login: {username}"))
        if generated:
            self.stdout.write(f"Generated password (shown once): {password}")
