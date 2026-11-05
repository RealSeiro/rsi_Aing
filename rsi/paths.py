"""경로를 한곳에서 관리한다(ADR-006: 역할별 파일 분리와 읽기 범위).

목적: 저장소 루트 기준 경로, 실행 폴더 `experiments/<prefix>-<YYYYMMDD-HHMM>/` 만들기,
      실행 폴더 안 역할별 파일(과제 입력·정답·봉인 시드·사례 목록·어댑터 기록 등) 경로를 정한다.
실행: 직접 실행하지 않는다. 다른 모듈이 `RunPaths(run_dir)`로 경로를 얻는다.
결과 위치: 이 모듈은 폴더만 만든다(`new_run_dir`). 이미 있는 폴더는 덮어쓰지 않는다(NFR6.3).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS_DIR = REPO_ROOT / "experiments"
HF_CACHE_DIR = REPO_ROOT / "hf-cache"


def repo_path(rel: str | Path) -> Path:
    """저장소 루트 기준 상대 경로를 절대 경로로 바꾼다. 절대 경로는 그대로 돌려준다."""
    path = Path(rel)
    return path if path.is_absolute() else REPO_ROOT / path


def new_run_dir(prefix: str, root: Path | None = None, now: dt.datetime | None = None) -> Path:
    """시각이 들어간 새 실행 폴더를 만든다.

    같은 이름이 있으면 `-2`, `-3`을 붙인다(덮어쓰지 않음).
    """
    if not prefix or "/" in prefix or "\\" in prefix:
        raise ValueError(f"실행 폴더 접두어가 잘못됨: {prefix!r}")
    base = root if root is not None else EXPERIMENTS_DIR
    base.mkdir(parents=True, exist_ok=True)
    stamp = (now or dt.datetime.now()).strftime("%Y%m%d-%H%M")
    name = f"{prefix}-{stamp}"
    for n in range(1, 1000):
        candidate = base / (name if n == 1 else f"{name}-{n}")
        try:
            candidate.mkdir()
        except FileExistsError:
            continue
        return candidate
    raise RuntimeError(f"실행 폴더 이름을 만들 수 없음: {base / name}-*")


@dataclass(frozen=True)
class RunPaths:
    """실행 폴더 하나 안의 역할별 파일 경로.

    읽기 범위(ADR-006): 예측은 평가 입력·사례 목록·어댑터만, C 학습은 학습 입력·정답·사례 목록만,
    판정만 평가 정답을 읽는다. 봉인 시드 파일은 과제 생성과 구멍 검사만 연다.
    """

    run_dir: Path

    @property
    def world(self) -> Path:
        return self.run_dir / "world.parquet"

    @property
    def tasks_dir(self) -> Path:
        return self.run_dir / "tasks"

    @property
    def train_inputs(self) -> Path:
        return self.tasks_dir / "train_inputs.jsonl"

    @property
    def train_answers(self) -> Path:
        return self.tasks_dir / "train_answers.jsonl"

    @property
    def eval_inputs(self) -> Path:
        return self.tasks_dir / "eval_inputs.jsonl"

    @property
    def eval_answers(self) -> Path:
        return self.tasks_dir / "eval_answers.jsonl"

    @property
    def split(self) -> Path:
        return self.tasks_dir / "split.json"

    @property
    def sealed_seeds(self) -> Path:
        return self.tasks_dir / "sealed_seeds.json"

    @property
    def case_list(self) -> Path:
        return self.tasks_dir / "case_list.json"

    @property
    def task_report(self) -> Path:
        return self.tasks_dir / "task_report.json"

    @property
    def adapters_dir(self) -> Path:
        """LoRA 어댑터 파일 폴더. git 밖(.gitignore)에 두고 위치·해시만 기록한다(NFR6.2)."""
        return self.run_dir / "adapters"

    @property
    def adapter_record(self) -> Path:
        return self.run_dir / "adapter_record.json"

    @property
    def predictions(self) -> Path:
        return self.run_dir / "predictions.jsonl"

    @property
    def verdict_json(self) -> Path:
        return self.run_dir / "verdict_table.json"

    @property
    def verdict_md(self) -> Path:
        return self.run_dir / "verdict_table.md"

    @property
    def check_report(self) -> Path:
        return self.run_dir / "check_report.json"

    @property
    def run_meta(self) -> Path:
        return self.run_dir / "run_meta.json"

    @property
    def log(self) -> Path:
        return self.run_dir / "log.txt"
