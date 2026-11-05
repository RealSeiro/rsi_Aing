"""IntegrityChecker 본체 — 가짜 결과 구멍 검사를 한곳에 모은다(ADR-004).

목적: 구멍별 검사를 등록(Registry)하고, 실행 폴더 하나에 대해 돌려(run_checks) 구멍별 통과/실패와
      이유를 CheckReport로 모은 뒤 실행 폴더의 `check_report.json`에 덧붙여 쓴다(NFR4.5).
      하나라도 실패하면 report.ok가 거짓이고, 호출한 쪽(첫 줄기 스크립트)이 멈춘다(NFR1.5).
실행: 직접 실행하지 않는다.
      `scripts/skeleton.py`가 단계마다 `run_checks(run_dir, stage=...)`를 부른다.
결과 위치: `<run_dir>/check_report.json` ({"reports": [...]}, 실행할 때마다 덧붙임).

확장(뒤 단위): 이 파일은 고치지 않는다. `rsi/integrity/<구멍>.py`에 `CHECKS = [Check(...)]`를 두면
`discover_registry()`가 자동으로 찾는다.
"""

from __future__ import annotations

import datetime as dt
import importlib
import pkgutil
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from rsi.schema import read_json, write_json

REPORT_NAME = "check_report.json"


@dataclass(frozen=True)
class Check:
    """구멍 검사 하나. run(run_dir)은 찾은 문제 목록을 돌려준다(빈 목록 = 통과)."""

    name: str
    hole: str
    stage: str
    run: Callable[[Path], list[str]]


@dataclass(frozen=True)
class CheckResult:
    name: str
    hole: str
    stage: str
    status: str
    details: list[str]
    checked_at: str


@dataclass
class CheckReport:
    stage: str | None
    results: list[CheckResult] = field(default_factory=list)
    note: str = ""
    created_at: str = field(default_factory=lambda: _now())

    @property
    def ok(self) -> bool:
        """검사가 하나 이상 있고 모두 통과했을 때만 참. 빈 보고서는 통과가 아니다."""
        return bool(self.results) and all(r.status == "pass" for r in self.results)

    def failures(self) -> list[CheckResult]:
        return [r for r in self.results if r.status != "pass"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage": self.stage,
            "ok": self.ok,
            "note": self.note,
            "created_at": self.created_at,
            "results": [asdict(r) for r in self.results],
        }

    def append_to(self, path: Path) -> None:
        """기존 보고서는 지우지 않고 뒤에 덧붙인다."""
        existing: dict[str, Any] = {"reports": []}
        if path.exists():
            existing = read_json(path)
            if not isinstance(existing.get("reports"), list):
                raise ValueError(f"{path}: 보고서 형식이 다름(reports 목록 없음)")
        existing["reports"].append(self.to_dict())
        write_json(path, existing)


class Registry:
    """검사 등록부. 같은 이름은 두 번 등록할 수 없다."""

    def __init__(self) -> None:
        self._checks: dict[str, Check] = {}

    def register(self, check: Check) -> None:
        if check.name in self._checks:
            raise ValueError(f"이미 등록된 검사 이름: {check.name}")
        self._checks[check.name] = check

    def checks(self, stage: str | None = None) -> list[Check]:
        return [c for c in self._checks.values() if stage is None or c.stage == stage]


def discover_registry() -> Registry:
    """rsi.integrity 아래 모든 모듈의 CHECKS를 모아 등록부를 만든다."""
    registry = Registry()
    for info in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        module = importlib.import_module(f"{__name__}.{info.name}")
        for check in getattr(module, "CHECKS", []):
            registry.register(check)
    return registry


def run_checks(
    run_dir: Path, registry: Registry | None = None, stage: str | None = None
) -> CheckReport:
    """등록된 검사를 돌려 보고서를 쓰고 돌려준다. 검사 안의 예외는 실패로 기록한다(숨기지 않음)."""
    registry = registry if registry is not None else discover_registry()
    report = CheckReport(stage=stage)
    selected = registry.checks(stage)
    if not selected:
        report.note = f"등록된 검사 없음(stage={stage}) — 검사 없이 통과로 보지 않는다"
    for check in selected:
        try:
            problems = list(check.run(run_dir))
        except Exception as exc:  # noqa: BLE001 — 검사 실패로 기록하고 호출한 쪽이 멈춘다
            problems = [f"검사 실행 오류: {type(exc).__name__}: {exc}"]
        report.results.append(
            CheckResult(
                name=check.name,
                hole=check.hole,
                stage=check.stage,
                status="pass" if not problems else "fail",
                details=problems,
                checked_at=_now(),
            )
        )
    report.append_to(run_dir / REPORT_NAME)
    return report


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")
