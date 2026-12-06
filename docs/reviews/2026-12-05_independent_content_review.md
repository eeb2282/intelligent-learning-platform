# Independent content review: English reading and grammar drills (2026-12-05)

**Reviewer:** a separate automated reviewer agent that did not write the content (Claude, Sonnet model), read-only.
**Not a qualified teacher review.** This is an internal quality check. Arabic content was not covered by this
review (it needs a qualified MSA reviewer). Maths answers are recomputed by automated tests instead.

## Method
- Reading: random sample, `random.seed(7)`, 15 passages per grade (90 of 600). For every question: is the key
  clearly correct from the text; is any distractor also defensible; does the evidence index point at the supporting
  sentence; is the passage age-suitable, culturally suitable (Jordanian Muslim family), factually careful and coherent.
- Grammar drills: random sample, `random.seed(11)`, 25 per grade (150 of 598). Exactly one defensible answer;
  British/International English conventions; explanation correct.

## Results of the sample
- **Wrong answer keys: 0 of 240 sampled items.** Evidence indices correct in every sampled question.
- **No unsuitable content** found in the sample.
- About **6%** of sampled items had fixable issues (ambiguity, US/UK usage, loose facts, quality).

| Grade | Reading issues | Drill issues |
|---|---|---|
| 1 | 0/15 | 3/25 |
| 2 | 0/15 | 0/25 |
| 3 | 1/15 | 1/25 |
| 4 | 0/15 | 0/25 (convention note only) |
| 5 | 3/15 (+1 minor) | 3/25 |
| 6 | 1/15 | 2/25 |

### Findings (all fixed)
| Item | Type | Issue | Fix applied |
|---|---|---|---|
| R5a18 q2 | ambiguous | "What happens after…" had two defensible answers | Prompt now "right after" |
| R5a26 s21 | facts | Muddled water-cycle sentence | Replaced with an accurate sentence (sentence count kept) |
| R5a05 s15, q2 | facts | Repeated the myth that touching a fledgling makes the mother reject it | Reworded to "going close may frighten the mother away" |
| R3a34 s3 | facts | "minerals are like vitamins for the plant" | "tiny amounts of nutrients the plant needs" |
| R6b13 | quality/facts | "cheapest way to cross"; title said one day for a three-day diary | "a popular way"; title "Two Continents, Three Days" |
| R5a35 q5 | sequence | Prompt did not match the next event | Rewritten as a literal question |
| All reading | convention | Mixed "Mr." / "Mr" | British style without full stop throughout |
| D1014, D1010 | ambiguous | "fish", "run", "wet" can be other word classes | Replaced with unambiguous words |
| D1087 | ambiguous | "She" defensible for a pet cat | Distractor changed to "We" |
| D5009 | ambiguous | "who" acceptable for pets | Distractor changed |
| D5025 | UK/US | "have gone to Aqaba twice" | Key now "been" |
| D5087 | UK/US | Collective noun explanation ignored British plural use | Explanation extended |
| D6022, D6014, D6015, D6019, D6020, D6023 | UK/US | British indicative also defensible beside the subjunctive | Options changed so only one answer fits |
| D6058, D6060, D6066 | ambiguous | Two connectives fitted | Distractors replaced |
| D3009 | ambiguous | British plural "are" defensible | Distractor replaced |
| D3079, D1062 | quality | Non-word option / typo-like distractor | Replaced |

## Follow-up full review (same day)
Because Grade 5 had the highest issue rate, a second pass reviewed **all 94 Grade 5 bank passages and all 180
Grade 5–6 drills**, plus pattern searches across every grade (animal pronouns, words that are both nouns and verbs,
"have gone/been", subjunctive and collective-noun items, non-word distractors). Additional fixes: R5a22, R5a29,
R5a43 (overclaims softened), R5a21 q2 (partly-true distractor replaced), R5b23 (misattributed phrase about the Nile),
R5b26 (Ibn Battuta claim qualified), D5015, D5033, D5058.

After all fixes: reading bank checker 0 problems (12 modules), drill bank checker 0 problems (6 modules), all tests pass.

## Recommendation
- Grades 1–4 English: spot checks look healthy; a qualified reviewer can sample rather than read everything.
- Grade 5–6 English: reviewed in full by the internal reviewer; still needs a qualified teacher's sample.
- **Arabic: not covered here. Highest priority for a qualified MSA reviewer** (case endings, meaning, curriculum fit).
- Maths explanations and misconception messages: a qualified maths reviewer should sample them.
