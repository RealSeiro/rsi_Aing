# aing-rsi: 바깥 고리 자기개선 연구 에이전트

## 이 폴더가 하는 일
Claude Code가 이 프로젝트를 **한 번에 작업 하나씩** 만들어 간다. 매번
"예측 적기 → 작업 → 직접 실행해 확인 → 예측과 비교 → 교훈·상태 갱신"을 하고 끝낸다.
다음 실행은 이전 기억이 없으니, 이 파일들이 기억 역할을 한다.

```
aing-rsi/
├── CLAUDE.md                  ← Claude Code가 매번 자동으로 읽는 규칙
├── aidlc-docs/iterate.md      ← 한 반복 절차
├── aidlc-docs/
│   ├── research-state.md      ← 지금 상태 · STATUS · 다음 할 일   (사람이 조종하는 곳)
│   ├── audit.md               ← 반복별 예측 vs 실제 기록 (추가만)
│   ├── inception/             ← 무엇을, 왜 (개요, 요구사항)
│   └── construction/plan.md   ← 작업 단위 U0~U8과 완료 기준
├── context/lessons.md         ← 시행착오에서 얻은 교훈 (가설 → 확인됨 → 폐기)
├── scripts/loop.sh, loop.ps1  ← 자동 반복 실행
└── experiments/               ← 연구 에이전트 실행 결과 (나중에 생김)
```

## 시작하기
1. `aidlc-docs/inception/01-requirements.md`의 **D1~D4**(GPU, API 모델, 예산, 연구 초점)를 확인한다. 기본값으로 둬도 된다.
2. `.env.example`을 `.env`로 복사하고 API 키를 넣는다. (U4부터 필요. 그 전까지는 없어도 진행됨)
3. `aidlc-docs/research-state.md`에서 `STATUS: ACTIVE`, `PHASE: CONSTRUCTION`으로 바꾼다.
4. 실행 방법 둘 중 하나:
   - **한 번씩 보면서**: 이 폴더에서 `claude` 실행 → "aidlc-docs/iterate.md 절차대로 한 번 반복해줘"
   - **자동 반복**: `MAX_ITERS=5 ./scripts/loop.sh` (Windows: `.\scripts\loop.ps1 -MaxIters 5`)

## 사람이 개입하는 법
- 루프는 `STATUS`가 `ACTIVE`가 아니면 멈춘다. 멈추면 `research-state.md`의 "사람에게 요청"을 읽고 처리한 뒤 다시 `ACTIVE`로.
- 방향을 바꾸고 싶으면 "다음 할 일" 순서를 직접 고친다.
- 반복마다 git 커밋되니, 망가지면 `git log`로 보고 되돌린다.

## 주의
- 자동 반복은 Claude Code가 파이썬 코드를 허락 없이 실행한다. 이 폴더 안에서만 쓰고, 중요한 파일이 있는 곳에서 돌리지 말 것.
- 루프는 Claude 사용량을 계속 쓴다. 처음엔 `MAX_ITERS=3` 정도로 돌려서 기록이 제대로 쌓이는지 먼저 확인할 것.
