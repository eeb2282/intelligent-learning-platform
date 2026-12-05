"""Shared spaced-retrieval scheduler (Charter §8).

Illustrative stages 1, 3, 7, 14, 30, 90 days (design parameters from the charter
and the D03 proposal, not proven optima). Rules:
* clean correct recall  -> next stage
* correct with help     -> same stage, due again tomorrow
* incorrect             -> back to stage 0 (relearn), due tomorrow, lapse counted
* absence is never penalised; overdue cards simply wait in a bounded queue
* a reveal is only allowed after a recall attempt (enforced by callers through
  ``can_reveal``)
"""
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone

STAGES = (1, 3, 7, 14, 30, 90)
QUEUE_LIMIT = 8  # roughly 3-5 minutes of review for a typical session
POLICY = "ILP-REVIEW-provisional-1"


def _midnight(t):
    return datetime(t.year, t.month, t.day, tzinfo=t.tzinfo or timezone.utc)


@dataclass(frozen=True)
class Card:
    key: str
    stage: int = -1  # -1 = scheduled but never reviewed
    due: datetime | None = None
    lapses: int = 0
    reviews: int = 0


def new_card(key, now):
    return Card(key=key, stage=-1, due=_midnight(now) + timedelta(days=1))


def after_recall(card, now, correct, assisted=False):
    if correct and not assisted:
        stage = min(card.stage + 1, len(STAGES) - 1)
        return replace(card, stage=stage, due=_midnight(now) + timedelta(days=STAGES[stage]), reviews=card.reviews + 1)
    if correct:
        return replace(card, due=_midnight(now) + timedelta(days=1), reviews=card.reviews + 1)
    return replace(card, stage=-1, due=_midnight(now) + timedelta(days=1), lapses=card.lapses + 1, reviews=card.reviews + 1)


def due_queue(cards, now, limit=QUEUE_LIMIT):
    """Most overdue first, bounded so a long absence never floods the learner."""
    due = [c for c in cards if c.due is not None and c.due <= now]
    due.sort(key=lambda c: (c.due, -c.lapses, c.key))
    return due[:limit]


def can_reveal(recall_attempted):
    return bool(recall_attempted)
