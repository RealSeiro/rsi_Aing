# Team-Level Rules

> This team's affirmed practices and corrections. Loaded after `org.md` as
> strict-additive guidance; contradictions with broader policy are rejected.
> Populated by the practices-discovery affirmation gate. Edit at the gate,
> not directly.

## Way of Working

- 우리는 **작업 단위마다 따로 브랜치(작업 폴더, worktree)를 만들고**, 단위가 끝나면 `main`에 **커밋 하나로 합친다**(스쿼시 병합, 기준 브랜치와 병합 대상 모두 `main`). (Q1 B)
- 커밋·푸시는 연구 책임자가 요청할 때만 한다. 작업 단위를 `main`에 합치는 병합 커밋도, 원격으로 올리는 푸시도 **연구 책임자가 확인한 뒤에만** 한다. 요청받은 커밋은 지금 있는 브랜치에 올린다.
- 원격 저장소: **비공개 GitHub 저장소를 지금(코드 생성 전) 만든다.** Colab/Kaggle에서는 이 저장소를 `git clone`하고, 이후에는 `git pull`로 최신 코드를 받는다. 푸시는 승인 뒤에만 한다. (Q2 A)
- 공식 AI-DLC 기록(`aidlc/`)과 `.aidlc-version`은 커밋 대상이다. 연구 기록(`aidlc-docs/audit.md` 추가만, `context/lessons.md`, `experiments/<run>/`)은 공식 감사 기록과 섞지 않는다.
- 커밋 메시지는 `chore:`·`feat:` 같은 짧은 접두어를 쓴다(지금 기록 기준, 강한 관례는 아님).

## Walking Skeleton

- 우리는 GPU로 가기 전에 **얇은 첫 줄기를 CPU에서 처음부터 끝까지 한 번 돌린다.** (Q3 A)
- 첫 줄기: 세계 표 → 과제 생성 → A/B/C 예측 → 평가·판정표까지, 아주 작은 설정(손잡이 종류·변형·시드 몇 개, 짧은 스텝)으로 이어 본다.
- 판단 모델 자리는 **아주 작은 실제 모델(예: Qwen 0.5B)** 로 몇 과제만 돌린다. 가짜 예측기가 아니라 **실제 LoRA 학습과 실제 추론**을 거친다.
- 로컬 CPU 한 번 실행 합계 **15분 안**에 끝나야 한다(`project.md`).
- 첫 줄기의 결과로 **판정표 모양의 결과 파일과 `run_meta.json`** 이 나와야 한다. 숫자 자체는 의미를 두지 않고, 조각들이 이어지는지만 본다.
- GPU(Colab/Kaggle T4) 실행은 이 첫 줄기가 연구 책임자의 확인을 받은 뒤에 시작한다.
- 확인 명령(Construction Verification Command)은 구성 단계에서 연구 책임자가 승인한다. 후보: 첫 줄기 스크립트 한 줄(`python scripts/...`) + 병합 전 검사 명령(아래 Testing Posture).

## Testing Posture

- **Methodology**: custom
- **Methodology evidence**: 연구 책임자가 면담 Q4에서 B를 골랐다. 연구 코드는 무엇을 잴지가 실행하며 드러나는 경우가 많아 대부분은 구현 뒤에 검사를 붙이지만, 결과를 가짜로 만들 수 있는 구멍(`aidlc-docs/construction/plan.md` "가짜 결과가 나올 구멍" 표)은 코드가 생기기 전에 검사로 먼저 막아 두는 것이 안전하다.
- **Ordering**: 가짜 결과 구멍 검사(정답 누출, 학습·평가 쌍 겹침, 평가 시드 봉인, B/C 같은 사례 집합)는 그것이 지키는 코드보다 먼저 쓰고, 나머지 검사는 구현 뒤에 쓴다.
- 커버리지: **줄 커버리지 숫자 하한은 두지 않는다.** 대신 `plan.md`에 적힌 **가짜 결과 구멍마다 검사가 하나 이상** 있어야 한다. 이는 `org.md` classic 기본값(줄 커버리지 80%)보다 느슨한 기준이며, 연구 책임자가 면담 Q5에서 B로 직접 골랐다.
- CI 서버는 두지 않는다. (Q6 A) 대신 **모든 병합 전에** 로컬에서 아래 명령을 돌리고 모두 통과해야 한다.
  - `python scripts/check.py`
  - `python -m unittest discover -s tests`
  - 포매터·린터 검사(Black 형식 검사, Ruff 검사 — Code Style 참고)
- 도구: 표준 라이브러리 `unittest`(pytest 미설치).
- 연구 결과 비교는 항상 노이즈 크기와 함께 한다(다중 시드, 부트스트랩 CI). 판정 기준은 실행 전에 고정하고 결과를 보고 바꾸지 않는다(`project.md`).
- 아직 없는 구현의 검사를 통과한 것으로 표시하지 않는다. 항상 통과하는 검사(`assert True`)는 쓰지 않는다.

## Guard Policy

<!-- Affirmed by the team. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless project.md or the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

- 이 프로젝트에는 운영(production) 환경이 없다. 여기서 "배포"는 **실험 스크립트를 GPU(무료 Colab 또는 Kaggle T4)에서 돌리고 결과를 저장소로 가져오는 것**이다. 운영 단계(Operation)의 배포 단계들은 모두 SKIP이다.
- 절차(`aidlc-docs/construction/plan.md` "GPU에서 돌리는 방법" 기준):
  1. 비공개 GitHub 저장소를 `git clone`(이후 `git pull`). `.env`는 따로 올리고 커밋하지 않는다.
  2. 의존성 설치 뒤 `python scripts/<작업>.py ...` 한 줄로 실행한다.
  3. 스크립트는 이어 달리기가 된다: 세션이 끊겨도 이미 끝난 (설정, 시드, 예산) 조합은 건너뛰고 재개한다.
  4. 실행마다 `run_meta.json`(커밋 해시, GPU, torch 버전, 표 해시 등)을 남긴다.
- **GPU 실행 성공 기준(스모크 검사)** — 넷 모두 만족해야 성공이다. (Q7 A, B, C, D)
  - 결과 표의 행 수가 계획과 같고 빈 값이 없다.
  - `run_meta.json`이 있다.
  - 시드 간 흔들림(σ)이 파일럿 범위(약 0.03 bpc) 안에 있고, 0이 아니다.
  - 실패한 실행도 지우지 않고 "실패"로 표시해 남긴다.
- **결과물 보관**: 작은 것(세계 표, 실행 기록)은 git에 넣고, 큰 것(LoRA 어댑터)은 git 밖(Drive 등)에 두되 **그 위치와 해시를 git에 기록**한다. (Q8 A) 지금 `.gitignore`는 이 구분을 반영하지 않으므로 코드 생성 단계에서 맞춘다.
- 되돌리기: 서비스가 아니므로 되돌릴 대상은 결과물이다. 잘못된 실행은 지우지 않고 실패로 표시해 남기고, 같은 커밋 해시로 다시 돌린다.

## Code Style

- 언어는 Python이다. **포매터 Black과 린터 Ruff를 쓴다.** (Q9 A) 설정은 저장소 루트(`pyproject.toml` 등)에 두고, 두 검사는 병합 전 명령에 포함한다.
- Python 관례(snake_case 이름, `from __future__ import annotations`, 타입 힌트)를 따르고, 모듈 맨 위에 **한국어 독스트링**으로 목적·실행 방법·결과 위치를 적는다(지금 `scripts/check.py`, `scripts/pilot/*.py`처럼).
- 실행은 항상 `python scripts/...` 한 줄. 경로는 저장소 루트 기준으로 계산하고, 결과는 `experiments/<run>/` 아래에 쓴다.
- 비밀 값은 코드에 쓰지 않고 `.env`(`python-dotenv`)에서만 읽는다. 키 값은 출력하지 않는다.
- 판단 모델에 들어가는 프롬프트 파일(`prompts/`)에는 방향 판단 규칙·문턱·원리를 넣지 않는다. `scripts/check.py`가 이를 검사한다.
## Forbidden

<!-- Team-specific forbidden patterns -->

## Mandated

<!-- Team-specific mandates -->

## Corrections

<!-- Self-learning loop appends here. -->
