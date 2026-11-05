"""구멍 2 학습·평가 쌍 겹침 검사(NFR1.2). 지키는 코드(과제 생성)보다 먼저 쓴 검사다.

일부러 심는 결함: 같은 (설정 쌍, 시드 조합)이 양쪽에 있음, 빠진 손잡이 종류 과제가 학습 쪽에 있음,
쌍둥이 순서만 바뀐 같은 쌍, 빈 분할.
실행: .venv/Scripts/python -m unittest tests.test_integrity_pair_overlap -v
"""

from __future__ import annotations

import unittest

from rsi.integrity.pair_overlap import find_pair_overlaps

SPLIT = {
    "split_id": "far-width",
    "kind": "far",
    "held_out_knob": "width",
    "held_out_configs": ["width96", "width48"],
    "train_seed_combos": [[0, 1], [0, 2]],
    "split_seed": 0,
}


def task(role: str, x: str, y: str, seeds: list[int], twin: str = "a") -> dict:
    return {
        "task_id": f"{role}-{x}-{y}-{seeds}-{twin}",
        "role": role,
        "x_config": x,
        "y_config": y,
        "seeds": seeds,
        "twin": twin,
    }


def clean_train() -> list[dict]:
    return [task("train", "base", "lr_x2", [0, 1]), task("train", "lr_x2", "base", [0, 1], "b")]


def clean_eval() -> list[dict]:
    return [task("eval", "base", "width96", [2, 3]), task("eval", "width96", "base", [2, 3], "b")]


class PairOverlapTests(unittest.TestCase):
    def test_disjoint_split_passes(self) -> None:
        self.assertEqual(find_pair_overlaps(clean_train(), clean_eval(), SPLIT), [])

    def test_same_pair_and_combo_on_both_sides_is_caught(self) -> None:
        eval_rows = clean_eval() + [task("eval", "base", "lr_x2", [0, 1])]
        problems = find_pair_overlaps(clean_train(), eval_rows, SPLIT)
        self.assertTrue(any("겹침" in p for p in problems), problems)

    def test_held_out_knob_task_in_train_is_caught(self) -> None:
        train_rows = clean_train() + [task("train", "width48", "base", [0, 2])]
        problems = find_pair_overlaps(train_rows, clean_eval(), SPLIT)
        self.assertTrue(any("width48" in p for p in problems), problems)

    def test_swapped_twin_order_counts_as_same_pair(self) -> None:
        train_rows = [task("train", "base", "width96", [2, 3])]
        eval_rows = [task("eval", "width96", "base", [3, 2], "b")]
        split = dict(SPLIT, held_out_configs=[])  # 종류 검사와 섞이지 않게 쌍 겹침만 본다
        problems = find_pair_overlaps(train_rows, eval_rows, split)
        self.assertTrue(any("겹침" in p for p in problems), problems)

    def test_empty_split_is_a_problem(self) -> None:
        self.assertTrue(find_pair_overlaps([], clean_eval(), SPLIT))
        self.assertTrue(find_pair_overlaps(clean_train(), [], SPLIT))


if __name__ == "__main__":
    unittest.main()
