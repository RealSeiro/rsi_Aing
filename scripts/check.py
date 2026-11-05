"""RSI 저장소 검사: 구조, 문서 링크, 동결 판정 문구, audit 추가 전용, 1순위 원칙, .env 비추적.

표준 라이브러리만 쓴다. 실행: python scripts/check.py  (문제가 있으면 종료 코드 1)
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = (
    "CLAUDE.md",
    "README.md",
    ".aidlc-version",
    ".gitignore",
    "aidlc-docs/audit.md",
    "aidlc-docs/research-state.md",
    "aidlc-docs/inception/01-requirements.md",
    "aidlc-docs/inception/02-bottleneck-chain.md",
    "aidlc-docs/construction/plan.md",
    "context/lessons.md",
    "aidlc/spaces/default/memory/project.md",
)

# 01-requirements.md에 그대로 남아 있어야 하는 동결 판정 문구 (바꾸려면 사람 승인).
FROZEN_PHRASES = (
    "C − B ≥ 5%p",
    "CI > 0",
    "|차이| < 2%p",
    "기준선 ②를 못 이김",
    "C − B ≤ −2%p",  # 역방향 판정(요구사항 FR6.2 1번, 2026-11-05 연구 책임자 승인 Q9 A)
)

# 1순위 원칙: 판단 모델에 들어가는 프롬프트에 방향 판단 규칙·문턱·원리를 넣지 않는다.
PROMPT_DIRS = ("prompts",)
FORBIDDEN_PROMPT_PATTERNS = (
    r"문턱",
    r"threshold",
    r"의심하라",
    r"믿어라",
    r"먼저 방법을",
    r"\bdoubt\b",
    r"\btrust the\b",
    r"재현하라",
    r"전환하라",
    r"계속하라",
)

SKIP_DIRS = {
    ".git",
    ".venv",
    ".claude",
    ".agents",
    "aidlc",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    "data",
    "worlds",
    "experiments",
}
LINK = re.compile(r"!?\[[^\]]*\]\((<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)")
FENCE = re.compile(r"(?ms)^\s*(```|~~~).*?^\s*\1[^\n]*$")


def required_files(root: Path, errors: list[str]) -> None:
    for name in REQUIRED:
        if not (root / name).exists():
            errors.append(f"{name}: 필수 파일 없음")


def markdown_links(root: Path, errors: list[str]) -> int:
    checked = 0
    for path in root.rglob("*.md"):
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        text = FENCE.sub("", path.read_text(encoding="utf-8-sig"))
        text = re.sub(r"`[^`\n]*`", "", text)  # 인라인 코드 안의 링크 모양은 무시
        for match in LINK.finditer(text):
            target = match.group(1).strip("<>")
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            target_path = unquote(parsed.path).split(":")[0]  # path:line 형식 허용
            if not target_path:
                continue
            base = root if target_path.startswith("/") else path.parent
            resolved = (base / target_path.lstrip("/")).resolve()
            checked += 1
            if not resolved.is_relative_to(root.resolve()) or not resolved.exists():
                errors.append(f"{rel.as_posix()}: 깨진 링크 {target}")
    return checked


def frozen_criteria(root: Path, errors: list[str]) -> None:
    path = root / "aidlc-docs/inception/01-requirements.md"
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8-sig")
    for phrase in FROZEN_PHRASES:
        if phrase not in text:
            errors.append(
                f"01-requirements.md: 동결 판정 문구가 없음/바뀜: {phrase!r} (바꾸려면 사람 승인)"
            )


def git_show(root: Path, spec: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "show", spec], capture_output=True, check=True
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout.decode("utf-8", errors="replace")


def audit_append_only(root: Path, errors: list[str], committed: str | None = None) -> None:
    """마지막 커밋의 audit.md가 지금 파일의 앞부분과 정확히 같아야 한다(기존 항목 수정 금지)."""
    path = root / "aidlc-docs/audit.md"
    if not path.exists():
        return
    if committed is None:
        committed = git_show(root, "HEAD:aidlc-docs/audit.md")
    if committed is None:
        return  # 아직 커밋된 판이 없음
    current = path.read_bytes().decode("utf-8", errors="replace")

    def norm(s: str) -> str:
        return s.replace("\r\n", "\n")

    if not norm(current).startswith(norm(committed)):
        errors.append("aidlc-docs/audit.md: 커밋된 기존 항목이 바뀜(추가만 허용)")


def prompt_principle(root: Path, errors: list[str]) -> int:
    scanned = 0
    for d in PROMPT_DIRS:
        base = root / d
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in {
                ".txt",
                ".md",
                ".jinja",
                ".j2",
                ".json",
                ".yaml",
                ".yml",
            }:
                continue
            scanned += 1
            text = path.read_text(encoding="utf-8-sig")
            for pat in FORBIDDEN_PROMPT_PATTERNS:
                if re.search(pat, text, flags=re.IGNORECASE):
                    rel = path.relative_to(root).as_posix()
                    errors.append(f"{rel}: 1순위 원칙 위반 의심 — 방향 판단 규칙·문턱 문구 {pat!r}")
    return scanned


def env_not_tracked(root: Path, errors: list[str]) -> None:
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--", ".env"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return
    if out.stdout.strip():
        errors.append(".env: git에 추적되고 있음(키 노출 위험) — git rm --cached .env")


def run(root: Path = ROOT) -> tuple[list[str], dict[str, int]]:
    errors: list[str] = []
    required_files(root, errors)
    links = markdown_links(root, errors)
    frozen_criteria(root, errors)
    audit_append_only(root, errors)
    prompts = prompt_principle(root, errors)
    env_not_tracked(root, errors)
    return errors, {"links": links, "prompt_files": prompts}


def main() -> int:
    errors, stats = run()
    for e in errors:
        print(f"[문제] {e}")
    print(
        f"검사 끝: 링크 {stats['links']}개, 프롬프트 파일 {stats['prompt_files']}개, "
        f"문제 {len(errors)}개"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
