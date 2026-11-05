# Project-Level Rules

> Project-specific specialisation and corrections. Loaded after `org.md` and
> `team.md` as strict-additive guidance; contradictions with broader policy
> are rejected. Populated by practices-discovery and the self-learning loop.
>
> Use sparingly: most teams don't need a project layer. Reach for it
> only when this specific project needs stable, durable guidance beyond the
> team practice (for example, package-specific release checks or an additional
> regression suite for a legacy component).

## Way of Working

- 사용자 요청(2026-11-05, "aidlc 너가 알아서 다 넣어줘, sound-haptic 참고"): 이 프로젝트는 연구 프로젝트다. 공식 AI-DLC가 단계·질문·승인·감사 기록을 맡고, 연구의 예측·결과 기록은 `aidlc-docs/audit.md`(추가만), 교훈은 `context/lessons.md`에 따로 남긴다. 둘을 섞지 않는다.
- `aidlc-docs/`는 AI-DLC 도입 전 연구 기록이며 공식 단계의 입력 자료다. 공식 상태 파일을 이 문서로 덮어쓰지 않는다. 근거 사슬은 `aidlc-docs/inception/02-bottleneck-chain.md` 맨 끝 "확정본", 동결 실험은 `aidlc-docs/inception/01-requirements.md`, 작업 단위는 `aidlc-docs/construction/plan.md`.
- 정직성(사용자 요청 2026-11-04~05): 사람이 답하지 않은 질문·승인을 채워 넣지 않는다. 런타임 게이트가 멈추면 실제 상태를 그대로 보고한다. 결과를 골라 보고하지 않고 실패한 실행도 지우지 않는다. 모델이 스스로 보고한 숫자나 자기 생성 라벨을 정답으로 쓰지 않는다. 확인 못 한 문헌 세부(학회·숫자)는 "미확인"으로 표시한다. 다른 세션·도구의 보고는 결과물을 직접 확인한 뒤에만 완료로 말한다.
- 1순위 원칙(사용자 확정 2026-11-04): 사람은 AI에게 연구 방법을 가르치지 않는다. 환경·현실 근거 피드백·학습 기제·검증만 만든다. 프롬프트·보상에 방향 판단 단계·문턱·원리를 넣지 않는다.
- git commit·push는 사용자가 요청할 때만 한다. API 키는 `.env`에만 두고 코드·문서·대화에 쓰지 않는다. 생성된 `.claude/` 파일·guards·승인 상태를 직접 수정하지 않는다.
- 로컬 CPU에서 한 번에 학습 실행 합계 15분을 넘기지 않는다. 큰 실행은 GPU에서 스크립트(`python scripts/...` 한 줄)로.

## Walking Skeleton

<!-- Project-specific specialisation. Example: -->
<!-- The walking skeleton must exercise the legacy service adapter as well -->
<!-- as the new service boundary. -->

## Testing Posture

- 사용자 요청(2026-11-05): 연구 결과 비교는 항상 노이즈 크기와 함께 한다(다중 시드, 부트스트랩 CI). 판정 기준은 실행 전에 고정하고 결과를 보고 바꾸지 않는다(바꾸려면 사람 승인).
- 코드 검사는 `python scripts/check.py`(구조·문서 링크·동결 판정 문구·audit 추가 전용)와 `python -m unittest discover -s tests`(표준 라이브러리, pytest 미설치)로 한다. 아직 없는 구현의 테스트를 통과한 것으로 표시하지 않는다.

## Guard Policy

<!-- Project-specific. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

<!-- Project-specific specialisation. -->

## Code Style

<!-- Project-specific specialisation. -->

## Tech Stack

- 사용자 확정(2026-11-04): Python + PyTorch(작은 문자 GPT 세계), transformers + peft(LoRA), 판단 모델은 같은 Qwen 계열 1.5B(기본)~3B 오픈 모델, 참고 조건은 Claude API(effort low). 로컬은 CPU 개발·파일럿용, 세계 표·LoRA는 GPU(A100 또는 Colab/Kaggle T4).

## Decided

- 사용자 확정(2026-11-04, "Yes, freeze it"): 주장 하나·실험 하나. 같은 실험 경험을 맥락에 넣는 B와 같은 경험으로 LoRA 학습한 C를, 처음 보는 손잡이 종류에서 "계속/전환" 정확도로 비교한다. 정답 = 긴 예산 실제 결과의 다중 시드 평균. 지지: C − B ≥ 5%p, 95% CI > 0, 기준선(변화 없음·짧은 결과 평균) 둘 다 이김. 반박: CI가 0 포함·|차이| < 2%p 또는 짧은 결과 평균 기준선을 못 이김. 세부는 `aidlc-docs/inception/01-requirements.md`. 이는 공식 단계 승인 기록이 아니다.
- 사용자 승인(2026-11-05, "해줘"): 판정 문턱은 그대로 두고 측정만 보강 — 공정한 B(같은 사례, many-shot), C LoRA 시드 3·B 예시 순서 3, 이득 지표(조건 − A). 예시 수 곡선·가까운 시험·하네스 RSI 결합(2×2)은 동결 실험 판정 뒤 사람이 결정할 후보.
- 마감(사용자 제시): 11/20 판정표(필수), 12/15 발표.

## Scope Overrides

<!-- Custom scope rules for this project. -->

## Forbidden

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: NEVER [behavior] (affirmed [date]) -->
<!-- Example: NEVER throw exceptions across service layer boundaries (affirmed 2026-05-17) -->

- NEVER 판단 모델의 프롬프트나 보상에 방향 판단 단계·문턱·원리를 넣는다(1순위 원칙). — 출처: `project.md` > Way of Working(사용자 확정 2026-11-04), `CLAUDE.md` "1순위 원칙", 면담 Q10 (affirmed 2026-11-05)

- NEVER 긴 예산 결과나 정답이 과제 입력에 새어 들어가게 한다. — 출처: `aidlc-docs/construction/plan.md` "가짜 결과가 나올 구멍" 1번, 면담 Q10 (affirmed 2026-11-05)

- NEVER 모델이 스스로 보고한 숫자나 자기 생성 라벨을 정답으로 쓴다. — 출처: `project.md` > Way of Working(정직성, 사용자 요청 2026-11-04~05), `CLAUDE.md` "연구 원칙", 면담 Q10 (affirmed 2026-11-05)

- NEVER 결과를 골라서 보고하거나 빼고 보고한다(실패한 실행도 포함해 보고한다). — 출처: `project.md` > Way of Working(정직성), `CLAUDE.md` "연구 원칙", 면담 Q10 (affirmed 2026-11-05)

## Mandated

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: ALWAYS [behavior] (affirmed [date]) -->
<!-- Example: ALWAYS use Result<T,E> for fallible operations in service layer (affirmed 2026-05-17) -->

- ALWAYS 연구 책임자가 동결한 판정 문턱은 실행 전에 고정하고, 결과를 본 뒤에 바꾸지 않는다(바꾸려면 연구 책임자의 승인이 필요하다). — 출처: `project.md` > Testing Posture·Decided(사용자 확정 2026-11-04, 요청 2026-11-05), `CLAUDE.md` "연구 원칙", 면담 Q10 (affirmed 2026-11-05)

## Corrections

<!-- Project-specific corrections from human feedback. -->
<!-- Format: NEVER/ALWAYS [behavior] (learned [date]) -->
- ALWAYS 단계마다 질문을 자주, 한 번에 하나씩 하고, 선택지마다 고르면 무엇이 달라지는지(영향·비용·위험)를 자세히 설명한다 — 사용자 요청 "하면서 나한테 질문 많이 해줘", "추가설명도 좀 많이 해줘 내 선택이 어떤 영향을 끼칠지 잘 몰라서" (learned 2026-11-05) (learned 2026-11-05) <!-- cid:261104-judgment-learning:intent-capture:11496eefa802ba4888eef821df49a5d4cf6489e6c38396d8919a06fe7cb83dfd -->
- ALWAYS 남은 설계 단계에서는 연구 책임자가 꼭 정해야 하는 질문만 1~3개 묻고, 나머지는 추천을 가정으로 적어 한 번에 확인받는다. 검토와 코드 계획 승인은 유지하고, 코드 단계는 계획 승인 뒤 자동 진행하며 실패나 중요한 갈림길에서만 멈춘다 — 사용자 요청 "너무 느리다 속도를 좀 많이 높이자", 제안에 "그렇게 하자" (learned 2026-11-05, 앞의 '질문을 자주' 규칙보다 우선) (learned 2026-11-05) <!-- cid:261104-judgment-learning:requirements-analysis:531f668fafd087f23cb124817a7ca2c447bd57f0fe6b7443b853bd6a3d2978a0 -->
- ALWAYS 연구 책임자의 선택과 AI가 대신 내린 판단을 aidlc-docs/decision-log.md에 누가·무엇·결정·이유로 추가만 해서 기록하고, 아직 정해야 할 것 목록을 최신으로 둔다 — 사용자 요청 "이런 선택들 뭐 판단들 다 기록해놔 내가 나중에 볼거니까" (learned 2026-11-05) <!-- cid:261104-judgment-learning:code-generation:89357845b0d8e5b1a13cf20ce1c798849d590d304399302dab0a7873ac19119c -->
