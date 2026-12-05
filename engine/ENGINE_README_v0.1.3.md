# ILP T10-C v0.1.3 — F08-26 bounded selection decision remediation
D06 | MR02-C12 / MR02-C09 | 2026-12-04 | Author-side evidence only; independent ACCEPT pending.

## Scope and source
D08 sanitized disposition (included) BLOCKs exact-output conformance, not a demonstrated high/critical safety failure. D03 public-only probe archive (included) records 21 read-only operations across S0/R1/R2, all unchanged state; legacy select returns None on exposed or empty K, route returns intent, serve separately rejects. Neither existing function provides the required read-only reason. Input and prior source archive SHA-256s independently verified; v0.1.2 engine SHA f8c8f12799d4d56d51b10917edd343ca49a6791635461032b3ab1624ab1214f2. No restricted corpus, oracle or concealed case identities accessed. Original archives v0.1.0–v0.1.2 remain unchanged. Prior README and results retained in evidence; consult v0.1.2_README.md for unchanged reviewer-admission APIs.

## Narrow source change and API
Only substantive engine change is shared `_selection` filtering and new `selection_decision`. Legacy private `select(profile,node,role,candidates,tags=None)` remains ID/None with same filter order, explicit candidate list, role, scope, active release/quarantine, prerequisite and family exposure rules. New interface uses same loop; no wrapper guessing from None and no call to serve. Version metadata and test runner updated; one new test module. No other engine operations, public loader, policy, projection, reviewer interfaces, graph or scheduling altered.

```python
from run_tests import probe
from tests.harness import setup
from ilp_core.spec import NODES
probe()
e = setup('public-exhaustion-demo', 'R2', ('B01',), 'ADD', history=('B06',))
e._seed_exposure('A', 'QA-B06')
assert e.selection_decision('LA', 'A', NODES[3], 'K', ['QA-B01']) == {
    'selected': None, 'reason': 'insufficient_clean_evidence'}
assert e.select('A', NODES[3], 'K', ['QA-B01']) is None
```

`selection_decision(actor,profile,node,role,candidates,tags=None)` is a **private trusted offline** API, not a learner-facing response. Authorize current learner grant and profile before examining query or state; parent/cross-profile/revoked/anonymous denied. No authentication claim; existing trusted host boundary remains. Accept node/role known strings, candidate list/tuple (max 4096, each nonempty string max 128), optional list/tuple of node tags (bounded by declared tag count). Empty list never means all catalog. Only returns `selected` (ID or null) and `reason`; no keys, family, scores, history, asset or other private data. On failure selected is null. Do not serialize private reason/selection into learner views, especially before form seal. Legacy select remains trusted-only, not newly exposed or authorized as public API. Actual delivery is separate and subject to unchanged serve guards.

| Reason | Condition |
|---|---|
| denied | Current actor/profile not authorized for learning (checked first) |
| unavailable | Engine unavailable (new interface check; legacy behavior unchanged) |
| invalid_node / invalid_command | Invalid typed query |
| assessment_in_progress | Existing assigned unsealed form guard |
| selected | First lexicographically ordered eligible explicit candidate |
| missing_prerequisite | Matching active K rows exist, but all fail their relevant prerequisite gate (direct-concept exception preserved) |
| insufficient_clean_evidence | K pool has no selectable clean row: explicit empty pool, no matching active row, or at least one gate-eligible row but none fresh |
| no_matching_candidates | Non-K pool has no matching active row |
| no_eligible_candidates | Non-K matching rows exist but all fail existing eligibility |

Precedence is as listed; selection does not promise a successful serve. New reason choices other than frozen exhaustion label distinguish broad categories without disclosure of individual rejected rows. No fallback, cursor movement, activity creation, exposure, attempts, evidence, receipts, review/trace or other state mutation. No automatic public delivery. Source-level tests use only author-created queries of frozen public items; independent retest must use the unchanged controlled workload and oracle under D08 custody.

## Reproduction and rollback
Use only EV07-01 approved Linux x86_64 Python 3.13.5 SQLite 3.46.1, standard library, one short job at a time, max 100 MiB logical disposable data. No network, dependency installs, credentials, metering, Replit, deployment, real data, persistent server or spending. Stop on incompatibility, resource uncertainty or high/critical defect. Keep original archive immutable; extract to disposable folder; validate ZIP CRC and SHA256SUMS. In extracted root:

```sh
python -B - <<'PY'
from pathlib import Path
import hashlib
for line in Path('SHA256SUMS').read_text().splitlines():
    digest,name=line.split('  ',1)
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
print('package checksums verified')
PY
python -B run_tests.py
```

Runner rechecks EV07-01 (temporary write, commit, reopen, integrity, cleanup) before actual tests, recomputes frozen bindings, runs fail-fast sequentially, and exports exact expected/actual assertions and source hashes. It replaces `evidence/test_results.json`; retain original archive for comparison. For a separate targeted-only run (after environment recheck): `python -B -c 'from run_tests import probe; probe(); import unittest; unittest.main(module="tests.test_selection_decision", verbosity=2, failfast=True)'`. Combined run is the actual recorded execution; separate targeted-only command is a reproduction option, not a second recorded run. Rollback: discard disposable state and extract original v0.1.2 archive SHA `3a570ea266a87685d0808cdd1c0a62775f4cd1a0a532198d260b7d3622d8a6fc` after verification. No production migration. Exact diff: `evidence/v0.1.2_to_v0.1.3.patch`.

## Actual results
One completed combined run: 414 registered, 411 passed, 3 pre-existing B33 variant-inapplicable skips; 9,497/9,497 assertions; zero failures/errors. Public gold 360 passes/7,223 assertions; v0.1.1 21/1,212; v0.1.2 18/468; new F08-26 12/594 (four scenarios across each variant). All 402 prior case check/status records compared exactly equal to v0.1.2, not just matching totals. New tests cover exposed/empty/inactive K, no fallback, clean control and stable sort, alternate clean candidate, quarantine, prerequisite/direct probe, explicit role and tag filters, blocked form, availability, typed validation, denial/revocation and snapshot/count invariance. One test replaces serve with a raising stub to prove decision does not invoke delivery. Environment verified; max logical profile-state representation 19,809 bytes, not RSS or capacity benchmark. No new defects observed in executed scope. Actual timing 3.001124158 seconds for combined runner test execution, not web performance. All eight frozen files and all prior test/harness sources byte-identical. Prior test results preserved. Three frozen bindings matched. Evidence files: `test_results.json`, `v0.1.3_run01_stdout.txt`, `v0.1.3_run01_stderr.txt`, `EV07-01_v0.1.3.json`, `version_integrity_v0.1.3.json`, source patch and input evidence copies. Full source hashes included. Charter unchanged. No independent acceptance claimed. D08 intake and independent restricted retest mandatory, T11 closure/T12/G1-C pending; no T10-I or deployment authorization. No separate account-wide billing audit.
