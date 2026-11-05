"""실행 기록 검사(NFR4.1, NFR5.1, NFR6.1, NFR6.3): 필수 항목, 실패 기록, 시간 초과 표시,
단계 시간 기록, 실행 폴더 덮어쓰지 않음.

실행: .venv/Scripts/python -m unittest tests.test_run_meta -v
"""

from __future__ import annotations

import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from rsi.paths import new_run_dir
from rsi.run_meta import REQUIRED_FIELDS, RunMetaRecorder


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class RunMetaTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.run_dir = Path(self._tmp.name) / "skeleton-20261105-1200"
        self.run_dir.mkdir()
        self.clock = FakeClock()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def saved(self) -> dict:
        return json.loads((self.run_dir / "run_meta.json").read_text(encoding="utf-8"))

    def test_finished_run_has_all_required_fields(self) -> None:
        recorder = RunMetaRecorder(self.run_dir, 900, clock=self.clock)
        recorder.start_clock()
        self.clock.now = 120.0
        recorder.finish("ok", filled=True)
        meta = self.saved()
        missing = [k for k in REQUIRED_FIELDS if k not in meta]
        self.assertEqual(missing, [])
        self.assertEqual(
            (meta["status"], meta["over_budget"], meta["success"]), ("ok", False, True)
        )
        self.assertEqual(meta["total_seconds"], 120.0)
        self.assertIn("torch", meta["packages"])

    def test_failure_is_recorded_with_stage_and_error(self) -> None:
        recorder = RunMetaRecorder(self.run_dir, 900, clock=self.clock)
        recorder.start_clock()
        with self.assertRaises(ValueError):
            with recorder.stage("tasks"):
                raise ValueError("과제 생성 터짐")
        recorder.finish("failed", recorder.current_stage, "ValueError: 과제 생성 터짐")
        meta = self.saved()
        self.assertEqual(meta["status"], "failed")
        self.assertEqual(meta["failed_stage"], "tasks")
        self.assertIn("과제 생성 터짐", meta["error"])
        self.assertFalse(meta["success"])

    def test_over_budget_is_marked_and_not_success(self) -> None:
        recorder = RunMetaRecorder(self.run_dir, 900, clock=self.clock)
        self.clock.now = 50.0  # 받기 시간: 예산 시간에 넣지 않는다
        recorder.start_clock()
        self.clock.now = 50.0 + 901.0
        recorder.finish("ok", filled=True)
        meta = self.saved()
        self.assertTrue(meta["over_budget"])
        self.assertFalse(meta["success"])
        self.assertEqual(meta["status"], "ok")
        self.assertEqual(meta["total_seconds"], 901.0)

    def test_stage_seconds_are_recorded_even_without_log(self) -> None:
        recorder = RunMetaRecorder(self.run_dir, 900, clock=self.clock)
        recorder.start_clock()
        with recorder.stage("world"):
            self.clock.now = 12.5
        recorder.finish("ok", filled=False)  # 판정표가 비면 성공이 아니다
        meta = self.saved()
        self.assertEqual(meta["stage_seconds"], {"world": 12.5})
        self.assertFalse(meta["success"])

    def test_scoring_and_confidence_rules_are_recorded(self) -> None:
        from rsi.judge.predict import scoring_rule_sha256

        recorder = RunMetaRecorder(self.run_dir, 900, clock=self.clock)
        recorder.start_clock()
        recorder.finish("ok", filled=True)
        meta = self.saved()
        self.assertEqual(meta["scoring_rule"], "lenient-v1")
        self.assertEqual(meta["scoring_rule_sha256"], scoring_rule_sha256())
        self.assertEqual(meta["confidence_label_rule"], "measured-pairwise-v1")
        for key in ("gpu", "peak_vram_mb"):
            self.assertIn(key, meta)  # CUDA가 없으면 None, 있으면 이름·VRAM

    def test_cuda_request_without_cuda_stops_instead_of_falling_back(self) -> None:
        from unittest import mock

        from rsi.judge.model import resolve_judge_device
        from rsi.world import runner

        with self.assertRaises(RuntimeError):
            resolve_judge_device("cuda", cuda_available=False)
        self.assertEqual(resolve_judge_device("cuda", cuda_available=True), "cuda")
        self.assertEqual(resolve_judge_device("cpu", cuda_available=False), "cpu")
        with self.assertRaises(ValueError):
            resolve_judge_device("tpu", cuda_available=True)
        with mock.patch.object(runner.torch.cuda, "is_available", return_value=False):
            with self.assertRaises(RuntimeError):
                runner.resolve_device("cuda")

    def test_new_run_dir_never_overwrites(self) -> None:
        root = Path(self._tmp.name) / "experiments"
        now = dt.datetime(2026, 11, 5, 12, 0)
        first = new_run_dir("skeleton", root=root, now=now)
        (first / "run_meta.json").write_text("{}", encoding="utf-8")
        second = new_run_dir("skeleton", root=root, now=now)
        self.assertNotEqual(first, second)
        self.assertEqual(first.name, "skeleton-20261105-1200")
        self.assertEqual(second.name, "skeleton-20261105-1200-2")
        self.assertEqual((first / "run_meta.json").read_text(encoding="utf-8"), "{}")


if __name__ == "__main__":
    unittest.main()
