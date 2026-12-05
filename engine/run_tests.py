#!/usr/bin/env python3
"""One short standard-library job; exact local environment preflight then author tests."""
import sys,platform,sqlite3,tempfile,pathlib,json,unittest,time,os,hashlib
from collections import Counter
from datetime import datetime,timezone

ROOT=pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def probe():
    observed=(platform.system(),platform.machine(),sys.version.split()[0],sqlite3.sqlite_version)
    if observed!=("Linux","x86_64","3.13.5","3.46.1"):
        raise RuntimeError("STOP: EV07-01 runtime mismatch: "+repr(observed))
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/"probe.db"
        with sqlite3.connect(p) as c:
            c.execute("create table probe (v text)");c.execute("insert into probe values ('synthetic')")
        c.close()
        with sqlite3.connect(p) as c:
            row=c.execute("select v from probe").fetchone()
            integrity=c.execute("pragma integrity_check").fetchone()
        c.close()
    if row!=("synthetic",) or integrity!=("ok",) or p.exists(): raise RuntimeError("STOP: EV07-01 probe failed")
    return {"platform":observed[0],"arch":observed[1],"python":observed[2],"sqlite":observed[3],
            "write_reopen":row[0],"integrity":integrity[0],"cleanup":not p.exists()}
def main():
    os.chdir(ROOT)
    env=probe()
    from ilp_core.spec import verify_frozen
    bindings=verify_frozen()
    from tests import test_gold, test_remediation, test_reviewer_v2, test_selection_decision
    suite=unittest.TestSuite((unittest.defaultTestLoader.loadTestsFromModule(test_gold),
                             unittest.defaultTestLoader.loadTestsFromModule(test_remediation),
                             unittest.defaultTestLoader.loadTestsFromModule(test_reviewer_v2),
                             unittest.defaultTestLoader.loadTestsFromModule(test_selection_decision)))
    start=time.perf_counter()
    result=unittest.TextTestRunner(verbosity=2,failfast=True).run(suite)
    elapsed=time.perf_counter()-start
    all_results=test_gold.RESULTS+test_remediation.RESULTS+test_reviewer_v2.RESULTS+test_selection_decision.RESULTS
    counts=Counter(r["status"] for r in all_results)
    checks=sum(len(x["checks"]) for x in all_results)
    data={"version":"0.1.3","decision":"MR02-C12 / F08-26","kind":"D06 author-side public gold + generic remediation, not independent benchmark",
          "command":"python -B run_tests.py","environment":env,"bindings":bindings,
          "source_sha256":{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.rglob("*.py"))},
          "registered_test_count":len(test_gold.CASES)*len(test_gold.VARIANTS)+len(test_remediation.CASES)*len(test_remediation.VARIANTS)+len(test_reviewer_v2.CASES)*len(test_reviewer_v2.VARIANTS)+len(test_selection_decision.CASES)*len(test_selection_decision.VARIANTS),
          "public_counts":dict(Counter(x["status"] for x in test_gold.RESULTS)),
          "remediation_counts":dict(Counter(x["status"] for x in test_remediation.RESULTS)),
          "reviewer_v2_counts":dict(Counter(x["status"] for x in test_reviewer_v2.RESULTS)),
          "selection_decision_counts":dict(Counter(x["status"] for x in test_selection_decision.RESULTS)),
          "selection_decision_assertions":sum(len(x["checks"]) for x in test_selection_decision.RESULTS),
          "reviewer_v2_assertions":sum(len(x["checks"]) for x in test_reviewer_v2.RESULTS),
          "public_assertions":sum(len(x["checks"]) for x in test_gold.RESULTS),
          "remediation_assertions":sum(len(x["checks"]) for x in test_remediation.RESULTS),
          "tests_run_including_skips":result.testsRun,"counts":dict(counts),"assertions_recorded":checks,
          "assertions_passed":sum(c["pass"] for x in all_results for c in x["checks"]),
          "elapsed_seconds":elapsed,"max_logical_state_bytes":max(test_gold.MAX_LOGICAL,test_remediation.MAX_LOGICAL,test_reviewer_v2.MAX_LOGICAL,test_selection_decision.MAX_LOGICAL),
          "failures":[{"test":str(t),"trace":v} for t,v in result.failures+result.errors],
          "cases":all_results,
          "limitations":["No D08/D03 controlled unseen tests; generic author-created examples only","No website performance measurements","No real authentication, concurrency, database parity, UI, hosting, egress or educational outcome tests","B21–26, B39–40 and QA-X07 deferred","QA-X03 metadata only; no rendering"]}
    (ROOT/"evidence").mkdir(exist_ok=True)
    (ROOT/"evidence"/"test_results.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps({k:v for k,v in data.items() if k not in ("cases","failures")},indent=2))
    return 0 if result.wasSuccessful() else 1
if __name__=="__main__": sys.exit(main())
