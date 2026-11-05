"""프롬프트 틀 채우기(FR4.1, NFR1.7) — 설정 값 + P 결과 + 출력 형식만 넣는다.

목적: `prompts/judge_v1.txt`(구역: case_header, task, format)를 읽어 조건별 프롬프트를 만든다.
      A·C = 과제 + 출력 형식. B = 사례 목록(사례마다 과제 + 실제로 잰 정답) + 과제 + 출력 형식이며,
      실제로 맥락에 넣은 사례 ID 해시(context_case_hash)를 함께 돌려준다(ADR-008).
      방향 판단 단계·문턱·원리는 이 코드와 틀 어디에도 넣지 않는다(1순위 원칙).
      사례의 정답 줄은 출력 형식과 같은 모양이다. 확신 칸에는 세계 표에서 실제로 잰 값
      (규칙 measured-pairwise-v1, 사례 dict의 confidence)을 쓴다. 값이 없으면 지어내지 않고 멈춘다.
실행: 직접 실행하지 않는다.
결과 위치: 파일을 쓰지 않는다.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rsi.schema import case_list_hash, sha256_file

SECTIONS = ("case_header", "task", "format")
SECTION_LINE = re.compile(r"^=== (\w+) ===$")


@dataclass(frozen=True)
class PromptTemplate:
    path: str
    sha256: str
    case_header: str
    task: str
    format: str


@dataclass(frozen=True)
class BuiltPrompt:
    text: str
    context_case_ids: list[str]
    context_case_hash: str | None


def load_template(path: Path) -> PromptTemplate:
    """구역 머리줄(`=== 이름 ===`)로 나뉜 틀을 읽는다. 구역이 빠지거나 더 있으면 멈춘다."""
    parts: dict[str, list[str]] = {}
    current: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        match = SECTION_LINE.match(line.strip())
        if match:
            current = match.group(1)
            if current in parts:
                raise ValueError(f"{path}: 구역 '{current}'가 두 번 나옴")
            parts[current] = []
        elif current is not None:
            parts[current].append(line)
        elif line.strip():
            raise ValueError(f"{path}: 구역 머리줄 앞에 글이 있음")
    if sorted(parts) != sorted(SECTIONS):
        raise ValueError(f"{path}: 구역은 {SECTIONS}여야 함, 실제 {sorted(parts)}")
    texts = {name: "\n".join(lines).strip() for name, lines in parts.items()}
    return PromptTemplate(path=str(path), sha256=sha256_file(path), **texts)


def format_settings(settings: dict[str, Any]) -> str:
    return ", ".join(f"{key}={json.dumps(settings[key])}" for key in sorted(settings))


def format_values(values: list[float]) -> str:
    return ", ".join(json.dumps(v) for v in values)


def render_task(template: PromptTemplate, task: dict[str, Any]) -> str:
    return template.task.format(
        x_settings=format_settings(task["x_settings"]),
        y_settings=format_settings(task["y_settings"]),
        x_p=format_values(task["x_p"]),
        y_p=format_values(task["y_p"]),
        p_steps=task["p_steps"],
        t_steps=task["t_steps"],
    )


def answer_text(answer: str, confidence: float | None) -> str:
    """정답 줄(사례·C 학습 목표). 출력 형식과 같은 두 줄. 확신은 실측 값만 받는다."""
    if confidence is None or not 0.0 <= confidence <= 1.0:
        raise ValueError(f"정답 줄의 확신이 실측 값(0~1)이 아님: {confidence!r}")
    return f"choice: {answer}\nconfidence: {json.dumps(float(confidence))}"


def render_case(template: PromptTemplate, task: dict[str, Any], answer: str) -> str:
    """사례 하나(과제 + 정답 줄). task는 사례 목록의 사례 dict(confidence 칸 포함)."""
    return f"{render_task(template, task)}\n{answer_text(answer, task.get('confidence'))}"


def build_prompt(
    template: PromptTemplate, task: dict[str, Any], cases: list[dict[str, Any]] | None = None
) -> BuiltPrompt:
    """조건 A·C는 cases=None, 조건 B는 사례 목록의 cases(순서 = 예시 순서)를 넣는다."""
    body = f"{render_task(template, task)}\n{template.format}"
    if not cases:
        return BuiltPrompt(text=body, context_case_ids=[], context_case_hash=None)
    blocks = [render_case(template, case, case["answer"]) for case in cases]
    ids = [case["task_id"] for case in cases]
    text = template.case_header + "\n\n" + "\n\n".join(blocks) + "\n\nNew case:\n" + body
    return BuiltPrompt(text=text, context_case_ids=ids, context_case_hash=case_list_hash(ids))
