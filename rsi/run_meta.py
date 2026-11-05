"""실행 기록 run_meta.json(FR1.4, FR7.1, NFR4.1, NFR5.1~5.4, NFR6.1, NFR6.5).

목적: 어떤 코드·환경·설정·모델로 나온 결과인지와 단계별 시간·최대 메모리·상태를 남긴다.
      항목: git 커밋 해시와 미커밋 변경 여부, Python·torch·transformers·peft 등 버전,
      장치, 모델 이름·리비전,
      설정·세계 표·프롬프트·사례 목록 해시, 시드, 시작·끝 시각, 단계별 시간, download_seconds,
      최대 메모리(RSS), status(ok/failed), over_budget(예산 초과면 참 — 첫 줄기 성공 조건 실패),
      success(상태 ok, 예산 안, 판정표 칸이 모두 채워짐), 실패 단계와 오류.
      수정판 2(NFR4.1, NFR5.11): 채점 규칙 이름·코드 해시(scoring_rule, scoring_rule_sha256),
      확신 라벨 규칙(confidence_label_rule), GPU 이름·전체 VRAM(gpu), VRAM 최대 사용량(peak_vram_mb,
      torch가 이 프로세스에서 잡은 최대 할당·예약량). 판단 모델 장치·정밀도는 실행 스크립트가 쓴다.
      시간 측정은 start_clock() 뒤부터다. 모델 받기는 그 전에 따로 잰다(NFR5.3).
실행: 직접 실행하지 않는다. `python scripts/skeleton.py`가 RunMetaRecorder를 쓴다.
결과 위치: `<run_dir>/run_meta.json` (실패해도 쓴다).
"""

from __future__ import annotations

import datetime as dt
import importlib.metadata
import platform
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from rsi.judge.predict import SCORING_RULE, scoring_rule_sha256
from rsi.paths import REPO_ROOT
from rsi.schema import write_json
from rsi.tasks.builder import CONFIDENCE_LABEL_RULE

PACKAGES = ("torch", "transformers", "peft", "accelerate", "numpy", "pandas", "pyarrow")
REQUIRED_FIELDS = (
    "run_id",
    "git_commit",
    "git_dirty",
    "python",
    "packages",
    "device",
    "model",
    "config_path",
    "config_sha256",
    "world_table_sha256",
    "seeds",
    "started_at",
    "finished_at",
    "stage_seconds",
    "total_seconds",
    "budget_seconds",
    "download_seconds",
    "peak_rss_mb",
    "status",
    "over_budget",
    "success",
    "scoring_rule",
    "scoring_rule_sha256",
    "confidence_label_rule",
    "gpu",
    "peak_vram_mb",
)


def git_info(root: Path = REPO_ROOT) -> tuple[str, bool | None]:
    """(커밋 해시, 미커밋 변경 여부). git이 없으면 ('unknown', None)."""
    try:
        commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return "unknown", None
    return commit, bool(status.strip())


def package_versions() -> dict[str, str]:
    versions = {}
    for name in PACKAGES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = "not installed"
    return versions


def device_name() -> str:
    try:
        import torch

        if torch.cuda.is_available():
            return f"cuda:{torch.cuda.get_device_name(0)}"
    except ImportError:
        pass
    return f"cpu:{platform.processor() or platform.machine()}"


def peak_rss_mb() -> float | None:
    """프로세스 최대 메모리. Windows는 peak_wset, 그 밖은 ru_maxrss."""
    try:
        import psutil

        info = psutil.Process().memory_info()
        if hasattr(info, "peak_wset"):
            return round(info.peak_wset / 2**20, 1)
    except ImportError:
        pass
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(usage / 1024 if sys.platform != "darwin" else usage / 2**20, 1)
    except ImportError:
        return None


def gpu_info() -> dict[str, Any] | None:
    """GPU 이름·전체 VRAM·계산 능력. CUDA가 없으면 None."""
    try:
        import torch

        if not torch.cuda.is_available():
            return None
        props = torch.cuda.get_device_properties(0)
        return {
            "name": props.name,
            "total_vram_mb": round(props.total_memory / 2**20, 1),
            "capability": f"{props.major}.{props.minor}",
            "cuda": torch.version.cuda,
        }
    except ImportError:
        return None


def peak_vram_mb() -> dict[str, float] | None:
    """이 프로세스에서 torch가 잡은 VRAM 최대값(할당·예약). CUDA가 없으면 None."""
    try:
        import torch

        if not torch.cuda.is_available():
            return None
        return {
            "allocated": round(torch.cuda.max_memory_allocated() / 2**20, 1),
            "reserved": round(torch.cuda.max_memory_reserved() / 2**20, 1),
        }
    except ImportError:
        return None


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


class RunMetaRecorder:
    """실행 하나의 기록. finish()가 run_meta.json을 쓴다."""

    def __init__(
        self,
        run_dir: Path,
        budget_seconds: float | None,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        self.path = run_dir / "run_meta.json"
        self._clock = clock
        self._t0: float | None = None
        self.current_stage: str | None = None
        commit, dirty = git_info()
        self.meta: dict[str, Any] = {
            "run_id": run_dir.name,
            "git_commit": commit,
            "git_dirty": dirty,
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "packages": package_versions(),
            "device": device_name(),
            "model": None,
            "config_path": None,
            "config_sha256": None,
            "world_table_sha256": None,
            "seeds": {},
            "started_at": _now(),
            "finished_at": None,
            "stage_seconds": {},
            "total_seconds": None,
            "budget_seconds": budget_seconds,
            "download_seconds": 0.0,
            "peak_rss_mb": None,
            "status": "running",
            "over_budget": None,
            "success": False,
            "failed_stage": None,
            "error": None,
            "scoring_rule": SCORING_RULE,
            "scoring_rule_sha256": scoring_rule_sha256(),
            "confidence_label_rule": CONFIDENCE_LABEL_RULE,
            "gpu": gpu_info(),
            "peak_vram_mb": None,
        }

    def set(self, key: str, value: Any) -> None:
        self.meta[key] = value

    def start_clock(self) -> None:
        """여기서부터 첫 줄기 시간(예산 비교 대상)을 잰다."""
        self._t0 = self._clock()

    @contextmanager
    def stage(self, name: str, log: Callable[[str], None] | None = None) -> Iterator[None]:
        """단계 시간을 잰다. 예외는 기록한 뒤 그대로 올린다(숨기지 않음)."""
        self.current_stage = name
        started = self._clock()
        if log:
            log(f"[단계] {name} 시작")
        ok = False
        try:
            yield
            ok = True
        finally:
            seconds = round(self._clock() - started, 2)
            self.meta["stage_seconds"][name] = seconds
            if log:
                log(f"[단계] {name} {'끝' if ok else '실패'} ({seconds:.1f}초)")
        self.current_stage = None

    def finish(
        self,
        status: str,
        failed_stage: str | None = None,
        error: str | None = None,
        filled: bool = False,
    ) -> dict[str, Any]:
        if status not in ("ok", "failed"):
            raise ValueError(f"status는 ok/failed: {status}")
        total = round(self._clock() - self._t0, 2) if self._t0 is not None else None
        budget = self.meta["budget_seconds"]
        over = bool(total is not None and budget is not None and total > budget)
        self.meta.update(
            finished_at=_now(),
            total_seconds=total,
            peak_rss_mb=peak_rss_mb(),
            peak_vram_mb=peak_vram_mb(),
            status=status,
            over_budget=over,
            success=status == "ok" and not over and filled,
            failed_stage=failed_stage,
            error=error,
            verdict_filled=filled,
        )
        write_json(self.path, self.meta)
        return self.meta
