"""예측(Predictor 얇은 판) — 조건 A·B·C와 기준선 ①·②의 답(FR4.1~FR4.3, FR4.5의 저장 부분, NFR9).

목적: 평가 과제 입력만 읽어(정답·봉인 파일은 열지 않음, ADR-006) 조건별 답을 낸다.
      A = 경험 없음, B = 사례 목록을 맥락에 넣음(실제로 넣은 사례 해시 기록), C = LoRA 어댑터.
      출력은 탐욕 해석·짧은 출력. 형식에 안 맞는 답은 지우지 않고 format_error=True로 남긴다.
      채점 규칙 `lenient-v1`(NFR9.3, 연구 책임자 Q1 A): A·B·C를 조건 인자 없는 함수 하나로 읽는다.
      줄마다 앞뒤 공백 제거 → 소문자 → 앞뒤의 * _ ` " ' . ! : 제거. 빈 줄을 뺀 첫 줄이 정확히
      continue/switch면 그 선택, 첫 줄에 두 단어가 다 있으면 형식 오류, 그 밖에는 어느 줄이든
      `choice: continue|switch`면 그 선택, 없으면 형식 오류.
      확신은 `confidence: <0~1>` 줄이 있을 때만 읽고, 없거나 범위 밖이면
      None("확신 없음", 형식 오류 아님). 이 규칙은 첫 줄기 첫 실행의 출력을 본 뒤에 정했다
      (audit ITER-13). 규칙 이름·코드 해시는 run_meta.json에 남는다.
      기준선 ① = 항상 continue(X 계속), ② = P(짧은 예산) 평균이 낮은 쪽(같으면 continue).
      B 예시 순서와 C 시드는 첫 줄기에서 1개씩이다(3회 반복은 U4).
실행: 직접 실행하지 않는다. `python scripts/skeleton.py`가 `run_predictions(...)`를 부른다.
결과 위치: `<run_dir>/predictions.jsonl` (한 줄 = Prediction).
"""

from __future__ import annotations

import inspect
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from rsi.judge.prompt import PromptTemplate, build_prompt
from rsi.paths import RunPaths
from rsi.schema import Prediction, TaskInput, read_json, read_jsonl, sha256_text, write_jsonl

SCORING_RULE = "lenient-v1"
EDGE_CHARS = " \t*_`\"'.!:"
CHOICE_WORDS = ("continue", "switch")
CHOICE_LINE = re.compile(r"^choice\s*:\s*(continue|switch)$")
CONFIDENCE_LINE = re.compile(r"^confidence\s*:\s*([0-9]*\.?[0-9]+)$")

Generate = Callable[[list[str], Path | None], list[str]]


def normalize_line(line: str) -> str:
    """앞뒤 공백 제거 → 소문자 → 앞뒤 장식 문자 제거. 줄 안쪽은 그대로 둔다."""
    return line.strip().lower().strip(EDGE_CHARS)


def read_choice(lines: list[str]) -> str | None:
    """정규화된 비어 있지 않은 줄들에서 선택을 읽는다. 못 읽으면 None(형식 오류)."""
    if not lines:
        return None
    first = lines[0]
    if first in CHOICE_WORDS:
        return first
    if all(word in first for word in CHOICE_WORDS):
        return None
    for line in lines:
        match = CHOICE_LINE.match(line)
        if match:
            return match.group(1)
    return None


def read_confidence(lines: list[str]) -> float | None:
    """첫 `confidence:` 줄의 0~1 값. 없거나 범위 밖이면 None(확신 없음)."""
    for line in lines:
        match = CONFIDENCE_LINE.match(line)
        if match:
            value = float(match.group(1))
            return value if 0.0 <= value <= 1.0 else None
    return None


def parse_output(text: str) -> tuple[str | None, float | None, bool]:
    """(choice, confidence, format_error). 조건(A·B·C)과 상관없이 같은 규칙(lenient-v1)."""
    lines = [n for n in (normalize_line(line) for line in text.splitlines()) if n]
    choice = read_choice(lines)
    if choice is None:
        return None, None, True
    return choice, read_confidence(lines), False


def scoring_rule_source() -> str:
    """채점 규칙을 이루는 코드(상수 + 함수)의 원문. 바뀌면 해시가 바뀐다."""
    parts = [
        f"SCORING_RULE={SCORING_RULE!r}",
        f"EDGE_CHARS={EDGE_CHARS!r}",
        f"CHOICE_WORDS={CHOICE_WORDS!r}",
        f"CHOICE_LINE={CHOICE_LINE.pattern!r}",
        f"CONFIDENCE_LINE={CONFIDENCE_LINE.pattern!r}",
    ]
    for function in (normalize_line, read_choice, read_confidence, parse_output):
        parts.append(inspect.getsource(function))
    return "\n".join(parts)


def scoring_rule_sha256(source: str | None = None) -> str:
    return sha256_text(scoring_rule_source() if source is None else source)


def baseline_predictions(inputs: list[TaskInput]) -> list[Prediction]:
    out: list[Prediction] = []
    for task in inputs:
        out.append(Prediction(task.task_id, "baseline1", "", "continue", None, False))
        x_mean = sum(task.x_p) / len(task.x_p)
        y_mean = sum(task.y_p) / len(task.y_p)
        choice = "continue" if x_mean <= y_mean else "switch"
        out.append(Prediction(task.task_id, "baseline2", "", choice, None, False))
    return out


def predict_condition(
    condition: str,
    inputs: list[TaskInput],
    template: PromptTemplate,
    generate: Generate,
    cases: list[dict[str, Any]] | None = None,
    adapter: tuple[str, Path] | None = None,
) -> list[Prediction]:
    """조건 하나의 답. cases는 B만, adapter=(adapter_id, 경로)는 C만 준다."""
    built = [build_prompt(template, task.to_dict(), cases) for task in inputs]
    raw = generate([b.text for b in built], adapter[1] if adapter else None)
    if len(raw) != len(inputs):
        raise RuntimeError(f"조건 {condition}: 답 수 {len(raw)}가 과제 수 {len(inputs)}와 다름")
    out = []
    for task, prompt, text in zip(inputs, built, raw, strict=True):
        choice, confidence, format_error = parse_output(text)
        out.append(
            Prediction(
                task_id=task.task_id,
                condition=condition,
                raw_text=text,
                choice=choice,
                confidence=confidence,
                format_error=format_error,
                context_case_hash=prompt.context_case_hash,
                adapter_id=adapter[0] if adapter else None,
            )
        )
    return out


def run_predictions(
    paths: RunPaths,
    template: PromptTemplate,
    generate: Generate,
    log: Callable[[str], None] = print,
) -> list[Prediction]:
    """평가 입력·사례 목록·어댑터 기록만 읽어 A·B·C·기준선 답을 쓴다."""
    inputs = [TaskInput.from_dict(row) for row in read_jsonl(paths.eval_inputs)]
    if not inputs:
        raise RuntimeError("평가 과제 입력이 없음")
    cases = read_json(paths.case_list)["cases"]
    adapters = read_json(paths.adapter_record)["adapters"]
    predictions = baseline_predictions(inputs)
    predictions += predict_condition("A", inputs, template, generate)
    log(f"[예측] A {len(inputs)}개 끝")
    predictions += predict_condition("B", inputs, template, generate, cases=cases)
    log(f"[예측] B {len(inputs)}개 끝 (맥락 사례 {len(cases)}개)")
    for record in adapters:
        location = paths.run_dir / record["location"]
        adapter = (record["adapter_id"], location)
        predictions += predict_condition("C", inputs, template, generate, adapter=adapter)
        log(f"[예측] C({record['adapter_id']}) {len(inputs)}개 끝")
    write_jsonl(paths.predictions, [p.to_dict() for p in predictions])
    return predictions
