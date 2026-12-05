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

## Manual walkthrough (2026-12-04, Mac, Safari-engine browser pane; phone 375px, tablet 768px, desktop)
Checked: sign-in, family page, child home, maths concept and number-line items (taps, jump arcs, engine feedback), Arabic text (RTL, harakat, colours, Read-to-Me speaking with the macOS Arabic voice "Majed"), chess game on a phone (moves, coach note, bot reply), reading evidence selection, parent unlock and dashboard.
Fixed from the walkthrough: chess board rows collapsed on empty ranks (mis-taps); maths retry wiped the child's jumps and feedback sat below the inputs; Arabic punctuation detached from words; English banner direction on Arabic pages; "with help" label shown for unassisted practice (now "Practising" / "Demonstrated in practice"); opponent card alignment; reading question now shown before the passage on phones; Read-to-Me highlights the sentence being read (word highlighting is only shown when the browser reports real word boundaries, which macOS did not).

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
