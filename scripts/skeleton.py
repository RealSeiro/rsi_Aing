"""첫 줄기(walking skeleton, FR7.1) — 처음부터 끝까지 한 번 돈다(수정판 2부터 기본 설정은 GPU).

목적: 아주 작은 세계 표 → 과제 → 구멍 검사 → C 학습(실제 LoRA) → 구멍 검사 → A·B·C 예측(실제 추론)
      → 판정표 모양 결과 + run_meta.json. 숫자에는 의미를 두지 않고 조각이 이어지는지만 본다.
      구멍 검사가 하나라도 실패하면 그 자리에서 종료 코드 2로 멈추고 실패를 기록한다(NFR1.5).
      어느 단계든 실패하면 실행 폴더와 지금까지의 출력을 지우지 않고
      run_meta.json에 실패를 쓴다(NFR6.1).
      판단 모델 가중치는 시간 측정 전에 받는다(NFR5.3). 예산(기본 900초)을 넘으면 끝까지 돌고
      over_budget=true로 남기며 종료 코드 3을 낸다(첫 줄기 성공 조건 실패).
      절대 중단(hard_limit_seconds, 기본 1800초): 시간 측정 시작부터 이 시간을 넘으면 그 자리에서
      run_meta.json에 failed(사유: 시간 초과)를 쓰고 종료 코드 4로 강제 종료한다
      (폴더는 지우지 않음).
      GPU 재현성: 시드 고정 + torch.use_deterministic_algorithms(True, warn_only=True)
      + CUBLAS_WORKSPACE_CONFIG. 세계 표의 측정값 해시(world_values_sha256, 걸린 시간 칸 제외)를
      남겨 두 실행이 같은 세계를 썼는지 비교할 수 있게 한다.
실행:
    .venv/Scripts/python scripts/skeleton.py --download-only   # 판단 모델만 미리 받기
    .venv/Scripts/python scripts/skeleton.py                   # 첫 줄기 실행(기본 설정, GPU)
    (설정 바꾸기: --config configs/<파일>.json, 예: configs/skeleton-1.5b.json)
결과 위치: `experiments/skeleton-<YYYYMMDD-HHMM>/`
    (log.txt, world.parquet, tasks/, check_report.json, adapter_record.json,
     adapters/(git 밖), predictions.jsonl, verdict_table.json/.md, run_meta.json).
종료 코드: 0 성공, 1 단계 실패, 2 구멍 검사 실패, 3 끝까지 돌았지만 성공 조건(예산·판정표 칸) 실패,
          4 절대 중단 시간 초과.
"""

from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import statistics
import sys
import threading
import traceback
from collections import defaultdict
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rsi.evaluate.verdict import evaluate_run  # noqa: E402
from rsi.integrity import run_checks  # noqa: E402
from rsi.judge.predict import run_predictions  # noqa: E402
from rsi.judge.prompt import load_template, render_case  # noqa: E402
from rsi.judge.train import train_condition_c  # noqa: E402
from rsi.paths import RunPaths, new_run_dir, repo_path  # noqa: E402
from rsi.run_meta import RunMetaRecorder  # noqa: E402
from rsi.schema import (  # noqa: E402
    WorldConfig,
    canonical_json,
    load_config,
    sha256_file,
    sha256_text,
)
from rsi.tasks.builder import build_case_list, build_tasks, write_task_files  # noqa: E402
from rsi.world.model import load_corpus  # noqa: E402
from rsi.world.runner import build_world  # noqa: E402

DEFAULT_CONFIG = "configs/skeleton.json"
# NFR5.2 단계별 안내값(초). 넘으면 경고만 하고 실패로 보지 않는다. 실패 기준은 합계 예산뿐이다.
STAGE_GUIDE_SECONDS = {"world": 240, "tasks": 60, "train_c": 360, "predict": 180, "verdict": 60}
EXIT_STAGE_FAILED, EXIT_INTEGRITY_FAILED, EXIT_NOT_SUCCESS, EXIT_TIMEOUT = 1, 2, 3, 4
DEFAULT_HARD_LIMIT_SECONDS = 1800
CUBLAS_WORKSPACE = ":4096:8"


class IntegrityFailure(RuntimeError):
    """구멍 검사 실패 — 바로 멈추는 오류."""


def make_logger(log_path: Path) -> Callable[[str], None]:
    def log(message: str) -> None:
        line = f"{dt.datetime.now().strftime('%H:%M:%S')} {message}"
        print(line, flush=True)
        with log_path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")

    return log


def require_checks(run_dir: Path, stage: str, log: Callable[[str], None]) -> None:
    report = run_checks(run_dir, stage=stage)
    for result in report.results:
        log(f"[구멍 검사] {result.name}(구멍 {result.hole}): {result.status}")
        for detail in result.details:
            log(f"    - {detail}")
    if not report.ok:
        names = [r.name for r in report.failures()] or [report.note]
        raise IntegrityFailure(f"구멍 검사 실패({stage}): {names}")


def run_pipeline(
    cfg: dict[str, Any],
    run_dir: Path,
    backend: Any,
    recorder: RunMetaRecorder,
    log: Callable[[str], None],
) -> dict[str, Any]:
    """단계 순서: 세계 표 → 과제 → 구멍 검사 → C 학습 → 구멍 검사 → A·B·C 예측 → 판정."""
    paths = RunPaths(run_dir)
    world = WorldConfig.from_dict(cfg["world"])
    template = load_template(repo_path(cfg["judge"]["prompt"]))
    recorder.set("prompt_sha256", template.sha256)
    with recorder.stage("world", log):
        rows = build_world(world, load_corpus(repo_path(world.data)), paths.world, log)
        failed = sum(r.failed for r in rows)
        log(f"[세계] 행 {len(rows)}개(실패 {failed}개) → {paths.world.name}")
        recorder.set("world_table_sha256", sha256_file(paths.world))
        recorder.set("world_values_sha256", world_values_sha256([r.to_dict() for r in rows]))
        recorder.set("world_seed_sigma", seed_sigma([r.to_dict() for r in rows]))
        recorder.set("world_rows", {"total": len(rows), "failed": failed})
    with recorder.stage("tasks", log):
        taskset = build_tasks(world, [r.to_dict() for r in rows], cfg["tasks"])
        case_list = build_case_list(
            taskset,
            backend.model_name,
            backend.count_tokens,
            partial(render_case, template),
            cfg["tasks"]["context_token_budget"],
            cfg["tasks"]["case_order_seed"],
        )
        report = write_task_files(paths, taskset, case_list)
        recorder.set("case_list_sha256", case_list.sha256)
        log(
            f"[과제] 학습 {report['train_tasks']}개, 평가 {report['eval_tasks']}개, "
            f"B·C 사례 {report['case_count']}개({report['case_tokens']}토큰)"
        )
    with recorder.stage("checks_tasks", log):
        require_checks(run_dir, "tasks", log)
    with recorder.stage("train_c", log):
        train_condition_c(paths, template, backend, cfg["judge"]["lora"], log)
    with recorder.stage("checks_adapter", log):
        require_checks(run_dir, "adapter", log)
    with recorder.stage("predict", log):
        run_predictions(paths, template, backend.generate, log)
    with recorder.stage("verdict", log):
        table = evaluate_run(paths, cfg["evaluate"])
        log(f"[판정] {table['verdict_ko']} — C − B {table['comparisons']['c_minus_b']}")
    for stage, limit in STAGE_GUIDE_SECONDS.items():
        seconds = recorder.meta["stage_seconds"].get(stage, 0)
        if seconds > limit:
            log(f"[경고] {stage} 단계 {seconds:.0f}초 — 안내값 {limit}초를 넘음(실패 아님)")
    return table


def table_filled(value: Any) -> bool:
    """판정표 칸이 모두 채워졌나(None·NaN 없음). 빈 목록(실패한 접힘 없음)은 채워진 것으로 본다."""
    if isinstance(value, dict):
        return all(table_filled(v) for v in value.values())
    if isinstance(value, list):
        return all(table_filled(v) for v in value)
    if isinstance(value, float):
        return math.isfinite(value)
    return value is not None


def world_values_sha256(rows: list[dict[str, Any]]) -> str:
    """세계 표의 측정값만(설정, 시드, 예산, val_bpc, 실패 여부)의 해시. 걸린 시간 칸은 뺀다."""
    keys = ("config_id", "seed", "budget", "val_bpc", "failed")
    values = sorted(
        ([row[k] if k != "val_bpc" else repr(float(row[k])) for k in keys] for row in rows),
        key=lambda v: (v[0], v[1], v[2]),
    )
    return sha256_text(canonical_json(values))


def seed_sigma(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """예산별로 설정마다 시드 간 표준편차(bpc)를 구해 평균·최대를 낸다(팀 스모크 기준 σ 비교용)."""
    by: dict[tuple[str, str], list[float]] = defaultdict(list)
    for row in rows:
        if not row["failed"]:
            by[(row["budget"], row["config_id"])].append(float(row["val_bpc"]))
    out: dict[str, Any] = {}
    for budget in ("P", "T"):
        sigmas = [statistics.stdev(v) for (b, _c), v in by.items() if b == budget and len(v) > 1]
        out[budget] = (
            {"mean": round(statistics.fmean(sigmas), 5), "max": round(max(sigmas), 5)}
            if sigmas
            else "없음"
        )
    return out


def setup_determinism() -> dict[str, Any]:
    """GPU 재현성 설정. CUDA를 처음 쓰기 전에 불러야 CUBLAS 설정이 먹는다."""
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", CUBLAS_WORKSPACE)
    import torch

    torch.use_deterministic_algorithms(True, warn_only=True)
    return {
        "use_deterministic_algorithms": "warn_only",
        "cublas_workspace_config": os.environ["CUBLAS_WORKSPACE_CONFIG"],
    }


def start_watchdog(
    recorder: RunMetaRecorder, limit: float, log: Callable[[str], None]
) -> threading.Timer:
    """절대 중단 시각이 지나면 실패를 기록하고 프로세스를 끝낸다(학습 중이어도)."""

    def stop() -> None:
        message = f"시간 초과: 절대 중단 {limit:.0f}초를 넘어 강제 중단"
        recorder.finish("failed", recorder.current_stage, message)
        log(f"[멈춤] {recorder.meta['failed_stage']} 단계에서 {message}")
        os._exit(EXIT_TIMEOUT)

    timer = threading.Timer(limit, stop)
    timer.daemon = True
    timer.start()
    return timer


def seeds_used(cfg: dict[str, Any]) -> dict[str, Any]:
    return {
        "world": cfg["world"]["seeds"],
        "split": cfg["tasks"]["split_seed"],
        "case_order": cfg["tasks"]["case_order_seed"],
        "lora": cfg["judge"]["lora"]["seeds"],
        "bootstrap": cfg["evaluate"]["bootstrap_seed"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="첫 줄기(기본 GPU, 15분 예산, 30분 절대 중단)")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--download-only", action="store_true", help="판단 모델만 받고 끝낸다")
    args = parser.parse_args(argv)
    from rsi.judge.model import HFJudge, ensure_model, read_download_record

    config_path = repo_path(args.config)
    cfg = load_config(config_path)
    determinism = setup_determinism()
    judge_cfg = cfg["judge"]
    if args.download_only:
        files = ensure_model(judge_cfg["model"], judge_cfg["revision"])
        print(f"[받기] {files.model_name}@{files.revision} 받은 시간 {files.download_seconds}초")
        return 0
    run_dir = new_run_dir(cfg["name"])
    paths = RunPaths(run_dir)
    log = make_logger(paths.log)
    recorder = RunMetaRecorder(run_dir, cfg.get("budget_seconds"))
    recorder.set("config_path", config_path.relative_to(ROOT).as_posix())
    recorder.set("config_sha256", sha256_file(config_path))
    recorder.set("seeds", seeds_used(cfg))
    recorder.set("determinism", determinism)
    hard_limit = float(cfg.get("hard_limit_seconds") or DEFAULT_HARD_LIMIT_SECONDS)
    recorder.set("hard_limit_seconds", hard_limit)
    log(f"[시작] 실행 폴더 {run_dir.relative_to(ROOT).as_posix()}")
    watchdog: threading.Timer | None = None
    try:
        with recorder.stage("download", log):  # 예산 시간에 넣지 않는다(start_clock 전)
            files = ensure_model(judge_cfg["model"], judge_cfg["revision"])
        recorder.set("download_seconds", files.download_seconds)
        recorder.set("download_record", read_download_record(files.model_name))
        recorder.set("model", {"name": files.model_name, "revision": files.revision})
        backend = HFJudge(
            files,
            judge_cfg["max_new_tokens"],
            judge_cfg.get("threads"),
            device=judge_cfg.get("device", "cpu"),
            dtype=judge_cfg.get("dtype", "float32"),
        )
        recorder.set("judge_threads", backend.threads)
        recorder.set("judge_device", backend.device)
        recorder.set("judge_dtype", backend.dtype)
        recorder.set("world_device", cfg["world"].get("device", "cpu"))
        recorder.start_clock()
        watchdog = start_watchdog(recorder, hard_limit, log)
        table = run_pipeline(cfg, run_dir, backend, recorder, log)
        watchdog.cancel()
    except IntegrityFailure as exc:
        if watchdog:
            watchdog.cancel()
        recorder.finish("failed", recorder.current_stage, str(exc))
        log(f"[멈춤] {exc}")
        return EXIT_INTEGRITY_FAILED
    except Exception as exc:  # noqa: BLE001 — 실행 경계: 기록하고 0이 아닌 코드로 멈춘다
        if watchdog:
            watchdog.cancel()
        detail = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"
        recorder.finish("failed", recorder.current_stage, detail)
        log(f"[멈춤] {recorder.meta['failed_stage']} 단계 실패: {type(exc).__name__}: {exc}")
        return EXIT_STAGE_FAILED
    meta = recorder.finish("ok", filled=table_filled(table))
    log(
        f"[끝] 전체 {meta['total_seconds']}초(예산 {meta['budget_seconds']}초), "
        f"최대 메모리 {meta['peak_rss_mb']}MB, over_budget={meta['over_budget']}, "
        f"success={meta['success']}"
    )
    return 0 if meta["success"] else EXIT_NOT_SUCCESS


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
