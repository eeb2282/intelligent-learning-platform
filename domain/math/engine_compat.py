"""Compatibility checks for the vendored ilp_core v0.1.3 engine (restores the checks that were bypassed).

The engine's own preflight (engine/run_tests.py) demands one exact runtime: Linux x86_64, Python 3.13.5,
SQLite 3.46.1 (EV07-01). That environment is a test-lab control: the family's Mac and Windows laptops cannot
match it. Instead of bypassing the check, this module runs three explicit checks and reports the result:

1. integrity  - every vendored engine file is listed in engine/SHA256SUMS and matches its checksum,
                no unlisted code was added to ilp_core/, and the frozen contract copies verify (verify_frozen).
2. runtime    - the observed platform, Python and SQLite versions, whether they match the exact pin, and
                whether they are inside the supported envelope (Python >= 3.10, SQLite >= 3.31).
3. functional - the engine's own author test suite (gold, remediation, reviewer, selection: 414 tests)
                runs and passes on THIS machine.

Status: "exact" (pin matched and all checks pass), "compatible" (outside the exact pin, but integrity and the
full functional suite pass here), or "incompatible" (any failure: the site refuses to start, see learning/apps.py).
No network, no installs, standard library only.
"""
import hashlib
import io
import json
import os
import platform
import sqlite3
import sys
import time
import unittest
from contextlib import redirect_stderr
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[2] / "engine"
PIN = {"platform": "Linux", "arch": "x86_64", "python": "3.13.5", "sqlite": "3.46.1"}
MIN_PYTHON = (3, 10)
MIN_SQLITE = (3, 31)
REPORT_PATH = Path(__file__).resolve().parents[2] / "data" / "engine_compat.json"


def _vtuple(s):
    return tuple(int(x) for x in s.split(".")[:3] if x.isdigit())


def integrity():
    """List of problems (empty = intact)."""
    problems = []
    sums = {}
    for line in (ENGINE_DIR / "SHA256SUMS").read_text().splitlines():
        if line.strip():
            digest, name = line.split(None, 1)
            sums[name.strip()] = digest
    vendored = [p for p in ENGINE_DIR.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                and p.name not in ("SHA256SUMS", "ENGINE_README_v0.1.3.md", "PROVENANCE.md", "run_tests.py")]
    for p in vendored:
        rel = p.relative_to(ENGINE_DIR).as_posix()
        if rel not in sums:
            problems.append(f"unlisted file in engine: {rel}")
        elif hashlib.sha256(p.read_bytes()).hexdigest() != sums[rel]:
            problems.append(f"checksum mismatch: {rel}")
    for required in ("ilp_core/spec.py", "ilp_core/math_rules.py", "ilp_core/projection.py", "frozen/manifest.jsonl"):
        if not (ENGINE_DIR / required).exists():
            problems.append(f"missing engine file: {required}")
    if not problems:
        sys.path.insert(0, str(ENGINE_DIR))
        try:
            from ilp_core.spec import verify_frozen
            verify_frozen(ENGINE_DIR / "frozen")
        except Exception as exc:  # noqa: BLE001 - any failure is a failed check
            problems.append(f"verify_frozen failed: {type(exc).__name__}: {exc}")
    return problems


def runtime():
    observed = {"platform": platform.system(), "arch": platform.machine(),
                "python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version}
    supported = _vtuple(observed["python"]) >= MIN_PYTHON and _vtuple(observed["sqlite"]) >= MIN_SQLITE
    return {"observed": observed, "pin": PIN, "exact_pin": observed == PIN, "supported": supported}


def functional():
    """Run the engine's own author suite here. Returns counts; never raises."""
    started = time.time()
    cwd = os.getcwd()
    sys.path.insert(0, str(ENGINE_DIR))
    try:
        os.chdir(ENGINE_DIR)
        from tests import test_gold, test_remediation, test_reviewer_v2, test_selection_decision
        suite = unittest.TestSuite()
        for m in (test_gold, test_remediation, test_reviewer_v2, test_selection_decision):
            suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(m))
        buf = io.StringIO()
        with redirect_stderr(buf):
            result = unittest.TextTestRunner(stream=buf, verbosity=0).run(suite)
        return {"ran": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
                "skipped": len(result.skipped), "ok": result.wasSuccessful(), "seconds": round(time.time() - started, 2)}
    except Exception as exc:  # noqa: BLE001
        return {"ran": 0, "failures": 0, "errors": 1, "skipped": 0, "ok": False, "error": f"{type(exc).__name__}: {exc}"}
    finally:
        os.chdir(cwd)


def report(run_functional=True):
    problems = integrity()
    rt = runtime()
    fn = functional() if run_functional and not problems else None
    if problems or not rt["supported"] or (fn is not None and not fn["ok"]):
        status = "incompatible"
    elif fn is None:
        status = "unchecked"
    else:
        status = "exact" if rt["exact_pin"] else "compatible"
    return {"engine": "ilp_core v0.1.3", "status": status, "integrity_problems": problems, "runtime": rt,
            "functional": fn, "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


def write_report(rep=None):
    rep = rep or report()
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(rep, indent=2))
    return rep


if __name__ == "__main__":
    r = report()
    print(json.dumps(r, indent=2))
    sys.exit(0 if r["status"] in ("exact", "compatible") else 1)
