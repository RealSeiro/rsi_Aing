"""구멍 2 평가 시드 봉인 검사(NFR1.3). 지키는 코드(과제 생성·예측)보다 먼저 쓴 검사다.

일부러 심는 결함: 봉인 조합을 학습 과제에 씀, 공개 분할 파일에 봉인 값을 씀,
허용된 곳(rsi/tasks/, rsi/integrity/, rsi/paths.py) 밖의 코드가 봉인 시드 경로 키를 참조함.
실행: .venv/Scripts/python -m unittest tests.test_integrity_sealed_seeds -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from rsi.integrity.sealed_seeds import (
    ALLOWED_READERS,
    find_sealed_key_references,
    find_sealed_violations,
)
from rsi.paths import REPO_ROOT

SEALED = {"split_id": "far-width", "eval_seed_combos": [[2, 3], [1, 3]]}
SPLIT = {
    "split_id": "far-width",
    "kind": "far",
    "held_out_knob": "width",
    "held_out_configs": ["width96"],
    "train_seed_combos": [[0, 1], [0, 2], [0, 3], [1, 2]],
    "split_seed": 0,
}


def train_task(seeds: list[int]) -> dict:
    return {"task_id": f"train-base__lr_x2-{seeds}", "seeds": seeds}


class SealedSeedsTests(unittest.TestCase):
    def test_clean_split_passes(self) -> None:
        rows = [train_task([0, 1]), train_task([2, 1])]
        self.assertEqual(find_sealed_violations(SEALED, rows, SPLIT), [])

    def test_sealed_combo_used_in_training_is_caught(self) -> None:
        rows = [train_task([0, 1]), train_task([3, 2])]  # 순서만 바뀐 봉인 조합
        problems = find_sealed_violations(SEALED, rows, SPLIT)
        self.assertTrue(any("[2, 3]" in p for p in problems), problems)

    def test_sealed_values_in_public_split_are_caught(self) -> None:
        leaked_combo = dict(SPLIT, train_seed_combos=SPLIT["train_seed_combos"] + [[3, 1]])
        leaked_key = dict(SPLIT, eval_seed_combos=[[9, 9]])
        self.assertTrue(find_sealed_violations(SEALED, [train_task([0, 1])], leaked_combo))
        self.assertTrue(find_sealed_violations(SEALED, [train_task([0, 1])], leaked_key))

    def test_code_outside_allowed_readers_referencing_key_is_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tasks").mkdir()
            (root / "judge").mkdir()
            (root / "tasks" / "builder.py").write_text("p = paths.sealed_seeds\n", "utf-8")
            (root / "judge" / "predict.py").write_text("x = paths.sealed_seeds\n", "utf-8")
            (root / "judge" / "prompt.py").write_text("y = 1\n", "utf-8")
            problems = find_sealed_key_references(root, ALLOWED_READERS)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("judge/predict.py", problems[0])
        # 실제 rsi/ 패키지도 같은 규칙을 지켜야 한다.
        self.assertEqual(find_sealed_key_references(REPO_ROOT / "rsi", ALLOWED_READERS), [])


if __name__ == "__main__":
    unittest.main()
