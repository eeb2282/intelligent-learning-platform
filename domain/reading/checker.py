"""Reading answer checking with evidence location and return-to-text feedback.

Practice mode: a wrong answer sends the learner back to the relevant paragraph
(without revealing the answer) and allows a retry; the full explanation is only
shown after a correct answer or after two tries (which marks the item assisted).
Independent/transfer mode: one try, no hints; feedback after submission.
"""
from dataclasses import dataclass

from .content import sentences

MAX_PRACTICE_TRIES = 2


@dataclass(frozen=True)
class ReadingResult:
    status: str  # correct | partial | incorrect | invalid
    message: str
    reread_paragraph: int | None = None  # 1-based paragraph to return to
    show_explanation: bool = False


def evidence_ok(selected, evidence):
    selected, evidence = set(selected), set(evidence)
    return bool(selected & evidence) and len(selected - evidence) <= 1


def check(passage, q, choice, selected_sentences=(), mode="practice", tries_so_far=0):
    try:
        choice = int(choice)
    except (TypeError, ValueError):
        return ReadingResult("invalid", "Choose an answer first.")
    if not 0 <= choice < len(q["options"]):
        return ReadingResult("invalid", "Choose one of the answers.")
    n = len(sentences(passage))
    try:
        selected = {int(s) for s in selected_sentences}
    except (TypeError, ValueError):
        return ReadingResult("invalid", "Something went wrong with the sentence you selected. Please select it again.")
    if any(not 0 <= s < n for s in selected):
        return ReadingResult("invalid", "Please select sentences from the passage.")
    first_para = sentences(passage)[min(q["evidence"])][0] + 1
    correct_choice = choice == q["answer"]
    if q["need_evidence"] and not selected:
        return ReadingResult("invalid", "Tap the sentence in the passage that proves your answer, then check.")
    ev = evidence_ok(selected, q["evidence"]) if q["need_evidence"] else True
    if correct_choice and ev:
        return ReadingResult("correct", "Correct! " + q["explanation"], show_explanation=True)
    last_try = mode != "practice" or tries_so_far + 1 >= MAX_PRACTICE_TRIES
    if correct_choice and not ev:
        msg = (f"Your answer is right. The sentence that proves it is in paragraph {first_para}. Look there again."
               if not last_try else "Your answer is right, but the evidence you chose doesn't prove it. " + q["explanation"])
        return ReadingResult("partial", msg, first_para, show_explanation=last_try)
    if last_try:
        return ReadingResult("incorrect", "Not this time. " + q["explanation"], first_para, show_explanation=True)
    return ReadingResult("incorrect", f"Not quite. Reread paragraph {first_para} and look for the words that answer the question.",
                         first_para)
