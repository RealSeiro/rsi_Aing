"""구멍 2 — 학습·평가 쌍 겹침 검사(NFR1.2, plan.md "가짜 결과가 나올 구멍" 2번).

목적: 학습 과제와 평가 과제 사이에 같은 (설정 쌍, 시드 조합)이 없는지 본다. 쌍은 X·Y 순서와
      상관없는 집합으로, 시드 조합도 순서와 상관없는 집합으로 비교한다(쌍둥이 과제는 같은 쌍).
      빼기 단위는 손잡이 종류다: 학습 과제가 빠진 종류의 설정(분할 정보의 held_out_configs)을
      X나 Y로 쓰면 실패, 평가 과제가 빠진 종류를 건드리지 않아도 실패. 빈 분할도 실패로 본다.
실행: 직접 실행하지 않는다. `rsi.integrity.run_checks(run_dir, stage="tasks")`가 부른다.
결과 위치: 찾은 문제는 `<run_dir>/check_report.json`에 기록된다.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from rsi.integrity import Check
from rsi.paths import RunPaths
from rsi.schema import read_json, read_jsonl


def _pair_key(row: dict[str, Any]) -> tuple[frozenset[str], tuple[int, ...]]:
    return frozenset((row["x_config"], row["y_config"])), tuple(sorted(row["seeds"]))


def find_pair_overlaps(
    train_rows: list[dict[str, Any]], eval_rows: list[dict[str, Any]], split: dict[str, Any]
) -> list[str]:
    """빈 목록이면 통과."""
    problems: list[str] = []
    if not train_rows:
        problems.append("빈 분할: 학습 과제가 하나도 없음")
    if not eval_rows:
        problems.append("빈 분할: 평가 과제가 하나도 없음")
    held_out = set(split.get("held_out_configs") or [])
    train_keys = {_pair_key(row): row["task_id"] for row in train_rows}
    for row in eval_rows:
        key = _pair_key(row)
        if key in train_keys:
            pair = "/".join(sorted(key[0]))
            problems.append(
                f"학습·평가 겹침: 쌍 {pair}, 시드 {list(key[1])} "
                f"(학습 {train_keys[key]}, 평가 {row['task_id']})"
            )
        if held_out and not held_out & {row["x_config"], row["y_config"]}:
            problems.append(f"평가 과제 {row['task_id']}가 빠진 종류를 건드리지 않음")
    for row in train_rows:
        touched = held_out & {row["x_config"], row["y_config"]}
        if touched:
            problems.append(
                f"빠진 종류({split.get('held_out_knob')})의 설정 {sorted(touched)}이 "
                f"학습 과제 {row['task_id']}에 있음"
            )
    return problems


def check(run_dir: Path) -> list[str]:
    paths = RunPaths(run_dir)
    missing = [p for p in (paths.train_inputs, paths.eval_inputs, paths.split) if not p.exists()]
    if missing:
        return [f"검사할 파일 없음: {p}" for p in missing]
    return find_pair_overlaps(
        read_jsonl(paths.train_inputs), read_jsonl(paths.eval_inputs), read_json(paths.split)
    )


CHECKS = [Check(name="pair_overlap", hole="2", stage="tasks", run=check)]
