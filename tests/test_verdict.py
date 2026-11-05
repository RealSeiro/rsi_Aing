"""판정 검사(FR4.5, FR6.1, FR6.2 수락 기준, NFR2.1, NFR3, NFR9.1).

쌍둥이 집계 3경우, 역방향(−3%p, CI 전부 0 아래), 반박(+6%p인데 기준선 ② CI 하한 −0.5%p),
지지, 약한 효과, CI 재현성과 판정표 칸 채움.
실행: .venv/Scripts/python -m unittest tests.test_verdict -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from rsi.evaluate.verdict import bootstrap_diff, decide, evaluate_run, twin_outcome
from rsi.paths import RunPaths
from rsi.schema import Prediction, TaskInput, write_jsonl


def task(task_id: str, pair: str, twin: str, x: str, y: str, seeds: list[int]) -> TaskInput:
    return TaskInput(
        task_id=task_id,
        split_id="far-width",
        role="eval",
        pair_id=pair,
        twin=twin,
        knob="width",
        x_config=x,
        y_config=y,
        x_settings={"n_embd": 64},
        y_settings={"n_embd": 96},
        seeds=seeds,
        x_p=[3.0] * len(seeds),
        y_p=[3.1] * len(seeds),
        p_steps=75,
        t_steps=300,
    )


def pred(task_id: str, choice: str | None, condition: str = "C", error: bool = False):
    return Prediction(task_id, condition, "", choice, 0.5 if choice else None, error)


TWINS = (task("u-a", "p", "a", "base", "w96", [0, 1]), task("u-b", "p", "b", "w96", "base", [0, 1]))


class VerdictTests(unittest.TestCase):
    def test_twins_agreeing_on_better_config_are_correct(self) -> None:
        preds = (pred("u-a", "switch"), pred("u-b", "continue"))  # 둘 다 w96을 고름
        self.assertEqual(twin_outcome(TWINS, preds, better="w96"), "correct")

    def test_twins_disagreeing_are_wrong(self) -> None:
        preds = (pred("u-a", "continue"), pred("u-b", "continue"))  # base와 w96으로 엇갈림
        self.assertEqual(twin_outcome(TWINS, preds, better="w96"), "wrong")

    def test_one_format_error_makes_the_pair_a_format_error(self) -> None:
        preds = (pred("u-a", "switch"), pred("u-b", None, error=True))
        self.assertEqual(twin_outcome(TWINS, preds, better="w96"), "format_error")

    def test_minus_three_with_ci_below_zero_is_reverse(self) -> None:
        stats = {
            "c_minus_b": -0.03,
            "ci_low": -0.06,
            "ci_high": -0.005,
            "c_minus_b1_ci_low": 0.01,
            "c_minus_b2_ci_low": 0.01,
        }
        self.assertEqual(decide(stats).label, "reverse")

    def test_plus_six_but_baseline_two_low_below_zero_is_refute(self) -> None:
        stats = {
            "c_minus_b": 0.06,
            "ci_low": 0.01,
            "ci_high": 0.11,
            "c_minus_b1_ci_low": 0.02,
            "c_minus_b2_ci_low": -0.005,
        }
        self.assertEqual(decide(stats).label, "refute")

    def test_support_including_exact_five_point_difference(self) -> None:
        stats = {
            "c_minus_b": 0.6 - 0.55,
            "ci_low": 0.01,
            "ci_high": 0.09,
            "c_minus_b1_ci_low": 0.02,
            "c_minus_b2_ci_low": 0.01,
        }
        self.assertEqual(decide(stats).label, "support")

    def test_otherwise_weak_effect(self) -> None:
        stats = {
            "c_minus_b": 0.03,
            "ci_low": -0.01,
            "ci_high": 0.07,
            "c_minus_b1_ci_low": 0.01,
            "c_minus_b2_ci_low": 0.01,
        }
        self.assertEqual(decide(stats).label, "weak")

    def test_ci_is_reproducible_and_table_is_filled(self) -> None:
        inputs, answers, preds = [], [], []
        for i, (pair, better) in enumerate((("p1", "w96"), ("p2", "base"), ("p3", "w96"))):
            a = task(f"{pair}-a", pair, "a", "base", "w96", [i, i + 1])
            b = task(f"{pair}-b", pair, "b", "w96", "base", [i, i + 1])
            inputs += [a, b]
            answers += [
                {"task_id": a.task_id, "answer": "switch" if better == "w96" else "continue"},
                {"task_id": b.task_id, "answer": "continue" if better == "w96" else "switch"},
            ]
            for cond in ("A", "B", "C", "baseline1", "baseline2"):
                error = cond == "A" and i == 0
                preds += [
                    pred(a.task_id, None if error else "switch", cond, error),
                    pred(b.task_id, "continue", cond),
                ]
        with tempfile.TemporaryDirectory() as tmp:
            paths = RunPaths(Path(tmp))
            write_jsonl(paths.eval_inputs, [t.to_dict() for t in inputs])
            write_jsonl(paths.eval_answers, answers)
            write_jsonl(paths.predictions, [p.to_dict() for p in preds])
            cfg = {"bootstrap": 200, "bootstrap_seed": 7}
            first, second = evaluate_run(paths, cfg), evaluate_run(paths, cfg)
            markdown = paths.verdict_md.read_text(encoding="utf-8")
        self.assertEqual(first, second)
        self.assertEqual(first["format_errors"]["A"]["count"], 1)
        self.assertAlmostEqual(first["format_errors"]["A"]["rate"], 1 / 3)
        for comp in first["comparisons"].values():
            self.assertLessEqual(comp["ci_low"], comp["ci_high"])
        self.assertIn(first["verdict"], ("reverse", "support", "refute", "weak"))
        self.assertIn("형식 오류", markdown)
        scores = {("p", (0,)): 1.0, ("q", (0,)): 0.0}
        self.assertEqual(
            bootstrap_diff(scores, scores, 50, 1), bootstrap_diff(scores, scores, 50, 1)
        )


if __name__ == "__main__":
    unittest.main()
