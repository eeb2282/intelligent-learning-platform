"""Competency state projection (Charter §15).

State is *derived* from the attempt history every time, never stored as a bare
number, so it can be re-projected when a rule changes and historical attempts are
never overwritten.

PROVISIONAL RULES (documented defaults, not validated thresholds; they follow the
D03/D05 proposals in the hand-off pack):
* independent  = 3 clean independent correct answers on *fresh* item families
                 spread over at least 2 different sessions, with no clean
                 independent error after the run started.
* retained     = independent, then a clean delayed check (>= 7 days after the
                 skill became independent) answered correctly.
* transferable = independent and a clean transfer/novel-context item correct.
* A clean delayed-check error after independence regresses the skill to
  "developing" (review needed); the earlier evidence is kept.
Assisted answers (any hint, worked solution or reveal) never count toward
independent evidence.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta

STATES = (
    "not_introduced",
    "introduced",
    "developing",
    "with_help",
    "independent",
    "retained",
    "transferable",
)
LABELS = {
    "not_introduced": "Not introduced",
    "introduced": "Introduced",
    "developing": "Developing",
    "with_help": "Demonstrated in practice",
    "independent": "Independently demonstrated",
    "retained": "Retained",
    "transferable": "Transferable mastery",
}
RULE_VERSION = "ILP-MASTERY-provisional-1"
REQUIRED_CLEAN = 3
REQUIRED_SESSIONS = 2
DELAY_DAYS = 7

MODES = ("lesson", "practice", "independent", "review", "delayed", "transfer", "placement")


@dataclass(frozen=True)
class Evidence:
    """One scored attempt as the projection sees it."""

    at: datetime
    mode: str
    correct: bool
    assisted: bool
    session: str
    family: str
    fresh: bool = True  # family not seen before this attempt

    @property
    def clean(self):
        return not self.assisted and self.fresh


@dataclass
class Projection:
    state: str = "not_introduced"
    reasons: list = field(default_factory=list)
    clean_correct: int = 0
    sessions: int = 0
    independent_at: datetime | None = None
    rule: str = RULE_VERSION

    @property
    def label(self):
        return LABELS[self.state]


def project(events, introduced=False):
    """Return the competency projection for one learner and one skill."""
    events = sorted(events, key=lambda e: e.at)
    p = Projection()
    if introduced or events:
        p.state = "introduced"
    run = []  # clean independent correct answers in the current run
    retained = transferred = False
    for e in events:
        if e.mode in ("practice", "lesson", "review", "placement"):
            if p.state in ("introduced", "not_introduced"):
                p.state = "developing"
            # Success in supported practice (hints available) shows the skill
            # with help; it is never confirmation of independent mastery.
            if e.correct and p.state == "developing":
                p.state = "with_help"
            continue
        if e.mode == "independent":
            if not e.clean:
                p.reasons.append("assisted or repeated item not counted")
                continue
            if e.correct:
                run.append(e)
            else:
                run = []
                if p.independent_at is None and p.state in ("introduced", "not_introduced"):
                    p.state = "developing"
                p.reasons.append("independent error restarted the confirmation run")
            sessions = {x.session for x in run}
            p.clean_correct, p.sessions = len(run), len(sessions)
            if p.independent_at is None and len(run) >= REQUIRED_CLEAN and len(sessions) >= REQUIRED_SESSIONS:
                p.independent_at = e.at
                p.state = "independent"
            elif p.independent_at is None and p.state in ("introduced", "not_introduced"):
                p.state = "developing"
            continue
        if e.mode == "delayed" and p.independent_at is not None and e.clean:
            if e.at - p.independent_at < timedelta(days=DELAY_DAYS):
                p.reasons.append("delayed check too soon to show retention")
                continue
            if e.correct:
                retained = True
            else:
                retained = transferred = False
                p.independent_at = None
                run = []
                p.state = "developing"
                p.reasons.append("delayed check missed: skill returned to review")
            continue
        if e.mode == "transfer" and p.independent_at is not None and e.clean and e.correct:
            transferred = True
    if p.independent_at is not None:
        p.state = "transferable" if (retained and transferred) else "retained" if retained else "independent"
    return p


def summary_counts(events):
    """Assisted vs independent breakdown for dashboards (no invented percentages)."""
    out = {"independent_correct": 0, "independent_total": 0, "assisted_total": 0, "practice_total": 0}
    for e in events:
        if e.mode in ("independent", "delayed", "transfer") and not e.assisted:
            out["independent_total"] += 1
            out["independent_correct"] += int(e.correct)
        elif e.assisted:
            out["assisted_total"] += 1
        else:
            out["practice_total"] += 1
    return out
