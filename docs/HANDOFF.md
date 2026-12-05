# Handoff record: v0.2 (2026-12-05)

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
