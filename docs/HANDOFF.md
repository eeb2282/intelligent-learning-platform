# Handoff record: v0.5 (2026-12-07)

## What changed since v0.4
- Chess: animated SVG board (pieces glide, drag or tap, move hints, sounds with mute, move list replay, optional
  clocks, resign/draw), 8 original opponents unlocked in order, parent dashboard shows opponent names.
- Writing to college level: advanced track Grades 7-12 and College (43 lessons, 420 drills, 36 new checks);
  essays up to 6,000 characters; level-up continues to College.
- Writing level estimate (founder-approved deviation): six-trait estimated level and readability shown separately,
  level-check page, dashboard trend. Estimate only; not validated against human-marked samples.
- Arabic Read-to-Me audio pack (Piper ar_JO voice, built on the Mac; see `docs/DEVICES.md` step 4).

---

## Previous: v0.4 (2026-12-06)

Status: **safe local release candidate for 11 December** (synthetic data, home network only; see `docs/DEVICES.md`).
Requirement status: `docs/CHARTER_COMPLIANCE.md`. Test logs: `docs/test-logs/2026-12-06/`.

## What changed since v0.3
- Maths engine compatibility checks restored: integrity, runtime and the engine's own 414-test suite run at startup
  (`manage.py check_engine`); the site refuses to start on failure.
- Adaptive placement across Grades 1-6 per subject; unit and topic test-out; prerequisite safety; parent-approved
  move-up-early; untimed maths challenge sets with personal bests.
- Writing: sentence-by-sentence notes, creative strengths, one technique per draft, draft comparison, five dimensions.
- Arabic Read-to-Me: best local MSA voice, always vowelled, iOS-safe, honest highlighting fallback, voice-check panel.
- Chess: engine-grounded coaching, take back, post-game review, recurring errors; 6 engine bugs fixed; perft suite,
  fuzz, bot and coach tests; illegal puzzle P2 corrected.
- Security and data: login lockout, parent idle timeout, password change, WAL, verified backup/restore, full export;
  home-network mode (`scripts/run_lan.sh`).

---

## Previous: v0.3 (2026-12-05)

Status: **complete Grade 1-6 curriculum, synthetic-data demonstration.** All content is original and unreviewed by a
qualified teacher. Generated scope and sequence: `docs/CURRICULUM.md`.

## What changed since v0.2
- Grade 1-6 curriculum for all academies (chess: six stages) with learning maps, next-unit suggestions and a parent
  curriculum view. Content contract: `docs/CURRICULUM_CONTRACT.md`.
- Maths: 21 → 104 generator skills (75 units) and 26 diagram types; multiple-choice maths items now checked.
- Reading: 15 → 600 passages (100 per grade, 2,841 questions) in a bank with its own checker (`scripts/reading_bank_check.py`).
- Grammar & writing: 10 → 36 lessons (8 practice + 6 independent prompts each, 27 new checks), 598 grammar drills with
  topic rules and examples (`scripts/drill_bank_check.py`).
- Arabic: levels 1-6; letters and harakat page; 72 texts, 456 words, 638 grammar/spelling items with rules, 43 word-order
  tasks, 32 prompts.
- Chess: 45 lessons, 180 engine-verified puzzles.
- Mastery-gated topic practice (learn → practise → check myself on fresh items → mastered → memory check) and automatic
  level-up when every unit of a level is complete.
- Independent review: a separate reviewer sampled 90 passages and 150 drills (no wrong keys; ~6% fixable issues), then
  Grade 5 reading and Grade 5-6 drills were reviewed in full and fixed.

## Tested (executed)
| Suite | Result |
|---|---|
| Domain tests (maths incl. answer recomputation for every new skill, reading bank checker, writing checks and drills, Arabic diacritics lint and coverage on every string, curriculum structure, chess curriculum) | 182/182 pass |
| Chess verifier (every lesson and puzzle solved by the engine) | 45 lessons, 180 puzzles pass |
| Django web tests (isolation, security, idempotency, every page for every learner incl. every passage, text, puzzle, letter and practice topic, mastery gate, level-up) | 51/51 pass |
| Curriculum structure (`domain.curriculum.validate()`) | 0 problems, every item in a unit |

## Before any real child data (unchanged, and more important now)
1. Qualified review: Arabic (MSA, case endings, diacritics) above all; English passages and drills; maths explanations.
   The automated checks verify structure, answer keys and diacritics mechanics, not educational quality.
2. Independent test pass, including a Windows laptop and a screen reader.
3. Privacy and security review; hosting decision.
4. Demo mode off, strong `SECRET_KEY`, new parent password.

---

## Previous: v0.2 (2026-12-05)

Status: **complete synthetic-data demonstration**. Every feature in the README "What it does" table is built, tested and running on the founder's Mac (localhost) and in the Replit workspace (development server, not published).

## What changed since v0.1
- Visual redesign for children (night-sky theme, academy colour themes, home "planets" with progress rings, cheers, original star mark).
- Laptop focus: keyboard shortcuts (1–9, Enter, H, N), wider laptop layout, Windows PowerShell scripts, self-hosted Nunito and Noto Naskh Arabic fonts (OFL) so Mac and Windows look the same.
- Smarter maths start: skills below the learner's band are assumed known, so an 11-year-old is not sent back to counting.
- Content 0.2: reading 9 → 15 passages, Arabic 6 → 10 texts (three at level 1 for the youngest learner), 30 → 38 vocabulary cards, 8 → 12 word-order tasks, 6 → 8 writing prompts; chess 16 → 24 puzzles with friendly theme names.
- Friendly 404, 403, form-expired and 500 pages.
- Backup and restore: `manage.py backup_db` (also runs automatically on every start) and `manage.py restore_db`.
- Replit fix: the host's own `DATABASE_URL` is ignored; PostgreSQL only with `ILP_DATABASE_URL`.

## Tested (executed)
| Suite | Result |
|---|---|
| Domain unit tests (maths, reading, writing, Arabic incl. diacritics lint, mastery, review) | 60/60 pass |
| Chess perft (5 reference positions) and rules/bots/coach | pass, 22/22 |
| Chess content verifier (every lesson and puzzle solved by the engine; "win" puzzles must gain ≥3 pawns and accept only near-best moves) | 10 lessons, 24 puzzles pass |
| Django web tests (isolation, child mode, security headers, idempotency, mastery, review, all academies, placement, dashboard, export/delete, backup/restore, error pages, every page for every learner incl. every passage, text and puzzle) | 44/44 pass |
| ilp_core v0.1.3 original suite | 414 run, 3 known skips |

## Manual checks (founder's Mac, built-in browser pane)
Phone, tablet and laptop widths; sign-in, child mode and parent unlock; maths number line and feedback; Arabic right-to-left text, diacritics, Read-to-Me with the macOS Arabic voice; chess play and puzzles; reading evidence; keyboard shortcuts; fonts loading from the site itself.

## Not yet tested
Windows laptop in person (scripts written, not run on Windows); screen readers; Read-to-Me voices on Windows; PostgreSQL; load and performance; long-term use over weeks (spaced review intervals are unit-tested, not lived).

## Verified vs unverified
- Verified by machine: maths answer keys, engine-scored early-number items, reading evidence indices, chess solutions and legality, Arabic diacritics mechanics.
- **Unverified (needs qualified review before real use):** educational quality and curriculum fit, Arabic grammar and case endings, English passage difficulty, writing-feedback accuracy, misconception explanations, Arabic texts' factual statements.

## Before any real child data
1. Qualified review of Arabic (MSA, diacritics), English passages and maths explanations.
2. Independent test pass (someone other than the author), including a Windows laptop and a screen reader.
3. Privacy and security review; decide hosting (local laptops only, or a host whose cost and under-13 terms are acceptable).
4. Turn off demo mode (`SYNTHETIC_ONLY=false`), set a strong `SECRET_KEY` and a new parent password.
