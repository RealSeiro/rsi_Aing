"""판정표 진단 칸 검사(NFR4.8, NFR4.9).

입력과 무관한 답 표시, "계속" 비율, 헷갈리는 과제 비율·부분집합, 공통 부분집합 브라이어,
진단이 판정 결과를 바꾸지 않음.

손으로 만든 예측 목록을 쓴다(실제 모델·실제 첫 줄기 결과 아님).
실행: .venv\\Scripts\\python.exe -m unittest tests.test_verdict_diagnostics -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from rsi.evaluate.verdict import (
    brier_common_subset,
    ceiling_diagnostics,
    condition_diagnostics,
    decide,
    evaluate_run,
    score_units,
)
from rsi.paths import RunPaths
from rsi.schema import Prediction, TaskAnswer, TaskInput, write_json, write_jsonl


def task(pair: str, twin: str, x: str, y: str) -> TaskInput:
    return TaskInput(
        task_id=f"{pair}-{twin}",
        split_id="far-width",
        role="eval",
        pair_id=pair,
        twin=twin,
        knob="width",
        x_config=x,
        y_config=y,
        x_settings={"n_embd": 64},
        y_settings={"n_embd": 96},
        seeds=[0, 1],
        x_p=[3.0, 3.0],
        y_p=[3.1, 3.1],
        p_steps=75,
        t_steps=300,
    )


# 쌍 p1: 더 나은 쪽 w96(a에서 switch가 정답), 쌍 p2: 더 나은 쪽 base(a에서 continue가 정답)
INPUTS = [
    task("p1", "a", "base", "w96"),
    task("p1", "b", "w96", "base"),
    task("p2", "a", "base", "w96"),
    task("p2", "b", "w96", "base"),
]
ANSWERS = [
    TaskAnswer("p1-a", "switch"),
    TaskAnswer("p1-b", "continue"),
    TaskAnswer("p2-a", "continue"),
    TaskAnswer("p2-b", "switch"),
]


def pred(task_id: str, condition: str, choice: str | None, conf: float | None = None):
    return Prediction(task_id, condition, "", choice, conf, choice is None)


def predictions(b_conf: float | None = 0.6) -> list[Prediction]:
    out = []
    for t in INPUTS:
        out.append(pred(t.task_id, "A", "continue", 0.9))  # A: 입력과 무관한 같은 답
        out.append(pred(t.task_id, "baseline1", "continue"))
    out += [
        pred("p1-a", "B", "switch", b_conf),
        pred("p1-b", "B", "continue", 0.7),
        pred("p2-a", "B", "continue", 0.8),
        pred("p2-b", "B", None),  # 형식 오류
        pred("p1-a", "C", "switch", 0.75),
        pred("p1-b", "C", "continue", 0.75),
        pred("p2-a", "C", "continue", 0.5),
        pred("p2-b", "C", "switch", 1.0),
        # 기준선 ②: p1은 맞힘, p2는 둘 다 틀림(헷갈리는 쌍)
        pred("p1-a", "baseline2", "switch"),
        pred("p1-b", "baseline2", "continue"),
        pred("p2-a", "baseline2", "switch"),
        pred("p2-b", "baseline2", "continue"),
    ]
    return out


class VerdictDiagnosticsTests(unittest.TestCase):
    def test_same_answer_everywhere_is_flagged_input_independent(self) -> None:
        diag = condition_diagnostics(predictions())
        self.assertTrue(diag["A"]["input_independent"])
        self.assertEqual(diag["A"]["distinct_answers"], 1)
        self.assertFalse(diag["C"]["input_independent"])
        self.assertEqual(diag["C"]["distinct_answers"], 4)

    def test_continue_ratio_format_errors_and_missing_confidence(self) -> None:
        diag = condition_diagnostics(predictions(b_conf=None))
        self.assertEqual(diag["A"]["continue_ratio"], 1.0)
        self.assertEqual(diag["B"]["format_errors"], 1)
        self.assertAlmostEqual(diag["B"]["continue_ratio"], 2 / 3)  # 형식 오류는 분모에서 뺌
        self.assertEqual(diag["B"]["no_confidence"], 1)
        self.assertEqual(diag["C"]["continue_ratio"], 0.5)

    def test_confusing_ratio_and_subset_accuracy(self) -> None:
        preds = predictions()
        scores, _ = score_units(INPUTS, ANSWERS, preds)
        ceiling = ceiling_diagnostics(INPUTS, ANSWERS, preds, scores)
        self.assertEqual((ceiling["confusing_tasks"], ceiling["confusing_units"]), (2, 1))
        self.assertEqual(ceiling["confusing_ratio"], 0.5)
        self.assertEqual(ceiling["subset_accuracy"]["baseline2"], 0.0)
        self.assertEqual(ceiling["subset_accuracy"]["C"], 1.0)  # p2: base를 둘 다 고름
        self.assertEqual(ceiling["subset_accuracy"]["B"], 0.0)  # 형식 오류

    def test_empty_confusing_subset_is_written_as_none_word(self) -> None:
        preds = [p for p in predictions() if p.condition != "baseline2"]
        preds += [
            pred(a.task_id, "baseline2", a.answer) for a in ANSWERS
        ]  # 기준선 ②가 모두 맞힘 = 천장
        scores, _ = score_units(INPUTS, ANSWERS, preds)
        ceiling = ceiling_diagnostics(INPUTS, ANSWERS, preds, scores)
        self.assertEqual(ceiling["confusing_ratio"], 0.0)
        self.assertEqual(ceiling["subset_accuracy"]["C"], "없음")

    def test_brier_uses_only_pairs_where_every_llm_condition_gave_confidence(self) -> None:
        brier = brier_common_subset(INPUTS, ANSWERS, predictions())
        self.assertEqual((brier["common_pairs"], brier["total_pairs"]), (1, 2))  # p2는 B 오류
        # p1에서 C: 두 과제 모두 정답 쪽 0.75 → (0.25)^2
        self.assertAlmostEqual(brier["by_condition"]["C"], 0.0625)
        # A: p1-a는 continue 0.9인데 정답 switch → 0.81, p1-b는 맞음 0.9 → 0.01
        self.assertAlmostEqual(brier["by_condition"]["A"], (0.81 + 0.01) / 2)
        none = brier_common_subset(INPUTS, ANSWERS, predictions(b_conf=None))
        self.assertEqual(none["common_pairs"], 0)
        self.assertEqual(none["by_condition"]["C"], "없음")

    def test_diagnostics_do_not_change_the_verdict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = RunPaths(Path(tmp))
            write_jsonl(paths.eval_inputs, [t.to_dict() for t in INPUTS])
            write_jsonl(paths.eval_answers, [a.to_dict() for a in ANSWERS])
            write_jsonl(paths.predictions, [p.to_dict() for p in predictions()])
            cfg = {"bootstrap": 100, "bootstrap_seed": 3}
            without_report = evaluate_run(paths, cfg)
            write_json(paths.task_report, {"low_confidence_train_tasks": 7})
            with_report = evaluate_run(paths, cfg)
            markdown = paths.verdict_md.read_text(encoding="utf-8")
        self.assertEqual(without_report["human_check"]["low_confidence_train_tasks"], "기록 없음")
        self.assertEqual(with_report["human_check"]["low_confidence_train_tasks"], 7)
        for key in ("verdict", "accuracy", "comparisons", "format_errors"):
            self.assertEqual(without_report[key], with_report[key], key)
        comp = with_report["comparisons"]
        expected = decide(
            {
                "c_minus_b": comp["c_minus_b"]["diff"],
                "ci_low": comp["c_minus_b"]["ci_low"],
                "ci_high": comp["c_minus_b"]["ci_high"],
                "c_minus_b1_ci_low": comp["c_minus_baseline1"]["ci_low"],
                "c_minus_b2_ci_low": comp["c_minus_baseline2"]["ci_low"],
            }
        )
        self.assertEqual(with_report["verdict"], expected.label)
        self.assertTrue(markdown.index("사람이 확인할 항목") < markdown.index("- 판정:"))
        self.assertIn("입력과 무관한 답", markdown)


if __name__ == "__main__":
    unittest.main()
