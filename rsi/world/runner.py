"""세계 표 실행기(얇은 판) — 설정 × 시드 × 예산(P, T)을 고정 스텝으로 학습해 world.parquet로 쓴다.

목적: FR1.2(세계 표), FR1.4의 표 부분, NFR6.1(실패한 행을 지우지 않고 failed=True와 오류를 남김).
      이어 달리기·첫 묶음 실행은 U2가 붙인다.
실행: 직접 실행하지 않는다. `python scripts/skeleton.py`가 `build_world(...)`를 부른다.
결과 위치: `<run_dir>/world.parquet` (한 행 = RunRecord).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

import torch

from rsi.schema import BUDGETS, RunRecord, WorldConfig
from rsi.world.model import Corpus, run_one


def resolve_device(requested: str) -> str:
    if requested.startswith("cuda") and not torch.cuda.is_available():
        raise RuntimeError(f"설정 장치가 {requested}인데 CUDA를 쓸 수 없음")
    return requested


def build_world(
    world: WorldConfig,
    corpus: Corpus,
    out_path: Path,
    log: Callable[[str], None] = print,
) -> list[RunRecord]:
    """모든 행을 돌리고 parquet로 쓴다. 한 행이 실패해도 나머지는 계속 돌린다."""
    import pandas as pd

    device = resolve_device(world.device)
    if world.threads:
        torch.set_num_threads(world.threads)
    rows: list[RunRecord] = []
    for config_id, knob, settings in world.configs():
        for seed in world.seeds:
            for budget in BUDGETS:
                rows.append(
                    _run_row(world, corpus, device, (config_id, knob, settings), seed, budget)
                )
                if rows[-1].failed:
                    log(f"[세계] 실패 기록: {config_id} seed={seed} {budget}: {rows[-1].error}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([r.to_dict() for r in rows]).to_parquet(out_path, index=False)
    return rows


def _run_row(
    world: WorldConfig,
    corpus: Corpus,
    device: str,
    config: tuple[str, str, dict],
    seed: int,
    budget: str,
) -> RunRecord:
    config_id, knob, settings = config
    steps = world.budgets[budget]
    started = time.perf_counter()
    try:
        bpc = run_one(settings, seed, steps, corpus, world.eval_chars, device)
        failed, error = False, ""
    except (RuntimeError, ValueError, AssertionError) as exc:
        # 학습 실패는 행으로 남긴다(지우지 않음). 그 밖의 예외는 그대로 올려 실행을 멈춘다.
        bpc, failed, error = float("nan"), True, f"{type(exc).__name__}: {exc}"
    return RunRecord(
        config_id=config_id,
        knob=knob,
        variant=config_id,
        seed=seed,
        budget=budget,
        steps=steps,
        val_bpc=bpc,
        failed=failed,
        error=error,
        seconds=round(time.perf_counter() - started, 3),
    )
