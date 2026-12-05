# Reading bank brief (for passage writers)

Goal: 100 English reading passages per grade, Grades 1 to 6. 36 core passages already exist in
`domain/reading/content.py` (6 per grade). Each grade gets two bank modules of 47 passages:
`domain/reading/bank/g<grade>a.py` and `g<grade>b.py`.

## Rules
- Write ONLY your own module file. No git commands. Do not edit any other file.
- Read `docs/CURRICULUM_CONTRACT.md` (content rules: original writing, suitable for a Jordanian Muslim family,
  no pork/alcohol/romance/horror/violence, careful facts, no claims about living people).
- Read the top of `domain/reading/content.py` for `P()`, `Q()` and `SKILLS`, and look at 2 or 3 existing passages of
  your grade (search for `grade=<n>` and band letter) to match the style.

## Module format
```python
"""Grade N reading bank, part X (original, unreviewed)."""
from ..content import P, Q

PASSAGES = [
    P("R3a01", "Title", "B", "fiction", "topic word", "practice", [
        ["Sentence one.", "Sentence two."],          # paragraph 1
        ["Sentence three.", "Sentence four."],       # paragraph 2
    ], [
        Q("R3a01q1", "literal", "Question?", ["Option", "Option", "Option"], 1, [2],
          "One-sentence explanation of why the answer is right."),
    ], glossary=(("word", "child-friendly meaning"), ("word", "meaning")), grade=3),
]

UNITS = [
    {"id": "RE-G3-A01", "grade": 3, "strand": "Fiction", "title": "Unit title", "summary": "One child-friendly sentence.",
     "refs": ["passage:R3a01", "passage:R3a02"]},
]
```
- Band: grades 1-2 "A", 3-4 "B", 5-6 "C". Ids R<grade><part><nn> (two digits, 01-47). Question ids `<pid>q1`, `q2`...
- Genres allowed: fiction, informational, poem, letter, instructions, biography, persuasive, play, news, fable, myth,
  diary, interview, recipe, review, advertisement, email, speech.
- Roles: about 60% "practice" (feedback and retry), 40% "transfer" (answered independently).
- Length and questions are checked by `scripts/reading_bank_check.py`:

| Grade | Words | Questions | Options | Evidence required |
|---|---|---|---|---|
| 1 | 25-80 | 3-4 | 3 | no (`need_evidence=False`) |
| 2 | 50-130 | 3-5 | 3 | no |
| 3 | 110-220 | 4-5 | 3-4 | yes |
| 4 | 160-300 | 4-6 | 3-4 | yes |
| 5 | 230-400 | 5-6 | 4 | yes |
| 6 | 280-480 | 5-6 | 4 | yes |

- Evidence: global 0-based sentence indices across all paragraphs; they must point at the sentence(s) that prove the
  answer. Every question needs at least one evidence index (even in grades 1-2, where it is used for the reread hint).
- Vary the position of the correct answer (no position used for more than 40% of answers). Distractors must be
  plausible but clearly wrong from the text. Avoid "all of the above" and trick questions.
- Use the full range of SKILLS across the module; higher grades lean on inference, theme, author purpose, structure,
  figurative language, fact/opinion, point of view and compare.
- Glossary: 2-3 words from the passage with child-friendly meanings.
- Titles must be unique across the whole site (the checker compares).
- Units: 6-8 per module, 5-8 passages each, every passage in exactly one unit, in teaching order. Strands:
  "Fiction", "Poetry and figurative language", "Reading for information", "Writer's purpose".
  Unit ids `RE-G<grade>-<PART><nn>` (part letter upper-case), e.g. RE-G3-A01.

## Workflow (so nothing is lost if you are interrupted)
1. Write the module in batches of about 8 passages: create the file with the first batch, then append.
2. After each batch run `python3 scripts/reading_bank_check.py g<grade><part> --show` and read every question beside
   its evidence; fix wrong indices and any problem listed.
3. Add UNITS at the end, run the checker until it reports 0 problems, then run
   `python3 -m unittest tests_domain.test_reading`.
4. Final report: under 120 words: passage count, genres, units, checker result.
