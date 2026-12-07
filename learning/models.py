"""Shared learning records (Charter §18 suggested data model, simplified).

* Activity  : one served item for one learner (server-assigned; key never sent to browser)
* Attempt   : immutable scored response; idempotency key prevents duplicate scores
* ReviewCard: spaced-retrieval state per learner and item/skill
* Placement : provisional per-subject starting point with coverage
* WritingSubmission / WritingRevision: original and every revision with feedback
* ChessGame : finished games (client-played, moves recorded)
* XPEvent   : engagement points, deliberately separate from academic evidence
"""
import uuid

from django.db import models

from accounts.models import LearnerProfile

SUBJECTS = [("math", "Mathematics"), ("reading", "English Reading"), ("writing", "Grammar & Writing"),
            ("arabic", "Arabic"), ("chess", "Chess")]
MODES = [(m, m) for m in ("lesson", "practice", "independent", "review", "delayed", "transfer", "placement")]


class Activity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    learner = models.ForeignKey(LearnerProfile, on_delete=models.CASCADE, related_name="activities")
    subject = models.CharField(max_length=10, choices=SUBJECTS)
    skill = models.CharField(max_length=40)
    item_ref = models.CharField(max_length=80)
    family = models.CharField(max_length=120)
    mode = models.CharField(max_length=12, choices=MODES)
    session = models.CharField(max_length=32)
    hints_used = models.PositiveSmallIntegerField(default=0)
    solution_shown = models.BooleanField(default=False)
    tries = models.PositiveSmallIntegerField(default=0)
    fresh = models.BooleanField(default=True)
    content_version = models.CharField(max_length=40)
    created_at = models.DateTimeField()
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["learner", "subject", "skill"]), models.Index(fields=["learner", "family"])]

    @property
    def assisted(self):
        return self.hints_used > 0 or self.solution_shown


class Attempt(models.Model):
    learner = models.ForeignKey(LearnerProfile, on_delete=models.CASCADE, related_name="attempts")
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="attempts")
    subject = models.CharField(max_length=10, choices=SUBJECTS)
    skill = models.CharField(max_length=40)
    mode = models.CharField(max_length=12, choices=MODES)
    session = models.CharField(max_length=32)
    family = models.CharField(max_length=120)
    response = models.JSONField(default=dict)
    status = models.CharField(max_length=12)  # correct | partial | incorrect | invalid | met | not_yet
    correct = models.BooleanField(default=False)
    assisted = models.BooleanField(default=False)
    fresh = models.BooleanField(default=True)
    misconception = models.CharField(max_length=40, blank=True)
    idempotency_key = models.CharField(max_length=120)
    rule_version = models.CharField(max_length=60, blank=True)
    created_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["learner", "idempotency_key"], name="unique_attempt_per_key")]
        indexes = [models.Index(fields=["learner", "subject", "skill", "created_at"])]


class ReviewCard(models.Model):
    learner = models.ForeignKey(LearnerProfile, on_delete=models.CASCADE, related_name="review_cards")
    key = models.CharField(max_length=120)
    subject = models.CharField(max_length=10, choices=SUBJECTS)
    stage = models.SmallIntegerField(default=-1)
    due = models.DateTimeField()
    lapses = models.PositiveIntegerField(default=0)
    reviews = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["learner", "key"], name="unique_card_per_learner")]


class Placement(models.Model):
    learner = models.ForeignKey(LearnerProfile, on_delete=models.CASCADE, related_name="placements")
    subject = models.CharField(max_length=10, choices=SUBJECTS)
    status = models.CharField(max_length=12, default="in_progress")  # in_progress | provisional | deferred
    level = models.CharField(max_length=20, blank=True)
    items = models.PositiveSmallIntegerField(default=0)
    correct = models.PositiveSmallIntegerField(default=0)
    state = models.JSONField(default=dict)
    coverage = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["learner", "subject"], name="one_placement_per_subject")]


class WritingSubmission(models.Model):
    learner = models.ForeignKey(LearnerProfile, on_delete=models.CASCADE, related_name="writing")
    lesson_id = models.CharField(max_length=10)
    prompt = models.CharField(max_length=300)
    mode = models.CharField(max_length=12, choices=MODES)
    hints_used = models.PositiveSmallIntegerField(default=0)
    model_revealed = models.BooleanField(default=False)
    rubric_version = models.CharField(max_length=40)
    content_version = models.CharField(max_length=40)
    session = models.CharField(max_length=32)
    created_at = models.DateTimeField()


class WritingRevision(models.Model):
    submission = models.ForeignKey(WritingSubmission, on_delete=models.CASCADE, related_name="revisions")
    number = models.PositiveSmallIntegerField()  # 1 = original
    text = models.TextField(max_length=6000)
    feedback = models.JSONField(default=dict)
    focus_met = models.BooleanField(default=False)
    created_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["submission", "number"], name="unique_revision_number")]
        ordering = ["number"]


class ChessGame(models.Model):
    learner = models.ForeignKey(LearnerProfile, on_delete=models.CASCADE, related_name="chess_games")
    client_id = models.CharField(max_length=40)
    bot = models.CharField(max_length=20)
    mode = models.CharField(max_length=12)  # practice | assessment
    coached = models.BooleanField(default=False)
    learner_color = models.CharField(max_length=1, default="w")
    result = models.CharField(max_length=8)
    reason = models.CharField(max_length=40)
    moves = models.JSONField(default=list)
    mistakes_flagged = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["learner", "client_id"], name="unique_game_per_client_id")]


class XPEvent(models.Model):
    learner = models.ForeignKey(LearnerProfile, on_delete=models.CASCADE, related_name="xp_events")
    kind = models.CharField(max_length=30)
    points = models.PositiveSmallIntegerField()
    ref = models.CharField(max_length=120)
    created_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["learner", "kind", "ref"], name="xp_once_per_ref")]
