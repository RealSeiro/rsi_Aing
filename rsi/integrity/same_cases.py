"""구멍 4b — B/C 같은 사례 집합 검사(NFR1.4, ADR-003·008, plan.md "가짜 결과가 나올 구멍" 4b).

목적: B가 맥락에 넣을 사례 목록(case_list.json)의 ID 집합 해시와, C 어댑터 학습에 쓴 사례 해시
      (adapter_record.json의 case_list_hash)가 같은지 본다. 사례 목록에 적힌 해시도 ID로 다시 계산해
      맞는지 확인한다. 순서만 다른 목록은 같은 집합이다. 해시 기록이 없으면 실패로 본다.
      U1은 목록 단위 비교만 한다. 예측마다의 context_case_hash 비교는 U4가 이 파일에서 넓힌다.
실행: 직접 실행하지 않는다. `rsi.integrity.run_checks(run_dir, stage="adapter")`가 C 학습 뒤 부른다.
결과 위치: 찾은 문제는 `<run_dir>/check_report.json`에 기록된다.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from rsi.integrity import Check
from rsi.paths import RunPaths
from rsi.schema import case_list_hash, read_json


def compare_case_hashes(
    case_list: dict[str, Any] | None, adapter_record: dict[str, Any] | None
) -> list[str]:
    """빈 목록이면 통과."""
    if case_list is None:
        return ["B 사례 목록 기록이 없음"]
    if adapter_record is None:
        return ["C 어댑터 기록이 없음"]
    problems: list[str] = []
    ids = case_list.get("case_ids")
    if not ids:
        problems.append("B 사례 목록에 사례 ID가 없음")
        return problems
    recomputed = case_list_hash(ids)
    if case_list.get("sha256") != recomputed:
        problems.append(
            f"사례 목록에 적힌 해시 {case_list.get('sha256')}가 "
            f"ID로 다시 계산한 {recomputed}와 다름"
        )
    adapter_hash = adapter_record.get("case_list_hash")
    adapter_id = adapter_record.get("adapter_id", "?")
    if not adapter_hash:
        problems.append(f"어댑터 {adapter_id}에 사례 해시 기록이 없음")
    elif adapter_hash != recomputed:
        problems.append(
            f"어댑터 {adapter_id}의 학습 사례 해시 {adapter_hash}가 B 사례 목록 {recomputed}와 다름"
        )
    return problems


def check(run_dir: Path) -> list[str]:
    paths = RunPaths(run_dir)
    if not paths.case_list.exists():
        return [f"검사할 파일 없음: {paths.case_list}"]
    if not paths.adapter_record.exists():
        return [f"검사할 파일 없음: {paths.adapter_record}"]
    case_list = read_json(paths.case_list)
    adapters = read_json(paths.adapter_record).get("adapters") or []
    if not adapters:
        return ["어댑터 기록 목록이 비어 있음"]
    problems: list[str] = []
    for record in adapters:
        problems.extend(compare_case_hashes(case_list, record))
    return problems


CHECKS = [Check(name="same_cases", hole="4b", stage="adapter", run=check)]
