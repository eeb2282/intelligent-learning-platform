"""Compose focused, actionable feedback from analyzer observations.

* At most two strengths ("what works"), taken from the lesson focus first.
* Exactly one next step, from the lesson focus only (the charter asks us not to
  overwhelm the child with unrelated corrections).
* ``unsure`` checks are reported honestly and never counted as met.
* No numeric grade; the stored rubric is per-dimension status + evidence.
* Sentence-level annotations, named creative strengths, ONE technique with an
  example on a different topic, and five separately tracked writing dimensions
  come from ``sentences.py`` (deterministic, offline, never rewrites the text).
"""
from dataclasses import dataclass, field

from . import analyzer
from . import level as L
from . import sentences as S
from .lessons import CONVENTIONS, RUBRIC_VERSION

MAX_CHARS = 6000  # room for multi-paragraph essays on the advanced track


@dataclass
class Feedback:
    works: list = field(default_factory=list)
    next_step: str | None = None
    goal: str | None = None
    unsure: list = field(default_factory=list)
    dimensions: dict = field(default_factory=dict)
    focus_met: bool = False
    rubric: str = RUBRIC_VERSION
    # Sentence-level layer (sentences.py). All plain JSON so it is stored with the revision.
    sentences: list = field(default_factory=list)      # the child's own sentences + short notes beside them
    text_notes: list = field(default_factory=list)     # whole-text observations (length variety, was/were)
    strengths: list = field(default_factory=list)      # named creative strengths with evidence
    technique: dict | None = None                      # ONE technique for the next step, example on another topic
    tracking: dict = field(default_factory=dict)       # five writing dimensions, counts + met/not_yet/unsure
    comparison: list = field(default_factory=list)     # filled by the view when this is a revision
    level: dict | None = None                          # level.py estimate (or "write more" under 100 words)


PRAISE = {
    "capital_start": "Your sentence starts with a capital letter.",
    "end_punctuation": "You ended with the right punctuation mark.",
    "complete_sentence": "It's a complete sentence: it says who and what happens ({ev}).",
    "sentence_boundaries": "Your sentence boundaries are clear.",
    "detail_where_when": "You added where/when detail ({ev}), so we can picture it.",
    "precise_verbs": "Strong verb choice: '{ev}' shows exactly what happens.",
    "sensory_detail": "Nice sensory detail: '{ev}' helps us imagine the scene.",
    "simile": "Your simile '{ev}' creates a clear picture.",
    "combined_sentence": "You joined the ideas with '{ev}', which shows how they connect.",
    "show_not_tell": "You showed the feeling through action ({ev}) instead of naming it.",
    "varied_openings": "Each sentence starts differently ({ev}), which gives your writing rhythm.",
    "transitions": "Your transitions ({ev}) guide the reader.",
    "paragraph_shape": "Your paragraph has a good shape ({ev}).",
}
GOALS = {
    "capital_start": "Goal: capital letter at the start (and for 'I').",
    "end_punctuation": "Goal: finish with . ! or ?",
    "complete_sentence": "Goal: one sentence with who + action word.",
    "sentence_boundaries": "Goal: split the long sentence into two clear ones.",
    "detail_where_when": "Goal: add one 'where' or 'when' phrase.",
    "precise_verbs": "Goal: swap one general verb for a precise one.",
    "sensory_detail": "Goal: add one sound, smell, touch or taste detail.",
    "simile": "Goal: add a comparison with 'like' or 'as ... as'.",
    "combined_sentence": "Goal: one sentence, one joining word.",
    "show_not_tell": "Goal: remove the feeling word and add an action that shows it.",
    "varied_openings": "Goal: change the first word of one repeated opening.",
    "transitions": "Goal: link two ideas with a transition word.",
    "paragraph_shape": "Goal: topic sentence, 2-3 details, closing sentence.",
}

# Wording for checks added in content 0.3 lives next to the checks; existing entries win.
for _k, _v in analyzer.PRAISE_EXTRA.items():
    PRAISE.setdefault(_k, _v)
for _k, _v in analyzer.GOALS_EXTRA.items():
    GOALS.setdefault(_k, _v)


# Dimension rows are mirrored into ``dimensions`` so the existing parent dashboard
# (which lists rev.feedback.dimensions) shows them without a template change.
DIMENSION_KEYS = {k: f"Overall: {label}" for k, label in S.DIMENSIONS}
for _k, _label in DIMENSION_KEYS.items():
    analyzer.LABELS.setdefault(_label, _label)


def analyse(lesson, text, prompt=""):
    text = (text or "")[:MAX_CHARS]
    checks = list(lesson["focus"]) + [c for c in CONVENTIONS if c not in lesson["focus"]]
    obs = {}
    for c in checks:
        kw = {}
        if c == "detail_where_when" and lesson.get("base"):
            kw["base"] = lesson["base"]
        if c == "show_not_tell":
            kw["banned"] = lesson.get("banned", ())
        obs[c] = analyzer.run(c, text, **kw)
    fb = Feedback()
    fb.dimensions = {c: {"status": o.status, "evidence": o.evidence} for c, o in obs.items()}
    ordered = list(lesson["focus"]) + [c for c in checks if c not in lesson["focus"]]
    for c in ordered:
        o = obs[c]
        if o.status == "met" and len(fb.works) < 2:
            ev = ", ".join(o.evidence[:2]) if o.evidence else ""
            fb.works.append(PRAISE[c].format(ev=ev).replace(" ()", "").replace("''", ""))
        elif o.status == "unsure":
            fb.unsure.append(f"{analyzer.LABELS[c]}: {o.note} Ask a grown-up to read this part with you if you're not sure.")
    for c in lesson["focus"]:
        if obs[c].status == "not_yet":
            fb.next_step = obs[c].note
            fb.goal = GOALS[c]
            break
    fb.focus_met = all(obs[c].status == "met" for c in lesson["focus"])
    if fb.focus_met and not fb.next_step:
        fb.next_step = "You met today's goal. If you want a challenge, make one more word even more precise."
    if not fb.works:
        fb.works.append("You've made a start, and every writer starts with a draft.")
    _sentence_layer(fb, lesson, text, obs, prompt)
    fb.level = L.estimate(text)
    return fb


def _sentence_layer(fb, lesson, text, obs, prompt):
    ann = S.annotate(text, lesson["focus"])
    fb.sentences = ann["sentences"]
    fb.text_notes = ann["text_notes"]
    fb.strengths = S.strengths(ann["profile"])
    fb.tracking = S.track(ann["profile"])
    for k, row in fb.tracking.items():
        fb.dimensions[DIMENSION_KEYS[k]] = {"status": row["status"], "evidence": row["evidence"]}
    # The technique follows the ONE next step: the first focus check that is not met, else the first focus check.
    target = next((c for c in lesson["focus"] if obs[c].status != "met"), None)
    fb.technique = S.technique(target or lesson["focus"][0], text, prompt)
    if fb.focus_met:
        stretch = _stretch(lesson["focus"][0], ann["profile"])
        if stretch:
            fb.next_step = stretch
        if fb.technique:
            fb.technique["stretch"] = True


def _stretch(check, prof):
    """When today's goal is met, the one next step is a stretch of the SAME skill."""
    if check == "sensory_detail":
        used = sorted(prof["senses"])
        other = [x for x in ("sound", "smell", "touch", "taste", "sight") if x not in used]
        if used and other:
            return f"You met today's goal. Challenge: you used {' and '.join(used)}. Add one {other[0]} detail too."
    if check in ("simile", "figurative"):
        return "You met today's goal. Challenge: make a comparison nobody else would think of, that still makes sense."
    if check == "show_not_tell":
        return "You met today's goal. Challenge: add a second clue, such as what the character says or how their voice sounds."
    if check == "varied_openings":
        return "You met today's goal. Challenge: make one sentence very short (three or four words) for punch."
    if check == "precise_verbs" and prof["weak"]:
        return f"You met today's goal. Challenge: can '{prof['weak'][0]}' become a precise verb too?"
    return None
