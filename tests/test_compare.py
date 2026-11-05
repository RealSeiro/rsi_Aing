"""실행 비교표 검사(NFR4.10, NFR5.11): 두 실행을 한 표로, 세계 표 해시가 다르면 숨기지 않음,
실패 실행도 포함.

임시 폴더에 가짜 run_meta.json·판정표를 만든다(실제 첫 줄기 결과 아님).
실행: .venv\\Scripts\\python.exe -m unittest tests.test_compare -v
"""

from __future__ import annotations

import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

from rsi.paths import REPO_ROOT
from rsi.schema import write_json

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import compare_skeleton  # noqa: E402


def fake_run(root: Path, name: str, model: str, world_hash: str, verdict: bool = True) -> Path:
    run_dir = root / name
    run_dir.mkdir()
    write_json(
        run_dir / "run_meta.json",
        {
            "model": {"name": model, "revision": "r"},
            "status": "ok" if verdict else "failed",
            "success": verdict,
            "over_budget": False,
            "total_seconds": 61.5,
            "stage_seconds": {"world": 20.0, "predict": 30.0},
            "peak_rss_mb": 2048.0,
            "peak_vram_mb": {"allocated": 1500.0, "reserved": 1800.0},
            "world_values_sha256": world_hash,
            "world_device": "cuda",
            "judge_device": "cuda",
            "judge_dtype": "bfloat16",
            "gpu": {"name": "Stand-in GPU"},
            "scoring_rule": "lenient-v1",
            "scoring_rule_sha256": "sha256:x",
        },
    )
    if verdict:
        conditions = {
            c: {
                "predictions": 12,
                "format_errors": 0,
                "no_confidence": 12 if c == "B" else 0,
                "continue_ratio": 1.0 if c == "A" else 0.5,
                "distinct_answers": 1 if c == "A" else 3,
                "input_independent": c == "A",
            }
            for c in ("A", "B", "C")
        }
        write_json(
            run_dir / "verdict_table.json",
            {
                "verdict_ko": "반박",
                "accuracy": {"A": 0.5, "B": 0.5, "C": 0.5, "baseline1": 0.5, "baseline2": 1.0},
                "human_check": {
                    "conditions": conditions,
                    "ceiling": {"confusing_ratio": 0.0},
                    "low_confidence_train_tasks": 2,
                },
            },
        )
    return run_dir


class CompareTests(unittest.TestCase):
    def test_two_runs_side_by_side_with_same_world(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = fake_run(root, "skeleton-a", "Qwen-0.5B", "sha256:w")
            second = fake_run(root, "skeleton-b", "Qwen-1.5B", "sha256:w")
            text = compare_skeleton.build_comparison([first, second])
        self.assertIn("| 항목 | skeleton-a | skeleton-b |", text)
        self.assertIn("Qwen-0.5B", text)
        self.assertIn("Qwen-1.5B", text)
        self.assertIn("0/12 / 0 / 100.0% / 1 / True", text)  # A: 입력과 무관한 답
        self.assertIn("1500.0 / 1800.0", text)
        self.assertIn("같은 세계·과제에서 판단 모델만 비교했다", text)

    def test_different_world_hash_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runs = [
                fake_run(root, "skeleton-a", "m", "sha256:w1"),
                fake_run(root, "skeleton-b", "m", "sha256:w2"),
            ]
            text = compare_skeleton.build_comparison(runs)
        self.assertIn("세계 표 측정값 해시가 서로 다르다", text)

    def test_failed_run_without_verdict_is_kept_and_missing_meta_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ok = fake_run(root, "skeleton-a", "m", "sha256:w")
            failed = fake_run(root, "skeleton-b", "m", "sha256:w", verdict=False)
            text = compare_skeleton.build_comparison([ok, failed])
            empty = root / "skeleton-c"
            empty.mkdir()
            with self.assertRaises(FileNotFoundError):
                compare_skeleton.build_comparison([ok, empty])
            now = dt.datetime(2026, 11, 5, 18, 0)
            (root / "skeleton-compare-20261105-1800.md").write_text("x", encoding="utf-8")
            second_name = compare_skeleton.output_path(now, root).name
        self.assertIn("failed / False", text)
        self.assertIn("| 판정 | 반박 | 없음 |", text)
        self.assertEqual(second_name, "skeleton-compare-20261105-1800-2.md")


if __name__ == "__main__":
    unittest.main()
