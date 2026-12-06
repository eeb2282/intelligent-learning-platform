# Deviations, decisions and open blockers (v0.1)

Recorded per Master Charter §0, §18 and §21. None of these silently drops a requirement.

## Governance
| Item | Decision | Authority |
|---|---|---|
| MR02 gates (T10-C/T10-I sequencing, no installs, no Replit, no GitHub writes, sequential department approvals) | Superseded for development. All five academies were built concurrently and integrated into the website before formal core-engine acceptance. | Founder directive, 2026-12-04 |
| Independent testing, privacy, security and financial clearance | **Still mandatory before any real student use.** This build has had author-side testing only and has not been independently reviewed (no Department 08 equivalent). | Founder directive; Charter §19 |

## Engineering
| Charter / spec expectation | What v0.1 does | Why / next step |
|---|---|---|
| Reuse the `ilp_core` engine | Vendored unchanged (23 files, checksums match). Its item validation (`_validate_item_content`), scoring (`math_rules.score`, including number-line path errors), graph and stimulus projection drive the early-number skills. | The `Engine` orchestration class is not used to serve web items. It is bound to the frozen 42-item QA catalogue, hard-coded actors A/B/C, in-memory state and grant expiry 2027-01-31. The web layer re-implements the same policy (fresh families, assisted never credited, 3 clean over 2 sessions, stages 1/3/7/14/30/90) in `domain/mastery.py` and `domain/review.py`, persisted in the database. Next: an adapter that persists `Engine` profiles if strict engine authority is required. |
| Engine runtime pin (Python 3.13.5 / SQLite 3.46.1) | **Checks restored (v0.3):** instead of bypassing the pin, `domain/math/engine_compat.py` checks (1) integrity of every vendored engine file against `SHA256SUMS` plus `verify_frozen`, (2) the runtime (exact pin reported; supported envelope Python 3.10+, SQLite 3.31+), and (3) runs the engine's own 414-test suite on the machine. A Django system check runs these on `runserver`/`migrate`: any failure stops the site from starting. `manage.py check_engine` prints the report; `scripts/test_all.sh` runs it and reports the exact-pin preflight separately. Status on a non-pinned machine is "compatible", never "exact". | The exact pin is a test-lab control (EV07-01) that family laptops cannot match; compatibility is now decided by evidence on the actual machine. |
| PostgreSQL | SQLite by default; PostgreSQL only via an explicit `ILP_DATABASE_URL` (a host-injected `DATABASE_URL` is ignored). | Zero cost for the demo. PostgreSQL parity is untested. |
| Stockfish-strength play | Original JavaScript engine (alpha-beta search to depth 4 plus quiescence). Rules are verified by perft on 5 standard positions. | No GPL distribution and no downloads; strength is club-beginner level, not "strong engine". Stockfish.js (WASM, GPL) can be added later behind the same interface after a licence review. |
| Verified Read-to-Me audio | Browser `speechSynthesis` (on-device voice). Rate control, replay and tap-to-hear. Word highlighting only from real boundary events. | No free, verified MSA audio is available offline. Voice quality and diacritic handling vary by device and are unverified. Next: pre-recorded audio checked by a native MSA reviewer. |
| Verified content and curriculum mapping | All content is original and labelled *unreviewed*. Maths keys are computed; reading evidence indices and chess solutions are machine-checked; Arabic passes an automated diacritics lint. | Qualified human review is still required (Arabic MSA teacher, English and maths reviewers). No Jordanian textbook, Cambridge or MOE text is copied (rights not granted per D02). |
| Content volume | Initial slices only (see README). The maths early-number bank is generated, not the D02 50-item bank. | The D02 items remain quarantined pending review. The M20 skills generate many original items, validated by the engine's content checks. |
| Writing feedback | Deterministic rule checks that report `met`, `not_yet` or `unsure` and give no numeric grade. Arabic writing only checks the target word, length and end punctuation; it does not judge grammar. | Grading reliability against reference samples has not been established (Charter §12). |
| Chess game integrity | Games run in the browser and the server records the reported result and moves. Puzzles are checked on the server against engine-verified answers. | Acceptable for family use. A server-side rules port would be needed for audited assessments. |
| Engagement | XP, milestones and board themes. No streaks, timers or sibling rankings. | Avatar and board themes are the only cosmetics. |

## Open blockers (unchanged by this build)
1. **Hosting cost not proven $0.** D07 estimates about $5–24/month for a published Replit app, and its SQLite file is not durable. Run the demo in the Replit workspace only, and do not publish.
2. **Child-data clearance.** Replit Core under-13 eligibility and data-processing terms are unresolved. `SYNTHETIC_ONLY=true` stays on; profiles are flagged synthetic.
3. **Backups and restore** are not implemented beyond parent JSON export.
4. Accessibility (WCAG 2.2 AA) and performance targets are designed for but not measured.
| Chess engine reliability (v0.4) | Original engine kept (no Stockfish until GPL review). Reliability now evidenced by 23 exact perft positions, a 300-game fuzz test and bot legality/time tests; search lacks repetition detection; bot levels are not Elo ratings. | Licence review pending; evidence replaces the dependency for the local release. |
