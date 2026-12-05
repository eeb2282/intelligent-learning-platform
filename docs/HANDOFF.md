# Handoff record: v0.1 (2026-12-04)

## Built
Everything listed in the README "What it does" table, plus setup/run/test scripts and the Replit adapter.

## Tested (actually executed, author-side only)
| Suite | Result | Where |
|---|---|---|
| Domain unit tests (maths, reading, writing, Arabic, mastery, review) | 60/60 pass | `tests_domain/` |
| Chess perft (5 reference positions incl. Kiwipete) | pass | `tests_js/perft.test.js` |
| Chess rules, bots, coach | 22/22 pass | `tests_js/rules.test.js` |
| Chess content verifier (8 lessons, 11 puzzles) | pass | `scripts/verify_chess_content.js` |
| ilp_core v0.1.3 original suite | 414 run, 411 pass, 3 known skips | `engine/` |
| Arabic diacritics lint over all learner-facing Arabic strings | 0 problems, ≥90% vowelling coverage | `tests_domain/test_arabic.py` |
| Django web tests (isolation, child mode, security headers, idempotency, mastery, review, reading, writing, Arabic, chess, placement, dashboard, export/delete, every page renders for every learner) | 39/39 pass on Django 5.2.20 / Python 3.10 | `accounts/tests.py`, `learning/tests.py` |

## First-run fixes (2026-12-04)
- Arabic package name clash (`text` module shadowed the `text()` helper) broke the Arabic text page: renamed to `get_text()`.
- Two tests compared un-escaped apostrophes with correctly escaped HTML: tests fixed.
- Initial migrations generated and committed.

## Not tested at all
Visual rendering in a real browser on phones, tablets and desktops (pages are verified to render server-side, not yet looked at); screen readers; the Read-to-Me voice on actual devices; PostgreSQL; concurrency under a real server; performance (p95 targets); backup/restore; Replit hosting.

## Verified vs unverified
- Verified by machine: maths answer keys (computed), engine-scored M20 items, reading evidence indices, chess solutions, chess move legality, Arabic diacritics mechanics.
- Unverified: educational quality, curriculum alignment, Arabic case endings and meaning, English passage difficulty bands, writing-feedback accuracy, misconception explanations. **All require qualified review.**

## Next steps (in order)
1. Enable installs (or use the Mac), run `scripts/setup.sh` and `scripts/test_all.sh`, fix failures, commit migrations.
2. Manual walkthrough on a phone, a tablet and a computer.
3. Expand content per academy; arrange qualified Arabic/English/maths review.
4. Independent test pass, then privacy/hosting/cost clearance before any real child data.
