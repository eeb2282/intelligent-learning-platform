"""Curriculum map: every academy's Grade 1-6 units with the learner's own progress."""
from django.http import Http404
from django.shortcuts import render

from accounts.access import learner_required
from domain import curriculum

from ..catalog import ACADEMIES
from ..curriculum_progress import academy_map, maybe_promote

GRADE_WORD = {"chess": "Stage"}


@learner_required
def academy(request, academy):
    if academy not in curriculum.ACADEMIES:
        raise Http404
    m = academy_map(request.learner, academy)
    promoted = maybe_promote(request.learner, academy, m)
    if promoted:
        m = academy_map(request.learner, academy)
    return render(request, "learning/curriculum.html", {
        "academy": academy, "a": ACADEMIES[academy], "map": m, "grade_word": GRADE_WORD.get(academy, "Grade"),
        "stage_names": curriculum.CHESS_STAGES if academy == "chess" else {}, "rtl": academy == "arabic",
        "promoted": promoted})
