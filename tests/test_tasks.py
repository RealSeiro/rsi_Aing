"""과제 생성 검사(FR3.1~FR3.4, ADR-003·006, NFR4.2): 쌍둥이, 정답 = T 평균 비교, 접힘 분리,
봉인 기록, 사례 목록 해시 안정, 맥락 한도 자르기, 실패 행 처리.

토크나이저는 글자 수 세기 대역(len)으로 바꿔 끼운다. 실제 판단 모델은 부르지 않는다.
실행: .venv/Scripts/python -m unittest tests.test_tasks -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from rsi.paths import RunPaths
from rsi.schema import WorldConfig, case_list_hash, sha256_file
from rsi.tasks.builder import build_case_list, build_tasks, write_task_files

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
# T 평균 순위(낮을수록 좋음): width96 < lr_x2 < base < lr_half < width48.
# P 값은 일부러 반대 순위로 둬서, 정답이 P가 아니라 T에서 나오는지 확인한다.
T_MEAN = {"width96": 2.30, "lr_x2": 2.35, "base": 2.40, "lr_half": 2.45, "width48": 2.50}
P_MEAN = {"width96": 3.40, "lr_x2": 3.35, "base": 3.30, "lr_half": 3.25, "width48": 3.20}


def world_rows(failed: set[tuple[str, int, str]] = frozenset()) -> list[dict]:
    rows = []
    for config_id, knob, _settings in WORLD.configs():
        for seed in WORLD.seeds:
            for budget, mean in (("P", P_MEAN), ("T", T_MEAN)):
                is_failed = (config_id, seed, budget) in failed
                rows.append(
                    {
                        "config_id": config_id,
                        "knob": knob,
                        "variant": config_id,
                        "seed": seed,
                        "budget": budget,
                        "steps": WORLD.budgets[budget],
                        "val_bpc": float("nan") if is_failed else mean[config_id] + 0.001 * seed,
                        "failed": is_failed,
                        "error": "boom" if is_failed else "",
                        "seconds": 1.0,
                    }
                )
    return rows


def render(task: dict, answer: str) -> str:
    return f"{task['x_config']}|{task['y_config']}|{task['x_p']}|{task['y_p']}|{answer}"


class TaskBuilderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.taskset = build_tasks(WORLD, world_rows(), TASK_CFG)

    def test_twins_swap_x_and_y_and_flip_answer(self) -> None:
        inputs = {t.task_id: t for t in self.taskset.eval_inputs}
        answers = {a.task_id: a.answer for a in self.taskset.eval_answers}
        twin_a = [t for t in inputs.values() if t.twin == "a"]
        self.assertTrue(twin_a)
        for task in twin_a:
            other = inputs[task.task_id[:-1] + "b"]
            self.assertEqual((task.x_config, task.y_config), (other.y_config, other.x_config))
            self.assertEqual((task.x_p, task.y_p), (other.y_p, other.x_p))
            self.assertNotEqual(answers[task.task_id], answers[other.task_id])

    def test_answer_comes_from_t_seed_mean_not_p(self) -> None:
        answers = {a.task_id: a.answer for a in self.taskset.train_answers}
        for task in self.taskset.train_inputs:
            expected = "continue" if T_MEAN[task.x_config] < T_MEAN[task.y_config] else "switch"
            self.assertEqual(answers[task.task_id], expected, task.task_id)
            dumped = str(task.to_dict())
            self.assertNotIn("answer", dumped)

    def test_far_fold_keeps_held_out_knob_out_of_training(self) -> None:
        held_out = {"width96", "width48"}
        for task in self.taskset.train_inputs:
            self.assertFalse(held_out & {task.x_config, task.y_config}, task.task_id)
        for task in self.taskset.eval_inputs:
            self.assertTrue(held_out & {task.x_config, task.y_config}, task.task_id)
        self.assertEqual(self.taskset.split.held_out_configs, ["width96", "width48"])

    def test_eval_seed_combos_are_sealed_and_not_public(self) -> None:
        sealed = {tuple(c) for c in self.taskset.sealed.eval_seed_combos}
        public = {tuple(c) for c in self.taskset.split.train_seed_combos}
        self.assertEqual(len(sealed), 2)
        self.assertFalse(sealed & public)
        self.assertEqual({tuple(t.seeds) for t in self.taskset.eval_inputs}, sealed)
        self.assertTrue({tuple(t.seeds) for t in self.taskset.train_inputs} <= public)
        self.assertNotIn("eval_seed_combos", self.taskset.split.to_dict())

    def test_case_list_and_files_are_reproducible(self) -> None:
        first = build_case_list(self.taskset, "stand-in", len, render, 10_000, order_seed=0)
        second = build_case_list(
            build_tasks(WORLD, world_rows(), TASK_CFG), "stand-in", len, render, 10_000, 0
        )
        self.assertEqual(first.case_ids, second.case_ids)
        self.assertEqual(first.sha256, case_list_hash(reversed(first.case_ids)))
        reordered = build_case_list(self.taskset, "stand-in", len, render, 10_000, order_seed=5)
        self.assertNotEqual(reordered.case_ids, first.case_ids)  # 순서는 시드에 따라 다름
        self.assertEqual(reordered.sha256, first.sha256)  # 집합 해시는 같음
        hashes = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as tmp:
                paths = RunPaths(Path(tmp))
                write_task_files(paths, build_tasks(WORLD, world_rows(), TASK_CFG), first)
                hashes.append([sha256_file(p) for p in sorted(paths.tasks_dir.iterdir())])
        self.assertEqual(hashes[0], hashes[1])

    def test_case_list_is_cut_to_context_budget(self) -> None:
        one = len(render(self.taskset.train_inputs[0].to_dict(), "continue"))
        cut = build_case_list(self.taskset, "stand-in", len, render, int(one * 2.5), 0)
        self.assertEqual(len(cut.case_ids), 2)
        self.assertLessEqual(cut.token_count, int(one * 2.5))
        self.assertLess(len(cut.case_ids), len(self.taskset.train_inputs))
        with self.assertRaises(ValueError):
            build_case_list(self.taskset, "stand-in", len, render, 3, 0)

    def test_failed_rows_are_skipped_and_reported(self) -> None:
        failed = {("lr_half", 1, "P")} | {("width48", s, "T") for s in WORLD.seeds}
        taskset = build_tasks(WORLD, world_rows(failed), TASK_CFG)
        for task in taskset.train_inputs + taskset.eval_inputs:
            self.assertNotIn("width48", (task.x_config, task.y_config))
            if "lr_half" in (task.x_config, task.y_config):
                self.assertNotIn(1, task.seeds)
        joined = " ".join(taskset.skipped)
        self.assertIn("width48", joined)
        self.assertIn("lr_half", joined)


if __name__ == "__main__":
    unittest.main()
