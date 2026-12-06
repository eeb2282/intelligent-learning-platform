# Test execution logs, 2026-12-06

Run on a clean checkout of the commit named in the first line of each log (Linux x86_64, Python 3.13, Node 22).
Reproduce on any machine with `bash scripts/test_all.sh` (plus `python3 manage.py check --deploy` with production
environment variables for log 07).

| Log | What it runs | Result |
|---|---|---|
| 01_domain_tests.log | 206 framework-free tests: maths generators (answers recomputed), reading/writing/Arabic content, Arabic diacritics lint, curriculum structure, chess curriculum, engine compatibility | 206 passed |
| 02_javascript_tests.log | Chess: perft (5 + 18 positions), 32 rules tests, 300-game fuzz, bots (legality, time, tactics), 7 coach tests, 5 worker tests; Arabic Read-to-Me: 17 tests | all passed |
| 03_chess_content_verifier.log | Engine solves every lesson and puzzle; accepted answers computed | 45 lessons, 180 puzzles verified |
| 04_django_web_tests.log | 115 website tests: isolation, security, lockout, export/delete, idempotency, mastery, placement, test-out, writing feedback, chess coach, Read-to-Me, every page for every learner | 115 passed |
| 05_engine_compatibility.log | ilp_core v0.1.3 integrity, runtime and its own 414-test suite | compatible (exact pin not matched on this machine) |
| 06_content_checkers.log | Reading bank (600 passages), drill bank (598 drills), curriculum references | 0 problems |
| 07_deploy_check.log | Django production checklist | 2 warnings (HSTS subdomains/preload), deliberate for a local release; see docs/SECURITY_PRIVACY.md |

