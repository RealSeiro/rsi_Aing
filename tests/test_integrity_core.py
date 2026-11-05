"""IntegrityChecker 본체 검사(ADR-004, NFR1.5): 등록, 실행, 보고서 쓰기, 실패 전달, 빈 등록.

실행: .venv/Scripts/python -m unittest tests.test_integrity_core -v
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from rsi.integrity import Check, Registry, run_checks


def passing(_run_dir: Path) -> list[str]:
    return []


def failing(_run_dir: Path) -> list[str]:
    return ["일부러 심은 문제"]


def crashing(_run_dir: Path) -> list[str]:
    raise RuntimeError("파일을 읽다가 터짐")


class IntegrityCoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.run_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_register_rejects_duplicate_name(self) -> None:
        registry = Registry()
        registry.register(Check("leak", "1", "tasks", passing))
        with self.assertRaises(ValueError):
            registry.register(Check("leak", "1", "tasks", failing))
        self.assertEqual([c.name for c in registry.checks()], ["leak"])

    def test_passing_checks_give_ok_report_for_selected_stage(self) -> None:
        registry = Registry()
        registry.register(Check("a", "1", "tasks", passing))
        registry.register(Check("b", "4b", "adapter", failing))
        report = run_checks(self.run_dir, registry=registry, stage="tasks")
        self.assertTrue(report.ok)
        self.assertEqual([(r.name, r.status) for r in report.results], [("a", "pass")])

    def test_report_is_written_and_appended(self) -> None:
        registry = Registry()
        registry.register(Check("a", "1", "tasks", passing))
        run_checks(self.run_dir, registry=registry, stage="tasks")
        run_checks(self.run_dir, registry=registry, stage="tasks")
        saved = json.loads((self.run_dir / "check_report.json").read_text(encoding="utf-8"))
        self.assertEqual(len(saved["reports"]), 2)
        self.assertEqual(saved["reports"][0]["results"][0]["status"], "pass")
        self.assertTrue(saved["reports"][1]["ok"])

    def test_failure_and_crash_are_reported_not_swallowed(self) -> None:
        registry = Registry()
        registry.register(Check("bad", "2", "tasks", failing))
        registry.register(Check("boom", "2", "tasks", crashing))
        registry.register(Check("good", "1", "tasks", passing))
        report = run_checks(self.run_dir, registry=registry, stage="tasks")
        self.assertFalse(report.ok)
        status = {r.name: r for r in report.results}
        self.assertEqual(status["bad"].status, "fail")
        self.assertIn("일부러 심은 문제", status["bad"].details)
        self.assertEqual(status["boom"].status, "fail")
        self.assertTrue(any("파일을 읽다가 터짐" in d for d in status["boom"].details))
        self.assertEqual(status["good"].status, "pass")
        self.assertEqual(sorted(f.name for f in report.failures()), ["bad", "boom"])

    def test_empty_registry_is_not_ok(self) -> None:
        report = run_checks(self.run_dir, registry=Registry(), stage="tasks")
        self.assertFalse(report.ok)
        self.assertEqual(report.results, [])
        saved = json.loads((self.run_dir / "check_report.json").read_text(encoding="utf-8"))
        self.assertFalse(saved["reports"][0]["ok"])
        self.assertIn("등록된 검사 없음", saved["reports"][0]["note"])


if __name__ == "__main__":
    unittest.main()
