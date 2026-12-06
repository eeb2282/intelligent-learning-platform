"""Maths engine compatibility checks (domain/math/engine_compat.py)."""
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import domain  # noqa: F401
from domain.math import engine_compat as ec


class EngineCompatTests(unittest.TestCase):
    def test_vendored_engine_is_intact(self):
        self.assertEqual(ec.integrity(), [])

    def test_runtime_is_supported_and_pin_is_reported(self):
        rt = ec.runtime()
        self.assertTrue(rt["supported"])
        self.assertEqual(rt["pin"]["python"], "3.13.5")
        self.assertIn("exact_pin", rt)

    def test_tampering_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "engine"
            shutil.copytree(ec.ENGINE_DIR, copy, ignore=shutil.ignore_patterns("__pycache__"))
            (copy / "ilp_core" / "math_rules.py").write_text("# changed\n", encoding="utf-8")
            (copy / "ilp_core" / "extra.py").write_text("x = 1\n", encoding="utf-8")
            with mock.patch.object(ec, "ENGINE_DIR", copy):
                problems = ec.integrity()
        self.assertTrue(any("checksum mismatch: ilp_core/math_rules.py" in p for p in problems), problems)
        self.assertTrue(any("unlisted file in engine: ilp_core/extra.py" in p for p in problems), problems)

    def test_unsupported_runtime_is_incompatible(self):
        with mock.patch.object(ec.sys, "version", "3.8.0 (fake)"):
            rep = ec.report(run_functional=False)
        self.assertEqual(rep["status"], "incompatible")

    def test_full_report_passes_here(self):
        rep = ec.report(run_functional=True)
        self.assertIn(rep["status"], ("exact", "compatible"), rep)
        self.assertGreaterEqual(rep["functional"]["ran"], 400)
