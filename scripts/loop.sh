#!/usr/bin/env bash
# Claude Code를 반복 실행한다. 한 번 실행 = 작업 하나 (aidlc-docs/iterate.md 절차).
# STATUS가 ACTIVE가 아니게 되거나, 한 반복에서 진행(ITERATION 증가)이 없으면 멈춘다.
# 사용: MAX_ITERS=5 ./scripts/loop.sh
set -uo pipefail
cd "$(dirname "$0")/.."

MAX_ITERS="${MAX_ITERS:-10}"
MAX_TURNS="${MAX_TURNS:-60}"
STATE="aidlc-docs/aidlc-state.md"
PROMPT="Read aidlc-docs/iterate.md and follow it exactly for one iteration."

field() { grep -m1 "^$1:" "$STATE" | awk '{print $2}'; }

mkdir -p logs
[ -d .git ] || { git init -q && git add -A && git commit -qm "initial context"; }

for i in $(seq 1 "$MAX_ITERS"); do
  status=$(field STATUS)
  if [ "$status" != "ACTIVE" ]; then
    echo "[loop] STATUS=$status → 멈춤. $STATE 의 '사람에게 요청'을 확인하세요."
    break
  fi
  before=$(field ITERATION)

  log="logs/iter-$(date +%Y%m%d-%H%M%S).log"
  echo "[loop] 반복 $i/$MAX_ITERS 시작 → $log"
  claude -p "$PROMPT" \
    --permission-mode acceptEdits \
    --max-turns "$MAX_TURNS" \
    --allowedTools "Bash(python:*)" "Bash(python3:*)" "Bash(pip:*)" "Bash(uv:*)" \
                   "Bash(ls:*)" "Bash(mkdir:*)" "Bash(cat:*)" "Bash(head:*)" "Bash(tail:*)" \
                   "Bash(timeout:*)" "Bash(nvidia-smi:*)" "Bash(curl:*)" \
    2>&1 | tee "$log"

  # 반복마다 커밋 → 망가지면 git log / git checkout 으로 되돌릴 수 있음
  git add -A && git commit -qm "loop iter $i" || true

  if [ "$(field ITERATION)" = "$before" ]; then
    echo "[loop] 이번 반복에서 ITERATION이 그대로 → 진행 없음으로 보고 멈춤. $log 확인"
    break
  fi
done
echo "[loop] 끝. 상태: $(grep -m1 '^STATUS:' "$STATE")"
