"""조건 C — LoRA 지도학습(JudgeTrainer 얇은 판, FR5.1, ADR-003·006, NFR4.7, NFR6.2).

목적: 학습 과제 입력·정답(TaskAnswer)과 사례 목록의 사례 ID로
      학습 예제(프롬프트 → 실제 정답 줄)를 만들고, 판단 모델에 LoRA를 붙여 짧게 학습한다.
      라벨은 TaskAnswer(선택 = 세계 표의 T 실측 시드 평균 비교, 확신 = measured-pairwise-v1
      실측 짝 비율)만 쓴다.
      사례 목록에 함께 적힌 answer는 쓰지 않는다.
      학습에 실제로 쓴 사례 ID로 해시를 다시 계산해 기록한다.
      스텝 수: 설정에 `steps_per_case`가 있으면 ceil(steps_per_case × 사례 수), 없으면 `steps`.
      어댑터 파일은 `<run_dir>/adapters/`(git 밖)에,
      위치·sha256·사례 해시·스텝별 손실은 adapter_record.json(git 안)에 쓴다.
      읽는 파일: 학습 입력·학습 정답·사례 목록뿐(평가 정답·봉인 파일은 열지 않음).
실행: 직접 실행하지 않는다. `python scripts/skeleton.py`가 `train_condition_c(...)`를 부른다.
결과 위치: `<run_dir>/adapters/<adapter_id>/`, `<run_dir>/adapter_record.json`.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from rsi.judge.prompt import PromptTemplate, answer_text, build_prompt
from rsi.paths import RunPaths
from rsi.schema import (
    AdapterRecord,
    TaskAnswer,
    TaskInput,
    case_list_hash,
    read_json,
    read_jsonl,
    sha256_bytes,
    sha256_file,
    write_json,
)


class Trainer(Protocol):
    model_name: str
    revision: str

    def train_adapter(
        self, examples: list[tuple[str, str]], out_dir: Path, lora: dict[str, Any], seed: int
    ) -> list[float]: ...


def build_training_examples(
    inputs: list[TaskInput],
    answers: list[TaskAnswer],
    case_ids: list[str],
    render_prompt: Callable[[dict[str, Any]], str],
) -> list[tuple[str, str]]:
    """(프롬프트, 목표 답) 목록. 라벨(선택·실측 확신)은 TaskAnswer에서만 온다.

    빠진 사례나 확신이 없는 라벨이 있으면 멈춘다(지어낸 값으로 채우지 않음).
    """
    by_id = {t.task_id: t for t in inputs}
    labels = {a.task_id: a for a in answers}
    missing = [cid for cid in case_ids if cid not in by_id or cid not in labels]
    if missing:
        raise ValueError(f"사례 목록의 ID가 학습 입력·정답에 없음: {missing}")
    no_confidence = [cid for cid in case_ids if labels[cid].confidence is None]
    if no_confidence:
        raise ValueError(f"실측 확신이 없는 학습 라벨: {no_confidence}")
    return [
        (
            render_prompt(by_id[cid].to_dict()),
            answer_text(labels[cid].answer, labels[cid].confidence),
        )
        for cid in case_ids
    ]


def lora_steps(lora: dict[str, Any], example_count: int) -> int:
    """학습 스텝 수. `steps_per_case`가 있으면 ceil(steps_per_case × 사례 수), 없으면 `steps`."""
    per_case = lora.get("steps_per_case")
    if per_case is None:
        return int(lora["steps"])
    if per_case <= 0 or example_count <= 0:
        raise ValueError(f"steps_per_case({per_case})와 사례 수({example_count})는 양수여야 함")
    return math.ceil(per_case * example_count)


def directory_sha256(directory: Path) -> str:
    """폴더 안 파일들의 (상대 경로, 해시)를 모아 만든 해시."""
    files = sorted(p for p in directory.rglob("*") if p.is_file())
    if not files:
        raise RuntimeError(f"어댑터 폴더가 비어 있음: {directory}")
    lines = [f"{p.relative_to(directory).as_posix()} {sha256_file(p)}" for p in files]
    return sha256_bytes("\n".join(lines).encode("utf-8"))


def train_condition_c(
    paths: RunPaths,
    template: PromptTemplate,
    trainer: Trainer,
    lora: dict[str, Any],
    log: Callable[[str], None] = print,
) -> list[AdapterRecord]:
    """LoRA 시드마다 어댑터 하나를 학습하고 adapter_record.json을 쓴다."""
    inputs = [TaskInput.from_dict(r) for r in read_jsonl(paths.train_inputs)]
    answers = [TaskAnswer.from_dict(r) for r in read_jsonl(paths.train_answers)]
    case_list = read_json(paths.case_list)
    case_ids = list(case_list["case_ids"])
    examples = build_training_examples(
        inputs, answers, case_ids, lambda task: build_prompt(template, task).text
    )
    lora = {**lora, "steps": lora_steps(lora, len(examples))}
    records: list[AdapterRecord] = []
    for seed in lora["seeds"]:
        adapter_id = f"c-{case_list['split_id']}-{case_list['kind']}-s{seed}"
        out_dir = paths.adapters_dir / adapter_id
        order = list(range(len(examples)))
        random.Random(seed).shuffle(order)
        losses = trainer.train_adapter([examples[i] for i in order], out_dir, lora, seed)
        records.append(
            AdapterRecord(
                adapter_id=adapter_id,
                split_id=case_list["split_id"],
                kind=case_list["kind"],
                lora_seed=seed,
                model=trainer.model_name,
                model_revision=trainer.revision,
                case_list_hash=case_list_hash(case_ids),
                location=out_dir.relative_to(paths.run_dir).as_posix(),
                sha256=directory_sha256(out_dir),
                losses=[round(v, 6) for v in losses],
                steps=len(losses),
                status="ok",
            )
        )
        log(f"[C 학습] {adapter_id}: {len(losses)}스텝, 마지막 손실 {losses[-1]:.4f}")
    write_json(paths.adapter_record, {"adapters": [r.to_dict() for r in records]})
    return records


def train_lora(
    model: Any,
    tokenizer: Any,
    chat_text: Callable[[str], str],
    examples: list[tuple[str, str]],
    out_dir: Path,
    lora: dict[str, Any],
    seed: int,
) -> list[float]:
    """판단 모델에 LoRA를 붙여 lora['steps']스텝 학습하고 어댑터를 저장한다.

    스텝별 손실을 돌려준다.
    """
    import torch
    from peft import LoraConfig, get_peft_model

    if not examples:
        raise ValueError("학습 예제가 없음")
    torch.manual_seed(seed)
    peft_model = get_peft_model(
        model,
        LoraConfig(
            r=lora["r"],
            lora_alpha=lora["alpha"],
            lora_dropout=lora["dropout"],
            target_modules=list(lora["target_modules"]),
            task_type="CAUSAL_LM",
        ),
    )
    peft_model.train()
    params = [p for p in peft_model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=lora["lr"])
    encoded = [_encode(tokenizer, chat_text(prompt), target) for prompt, target in examples]
    losses: list[float] = []
    batch_size = lora["batch_size"]
    device = next(peft_model.parameters()).device  # 판단 모델이 올라간 장치(cpu/cuda)
    for step in range(lora["steps"]):
        start = (step * batch_size) % len(encoded)
        batch = [encoded[(start + i) % len(encoded)] for i in range(batch_size)]
        input_ids, attention, labels = (
            t.to(device) for t in _pad(batch, tokenizer.pad_token_id or 0)
        )
        loss = peft_model(input_ids=input_ids, attention_mask=attention, labels=labels).loss
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
        losses.append(float(loss.item()))
    out_dir.mkdir(parents=True, exist_ok=True)
    peft_model.save_pretrained(str(out_dir), safe_serialization=True)
    return losses


def _encode(tokenizer: Any, prompt_text: str, target: str) -> tuple[list[int], list[int]]:
    """프롬프트 부분은 손실에서 빼고(-100) 목표 답 + 끝 토큰만 배운다."""
    prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
    target_ids = tokenizer(target + tokenizer.eos_token, add_special_tokens=False)["input_ids"]
    return prompt_ids + target_ids, [-100] * len(prompt_ids) + target_ids


def _pad(batch: list[tuple[list[int], list[int]]], pad_id: int) -> tuple[Any, Any, Any]:
    import torch

    width = max(len(ids) for ids, _ in batch)
    ids = [x + [pad_id] * (width - len(x)) for x, _ in batch]
    mask = [[1] * len(x) + [0] * (width - len(x)) for x, _ in batch]
    labels = [y + [-100] * (width - len(y)) for _, y in batch]
    return torch.tensor(ids), torch.tensor(mask), torch.tensor(labels)
