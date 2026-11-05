# 프로젝트: 연구 경험으로 판단을 배우는 AI (아잉 시니어, 12/15 발표)

AI가 더 좋은 AI를 만드는 루프의 첫 고리를 시험한다: 같은 실험 경험을 맥락에 넣어 줄 때와 판단으로 학습시킬 때,
처음 보는 종류의 변화에서 "계속할까, 바꿀까"를 누가 더 잘 정하나. 동결된 설계: `aidlc-docs/inception/01-requirements.md`.

## 공식 AI-DLC와의 관계 (이 파일은 연결 지침이다)
- 이 저장소에는 **AWS Labs AI-DLC Workflows 2.11.2**(Claude Code)가 설치돼 있다. 버전 기준은 `.aidlc-version`.
  생성된 `.claude/CLAUDE.md`가 공식 온보딩을 제공하므로 **수정하지 않는다**. `.claude/`의 생성 파일도 손대지 않는다.
- **진행 관리(단계·질문·승인·감사 기록)는 공식 AI-DLC가 맡는다.** `/aidlc`로 시작·재개하고, 기록은 `aidlc/` 아래에 남는다.
  사람이 답하지 않은 질문이나 승인을 채워 넣지 않는다. 런타임 게이트가 멈추면 실제 상태를 그대로 보고한다.
- `aidlc-docs/`는 **AI-DLC 도입 전에 만든 연구 기록**이다. 공식 단계(Intent Capture, Requirements 등)의 **입력 자료**로 읽고,
  승인된 공식 산출물과 연결한다. 공식 상태(`aidlc/spaces/default/intents/<record>/aidlc-state.md`)를 이 문서로 덮어쓰지 않는다.
  - 근거 사슬: `aidlc-docs/inception/02-bottleneck-chain.md` 맨 끝 "확정본"
  - 관련 연구: `aidlc-docs/inception/03-related-work.md`
  - 동결 설계: `aidlc-docs/inception/00-project-brief.md`, `01-requirements.md`, `aidlc-docs/construction/plan.md`
  - 도입 전 진행 상태·결정: `aidlc-docs/research-state.md` 맨 위 "최신 결정"
- 예전 자체 반복 절차(`aidlc-docs/iterate.md`, `scripts/loop.*`, `STATUS:` 줄)는 **보관용**이다. 새 작업은 공식 AI-DLC 흐름으로 한다.
- 프로젝트 공통 규칙을 AI-DLC 에이전트 모두가 읽게 하려면 `aidlc/spaces/default/memory/project.md`에 둔다(공식 경로).

## 세션 시작 시 읽기
1. 공식 진행 상태: `/aidlc --status` (또는 활성 intent의 `aidlc-state.md`)
2. 아직 공식 intent가 없다면: `aidlc-docs/research-state.md`의 "최신 결정"과 위 입력 자료
3. `context/lessons.md` — 개발하며 얻은 교훈
4. `aidlc-docs/audit.md`의 마지막 3개 항목 — 연구 예측·결과 기록

## 연구 기록 (공식 감사 기록과 별개)
| 파일 | 내용 |
|---|---|
| `aidlc-docs/audit.md` | 실험·검증 반복마다 **예측 → 실제 → 차이** (추가만, 기존 항목 수정 금지) |
| `context/lessons.md` | 개발하며 얻은 일반화된 교훈 |
| `experiments/<run>/` | 실험 결과(실패 실행 포함) |
공식 AI-DLC의 감사 기록은 단계 결정·승인용이고, 위 파일은 연구의 예측·결과 기록용이다. 섞지 않는다.

### 교훈 규칙
- 한 줄 규칙 + 근거 audit 번호. 한 번 본 것은 `[가설]`, 2번 이상 확인되면 `[확인됨]`, 틀리면 `[폐기]`로 옮기고 이유를 적는다. 40줄 넘으면 합친다.
- 같은 방식으로 2번 실패하면 접근을 바꾼다.

## 1순위 원칙
사람은 AI에게 연구 방법을 가르치지 않는다. 환경·현실 근거 피드백·학습 기제·검증만 만든다(쓴 교훈: 사람이 만든 구조가 학습을 제한하지 않게).
프롬프트·보상에 방향 판단 규칙·문턱·원리를 넣지 않는다(`01-requirements.md` 점검표).

## 연구 원칙
- 작은 모델 학습 결과는 시드와 스텝 수에 흔들린다. **비교는 항상 노이즈 크기와 함께** 한다.
- 정답은 실제로 잰 결과(다중 시드 평균)로만 정한다. 모델이 스스로 보고하는 숫자나 자기 생성 라벨은 쓰지 않는다.
- 판정 기준은 실행 전에 고정한다. 결과를 보고 기준을 바꾸지 않는다(바꾸려면 사람 승인).
- 한 번 이긴 걸로 결론 내지 않는다. 신뢰구간과 함께 보고한다.
- 실패한 실험도 지우지 않고 기록한다. 결과를 골라서 보고하지 않는다.

## 명령·실행 규칙
- 오래 걸리는 학습은 스크립트로 만들어 `python scripts/...` 한 줄로 실행한다.
- 로컬 CPU에서 한 번에 학습 실행 합계 15분을 넘기지 않는다. 큰 실행은 GPU에서 스크립트로.

## 금지
- 동결된 범위(`01-requirements.md`) 밖 기능 추가 금지. 필요해 보이면 제안만.
- API 키를 코드·문서·대화에 쓰지 않는다. `.env`만 사용(`.env.example` 참고).
- `aidlc-docs/audit.md`의 기존 항목 수정 금지(추가만).
- git commit·push는 사람이 요청할 때만 한다. 공식 AI-DLC 기록(`aidlc/`)과 `.aidlc-version`은 커밋 대상이다.
