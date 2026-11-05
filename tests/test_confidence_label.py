"""확신 라벨 `measured-pairwise-v1` 검사(NFR1.9, NFR1.1 확장, FR5.1).

지키는 코드보다 먼저 쓴 검사다.

손으로 만든 작은 세계 표(설정 5개 × 시드 4개)에서:
- 짝 비율 계산(동률 0.5 포함)이 맞는지,
- 평균과 짝 다수가 어긋나는 과제는 0.5 미만 값 그대로 쓰이고 그 수가 세어지는지,
- 학습 정답·B 사례·C 학습 목표의 확신이 세계 표에서 다시 계산한 값과 같은지(상수 1.0이면 실패),
- 평가 과제의 확신이 평가 입력·평가 정답·사례 목록 어디에도 없는지 본다.
실행: .venv\\Scripts\\python.exe -m unittest tests.test_confidence_label -v
"""

from __future__ import annotations

import itertools
import tempfile
import unittest
from pathlib import Path

from rsi.integrity.answer_leak import find_answer_leaks
from rsi.judge.prompt import load_template, render_case
from rsi.judge.train import build_training_examples
from rsi.paths import REPO_ROOT, RunPaths
from rsi.schema import SchemaError, TaskAnswer, WorldConfig
from rsi.tasks import builder
from rsi.tasks.builder import build_case_list, build_tasks, write_task_files

TEMPLATE = load_template(REPO_ROOT / "prompts/judge_v1.txt")
BASE = {
    "n_layer": 2,
    "n_embd": 64,
    "n_head": 4,
    "block": 64,
    "batch": 32,
    "lr": 0.003,
    "wd": 0.0,
    "sched": "const",
    "act": "gelu",
    "tie": False,
}
WORLD = WorldConfig.from_dict(
    {
        "seeds": [0, 1, 2, 3],
        "budgets": {"P": 75, "T": 300},
        "base": BASE,
        "knobs": {
            "lr": {"lr_x2": {"lr": 0.006}, "lr_half": {"lr": 0.0015}},
            "width": {"width96": {"n_embd": 96}, "width48": {"n_embd": 48}},
        },
    }
)
TASK_CFG = {
    "held_out_knob": "width",
    "seeds_per_task": 2,
    "eval_combo_count": 2,
    "split_seed": 0,
    "p_decimals": 4,
}
# T 시드별 값. base vs lr_x2: 평균은 base가 낮지만(2.40 < 2.45) 짝 16개 중 4개만 base가 낮다 → 0.25.
T_VALUES = {
    "base": [2.40, 2.40, 2.40, 2.40],
    "lr_x2": [2.30, 2.30, 2.30, 2.90],
    "lr_half": [2.35, 2.45, 2.50, 2.60],
    "width96": [2.20, 2.25, 2.30, 2.10],
    "width48": [2.60, 2.40, 2.70, 2.65],
}


def world_rows() -> list[dict]:
    rows = []
    for index, (config_id, knob, _settings) in enumerate(WORLD.configs()):
        for seed in WORLD.seeds:
            for budget in ("P", "T"):
                value = 3.0 + 0.01 * index + 0.001 * seed
                if budget == "T":
                    value = T_VALUES[config_id][seed]
                rows.append(
                    {
                        "config_id": config_id,
                        "knob": knob,
                        "variant": config_id,
                        "seed": seed,
                        "budget": budget,
                        "steps": WORLD.budgets[budget],
                        "val_bpc": value,
                        "failed": False,
                        "error": "",
                        "seconds": 1.0,
                    }
                )
    return rows


def recompute(better: str, other: str) -> float:
    """검사 안에서 따로 계산한 짝 비율(구현을 쓰지 않음)."""
    score = 0.0
    for b, o in itertools.product(T_VALUES[better], T_VALUES[other]):
        score += 1.0 if b < o else 0.5 if b == o else 0.0
    return round(score / 16, 4)


def better_config(task, answer: str) -> tuple[str, str]:
    return (
        (task.x_config, task.y_config) if answer == "continue" else (task.y_config, task.x_config)
    )


def render(task: dict, answer: str) -> str:
    return f"{task['task_id']}|{answer}"


class ConfidenceLabelTests(unittest.TestCase):
    def setUp(self) -> None:
        self.taskset = build_tasks(WORLD, world_rows(), TASK_CFG)

    def test_pairwise_ratio_with_ties(self) -> None:
        self.assertEqual(builder.CONFIDENCE_LABEL_RULE, "measured-pairwise-v1")
        self.assertEqual(builder.pairwise_confidence([1.0, 2.0], [1.0, 3.0]), 0.625)
        self.assertEqual(builder.pairwise_confidence([1.0], [2.0]), 1.0)
        self.assertEqual(builder.pairwise_confidence([2.0, 2.0], [2.0, 2.0]), 0.5)
        with self.assertRaises(ValueError):
            builder.pairwise_confidence([], [1.0])

    def test_train_labels_equal_world_recomputation_and_are_not_constant(self) -> None:
        inputs = {t.task_id: t for t in self.taskset.train_inputs}
        values = set()
        for answer in self.taskset.train_answers:
            better, other = better_config(inputs[answer.task_id], answer.answer)
            self.assertEqual(answer.confidence, recompute(better, other), answer.task_id)
            values.add(answer.confidence)
        self.assertGreater(len(values), 1)  # 상수(예: 모두 1.0)면 여기서 실패
        self.assertNotIn(None, values)

    def test_mean_vs_pair_majority_disagreement_kept_below_half_and_counted(self) -> None:
        low = [a for a in self.taskset.train_answers if a.confidence < 0.5]
        self.assertTrue(low)
        self.assertTrue(all(a.confidence == 0.25 for a in low))
        self.assertTrue(all("base__lr_x2" in a.task_id for a in low))
        case_list = build_case_list(self.taskset, "stand-in", len, render, 10**6, 0)
        with tempfile.TemporaryDirectory() as tmp:
            report = write_task_files(RunPaths(Path(tmp)), self.taskset, case_list)
        self.assertEqual(report["low_confidence_train_tasks"], len(low))
        self.assertEqual(report["confidence_label_rule"], "measured-pairwise-v1")

    def test_b_cases_and_c_targets_use_the_same_measured_value(self) -> None:
        case_list = build_case_list(self.taskset, "stand-in", len, render, 10**6, 0)
        measured = {a.task_id: a.confidence for a in self.taskset.train_answers}
        for case in case_list.cases:
            self.assertEqual(case["confidence"], measured[case["task_id"]])
            text = render_case(TEMPLATE, case, case["answer"])
            self.assertTrue(text.endswith(f"confidence: {case['confidence']}"))
        examples = build_training_examples(
            self.taskset.train_inputs,
            self.taskset.train_answers,
            case_list.case_ids,
            lambda t: t["task_id"],
        )
        for (prompt_id, target), case in zip(examples, case_list.cases, strict=True):
            self.assertEqual(prompt_id, case["task_id"])
            self.assertEqual(target, f"choice: {case['answer']}\nconfidence: {case['confidence']}")

    def test_missing_or_invalid_label_is_refused(self) -> None:
        bare = [TaskAnswer(a.task_id, a.answer) for a in self.taskset.train_answers]
        ids = [a.task_id for a in bare[:1]]
        with self.assertRaises(ValueError):
            build_training_examples(self.taskset.train_inputs, bare, ids, lambda t: t["task_id"])
        case = {**self.taskset.train_inputs[0].to_dict(), "answer": "continue"}
        with self.assertRaises(ValueError):
            render_case(TEMPLATE, case, "continue")
        with self.assertRaises(SchemaError):
            TaskAnswer("t", "continue", 1.5)

    def test_eval_confidence_is_written_nowhere(self) -> None:
        self.assertTrue(self.taskset.eval_answers)
        self.assertTrue(all(a.confidence is None for a in self.taskset.eval_answers))
        self.assertTrue(all("confidence" not in a.to_dict() for a in self.taskset.eval_answers))
        case_list = build_case_list(self.taskset, "stand-in", len, render, 10**6, 0)
        eval_ids = {t.task_id for t in self.taskset.eval_inputs}
        self.assertFalse(eval_ids & set(case_list.case_ids))
        with tempfile.TemporaryDirectory() as tmp:
            paths = RunPaths(Path(tmp))
            write_task_files(paths, self.taskset, case_list)
            for path in (paths.eval_inputs, paths.eval_answers, paths.train_inputs):
                self.assertNotIn("confidence", path.read_text(encoding="utf-8"), path.name)

    def test_leak_check_catches_confidence_field_in_inputs(self) -> None:
        row = self.taskset.eval_inputs[0].to_dict()
        planted = {**row, "x_settings": {**row["x_settings"], "confidence": 0.75}}
        problems = find_answer_leaks(world_rows(), [planted])
        self.assertTrue(any("confidence" in p for p in problems))
        self.assertEqual(find_answer_leaks(world_rows(), [row]), [])


if __name__ == "__main__":
    unittest.main()
