"""Shared learning services used by every academy.

All writes that score learning happen in one transaction, and every scored
response carries an idempotency key, so a double-tap or a page refresh can never
create a second score (Charter §19 Reliability).
"""
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from domain import mastery, review

from .models import Activity, Attempt, ReviewCard, XPEvent

SUBJECT_ORDER = ("math", "reading", "writing", "arabic", "chess")


def now():
    """Single clock for the app (patched in tests)."""
    return timezone.now()


# ------------------------------------------------------------------ activities
def exposed_families(learner, subject, skill=None):
    qs = Activity.objects.filter(learner=learner, subject=subject)
    if skill:
        qs = qs.filter(skill=skill)
    return set(qs.values_list("family", flat=True))


def open_activity(learner, subject, skill, mode, item_ref=None):
    qs = Activity.objects.filter(learner=learner, subject=subject, skill=skill, mode=mode, closed_at__isnull=True)
    if item_ref:
        qs = qs.filter(item_ref=item_ref)
    return qs.order_by("-created_at").first()


def start_activity(learner, subject, skill, mode, item_ref, family, session, content_version):
    fresh = not Activity.objects.filter(learner=learner, subject=subject, family=family).exists()
    return Activity.objects.create(learner=learner, subject=subject, skill=skill, mode=mode, item_ref=item_ref,
                                   family=family, session=session, fresh=fresh, content_version=content_version,
                                   created_at=now())


def get_activity(learner, activity_id):
    """Activities are always looked up through the learner (no cross-profile access)."""
    try:
        return Activity.objects.get(id=activity_id, learner=learner)
    except (Activity.DoesNotExist, ValueError, TypeError, Exception):
        return None


def record_attempt(activity, response, status, correct, misconception="", key=None, close=False, rule_version=""):
    """Record one scored attempt exactly once. Returns (attempt, created)."""
    key = key or f"{activity.id}:{activity.tries}"
    with transaction.atomic():
        existing = Attempt.objects.filter(learner=activity.learner, idempotency_key=key).first()
        if existing:
            return existing, False
        act = Activity.objects.select_for_update().get(pk=activity.pk)
        if act.closed_at is not None:
            prior = act.attempts.order_by("-created_at").first()
            return prior, False
        try:
            with transaction.atomic():
                attempt = Attempt.objects.create(
                    learner=act.learner, activity=act, subject=act.subject, skill=act.skill, mode=act.mode,
                    session=act.session, family=act.family, response=response, status=status, correct=bool(correct),
                    assisted=act.assisted, fresh=act.fresh and act.tries == 0, misconception=misconception or "",
                    idempotency_key=key, rule_version=rule_version or mastery.RULE_VERSION, created_at=now())
        except IntegrityError:
            return Attempt.objects.get(learner=act.learner, idempotency_key=key), False
        act.tries += 1
        if close:
            act.closed_at = now()
        act.save(update_fields=["tries", "closed_at"])
        activity.tries, activity.closed_at = act.tries, act.closed_at
        if correct and not act.assisted:
            award(act.learner, "correct", 2, str(attempt.pk))
        elif status != "invalid":
            award(act.learner, "attempt", 1, str(attempt.pk))
    return attempt, True


def use_hint(activity):
    with transaction.atomic():
        act = Activity.objects.select_for_update().get(pk=activity.pk)
        act.hints_used += 1
        act.save(update_fields=["hints_used"])
    activity.hints_used = act.hints_used
    return act.hints_used


def show_solution(activity):
    Activity.objects.filter(pk=activity.pk).update(solution_shown=True, closed_at=activity.closed_at or now())
    activity.solution_shown = True
    activity.closed_at = activity.closed_at or now()


def close(activity):
    if activity.closed_at is None:
        activity.closed_at = now()
        Activity.objects.filter(pk=activity.pk, closed_at__isnull=True).update(closed_at=activity.closed_at)


# --------------------------------------------------------------------- mastery
def evidence(learner, subject, skill):
    out = []
    for a in Attempt.objects.filter(learner=learner, subject=subject, skill=skill).exclude(status="invalid").order_by("created_at"):
        out.append(mastery.Evidence(a.created_at, a.mode, a.correct, a.assisted, a.session, a.family, a.fresh))
    return out


def projection(learner, subject, skill):
    introduced = Activity.objects.filter(learner=learner, subject=subject, skill=skill).exists()
    return mastery.project(evidence(learner, subject, skill), introduced=introduced)


def projections(learner, subject, skills):
    """Batch projection for dashboards (one query)."""
    rows = {}
    for a in Attempt.objects.filter(learner=learner, subject=subject).exclude(status="invalid").order_by("created_at"):
        rows.setdefault(a.skill, []).append(mastery.Evidence(a.created_at, a.mode, a.correct, a.assisted, a.session, a.family, a.fresh))
    introduced = set(Activity.objects.filter(learner=learner, subject=subject).values_list("skill", flat=True))
    out = {}
    for s in skills:
        p = mastery.project(rows.get(s, []), introduced=s in introduced)
        p.counts = mastery.summary_counts(rows.get(s, []))
        out[s] = p
    return out


# ---------------------------------------------------------------------- review
def ensure_card(learner, subject, key):
    card, _ = ReviewCard.objects.get_or_create(
        learner=learner, key=key, defaults={"subject": subject, "due": review.new_card(key, now()).due, "created_at": now()})
    return card


def review_result(card, correct, assisted=False):
    c = review.after_recall(review.Card(card.key, card.stage, card.due, card.lapses, card.reviews), now(), correct, assisted)
    ReviewCard.objects.filter(pk=card.pk).update(stage=c.stage, due=c.due, lapses=c.lapses, reviews=c.reviews)
    card.stage, card.due, card.lapses, card.reviews = c.stage, c.due, c.lapses, c.reviews
    award(card.learner, "review", 1, f"{card.key}:{card.reviews}")
    return card


def due_cards(learner):
    cards = list(ReviewCard.objects.filter(learner=learner, due__lte=now()))
    domain_cards = [review.Card(c.key, c.stage, c.due, c.lapses, c.reviews) for c in cards]
    order = [c.key for c in review.due_queue(domain_cards, now())]
    by_key = {c.key: c for c in cards}
    return [by_key[k] for k in order]


# ------------------------------------------------------------------ engagement
def award(learner, kind, points, ref):
    try:
        with transaction.atomic():
            XPEvent.objects.create(learner=learner, kind=kind, points=points, ref=ref[:120], created_at=now())
    except IntegrityError:
        pass


def xp_total(learner):
    return sum(XPEvent.objects.filter(learner=learner).values_list("points", flat=True))


def recent_misconceptions(learner, days=30):
    since = now() - timedelta(days=days)
    counts = {}
    for code, subject in Attempt.objects.filter(learner=learner, created_at__gte=since).exclude(misconception="").values_list("misconception", "subject"):
        counts[(subject, code)] = counts.get((subject, code), 0) + 1
    return sorted(counts.items(), key=lambda kv: -kv[1])
