# Intelligent Learning Platform (ILP)

A family learning website with three independent learner profiles, student and parent dashboards, and five academies: **Mathematics, English Reading, Grammar & Creative Writing, Arabic (MSA), and Chess**. It is built with Django, uses no paid services or external AI, and runs on **synthetic demo data** until privacy and security clearance.

> Status: working demonstration build (v0.1). The content is original and **unreviewed**. Skill thresholds are provisional. See `docs/HANDOFF.md` for what is tested and what is not, and `docs/DEVIATIONS.md` for every departure from the Master Charter.

## What it does

| Area | Implemented |
|---|---|
| Profiles | One parent login per household; independent learner profiles with separate records. Child mode keeps the learner ID server-side, and leaving it needs the parent password. |
| Placement | A brief, skippable, adaptive start check per subject (maths up to 6 items; reading and Arabic up to 6 questions; one writing sample; chess self-report). Always labelled *provisional*. |
| Curriculum | A complete **Grade 1 to 6** scope and sequence for every academy (chess: six stages), with a learning map per academy showing units, ticks and the next unit. Full list: [docs/CURRICULUM.md](docs/CURRICULUM.md) (generated from the content). |
| Mathematics | 104 skills in 75 units: number and place value to millions, written methods, fractions, decimals, percentages, ratio, measurement, time, money in JD, geometry, area and volume, statistics and early algebra. Each skill **generates fresh problems** (at least 30 problem types per mode), with worked examples, 3 hints, step-by-step solutions, misconception detection and 26 kinds of diagram (clocks, rulers, protractors, graphs, grids). |
| Reading | **600 original passages, 100 per grade** (2,841 questions): stories, poems, plays, letters, instructions, biographies, news reports and persuasive texts. Questions require evidence sentences; practice passages give feedback, transfer passages are answered independently. |
| Grammar & writing | 36 writing lessons (6 per grade, 8 practice and 6 independent prompts each, 27 rule-based checks) and **about 100 grammar drills per grade** (598), each topic with a rule and worked examples. |
| Arabic | MSA, right-to-left, fully vowelled. Letters and sounds (28 letters + hamza, harakat lessons, tap-to-hear), 72 texts (12 per level), 456 vocabulary cards, **638 grammar and spelling questions** (about 100 per level, with rules), 43 word-order tasks, 32 writing prompts. Read-to-Me uses the device voice. **No microphone.** |
| Chess | Original rules engine (perft-verified), 4 bots, coach panel, **45 lessons and 180 engine-verified puzzles** in six stages (Pawn to King): rules, mates, tactics, endgames and opening principles. |
| Placement and acceleration | Adaptive start check per subject across Grades 1-6 (2 items per grade, up/down, max 8; provisional with confidence). Gifted learners can test out of units and grammar topics on fresh items, move up early with parent approval, and try untimed maths challenge sets with personal bests. Missed lower-grade prerequisites are recommended first. |
| Local release | `bash scripts/run_lan.sh` serves the site from the Mac to the family's iPhone/iPad on home Wi-Fi only (debug off, private secret key, backup on start). See [docs/DEVICES.md](docs/DEVICES.md). |
| Mastery and levels | Grammar topics (English and Arabic) follow learn → practise with feedback → check myself on **new** items → mastered (3 correct in a row over 2 sessions) → memory check a week later. A unit is complete only when its topics are mastered and its activities done; when every unit of a level is complete the learner moves up a level automatically. |
| Shared | Mastery states (not introduced → transferable) derived from attempt history; spaced review (1, 3, 7, 14, 30, 90 days, bounded queue); idempotent scoring; XP kept separate from mastery; parent export and deletion; one-command backup and restore of all records. |

## Quick start (local or Replit)

Requirements: Python 3.11+ and Node 18+ (Node is used only for the chess tests).

```bash
bash scripts/setup.sh        # installs Django/whitenoise/gunicorn, builds the DB, seeds 3 synthetic profiles
bash scripts/run.sh          # http://localhost:8000  (prints the demo parent password on first seed)
```

On Replit: import this repository, then press **Run**. The app uses its own SQLite file and ignores the `DATABASE_URL` Replit adds automatically (set `ILP_DATABASE_URL` only if you deliberately want PostgreSQL). The `.replit` file calls `scripts/run.sh`. Run `bash scripts/setup.sh` once in the Shell first. Use the Replit workspace (development) for the demo; **do not publish/deploy** until the hosting-cost and child-data questions in `docs/DEVIATIONS.md` are resolved.

**Windows (PowerShell):** install Python 3.12 from python.org (tick "Add python.exe to PATH"), then in the project folder:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File scripts\run.ps1
```
Then open http://localhost:8000 in Edge or Chrome.

**Laptop keyboard shortcuts** (learning pages): <kbd>1</kbd>–<kbd>9</kbd> choose an answer, <kbd>Enter</kbd> check, <kbd>H</kbd> hint, <kbd>N</kbd> next question.

**Fonts:** Nunito and Noto Naskh Arabic (SIL Open Font License) are self-hosted from `static/fonts/` so Mac and Windows render the same; without them the site falls back to system fonts.

**Backups:** every start makes a safety copy in `data/backups/`. Make one any time with `bash scripts/backup.sh` (Windows: `scripts\backup.ps1`). To restore, stop the site, run `python3 manage.py restore_db` to list backups, then `python3 manage.py restore_db <file> --yes`. The newest 14 backups are kept.

Demo login: username `parent`. The password is printed by `seed_demo`, or set `DEMO_PARENT_PASSWORD` before seeding.

## Tests

```bash
bash scripts/test_all.sh
```
Runs: domain tests (pure Python), chess engine perft and rules tests (Node), the chess content verifier, Django web tests (isolation, security headers, idempotency, mastery, review, reading, writing, Arabic, chess, placement, dashboard, export/delete, backup/restore, error pages, every page for every learner), and the original `ilp_core` v0.1.3 suite (414 tests).

## Architecture

```
ilp_site/      Django settings/urls (security headers, no external AI, synthetic-only flag)
accounts/      households, parents, learner profiles, child mode, dashboard, export/delete
learning/      shared records (Activity, Attempt, ReviewCard, Placement, Writing*, ChessGame, XPEvent),
               services (idempotent attempts, mastery projection, review), academy views
domain/        framework-free learning logic + content (math, reading, writing, arabic, chess), unit-tested
engine/        ilp_core v0.1.3, vendored byte-for-byte (checksums in engine/SHA256SUMS)
static/        CSS and same-origin JS (number line, Arabic Read-to-Me, chess engine + board UI)
templates/     server-rendered pages (accessible forms; JS enhances but is not needed for most activities)
scripts/       setup, run, tests, chess content verification
```

Adding a sixth academy means adding a `domain/<subject>/` package, an entry in `learning/catalog.py`, views, and templates. The shared services (attempts, mastery, review, dashboard) work unchanged.

## Privacy and safety defaults
- No microphone, camera or location (enforced by `Permissions-Policy`); no recording APIs in any script (tested).
- No third-party scripts, fonts, analytics or CDNs; CSP is `default-src 'self'`.
- External AI cannot be enabled (the app refuses to start if `EXTERNAL_AI_ENABLED=true`).
- Minimal profile data (nickname, age, grade label, estimates). Server-side authorisation on every record. Parent re-authentication for export, deletion and leaving child mode.
- Logs exclude child answers and writing.

## Licences
Own code: all rights reserved by the project owner (choose a licence before any distribution). Dependencies: Django (BSD-3), whitenoise (MIT), gunicorn (MIT). No Stockfish or other GPL code is included.
