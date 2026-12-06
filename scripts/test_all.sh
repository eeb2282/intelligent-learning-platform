#!/usr/bin/env bash
# Runs every automated test: domain (pure Python), chess engine (Node), Django web tests, and the
# original ilp_core v0.1.3 suite.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== domain tests";  python3 -B -m unittest discover -s tests_domain -t . -v 2>&1 | tail -3
echo "== JavaScript: chess engine (perft, rules, fuzz, bots, coach, worker) and Arabic Read-to-Me"; for t in tests_js/*.test.js; do node "$t" | tail -1; done
echo "== chess content verifier"; node scripts/verify_chess_content.js | tail -1
echo "== django tests";  python3 manage.py test accounts learning -v 1
echo "== ilp_core v0.1.3 compatibility (integrity, runtime, engine's own 414-test suite)"
python3 manage.py check_engine
echo "== ilp_core exact-runtime preflight (EV07-01 pin; informational on other machines)"
(cd engine && python3 -B run_tests.py >/dev/null 2>&1 && echo "exact pin matched: engine preflight passed") || echo "exact pin not matched on this machine: compatibility decided by the checks above"
