"""첫 줄기 실행 비교표(NFR4.10, NFR5.11) — 두 개 이상의 실행 폴더를 한 표로 나란히 놓는다.

목적: 0.5B·1.5B 첫 줄기처럼 판단 모델만 바꾼 실행들의 시간·메모리·VRAM·세계 표 측정값 해시와
      조건(A·B·C)별 진단(형식 오류, 확신 없음, "계속" 비율, 서로 다른 답 수, 입력과 무관한 답),
      천장 효과(헷갈리는 과제 비율, 기준선 ② 정확도), 판정을 한 Markdown 표로 쓴다.
      세계 표 측정값 해시가 다르면 "같은 세계가 아님"을 표 아래에 적는다(숨기지 않음).
      실패한 실행도 표에 넣는다(판정표가 없으면 그 칸은 "없음").
실행: python scripts/compare_skeleton.py <실행폴더1> <실행폴더2> [...]
결과 위치: `experiments/skeleton-compare-<YYYYMMDD-HHMM>.md` (같은 이름이 있으면 -2, -3을 붙임).
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rsi.paths import EXPERIMENTS_DIR, repo_path  # noqa: E402
from rsi.schema import read_json  # noqa: E402

CONDITIONS = ("A", "B", "C")
NONE_KO = "없음"


def load_run(run_dir: Path) -> dict[str, Any]:
    """실행 폴더 하나의 run_meta.json(필수)과 verdict_table.json(있으면)."""
    meta_path = run_dir / "run_meta.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"run_meta.json이 없음: {run_dir}")
    verdict_path = run_dir / "verdict_table.json"
    verdict = read_json(verdict_path) if verdict_path.exists() else None
    return {"dir": run_dir, "meta": read_json(meta_path), "verdict": verdict}


def _pct(value: Any) -> str:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return NONE_KO if value is None else str(value)
    return f"{100 * value:.1f}%"


def _get(obj: Any, *keys: str) -> Any:
    for key in keys:
        if not isinstance(obj, dict) or key not in obj:
            return None
        obj = obj[key]
    return obj


def _cell(value: Any) -> str:
    return NONE_KO if value is None else str(value)


def run_rows(run: dict[str, Any]) -> list[tuple[str, str]]:
    """(항목, 값) 목록. 모든 실행이 같은 항목 순서를 쓴다."""
    meta, verdict = run["meta"], run["verdict"]
    check = _get(verdict, "human_check") or {}
    stages = meta.get("stage_seconds") or {}
    rows = [
        ("실행 폴더", run["dir"].name),
        ("판단 모델", _cell(_get(meta, "model", "name"))),
        (
            "장치(세계 / 판단 모델, 정밀도)",
            f"{meta.get('world_device')} / "
            f"{meta.get('judge_device')}, {meta.get('judge_dtype')}",
        ),
        ("GPU", _cell(_get(meta, "gpu", "name"))),
        (
            "상태 / success / over_budget",
            f"{meta.get('status')} / {meta.get('success')} / {meta.get('over_budget')}",
        ),
        ("전체 시간(초, 받기 제외)", _cell(meta.get("total_seconds"))),
        ("단계 시간(초)", ", ".join(f"{k} {v}" for k, v in stages.items()) or NONE_KO),
        ("받기 시간(초, 기록)", _cell(_get(meta, "download_record", "download_seconds"))),
        ("최대 RAM(MB)", _cell(meta.get("peak_rss_mb"))),
        (
            "최대 VRAM 할당 / 예약(MB)",
            f"{_cell(_get(meta, 'peak_vram_mb', 'allocated'))} / "
            f"{_cell(_get(meta, 'peak_vram_mb', 'reserved'))}",
        ),
        ("세계 표 측정값 해시", _cell(meta.get("world_values_sha256"))),
        ("채점 규칙", f"{meta.get('scoring_rule')} ({meta.get('scoring_rule_sha256')})"),
    ]
    for cond in CONDITIONS:
        d = _get(check, "conditions", cond) or {}
        rows.append(
            (
                f"{cond}: 형식 오류 / 확신 없음 / 계속 비율 / 서로 다른 답 / 입력과 무관",
                f"{_cell(d.get('format_errors'))}/{_cell(d.get('predictions'))} / "
                f"{_cell(d.get('no_confidence'))} / {_pct(d.get('continue_ratio'))} / "
                f"{_cell(d.get('distinct_answers'))} / {_cell(d.get('input_independent'))}",
            )
        )
    accuracy = _get(verdict, "accuracy") or {}
    rows += [
        ("정확도 A / B / C", " / ".join(_pct(accuracy.get(c)) for c in CONDITIONS)),
        (
            "기준선 ① / ② 정확도",
            f"{_pct(accuracy.get('baseline1'))} / " f"{_pct(accuracy.get('baseline2'))}",
        ),
        ("헷갈리는 평가 과제 비율", _pct(_get(check, "ceiling", "confusing_ratio"))),
        ("확신 < 0.5 학습 과제 수", _cell(check.get("low_confidence_train_tasks"))),
        ("판정", _cell(_get(verdict, "verdict_ko"))),
    ]
    return rows


def build_comparison(run_dirs: list[Path]) -> str:
    runs = [load_run(d) for d in run_dirs]
    columns = [run_rows(r) for r in runs]
    header = "| 항목 | " + " | ".join(r["dir"].name for r in runs) + " |"
    lines = [
        "# 첫 줄기 실행 비교 (숫자에는 의미를 두지 않는다 — 측정이 믿을 만한지 본다)",
        "",
        header,
        "|---" * (len(runs) + 1) + "|",
    ]
    for index, (name, _value) in enumerate(columns[0]):
        lines.append(f"| {name} | " + " | ".join(col[index][1] for col in columns) + " |")
    hashes = {r["meta"].get("world_values_sha256") for r in runs}
    lines.append("")
    if len(hashes) == 1 and None not in hashes:
        lines.append("- 세계 표 측정값 해시가 모두 같다: 같은 세계·과제에서 판단 모델만 비교했다.")
    else:
        lines.append("- **세계 표 측정값 해시가 서로 다르다**: 판단 모델 말고 세계 값도 달랐다.")
    lines.append("")
    return "\n".join(lines)


def output_path(now: dt.datetime | None = None, root: Path = EXPERIMENTS_DIR) -> Path:
    stamp = (now or dt.datetime.now()).strftime("%Y%m%d-%H%M")
    for n in range(1, 1000):
        path = root / f"skeleton-compare-{stamp}{'' if n == 1 else f'-{n}'}.md"
        if not path.exists():
            return path
    raise RuntimeError("비교표 파일 이름을 만들 수 없음")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="첫 줄기 실행 비교표")
    parser.add_argument("runs", nargs="+", help="실행 폴더(2개 이상)")
    args = parser.parse_args(argv)
    if len(args.runs) < 2:
        parser.error("실행 폴더를 2개 이상 주세요")
    text = build_comparison([repo_path(r) for r in args.runs])
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print(f"[비교표] {path.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
