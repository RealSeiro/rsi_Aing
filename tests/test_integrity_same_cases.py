"""구멍 4b B/C 같은 사례 집합 검사(NFR1.4, ADR-003·008). 지키는 코드(C 학습)보다 먼저 쓴 검사다.

일부러 심는 결함: C 어댑터 기록의 사례 해시가 B 사례 목록과 다름,
사례 목록 자체의 해시가 ID와 안 맞음, 해시 기록 없음. 사례 순서만 다른 것은 같은 집합으로 본다.
실행: .venv/Scripts/python -m unittest tests.test_integrity_same_cases -v
"""

from __future__ import annotations

import unittest

from rsi.integrity.same_cases import compare_case_hashes
from rsi.schema import case_list_hash

IDS = ["train-base__lr_x2-s0-1-a", "train-base__lr_x2-s0-1-b", "train-base__lr_half-s0-3-a"]


def case_list(ids: list[str]) -> dict:
    return {"split_id": "far-width", "case_ids": list(ids), "sha256": case_list_hash(ids)}


def adapter(hash_value: str | None) -> dict:
    record = {"adapter_id": "c-far-width-s0", "split_id": "far-width"}
    if hash_value is not None:
        record["case_list_hash"] = hash_value
    return record


class SameCasesTests(unittest.TestCase):
    def test_same_hash_passes(self) -> None:
        self.assertEqual(compare_case_hashes(case_list(IDS), adapter(case_list_hash(IDS))), [])

    def test_different_cases_are_caught(self) -> None:
        other = case_list_hash(IDS[:2])
        self.assertTrue(compare_case_hashes(case_list(IDS), adapter(other)))
        tampered = dict(case_list(IDS), sha256=other)  # 목록의 해시가 ID와 안 맞음
        self.assertTrue(compare_case_hashes(tampered, adapter(other)))

    def test_order_only_difference_is_same_set(self) -> None:
        reordered = list(reversed(IDS))
        self.assertEqual(
            compare_case_hashes(case_list(reordered), adapter(case_list_hash(IDS))), []
        )

    def test_missing_hash_record_is_failure(self) -> None:
        self.assertTrue(compare_case_hashes(case_list(IDS), adapter(None)))
        self.assertTrue(compare_case_hashes(case_list(IDS), None))
        self.assertTrue(compare_case_hashes(None, adapter(case_list_hash(IDS))))


if __name__ == "__main__":
    unittest.main()
