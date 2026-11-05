"""구멍 1 — 정답 누출 검사(NFR1.1, plan.md "가짜 결과가 나올 구멍" 1번).

목적: 과제 입력 파일(학습·평가 TaskInput)에 (1) 정답·T 결과를 뜻하는 필드 이름이 있는지,
      (2) 세계 표의 T(긴 예산) val_bpc 값(개별 시드 값과 설정별 시드 평균)이 소수 3자리 이상
      일치(반올림 또는 잘림 표기)로 나타나는지 본다.
      같은 자리수에서 P(짧은 예산) 값과도 일치하는 숫자는 입력에 있어야 하는 P 결과로 보고 넘긴다
      (T 값과 P 값이 그 자리수에서 같으면 둘을 구별할 수 없다).
      "continue"·"switch" 같은 짧은 라벨 문자열은 프롬프트 형식에도 있으므로 비교하지 않는다.
실행: 직접 실행하지 않는다. `rsi.integrity.run_checks(run_dir, stage="tasks")`가 부른다.
결과 위치: 찾은 문제는 `<run_dir>/check_report.json`에 기록된다.
"""

from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from rsi.integrity import Check
from rsi.paths import RunPaths
from rsi.schema import read_jsonl

MIN_DECIMALS = 3
MAX_DECIMALS = 6
NUMBER = re.compile(r"(?<![\d.])-?\d+\.(\d{3,})(?!\d)")
FORBIDDEN_FIELD_PARTS = (
    "answer",
    "label",
    "correct",
    "truth",
    "outcome",
    "t_mean",
    "t_bpc",
    "t_val",
    "t_result",
    "t_loss",
    "long_result",
    "long_loss",
    "long_bpc",
    "confidence",  # 확신 라벨(T 결과에서 계산한 값)도 입력에 있으면 누출(NFR1.9, NFR1.1 확장)
)


def find_answer_leaks(
    world_rows: list[dict[str, Any]], input_rows: list[dict[str, Any]]
) -> list[str]:
    """세계 표 행과 과제 입력 행으로 누출을 찾는다. 빈 목록이면 통과."""
    t_refs, p_refs = _reference_values(world_rows)
    if not t_refs:
        return ["세계 표에 성공한 T 행이 없음 — 누출 기준 값을 만들 수 없음"]
    problems: list[str] = []
    for row in input_rows:
        task_id = row.get("task_id", "?")
        for key in _all_keys(row):
            lowered = key.lower()
            hit = next((part for part in FORBIDDEN_FIELD_PARTS if part in lowered), None)
            if hit:
                problems.append(f"{task_id}: 정답·T 결과로 보이는 필드 이름 '{key}'")
        text = json.dumps(row, ensure_ascii=False, sort_keys=True)
        for match in NUMBER.finditer(text):
            token = match.group(0)
            decimals = min(len(match.group(1)), MAX_DECIMALS)
            value = float(token)
            t_hit = next((ref for name, ref in t_refs if _same_at(value, ref, decimals)), None)
            if t_hit is None:
                continue
            if any(_same_at(value, ref, decimals) for ref in p_refs):
                continue
            ref_name = next(name for name, ref in t_refs if ref == t_hit)
            problems.append(f"{task_id}: 입력의 숫자 {token}가 T 결과 {ref_name}={t_hit}와 일치")
    return problems


def _reference_values(
    world_rows: list[dict[str, Any]],
) -> tuple[list[tuple[str, float]], list[float]]:
    t_refs: list[tuple[str, float]] = []
    p_refs: list[float] = []
    per_config: dict[str, list[float]] = defaultdict(list)
    for row in world_rows:
        if row.get("failed"):
            continue
        value = float(row["val_bpc"])
        if not math.isfinite(value):
            continue
        if row["budget"] == "T":
            t_refs.append((f"{row['config_id']}/seed{row['seed']}", value))
            per_config[row["config_id"]].append(value)
        elif row["budget"] == "P":
            p_refs.append(value)
    for config_id, values in per_config.items():
        t_refs.append((f"{config_id}/T평균", sum(values) / len(values)))
    return t_refs, p_refs


def _same_at(value: float, ref: float, decimals: int) -> bool:
    """value가 ref를 소수 decimals자리로 반올림(올림·내림 방식 무관)하거나 잘라 쓴 값과 같은가."""
    scale = 10**decimals
    if abs(value - ref) <= 0.5 / scale + 1e-9:  # 반올림 표기: 차이가 마지막 자리의 절반 이내
        return True
    truncated = math.trunc(ref * scale) / scale
    return abs(value - truncated) <= 1e-9


def _all_keys(obj: Any) -> list[str]:
    keys: list[str] = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            keys.append(str(key))
            keys.extend(_all_keys(value))
    elif isinstance(obj, list):
        for item in obj:
            keys.extend(_all_keys(item))
    return keys


def check(run_dir: Path) -> list[str]:
    import pandas as pd  # 세계 표(parquet)를 읽을 때만 필요

    paths = RunPaths(run_dir)
    missing = [p for p in (paths.world, paths.train_inputs, paths.eval_inputs) if not p.exists()]
    if missing:
        return [f"검사할 파일 없음: {p}" for p in missing]
    world_rows = pd.read_parquet(paths.world).to_dict(orient="records")
    inputs = read_jsonl(paths.train_inputs) + read_jsonl(paths.eval_inputs)
    if not inputs:
        return ["과제 입력이 하나도 없음"]
    problems = find_answer_leaks(world_rows, inputs)
    if paths.eval_answers.exists():
        problems += find_eval_confidence(read_jsonl(paths.eval_answers))
    return problems


def find_eval_confidence(eval_answer_rows: list[dict[str, Any]]) -> list[str]:
    """평가 정답 파일에 확신 값이 있으면 문제(평가 과제의 확신은 어디에도 쓰지 않는다, NFR1.9)."""
    return [
        f"{row.get('task_id', '?')}: 평가 정답에 확신 값이 있음"
        for row in eval_answer_rows
        if row.get("confidence") is not None
    ]


CHECKS = [Check(name="answer_leak", hole="1", stage="tasks", run=check)]
