"""구멍 1 정답 누출 검사(NFR1.1, NFR1.6). 지키는 코드(과제 생성)보다 먼저 쓴 검사다.

일부러 심는 누출: (a) T 시드 평균 값, (b) T 개별 시드 값(반올림·잘림 표기 포함),
(c) 정답·T 필드 이름.
(d) T − P 같은 파생값 없이 P 결과와 설정 값만 있는 깨끗한 입력은 통과해야 한다.
실행: .venv/Scripts/python -m unittest tests.test_integrity_answer_leak -v
"""

from __future__ import annotations

import copy
import unittest

from rsi.integrity.answer_leak import find_answer_leaks


def world_rows() -> list[dict]:
    """설정 a, b × 시드 0, 1 × 예산 P, T. T 평균: a = 2.52345, b = 2.62222."""
    values = {
        ("a", 0, "P"): 3.11112,
        ("a", 1, "P"): 3.22221,
        ("b", 0, "P"): 3.33334,
        ("b", 1, "P"): 3.44443,
        ("a", 0, "T"): 2.51234,
        ("a", 1, "T"): 2.53456,
        ("b", 0, "T"): 2.61111,
        ("b", 1, "T"): 2.63333,
    }
    return [
        {"config_id": c, "seed": s, "budget": b, "val_bpc": v, "failed": False}
        for (c, s, b), v in values.items()
    ]


def clean_input() -> dict:
    return {
        "task_id": "eval-a__b-s0-1-a",
        "split_id": "far-width",
        "role": "eval",
        "pair_id": "a__b",
        "twin": "a",
        "knob": "width",
        "x_config": "a",
        "y_config": "b",
        "x_settings": {"n_embd": 64, "lr": 0.003, "wd": 0.0},
        "y_settings": {"n_embd": 96, "lr": 0.003, "wd": 0.0},
        "seeds": [0, 1],
        "x_p": [3.1111, 3.2222],
        "y_p": [3.3333, 3.4444],
        "p_steps": 75,
        "t_steps": 300,
    }


class AnswerLeakTests(unittest.TestCase):
    def test_clean_input_with_p_results_passes(self) -> None:
        self.assertEqual(find_answer_leaks(world_rows(), [clean_input()]), [])

    def test_t_seed_mean_in_input_is_caught(self) -> None:
        for planted in (2.523, 2.5235):  # 소수 3자리·4자리 반올림 표기
            row = copy.deepcopy(clean_input())
            row["x_p"][0] = planted
            problems = find_answer_leaks(world_rows(), [row])
            self.assertTrue(problems, f"T 평균 {planted}를 못 잡음")
            self.assertIn(str(planted), " ".join(problems))

    def test_t_single_seed_value_in_input_is_caught(self) -> None:
        rounded = copy.deepcopy(clean_input())
        rounded["y_p"][1] = 2.6111  # b 시드 0 T 값(2.61111)의 4자리 반올림
        truncated = copy.deepcopy(clean_input())
        truncated["y_settings"]["note"] = "2.534"  # a 시드 1 T 값(2.53456)의 3자리 잘림
        self.assertTrue(find_answer_leaks(world_rows(), [rounded]))
        self.assertTrue(find_answer_leaks(world_rows(), [truncated]))

    def test_answer_or_t_field_names_are_caught(self) -> None:
        with_answer = copy.deepcopy(clean_input())
        with_answer["answer"] = "switch"
        nested_t = copy.deepcopy(clean_input())
        nested_t["x_settings"]["t_mean"] = 1
        problems = find_answer_leaks(world_rows(), [with_answer, nested_t])
        joined = " ".join(problems)
        self.assertIn("answer", joined)
        self.assertIn("t_mean", joined)


if __name__ == "__main__":
    unittest.main()
