"""Household, parent membership and independent learner profiles (Charter §4, §17).

Minimal personal data: a display name (a pseudonym is recommended), age in years,
school grade label and per-subject starting estimates. No date of birth, school,
location, photo or contact details are collected.
"""
import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

AVATARS = ["🦊", "🐢", "🦉", "🐬", "🦁", "🐼", "🚀", "🌟", "🐙", "🦄"]
BANDS = [("early", "Early"), ("core", "Core"), ("advanced", "Advanced")]
READING_BANDS = [("A", "A"), ("B", "B"), ("C", "C")]


class Household(models.Model):
    name = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ParentMembership(models.Model):
    """Links an adult login to exactly one household."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parent")
    household = models.ForeignKey(Household, on_delete=models.CASCADE, related_name="parents")


class LearnerProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.ForeignKey(Household, on_delete=models.CASCADE, related_name="learners")
    display_name = models.CharField(max_length=40, help_text="A nickname is fine. Do not use a full name.")
    avatar = models.CharField(max_length=8, default=AVATARS[0])
    age = models.PositiveSmallIntegerField(validators=[MinValueValidator(4), MaxValueValidator(18)])
    school_grade = models.CharField(max_length=20, blank=True, help_text="School grade label, e.g. 'Grade 5'. Used only as a starting point.")
    # Starting estimates (parent-provided, provisional; refined by placement and lessons)
    math_band = models.CharField(max_length=10, choices=BANDS, default="early")
    reading_band = models.CharField(max_length=1, choices=READING_BANDS, default="A")
    arabic_level = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(6)],
                                                    help_text="Parent estimate of Jordanian Arabic level 1-6, one per school grade (provisional).")
    # Per-academy curriculum starting grade (1-6) set by the quick start check, a curriculum level-up or a
    # parent-approved "move up early". Provisional. Shape: {"math": {"grade": 4, "band": "core", "by": "placement"}}.
    # Maths/reading entries are used only while the matching band field is unchanged (a parent edit wins).
    start_grades = models.JSONField(default=dict, blank=True)
    goals = models.TextField(blank=True, max_length=500)
    show_harakat = models.BooleanField(default=True)
    chess_coach = models.BooleanField(default=True)
    board_theme = models.CharField(max_length=12, default="classic")
    is_synthetic = models.BooleanField(default=True, help_text="Demo/synthetic profile (required until privacy clearance).")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return self.display_name
