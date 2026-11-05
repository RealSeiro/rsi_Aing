"""판정(얇은 판) — FR4.5 집계, FR6.1·FR6.2, NFR2.1, NFR3, NFR9.1.

목적:
- 쌍둥이 한 쌍(같은 설정 쌍·같은 시드 조합의 a/b)을 1단위로 센다. 두 답이 고른 설정이 엇갈리면 오답,
  한쪽이라도 형식 오류면 형식 오류(정확도에서는 맞지 않은 것으로 세고, 개수·비율을 따로 적는다).
  기준선 ①·②는 순서와 상관없는 조건이라 쌍둥이 규칙을 쓰지 않고,
  과제별 정오의 평균을 단위 점수로 쓴다.
- 같은 조건의 반복(C 어댑터 여러 개 등)은 단위마다 평균한다(첫 줄기는 1회).
- 설정 쌍 단위 부트스트랩 95% CI(C − B, C − 기준선 ①, C − 기준선 ②).
- 판정 순서: 역방향 → 지지 → 반박 → 약한 효과.
  문턱은 아래 동결 상수 그대로다(바꾸려면 연구 책임자 승인).
  비교 전 소수 10자리로 반올림해 부동소수 오차(예: 0.6 − 0.55)만 없앤다. 문턱 자체는 바꾸지 않는다.
- "사람이 확인할 항목"(human_check, NFR4.8·4.9): 판정에는 쓰지 않는 진단 칸이다.
  조건(A·B·C)별 형식 오류 수·확신 없음 수·"계속" 비율·서로 다른 (선택, 확신) 답 수·
  입력과 무관한 답 표시, C 확신 분포, 확신 < 0.5 학습 과제 수(task_report),
  천장 효과(헷갈리는 평가 과제 = 기준선 ②가 틀린 과제의 비율과 그 부분집합의 조건별 정확도),
  브라이어(모든 LLM 조건이 확신을 낸 쌍둥이 쌍만, 쌍 수 함께).
  값이 없으면 None 대신 "없음"/"기록 없음"을 쓴다.
실행: 직접 실행하지 않는다. `python scripts/skeleton.py`가 `evaluate_run(...)`을 부른다.
결과 위치: `<run_dir>/verdict_table.json`, `<run_dir>/verdict_table.md`.
읽는 파일: 평가 과제 입력(쌍 묶기용), 평가 정답, 예측, 과제 보고서(task_report.json, 개수만).
          봉인 파일은 열지 않는다.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np

from rsi.paths import RunPaths
from rsi.schema import (
    Prediction,
    TaskAnswer,
    TaskInput,
    Verdict,
    read_json,
    read_jsonl,
    write_json,
)

# 동결 판정 문턱(aidlc-docs/inception/01-requirements.md "판정 기준", 요구사항 FR6.2).
# 바꾸지 않는다.
REVERSE_MAX_DIFF = -0.02  # 역방향: C − B ≤ −2%p (그리고 CI 상한 < 0)
SUPPORT_MIN_DIFF = 0.05  # 지지: C − B ≥ 5%p (그리고 CI 하한 > 0, 기준선 ①·② CI 하한 > 0)
REFUTE_MAX_ABS_DIFF = 0.02  # 반박: CI가 0 포함이고 |C − B| < 2%p, 또는 C − 기준선 ② CI 하한 ≤ 0
FLOAT_DECIMALS = 10
MODEL_CONDITIONS = ("A", "B", "C")
BASELINES = ("baseline1", "baseline2")
LABEL_KO = {"reverse": "역방향", "support": "지지", "refute": "반박", "weak": "약한 효과"}
NONE_KO = "없음"

Unit = tuple[str, tuple[int, ...]]


def _r(value: float) -> float:
    return round(value, FLOAT_DECIMALS)


def decide(stats: dict[str, float]) -> Verdict:
    """처음 맞는 판정 하나.

    stats 키: c_minus_b, ci_low, ci_high, c_minus_b1_ci_low, c_minus_b2_ci_low.
    """
    diff, low, high = _r(stats["c_minus_b"]), _r(stats["ci_low"]), _r(stats["ci_high"])
    b1_low, b2_low = _r(stats["c_minus_b1_ci_low"]), _r(stats["c_minus_b2_ci_low"])
    if high < 0 and diff <= REVERSE_MAX_DIFF:
        label = "reverse"
    elif diff >= SUPPORT_MIN_DIFF and low > 0 and b1_low > 0 and b2_low > 0:
        label = "support"
    elif (low <= 0 <= high and abs(diff) < REFUTE_MAX_ABS_DIFF) or b2_low <= 0:
        label = "refute"
    else:
        label = "weak"
    return Verdict(label, diff, low, high, b1_low, b2_low)


def twin_outcome(
    tasks: tuple[TaskInput, TaskInput], preds: tuple[Prediction, Prediction], better: str
) -> str:
    """쌍둥이 한 쌍의 결과: correct / wrong / format_error. better = T 평균이 낮은 설정."""
    if any(p.format_error for p in preds):
        return "format_error"
    chosen = {
        task.x_config if pred.choice == "continue" else task.y_config
        for task, pred in zip(tasks, preds, strict=True)
    }
    if len(chosen) != 1:
        return "wrong"
    return "correct" if chosen == {better} else "wrong"


def score_units(
    inputs: list[TaskInput], answers: list[TaskAnswer], predictions: list[Prediction]
) -> tuple[dict[str, dict[Unit, float]], dict[str, dict[str, int]]]:
    """조건별 단위 점수(0~1)와 조건별 형식 오류 개수(단위 기준)."""
    answer = {a.task_id: a.answer for a in answers}
    units: dict[Unit, dict[str, TaskInput]] = defaultdict(dict)
    for task in inputs:
        units[(task.pair_id, tuple(sorted(task.seeds)))][task.twin] = task
    incomplete = [u for u, twins in units.items() if set(twins) != {"a", "b"}]
    if incomplete:
        raise ValueError(f"쌍둥이가 빠진 단위: {incomplete}")
    better = {u: _better_config(t["a"], answer[t["a"].task_id]) for u, t in units.items()}
    by_condition: dict[str, dict[Any, dict[str, Prediction]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for pred in predictions:
        repeat = pred.adapter_id or pred.context_case_hash or "-"
        by_condition[pred.condition][repeat][pred.task_id] = pred
    scores: dict[str, dict[Unit, float]] = {}
    errors: dict[str, dict[str, int]] = {}
    for condition in MODEL_CONDITIONS + BASELINES:
        repeats = by_condition.get(condition)
        if not repeats:
            raise ValueError(f"조건 {condition}의 예측이 없음")
        scores[condition], errors[condition] = _score_condition(
            condition, repeats, units, better, answer
        )
    return scores, errors


def _better_config(task_a: TaskInput, answer_a: str) -> str:
    return task_a.x_config if answer_a == "continue" else task_a.y_config


def _score_condition(
    condition: str,
    repeats: dict[Any, dict[str, Prediction]],
    units: dict[Unit, dict[str, TaskInput]],
    better: dict[Unit, str],
    answer: dict[str, str],
) -> tuple[dict[Unit, float], dict[str, int]]:
    totals: dict[Unit, list[float]] = defaultdict(list)
    format_errors = 0
    for preds in repeats.values():
        for unit, twins in units.items():
            pair = (preds[twins["a"].task_id], preds[twins["b"].task_id])
            if condition in BASELINES:
                hits = [p.choice == answer[p.task_id] for p in pair]
                totals[unit].append(sum(hits) / 2)
                continue
            outcome = twin_outcome((twins["a"], twins["b"]), pair, better[unit])
            format_errors += outcome == "format_error"
            totals[unit].append(1.0 if outcome == "correct" else 0.0)
    count = len(units) * len(repeats)
    return {u: sum(v) / len(v) for u, v in totals.items()}, {
        "format_errors": format_errors,
        "units": count,
        "repeats": len(repeats),
    }


def bootstrap_diff(
    first: dict[Unit, float], second: dict[Unit, float], n: int, seed: int
) -> tuple[float, float, float]:
    """(first − second) 정확도 차이와 설정 쌍 단위 재표집 95% CI."""
    by_pair: dict[str, list[Unit]] = defaultdict(list)
    for unit in sorted(first):
        by_pair[unit[0]].append(unit)
    pairs = sorted(by_pair)
    diff = float(np.mean([first[u] for u in first]) - np.mean([second[u] for u in first]))
    rng = np.random.default_rng(seed)
    samples = []
    for _ in range(n):
        chosen = [u for i in rng.integers(0, len(pairs), len(pairs)) for u in by_pair[pairs[i]]]
        samples.append(np.mean([first[u] for u in chosen]) - np.mean([second[u] for u in chosen]))
    low, high = np.percentile(samples, [2.5, 97.5])
    return diff, float(low), float(high)


def evaluate_run(paths: RunPaths, cfg: dict[str, Any]) -> dict[str, Any]:
    """판정표를 만들어 JSON·Markdown으로 쓰고 돌려준다."""
    inputs = [TaskInput.from_dict(r) for r in read_jsonl(paths.eval_inputs)]
    answers = [TaskAnswer.from_dict(r) for r in read_jsonl(paths.eval_answers)]
    predictions = [Prediction.from_dict(r) for r in read_jsonl(paths.predictions)]
    scores, errors = score_units(inputs, answers, predictions)
    n, seed = cfg["bootstrap"], cfg["bootstrap_seed"]
    accuracy = {c: float(np.mean(list(s.values()))) for c, s in scores.items()}
    comparisons = {}
    for name, other in (
        ("c_minus_b", "B"),
        ("c_minus_baseline1", "baseline1"),
        ("c_minus_baseline2", "baseline2"),
    ):
        diff, low, high = bootstrap_diff(scores["C"], scores[other], n, seed)
        comparisons[name] = {"diff": diff, "ci_low": low, "ci_high": high}
    verdict = decide(
        {
            "c_minus_b": comparisons["c_minus_b"]["diff"],
            "ci_low": comparisons["c_minus_b"]["ci_low"],
            "ci_high": comparisons["c_minus_b"]["ci_high"],
            "c_minus_b1_ci_low": comparisons["c_minus_baseline1"]["ci_low"],
            "c_minus_b2_ci_low": comparisons["c_minus_baseline2"]["ci_low"],
        }
    )
    table = _table(inputs, scores, errors, accuracy, comparisons, verdict, cfg)
    report = read_json(paths.task_report) if paths.task_report.exists() else None
    table["human_check"] = human_check(inputs, answers, predictions, scores, report)
    write_json(paths.verdict_json, table)
    paths.verdict_md.write_text(render_markdown(table), encoding="utf-8", newline="\n")
    return table


def _table(
    inputs: list[TaskInput],
    scores: dict[str, dict[Unit, float]],
    errors: dict[str, dict[str, int]],
    accuracy: dict[str, float],
    comparisons: dict[str, dict[str, float]],
    verdict: Verdict,
    cfg: dict[str, Any],
) -> dict[str, Any]:
    units = scores["C"]
    format_errors = {
        c: {
            "count": e.get("format_errors", 0),
            "units": e.get("units", 0),
            "rate": e.get("format_errors", 0) / e["units"] if e.get("units") else 0.0,
            "repeats": e.get("repeats", 0),
        }
        for c, e in errors.items()
    }
    return {
        "verdict": verdict.label,
        "verdict_ko": LABEL_KO[verdict.label],
        "accuracy": accuracy,
        "comparisons": comparisons,
        "gain_vs_a": {c: accuracy[c] - accuracy["A"] for c in ("B", "C")},
        "format_errors": format_errors,
        "n_units": len(units),
        "n_config_pairs": len({u[0] for u in units}),
        "seeds_per_task": len(inputs[0].seeds),
        "bootstrap": {"n": cfg["bootstrap"], "seed": cfg["bootstrap_seed"], "unit": "config_pair"},
        "thresholds": {
            "reverse_max_diff": REVERSE_MAX_DIFF,
            "support_min_diff": SUPPORT_MIN_DIFF,
            "refute_max_abs_diff": REFUTE_MAX_ABS_DIFF,
        },
        "failed_splits": [],
    }


# ---------------------------------------------------- 사람이 확인할 항목(진단, 판정과 무관)


def condition_diagnostics(predictions: list[Prediction]) -> dict[str, dict[str, Any]]:
    """조건(A·B·C)별 형식 오류·확신 없음·"계속" 비율·서로 다른 답 수·입력과 무관한 답 표시."""
    out: dict[str, dict[str, Any]] = {}
    for condition in MODEL_CONDITIONS:
        preds = [p for p in predictions if p.condition == condition]
        parsed = [p for p in preds if not p.format_error]
        distinct = {(p.choice, p.confidence) for p in preds}
        out[condition] = {
            "predictions": len(preds),
            "format_errors": len(preds) - len(parsed),
            "no_confidence": sum(1 for p in parsed if p.confidence is None),
            "continue_ratio": (
                sum(p.choice == "continue" for p in parsed) / len(parsed) if parsed else NONE_KO
            ),
            "distinct_answers": len(distinct),
            "input_independent": len(preds) > 1 and len(distinct) == 1,
        }
    return out


def confidence_distribution(predictions: list[Prediction], condition: str = "C") -> dict[str, int]:
    """조건 하나가 낸 확신 값별 개수. 확신 없음·형식 오류는 따로 센다."""
    counts: dict[str, int] = defaultdict(int)
    for p in predictions:
        if p.condition != condition:
            continue
        if p.format_error:
            counts["형식 오류"] += 1
        elif p.confidence is None:
            counts["확신 없음"] += 1
        else:
            counts[f"{p.confidence:g}"] += 1
    return dict(sorted(counts.items())) or {NONE_KO: 0}


def ceiling_diagnostics(
    inputs: list[TaskInput],
    answers: list[TaskAnswer],
    predictions: list[Prediction],
    scores: dict[str, dict[Unit, float]],
) -> dict[str, Any]:
    """헷갈리는 평가 과제 비율과 그 부분집합 정확도.

    헷갈리는 과제 = 기준선 ②(짧은 결과 평균이 낮은 쪽)가 T 정답과 어긋나는 과제.
    """
    answer = {a.task_id: a.answer for a in answers}
    b2 = {p.task_id: p.choice for p in predictions if p.condition == "baseline2"}
    confusing = {t.task_id for t in inputs if b2.get(t.task_id) != answer[t.task_id]}
    units = {(t.pair_id, tuple(sorted(t.seeds))) for t in inputs if t.task_id in confusing}
    subset: dict[str, Any] = {}
    for condition, by_unit in scores.items():
        chosen = [by_unit[u] for u in units if u in by_unit]
        subset[condition] = float(np.mean(chosen)) if chosen else NONE_KO
    return {
        "confusing_tasks": len(confusing),
        "eval_tasks": len(inputs),
        "confusing_ratio": len(confusing) / len(inputs) if inputs else NONE_KO,
        "confusing_units": len(units),
        "subset_accuracy": subset,
    }


def brier_common_subset(
    inputs: list[TaskInput], answers: list[TaskAnswer], predictions: list[Prediction]
) -> dict[str, Any]:
    """모든 LLM 조건(모든 반복)이 쌍둥이 둘 다에 확신을 낸 쌍에서만 브라이어 점수를 계산한다."""
    answer = {a.task_id: a.answer for a in answers}
    twins: dict[Unit, list[str]] = defaultdict(list)
    for t in inputs:
        twins[(t.pair_id, tuple(sorted(t.seeds)))].append(t.task_id)
    by_task: dict[str, list[Prediction]] = defaultdict(list)
    for p in predictions:
        if p.condition in MODEL_CONDITIONS:
            by_task[p.task_id].append(p)

    def usable(task_id: str) -> bool:
        preds = by_task.get(task_id, [])
        present = {p.condition for p in preds}
        has_all = present == set(MODEL_CONDITIONS)
        return has_all and all(not p.format_error and p.confidence is not None for p in preds)

    common = [u for u, ids in twins.items() if all(usable(i) for i in ids)]
    result: dict[str, Any] = {}
    for condition in MODEL_CONDITIONS:
        errors = []
        for unit in common:
            for task_id in twins[unit]:
                for p in by_task[task_id]:
                    if p.condition != condition:
                        continue
                    prob_x = p.confidence if p.choice == "continue" else 1.0 - p.confidence
                    truth = 1.0 if answer[task_id] == "continue" else 0.0
                    errors.append((prob_x - truth) ** 2)
        result[condition] = float(np.mean(errors)) if errors else NONE_KO
    return {"common_pairs": len(common), "total_pairs": len(twins), "by_condition": result}


def human_check(
    inputs: list[TaskInput],
    answers: list[TaskAnswer],
    predictions: list[Prediction],
    scores: dict[str, dict[Unit, float]],
    task_report: dict[str, Any] | None,
) -> dict[str, Any]:
    """판정표 맨 위 "사람이 확인할 항목". 판정(decide)에는 들어가지 않는다."""
    low = "기록 없음"
    if task_report is not None and "low_confidence_train_tasks" in task_report:
        low = task_report["low_confidence_train_tasks"]
    return {
        "conditions": condition_diagnostics(predictions),
        "c_confidence_distribution": confidence_distribution(predictions, "C"),
        "low_confidence_train_tasks": low,
        "ceiling": ceiling_diagnostics(inputs, answers, predictions, scores),
        "brier": brier_common_subset(inputs, answers, predictions),
    }


def _fmt(value: Any, percent: bool = False, digits: int = 3) -> str:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return str(value)
    return f"{100 * value:.1f}%" if percent else f"{value:.{digits}f}"


def render_human_check(check: dict[str, Any]) -> list[str]:
    lines = [
        "## 사람이 확인할 항목 (진단 — 자동 판정에는 쓰지 않음)",
        "",
        "| 조건 | 예측 수 | 형식 오류 | 확신 없음 | "
        '"계속" 비율 | 서로 다른 답 | 입력과 무관한 답 |',
        "|---|---|---|---|---|---|---|",
    ]
    for cond, d in check["conditions"].items():
        lines.append(
            f"| {cond} | {d['predictions']} | {d['format_errors']} | {d['no_confidence']} | "
            f"{_fmt(d['continue_ratio'], percent=True)} | {d['distinct_answers']} | "
            f"{'**예**' if d['input_independent'] else '아니오'} |"
        )
    ceiling, brier = check["ceiling"], check["brier"]
    dist = ", ".join(f"{k}: {v}" for k, v in check["c_confidence_distribution"].items())
    subset = ", ".join(
        f"{c} {_fmt(v, percent=True)}" for c, v in ceiling["subset_accuracy"].items()
    )
    scores = ", ".join(f"{c} {_fmt(v)}" for c, v in brier["by_condition"].items())
    lines += [
        "",
        f"- C 확신 분포: {dist}",
        f"- 확신 < 0.5 학습 과제 수: {check['low_confidence_train_tasks']}",
        f"- 천장 효과: 헷갈리는 평가 과제 {ceiling['confusing_tasks']}/{ceiling['eval_tasks']}"
        f" ({_fmt(ceiling['confusing_ratio'], percent=True)}), 쌍 {ceiling['confusing_units']}개",
        f"- 헷갈리는 부분집합 정확도: {subset}",
        f"- 브라이어(공통 부분집합 쌍 {brier['common_pairs']}/{brier['total_pairs']}): {scores}",
        "",
    ]
    return lines


def pct(value: float) -> str:
    return f"{100 * value:+.1f}%p"


def render_markdown(table: dict[str, Any]) -> str:
    lines = ["# 판정표 (첫 줄기 — 숫자에는 의미를 두지 않는다)", ""]
    if "human_check" in table:
        lines += render_human_check(table["human_check"])
        lines += ["## 판정", ""]
    lines += [
        f"- 판정: **{table['verdict_ko']}** (`{table['verdict']}`)",
        f"- 단위: 쌍둥이 쌍 {table['n_units']}개, 설정 쌍 {table['n_config_pairs']}개, "
        f"과제당 시드 {table['seeds_per_task']}개",
        f"- 부트스트랩: {table['bootstrap']['n']}회, "
        f"시드 {table['bootstrap']['seed']}, 설정 쌍 단위",
        "",
        "| 조건 | 정확도 | 형식 오류 수 | 형식 오류 비율 | 반복 수 |",
        "|---|---|---|---|---|",
    ]
    for cond, acc in table["accuracy"].items():
        fe = table["format_errors"][cond]
        lines.append(
            f"| {cond} | {100 * acc:.1f}% | {fe['count']} | "
            f"{100 * fe['rate']:.1f}% | {fe['repeats']} |"
        )
    lines += ["", "| 비교 | 차이 | 95% CI 하한 | 95% CI 상한 |", "|---|---|---|---|"]
    for name, comp in table["comparisons"].items():
        lines.append(
            f"| {name} | {pct(comp['diff'])} | {pct(comp['ci_low'])} | {pct(comp['ci_high'])} |"
        )
    lines += [
        "",
        f"- 이득 지표(조건 − A): B {pct(table['gain_vs_a']['B'])}, "
        f"C {pct(table['gain_vs_a']['C'])}",
        f"- 실패한 접힘: {table['failed_splits'] or '없음'}",
        "",
    ]
    return "\n".join(lines)
