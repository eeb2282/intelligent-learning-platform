# Curriculum build contract (v0.3)

Scope: a complete **Grade 1 to Grade 6** curriculum (ages 6 to 12) for all five academies.
The family's learners are 6, 10 and 11, so every grade from 1 to 6 must have real, usable content.

## Grade mapping to existing fields
| Grade | Maths band | Reading band | Arabic level |
|---|---|---|---|
| 1, 2 | early | A | 1, 2 |
| 3, 4 | core | B | 3, 4 |
| 5, 6 | advanced | C | 5, 6 |

Arabic levels become 1 to 6 (one per grade). Chess uses six **stages** (1 to 6) instead of grades.

## Unit format (every academy exports `CURRICULUM`)
```python
CURRICULUM = [
    {
        "id": "MA-G3-U02",          # unique: <academy code>-G<grade>-U<nn>  (chess: CH-S<stage>-U<nn>)
        "grade": 3,                 # 1..6 (chess: stage 1..6)
        "strand": "Fractions",      # short strand name, used to group units on the map
        "title": "Equivalent fractions",
        "summary": "One child-friendly sentence: what you will learn.",
        "refs": ["skill:FR_EQ", "skill:FR_SIMPLIFY"],   # ordered; what the learner actually does in this unit
    },
    ...
]
```
Academy codes: MA (maths), RE (reading), WR (writing), AR (Arabic), CH (chess).

Ref kinds:
- maths: `skill:<code>`
- reading: `passage:<id>`
- writing: `lesson:<id>`, `drill:<id>` (grammar drills)
- Arabic: `letter:<id>`, `text:<id>`, `vocab:<bare word>`, `grammar:<id>`, `order:<id>`, `write:<id>`
- chess: `lesson:<id>`, `puzzle:<id>`

Rules:
- Every ref must exist. Every content item should appear in at least one unit.
- Units within a grade are in teaching order. Within a unit, refs are in teaching order.
- Existing IDs never change (learners already have attempt records against them).

## Content rules (all academies)
- Original writing only. Do not copy or closely paraphrase textbooks, publishers, websites or known puzzles collections. Jordanian curriculum alignment means matching the **outcomes and sequence**, not the text.
- Suitable for a Jordanian Muslim family: no pork, alcohol, gambling, dating or romance, horror or violence; modest everyday settings; names mix Arabic and international; Jordan settings welcome (Amman, Petra, Aqaba, Wadi Rum, Jerash, Dead Sea, olive harvest, mansaf, etc.).
- Facts must be well established and stated cautiously. No claims about living people.
- Every module sets `STATUS = "unreviewed-original"` (or keeps the existing status constant). Qualified review comes later.
- Answer keys are computed or structurally checked by tests, never trusted by eye alone.
