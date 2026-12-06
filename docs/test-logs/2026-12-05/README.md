# Test execution logs, 2026-12-05

Run on a clean checkout of the commit named in the first line of each log (Linux x86_64, Python 3.13, Node 22).
Reproduce on any machine with `bash scripts/test_all.sh` (plus `python3 manage.py check --deploy` with production
environment variables for log 07).

| Log | What it runs | Result |
|---|---|---|
| 01_domain_tests.log | 187 framework-free tests: maths generators (answers recomputed), reading/writing/Arabic content, Arabic diacritics lint, curriculum structure, chess curriculum, engine compatibility | 187 passed |
| 02_chess_engine_tests.log | Perft on 5 standard positions; 22 rules tests | passed |
| 03_chess_content_verifier.log | Engine solves every lesson and puzzle; accepted answers computed | 45 lessons, 180 puzzles verified |
| 04_django_web_tests.log | 85 website tests: isolation, security, lockout, export/delete, idempotency, mastery, every page for every learner | 85 passed |
| 05_engine_compatibility.log | ilp_core v0.1.3 integrity, runtime and its own 414-test suite | compatible (exact pin not matched on this machine) |
| 06_content_checkers.log | Reading bank (600 passages), drill bank (598 drills), curriculum references | 0 problems |
| 07_deploy_check.log | Django production checklist | 2 warnings (HSTS subdomains/preload), deliberate for a local release; see docs/SECURITY_PRIVACY.md |

Builds in progress for 11 December (placement, writing feedback, chess coaching, Arabic Read-to-Me) will get a new
dated log folder when merged.
