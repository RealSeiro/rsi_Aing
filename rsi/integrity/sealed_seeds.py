"""구멍 2 — 평가 시드 봉인 검사(NFR1.3, ADR-006, plan.md "가짜 결과가 나올 구멍" 2번).

목적: (1) 봉인된 평가 시드 조합이 학습 과제에 쓰이지 않았는지, (2) 공개 분할 정보(split.json)에
      봉인 값이나 봉인 필드가 없는지, (3) 평가 과제가 봉인 조합만 쓰는지,
      (4) rsi/ 안에서 허용된 곳(rsi/tasks/, rsi/integrity/, rsi/paths.py) 밖의 코드가
      봉인 시드 파일 경로 키를 참조하지 않는지(정적 검사 — "다른 부품이 열지 않음") 본다.
      정적 검사는 글자 `sealed_seeds`를 찾는다. 이름을 쪼개 만드는 우회까지는 잡지 못한다.
실행: 직접 실행하지 않는다. `rsi.integrity.run_checks(run_dir, stage="tasks")`가 부른다.
결과 위치: 찾은 문제는 `<run_dir>/check_report.json`에 기록된다.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from rsi.integrity import Check
from rsi.paths import REPO_ROOT, RunPaths
from rsi.schema import read_json, read_jsonl

KEY_TOKEN = "sealed_seeds"
ALLOWED_READERS = ("tasks/", "integrity/", "paths.py")
FORBIDDEN_SPLIT_KEY_PARTS = ("sealed", "eval_seed")


def _combo(seeds: list[int]) -> tuple[int, ...]:
    return tuple(sorted(int(s) for s in seeds))


def find_sealed_violations(
    sealed: dict[str, Any],
    train_rows: list[dict[str, Any]],
    split: dict[str, Any],
    eval_rows: list[dict[str, Any]] | None = None,
) -> list[str]:
    """빈 목록이면 통과."""
    problems: list[str] = []
    sealed_combos = {_combo(c) for c in sealed.get("eval_seed_combos") or []}
    if not sealed_combos:
        problems.append("봉인된 평가 시드 조합이 비어 있음")
    for row in train_rows:
        combo = _combo(row["seeds"])
        if combo in sealed_combos:
            problems.append(f"봉인 조합 {list(combo)}이 학습 과제 {row['task_id']}에 쓰임")
    for row in eval_rows or []:
        combo = _combo(row["seeds"])
        if combo not in sealed_combos:
            problems.append(f"평가 과제 {row['task_id']}가 봉인되지 않은 조합 {list(combo)}을 씀")
    for key in _all_keys(split):
        if any(part in key.lower() for part in FORBIDDEN_SPLIT_KEY_PARTS):
            problems.append(f"공개 분할 정보에 봉인 관련 필드 '{key}'가 있음")
    for combo in _int_lists(split):
        if combo in sealed_combos:
            problems.append(f"공개 분할 정보에 봉인 조합 {list(combo)}이 있음")
    return problems


def find_sealed_key_references(source_root: Path, allowed: tuple[str, ...]) -> list[str]:
    """source_root 아래 .py 파일 중 allowed 밖에서 봉인 시드 경로 키를 쓰는 곳을 찾는다."""
    problems: list[str] = []
    for path in sorted(source_root.rglob("*.py")):
        rel = path.relative_to(source_root).as_posix()
        if any(rel == a or (a.endswith("/") and rel.startswith(a)) for a in allowed):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if KEY_TOKEN in line:
                problems.append(f"{rel}:{number}: 허용되지 않은 곳에서 봉인 시드 키 참조")
    return problems


def _all_keys(obj: Any) -> list[str]:
    if isinstance(obj, dict):
        out = [str(k) for k in obj]
        for value in obj.values():
            out.extend(_all_keys(value))
        return out
    if isinstance(obj, list):
        return [k for item in obj for k in _all_keys(item)]
    return []


def _int_lists(obj: Any) -> list[tuple[int, ...]]:
    """중첩 구조 안의 정수 목록들을 순서 없는 조합으로 모은다."""
    if isinstance(obj, dict):
        return [c for value in obj.values() for c in _int_lists(value)]
    if isinstance(obj, list):
        if obj and all(isinstance(v, int) and not isinstance(v, bool) for v in obj):
            return [_combo(obj)]
        return [c for item in obj for c in _int_lists(item)]
    return []


def check(run_dir: Path) -> list[str]:
    paths = RunPaths(run_dir)
    needed = (paths.sealed_seeds, paths.train_inputs, paths.eval_inputs, paths.split)
    missing = [p for p in needed if not p.exists()]
    if missing:
        return [f"검사할 파일 없음: {p}" for p in missing]
    problems = find_sealed_violations(
        read_json(paths.sealed_seeds),
        read_jsonl(paths.train_inputs),
        read_json(paths.split),
        read_jsonl(paths.eval_inputs),
    )
    return problems + find_sealed_key_references(REPO_ROOT / "rsi", ALLOWED_READERS)


CHECKS = [Check(name="sealed_seeds", hole="2", stage="tasks", run=check)]
