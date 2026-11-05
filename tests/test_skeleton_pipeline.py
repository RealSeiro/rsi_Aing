"""첫 줄기 통합 검사(FR7.1의 파일 연결, NFR1.5) — 판단 모델 자리에 결정적 대역을 끼운다.

세계(아주 짧은 스텝) → 과제 → 구멍 검사 → C 학습(대역) → 구멍 검사 → 예측(대역) → 판정까지
파일이 이어지는지 본다. 실제 첫 줄기(`scripts/skeleton.py`)는 이 대역을 쓰지 않는다.
실행: .venv/Scripts/python -m unittest tests.test_skeleton_pipeline -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from rsi.paths import REPO_ROOT, RunPaths
from rsi.run_meta import RunMetaRecorder

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import skeleton  # noqa: E402


class StandInJudge:
    """입력과 상관없이 정해진 답을 내는 판단 모델 대역(검사 전용)."""

    model_name = "stand-in"
    revision = "none"

    def count_tokens(self, text: str) -> int:
        return len(text)

    def generate(self, prompts: list[str], _adapter: Path | None) -> list[str]:
        return ["choice: switch\nconfidence: 0.7" for _ in prompts]

    def train_adapter(self, examples, out_dir: Path, lora: dict, seed: int) -> list[float]:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "adapter_model.safetensors").write_bytes(f"stand-in {seed}".encode())
        return [1.0 / (step + 1) for step in range(lora["steps"])]


def tiny_config(data_path: Path) -> dict:
    cfg = json.loads((REPO_ROOT / "configs/skeleton.json").read_text(encoding="utf-8"))
    cfg["world"].update(
        data=str(data_path),
        device="cpu",  # 검사는 GPU 없이도 돈다(기본 설정은 cuda)
        threads=2,
        eval_chars=2000,
        budgets={"P": 2, "T": 8},
        base={
            **cfg["world"]["base"],
            "n_layer": 1,
            "n_embd": 16,
            "n_head": 2,
            "block": 16,
            "batch": 4,
        },
        knobs={
            "lr": {"lr_x2": {"lr": 0.006}, "lr_half": {"lr": 0.0015}},
            "width": {"width24": {"n_embd": 24}, "width8": {"n_embd": 8}},
        },
    )
    cfg["tasks"]["context_token_budget"] = 100_000
    cfg["judge"]["lora"]["steps"] = 3
    return cfg


class SkeletonPipelineTests(unittest.TestCase):
    def test_files_flow_from_world_to_verdict_with_stand_in_judge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            data = tmp_path / "text.txt"
            data.write_text("to be or not to be, that is the question. " * 300, encoding="utf-8")
            run_dir = tmp_path / "run"
            run_dir.mkdir()
            recorder = RunMetaRecorder(run_dir, 900)
            recorder.start_clock()
            lines: list[str] = []
            table = skeleton.run_pipeline(
                tiny_config(data), run_dir, StandInJudge(), recorder, lines.append
            )
            meta = recorder.finish("ok", filled=skeleton.table_filled(table))
            paths = RunPaths(run_dir)
            produced = [
                paths.world,
                paths.train_inputs,
                paths.eval_answers,
                paths.case_list,
                paths.check_report,
                paths.adapter_record,
                paths.predictions,
                paths.verdict_json,
                paths.verdict_md,
                paths.run_meta,
            ]
            missing = [p.name for p in produced if not p.exists()]
            reports = json.loads(paths.check_report.read_text(encoding="utf-8"))["reports"]
            predictions = paths.predictions.read_text(encoding="utf-8").splitlines()
        self.assertEqual(missing, [])
        self.assertEqual([r["stage"] for r in reports], ["tasks", "adapter"])
        self.assertTrue(all(r["ok"] for r in reports))
        self.assertEqual(sum(len(r["results"]) for r in reports), 4)  # 구멍 검사 4개 모두 돌았다
        self.assertEqual(len(predictions), 12 * 5)  # 평가 과제 12개 × (A, B, C, 기준선 2개)
        self.assertTrue(skeleton.table_filled(table))
        self.assertEqual((meta["status"], meta["success"]), ("ok", True))
        self.assertIn(table["verdict"], ("reverse", "support", "refute", "weak"))
        self.assertTrue(any("[단계] verdict 끝" in line for line in lines))
        # 수정판 2: 진단 칸이 채워지고, 대역의 같은 답은 "입력과 무관한 답"으로 표시된다
        self.assertTrue(table["human_check"]["conditions"]["A"]["input_independent"])
        self.assertEqual(meta["scoring_rule"], "lenient-v1")
        self.assertTrue(meta["world_values_sha256"].startswith("sha256:"))


if __name__ == "__main__":
    unittest.main()
