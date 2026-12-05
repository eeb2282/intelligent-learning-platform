#!/usr/bin/env bash
# Runs every automated test: domain (pure Python), chess engine (Node), Django web tests, and the
# original ilp_core v0.1.3 suite.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== domain tests";  python3 -B -m unittest discover -s tests_domain -t . -v 2>&1 | tail -3
echo "== chess engine";  node tests_js/perft.test.js && node tests_js/rules.test.js && node scripts/verify_chess_content.js | tail -1
echo "== django tests";  python3 manage.py test accounts learning -v 1
echo "== ilp_core v0.1.3 suite (runtime pin bypassed: see docs/DEVIATIONS.md)"
python3 -B -c "
import sys, os, unittest; os.chdir('engine'); sys.path.insert(0, '.')
from ilp_core.spec import verify_frozen; verify_frozen()
from tests import test_gold, test_remediation, test_reviewer_v2, test_selection_decision
s = unittest.TestSuite()
for m in (test_gold, test_remediation, test_reviewer_v2, test_selection_decision): s.addTests(unittest.defaultTestLoader.loadTestsFromModule(m))
r = unittest.TextTestRunner(verbosity=0).run(s); sys.exit(not r.wasSuccessful())"
