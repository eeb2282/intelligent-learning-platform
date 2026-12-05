# Grammar drill bank brief (English, Grades 1-6)

Goal: about 100 grammar and punctuation drills per grade, so every topic has enough fresh items for guided practice,
independent "check myself" rounds (mastery needs 3 correct new items in a row, over 2 sessions) and memory checks a
week later. Write ONE module: `domain/writing/drill_bank/g<grade>.py`. No git. Edit no other file.

Read first: `docs/CURRICULUM_CONTRACT.md` (content rules) and `domain/writing/drills.py` (the `D()` helper and the 60
existing drills: match their style; do not duplicate them).

## Module format
```python
"""Grade N grammar drill bank (original, unreviewed)."""
from ..drills import D

TOPIC_NOTES = {
    "plurals": {"rule": "Add -s to most nouns; add -es after s, x, ch, sh.",
                "examples": ["one fox, two foxes", "one bus, two buses", "one book, two books"]},
}

DRILLS = [
    D("D2001", 2, "plurals", "One box, two ...", ["boxs", "boxes", "boxies"], 1,
      "Words ending in x add -es: box, boxes."),
]

UNITS = [
    {"id": "WR-G2-G01", "grade": 2, "strand": "Grammar", "title": "More than one", "summary": "Spell plurals with -s and -es.",
     "refs": ["drill:D2001", "drill:D2002"]},
]
```
- Ids `D<grade><nnn>` (D2001 ... D2090). About 90 drills, 7 to 9 topics, **at least 10 drills per topic** (aim 11-13),
  ordered easy to hard within each topic.
- Item types to mix: choose the correct word, choose the correctly punctuated sentence, "fix it" (which version is
  right), identify the word class, complete the sentence, odd one out. 3 options for grades 1-2, 3-4 options above.
- Exactly one defensible correct answer (check British/International English conventions; avoid items where
  American and British usage differ). Vary the correct position (none above 40%).
- `explain`: one child-friendly sentence that states the rule, not just "B is right".
- `TOPIC_NOTES`: for every topic, a one-sentence rule and 3 example phrases or sentences (these are shown before
  practice, as the worked examples).
- UNITS: one unit per topic (or two small related topics), ids WR-G<grade>-G01..., strand "Grammar" or "Punctuation",
  every drill in exactly one unit, refs in easy-to-hard order.
- Original, culturally suitable content for a Jordanian Muslim family (names like Omar, Lina, Sami, Noor, Adam, Huda;
  everyday settings; Jordan places welcome).

## Checks
Run `python3 scripts/drill_bank_check.py g<grade>` until it reports 0 problems, then
`python3 -m unittest tests_domain.test_writing`. Write in batches (create the file, then append), so work is saved.
Final report under 100 words: topics with counts, unit count, checker result.
