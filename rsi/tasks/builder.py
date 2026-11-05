"""과제 생성(얇은 판) — FR3.1~FR3.4, ADR-003·006.

목적:
- 설정 쌍(같은 손잡이 종류 안의 설정 쌍, 기준 포함)마다 시드 조합 하나의 P 결과 2개로 과제를 만든다.
- 정답은 T(긴 예산) 시드 평균 손실이 낮은 쪽이다(실제로 잰 값만, 모델 자기 보고 없음).
- X·Y 순서를 바꾼 쌍둥이 과제(twin a/b)를 만든다.
- 시드 조합을 학습용/평가용으로 나누고, 평가용 조합은 봉인 파일에만 적는다(공개 분할 정보에는 없음).
- 먼 시험 접힘 1개: 손잡이 종류 하나(held_out_knob)를 통째로 빼고 나머지로 학습, 빠진 종류로 평가.
- B·C 공용 사례 목록(case_list.json): 학습 과제를 시드 고정 순서로 섞어 판단 모델의 맥락 한도
  (토큰 수, 판단 모델 토크나이저로 셈) 안에 들어가는 만큼 담고 ID 집합 해시를 남긴다.
- 역할별 파일을 따로 쓴다: 과제 입력(정답 없음)·정답·분할·봉인 시드·사례 목록(ADR-006).
- 확신 라벨 `measured-pairwise-v1`(NFR1.9, 연구 책임자 Q2 A): 학습 과제만, T 결과의 모든
  (X 시드, Y 시드) 짝 중 정답 쪽 손실이 더 낮은 짝의 비율(같으면 0.5), 소수 4자리.
  평균과 짝 다수가 어긋나 0.5 미만이 되어도 고치지 않고 쓰며 그 수를 task_report에 센다.
  평가 과제의 확신은 계산하지도, 어떤 파일에 쓰지도 않는다(누출 방지).
실행: 직접 실행하지 않는다. `python scripts/skeleton.py`가 부른다.
결과 위치: `<run_dir>/tasks/` (train_inputs.jsonl, train_answers.jsonl, eval_inputs.jsonl,
           eval_answers.jsonl, split.json, sealed_seeds.json, case_list.json, task_report.json).
"""

from __future__ import annotations

import itertools
import random
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from rsi.paths import RunPaths
from rsi.schema import (
    CaseList,
    SealedSeeds,
    Split,
    TaskAnswer,
    TaskInput,
    WorldConfig,
    case_list_hash,
    write_json,
    write_jsonl,
)

CONFIDENCE_LABEL_RULE = "measured-pairwise-v1"
CONFIDENCE_DECIMALS = 4


def pairwise_confidence(better_values: list[float], other_values: list[float]) -> float:
    """정답 쪽(better) T 값이 다른 쪽보다 낮은 (시드, 시드) 짝의 비율. 같으면 0.5로 센다."""
    if not better_values or not other_values:
        raise ValueError("확신 라벨: T 결과가 없는 쪽이 있음")
    score = 0.0
    for better, other in itertools.product(better_values, other_values):
        score += 1.0 if better < other else 0.5 if better == other else 0.0
    return round(score / (len(better_values) * len(other_values)), CONFIDENCE_DECIMALS)


@dataclass
class TaskSet:
    split: Split
    sealed: SealedSeeds
    train_inputs: list[TaskInput] = field(default_factory=list)
    train_answers: list[TaskAnswer] = field(default_factory=list)
    eval_inputs: list[TaskInput] = field(default_factory=list)
    eval_answers: list[TaskAnswer] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


def split_seed_combos(
    seeds: tuple[int, ...], per_task: int, eval_count: int, split_seed: int
) -> tuple[list[tuple[int, ...]], list[tuple[int, ...]]]:
    """시드 조합을 학습용/평가용으로 나눈다(조합 단위 분할, FR3.3). 평가용이 봉인 대상."""
    combos = list(itertools.combinations(sorted(seeds), per_task))
    if not 0 < eval_count < len(combos):
        raise ValueError(f"평가 조합 수 {eval_count}는 1 이상 {len(combos) - 1} 이하여야 함")
    sealed = sorted(random.Random(split_seed).sample(combos, eval_count))
    train = [c for c in combos if c not in sealed]
    return train, sealed


def build_tasks(world: WorldConfig, rows: list[dict[str, Any]], cfg: dict[str, Any]) -> TaskSet:
    """세계 표 행(dict)과 과제 설정으로 과제·정답·분할·봉인 조합을 만든다."""
    held_out = cfg["held_out_knob"]
    if held_out not in world.knobs or len(world.knobs) < 2:
        raise ValueError(f"빼 둘 종류 {held_out!r}가 없거나 종류가 2개 미만: {sorted(world.knobs)}")
    train_combos, eval_combos = split_seed_combos(
        world.seeds, cfg["seeds_per_task"], cfg["eval_combo_count"], cfg["split_seed"]
    )
    split_id = f"far-{held_out}"
    held_out_configs = world.members(held_out)[1:]
    taskset = TaskSet(
        split=Split(
            split_id=split_id,
            kind="far",
            held_out_knob=held_out,
            held_out_configs=held_out_configs,
            train_seed_combos=[list(c) for c in train_combos],
            split_seed=cfg["split_seed"],
        ),
        sealed=SealedSeeds(split_id=split_id, eval_seed_combos=[list(c) for c in eval_combos]),
    )
    p_values, t_values = _measured_values(rows)
    t_means = {cid: sum(v) / len(v) for cid, v in t_values.items()}
    for knob in world.knobs:
        role, combos = ("eval", eval_combos) if knob == held_out else ("train", train_combos)
        for a, b in itertools.combinations(sorted(world.members(knob)), 2):
            better = _better(a, b, t_means, taskset.skipped)
            if better is None:
                continue
            confidence = None
            if role == "train":  # 평가 과제의 확신은 계산하지 않는다
                other = b if better == a else a
                confidence = pairwise_confidence(t_values[better], t_values[other])
            for combo in combos:
                context = _TaskContext(world, split_id, role, knob, combo, cfg["p_decimals"])
                _add_twins(taskset, context, (a, b), (better, confidence), p_values)
    return taskset


@dataclass(frozen=True)
class _TaskContext:
    world: WorldConfig
    split_id: str
    role: str
    knob: str
    combo: tuple[int, ...]
    decimals: int


def _measured_values(
    rows: list[dict[str, Any]],
) -> tuple[dict[tuple[str, int], float], dict[str, list[float]]]:
    """성공한 행만 쓴다. P는 (설정, 시드)별 값, T는 설정별 시드 값 목록."""
    p_values: dict[tuple[str, int], float] = {}
    t_values: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        if row["failed"]:
            continue
        if row["budget"] == "P":
            p_values[(row["config_id"], int(row["seed"]))] = float(row["val_bpc"])
        elif row["budget"] == "T":
            t_values[row["config_id"]].append(float(row["val_bpc"]))
    return p_values, dict(t_values)


def _better(a: str, b: str, t_means: dict[str, float], skipped: list[str]) -> str | None:
    if a not in t_means or b not in t_means:
        skipped.append(f"{a}__{b}: T 결과가 없는 설정이 있어 과제를 만들지 않음")
        return None
    if t_means[a] == t_means[b]:
        skipped.append(f"{a}__{b}: T 평균이 같아 정답을 정할 수 없음")
        return None
    return a if t_means[a] < t_means[b] else b


def _add_twins(
    taskset: TaskSet,
    ctx: _TaskContext,
    pair: tuple[str, str],
    label: tuple[str, float | None],
    p_values: dict[tuple[str, int], float],
) -> None:
    a, b = pair
    better, confidence = label
    missing = [(c, s) for c in pair for s in ctx.combo if (c, s) not in p_values]
    pair_id = f"{a}__{b}"
    if missing:
        taskset.skipped.append(f"{pair_id} 시드 {list(ctx.combo)}: P 결과 없음 {missing}")
        return
    for twin, (x, y) in (("a", (a, b)), ("b", (b, a))):
        task_id = f"{ctx.role}-{pair_id}-s{'-'.join(map(str, ctx.combo))}-{twin}"
        task = TaskInput(
            task_id=task_id,
            split_id=ctx.split_id,
            role=ctx.role,
            pair_id=pair_id,
            twin=twin,
            knob=ctx.knob,
            x_config=x,
            y_config=y,
            x_settings=ctx.world.settings(x),
            y_settings=ctx.world.settings(y),
            seeds=list(ctx.combo),
            x_p=[round(p_values[(x, s)], ctx.decimals) for s in ctx.combo],
            y_p=[round(p_values[(y, s)], ctx.decimals) for s in ctx.combo],
            p_steps=ctx.world.budgets["P"],
            t_steps=ctx.world.budgets["T"],
        )
        answer = TaskAnswer(
            task_id=task_id,
            answer="continue" if better == x else "switch",
            confidence=confidence,
        )
        if ctx.role == "train":
            taskset.train_inputs.append(task)
            taskset.train_answers.append(answer)
        else:
            taskset.eval_inputs.append(task)
            taskset.eval_answers.append(answer)


def build_case_list(
    taskset: TaskSet,
    model: str,
    count_tokens: Callable[[str], int],
    render_case: Callable[[dict[str, Any], str], str],
    token_budget: int,
    order_seed: int,
) -> CaseList:
    """B·C 공용 사례 목록. 시드 고정 순서로 섞고, 맥락 한도 안에 들어가는 사례만 담는다.

    사례마다 실제 정답과 실측 확신(confidence)을 함께 담는다(B 맥락 = C 학습 목표와 같은 값).
    render_case(사례, 정답)는 사례 dict의 confidence까지 넣어 토큰을 센다.
    """
    answers = {a.task_id: a for a in taskset.train_answers}
    inputs = {t.task_id: t for t in taskset.train_inputs}
    order = sorted(inputs)
    random.Random(order_seed).shuffle(order)
    chosen: list[str] = []
    cases: list[dict[str, Any]] = []
    total = 0
    for task_id in order:
        label = answers[task_id]
        case = {**inputs[task_id].to_dict(), "answer": label.answer, "confidence": label.confidence}
        tokens = count_tokens(render_case(case, label.answer))
        if total + tokens > token_budget:
            continue
        chosen.append(task_id)
        cases.append(case)
        total += tokens
    if not chosen:
        raise ValueError(f"맥락 한도 {token_budget}토큰 안에 들어가는 사례가 하나도 없음")
    return CaseList(
        split_id=taskset.split.split_id,
        kind="primary",
        model=model,
        case_ids=chosen,
        sha256=case_list_hash(chosen),
        token_count=total,
        token_budget=token_budget,
        cases=cases,
    )


def write_task_files(paths: RunPaths, taskset: TaskSet, case_list: CaseList) -> dict[str, Any]:
    """역할별 파일을 쓰고 요약(task_report.json 내용)을 돌려준다."""
    write_jsonl(paths.train_inputs, [t.to_dict() for t in taskset.train_inputs])
    write_jsonl(paths.train_answers, [a.to_dict() for a in taskset.train_answers])
    write_jsonl(paths.eval_inputs, [t.to_dict() for t in taskset.eval_inputs])
    write_jsonl(paths.eval_answers, [a.to_dict() for a in taskset.eval_answers])
    write_json(paths.split, taskset.split.to_dict())
    write_json(paths.sealed_seeds, taskset.sealed.to_dict())
    write_json(paths.case_list, case_list.to_dict())
    report = {
        "split_id": taskset.split.split_id,
        "train_tasks": len(taskset.train_inputs),
        "eval_tasks": len(taskset.eval_inputs),
        "case_count": len(case_list.case_ids),
        "case_tokens": case_list.token_count,
        "case_token_budget": case_list.token_budget,
        "case_list_sha256": case_list.sha256,
        "skipped": list(taskset.skipped),
        "confidence_label_rule": CONFIDENCE_LABEL_RULE,
        "low_confidence_train_tasks": sum(
            1 for a in taskset.train_answers if a.confidence is not None and a.confidence < 0.5
        ),
        "train_tasks_not_in_context": len(taskset.train_inputs) - len(case_list.case_ids),
    }
    write_json(paths.task_report, report)
    return report
