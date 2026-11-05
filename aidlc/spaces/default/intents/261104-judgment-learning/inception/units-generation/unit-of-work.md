# 작업 단위 (Units of Work)

> 입력: 부품 목록(`inception/domain-design/components.md`, 부품 10개), 설계 결정(`decisions.md`, ADR-001~008), 요구사항(`inception/requirements-analysis/requirements.md`), 이 단계 질문 Q1 = A(단위 5개).
> 관례: 첫 줄기(walking skeleton)를 CPU에서 먼저 돌리고(team.md Walking Skeleton), 가짜 결과 구멍 검사는 그 코드보다 먼저 쓴다(team.md Testing Posture).
> 이 문서는 단위의 경계와 책임만 적는다. 만드는 순서와 마감(11/20) 맞추기는 이 단계가 정하지 않는다.

## 단위 표

| Unit ID | Directory | 이름 | 담는 부품 | kind | 크기 |
|---|---|---|---|---|---|
| U1 | u1-skeleton | 첫 줄기 | 전 부품의 얇은 판(WorldSpec·WorldRunner·TaskBuilder·JudgeTrainer·Predictor·Evaluator·IntegrityChecker·RunOrchestrator) + 파일 형식 정의 | service | L |
| U2 | u2-world | 세계 | PowerSimulator, WorldSpec(본판, world_size.json), WorldRunner(본판) | service | M |
| U3 | u3-tasks | 과제 생성 | TaskBuilder(본판) + 그 구멍 검사 | service | L |
| U4 | u4-conditions | 조건 예측과 C 학습 | Predictor(본판), JudgeTrainer(본판) + 그 구멍 검사 | service | L |
| U5 | u5-verdict | 판정·단계 실행·공개 점검 | Evaluator(본판), RunOrchestrator(본판), ReleaseChecker | service | M |

모든 단위의 배포 방식: 같은 저장소 안의 Python 패키지(`rsi/`) + `python scripts/<작업>.py` 한 줄 진입점(shared). 따로 배포하는 서비스는 없고, GPU 실행은 Colab/Kaggle에서 저장소를 `git clone`/`git pull` 해서 같은 스크립트를 돌린다(team.md Deployment). kind `service`는 "직접 실행하는 스크립트가 있다"는 뜻으로 썼다.

## U1 — 첫 줄기 (u1-skeleton)

- **설명**: 아주 작은 세계(손잡이 종류 2개 정도, 변형·시드 몇 개, 짧은 스텝) → 과제 → A/B/C 예측(Qwen 0.5B, 실제 LoRA 학습과 실제 추론) → 판정표 모양 결과 + `run_meta.json`을 CPU 15분 안에 처음부터 끝까지 한 번 돈다(FR7.1). 숫자에는 의미를 두지 않고 조각이 이어지는지만 본다.
- **책임**:
  - 단위 사이 약속인 파일 형식을 한 곳(`rsi/schema.py` 형태)에 정의: 손잡이 종류·변형 설정 형식(종류 수에 상관없이 같은 형식, 종류 6개짜리 예시 설정 파일 포함), 세계 표 행, TaskInput·TaskAnswer·Split·SealedSeeds·CaseList·Adapter 기록·Prediction·Verdict.
  - 역할별 파일 분리(ADR-006): 학습·평가 역할마다 TaskInput과 TaskAnswer를 서로 다른 파일로 쓰고, 봉인 시드는 또 다른 파일에 둔다. 경로는 설정 한 곳에서 나눠 관리한다.
  - 각 부품의 얇은 판(가장 작은 동작)과 `scripts/skeleton.py` 한 줄 실행.
  - IntegrityChecker 본체(검사 실행기, 구멍별 결과를 모은 CheckReport, 검사 등록 방식)를 U1이 소유한다(ADR-004). 뒤 단위는 구멍별 검사 파일만 추가하고 본체는 고치지 않는다.
  - 가짜 결과 구멍 검사 첫 4개를 해당 코드보다 먼저 작성: 정답 누출, 학습·평가 쌍 겹침, 평가 시드 봉인, B/C 같은 사례 집합(team.md Testing Posture Ordering). 구멍별로 따로 파일(`rsi/integrity/<구멍>.py` 형태).
  - `prompts/` 첫 프롬프트 틀(설정 값 + P 결과 + 출력 형식만, 1순위 원칙)과 `scripts/check.py` 검사 통과.
  - 판정 순서의 "역방향" 항목이 동결 문서(`aidlc-docs/inception/01-requirements.md`)에 반영됐는지 확인하고, 없으면 연구 책임자가 승인한 문구(요구 검토 R-03)로 넣은 뒤 `scripts/check.py`의 동결 문구 검사에 추가(NFR3).
  - 병합 전 검사 도구 준비: `pyproject.toml`의 Black·Ruff 설정, `.gitignore`의 결과물 구분(작은 결과는 git, 어댑터는 git 밖)(team.md Code Style·Deployment).
- **경계**: 본 실행 규모 기능(6접힘, 21어댑터, Claude B, 부트스트랩 CI 전부, 이어 달리기 세부)은 넣지 않는다. 얇은 판은 뒤 단위가 키운다.
- **구현 메모**: 로컬 CPU 합계 15분 이하(NFR5). 첫 줄기 결과는 `experiments/skeleton-<날짜>/`에 실패 실행 포함 그대로 남긴다(NFR6). 실제 모델 다운로드가 필요하므로 첫 실행 시간에 다운로드는 넣지 않고 따로 잰다.

## U2 — 세계 (u2-world)

- **설명**: 세계 크기를 정하고(검정력 시뮬레이션 → 사람 승인) 본 실행 세계 표를 GPU에서 만든다.
- **책임**:
  - PowerSimulator: 파일럿 노이즈로 가짜 세계, 가정(FR2.1.1) 기록, 80% 이상이 되는 가장 작은 크기와 GPU 시간 추정, 30시간 초과면 "사람 결정 필요" 표시(FR2.2). 보고서 파일만 쓰고 세계 크기 파일은 쓰지 않는다(ADR-007).
  - WorldSpec 본판: 손잡이 종류 6개, 사람이 승인한 `world_size.json`(승인자·시각 포함)만 읽는다(FR1.1).
  - 검정력 보고서 요약을 연구 기록 `aidlc-docs/audit.md`에 추가하는 함수(추가만, FR2.3). 호출 시점은 U5의 단계 실행이 정한다.
  - WorldRunner 본판: 설정 × 시드 8 × 예산(P=300, T=1200 시작값), 이어 달리기, 실패 보존, `run_meta.json`, "첫 묶음"(손잡이 종류 하나만) 실행 옵션(FR1.2~FR1.4, FR1.5의 실행 부분).
- **경계**: 헷갈리는 과제 비율 계산은 과제를 알아야 하므로 U3(TaskBuilder)가 한다. U2는 첫 묶음 세계 표를 낼 뿐이다.
- **구현 메모**: 세계 표는 parquet, git에 넣는다(작은 결과). GPU 실행 성공 기준은 team.md Deployment의 스모크 검사 4가지.

## U3 — 과제 생성 (u3-tasks)

- **설명**: 세계 표에서 과제·정답·분할·봉인 시드·B/C 공용 사례 목록을 만들고, 천장 효과를 잰다.
- **책임**:
  - 설정 쌍마다 P 결과 2~3개로 과제, T 시드 평균으로 정답(FR3.1). 쌍둥이 과제(X·Y 순서 바꿈)(FR3.4).
  - 먼 시험 6접힘 + 가까운 시험 분할 1개(종류마다 변형 하나 무작위, 시드 고정)를 실행 전에 파일로 기록(FR3.2). 평가 시드 조합 봉인(FR3.3).
  - 사례 목록 3종(primary·full·claude)과 해시, 맥락 한도에 맞춘 토큰 계산(FR4.2·FR4.6의 목록 부분, ADR-003·ADR-008). 작은 모델은 그 모델의 토크나이저로 센다. Claude 목록의 토큰 계산 방법(공식 토큰 세기 기능을 쓸지, 여유를 둔 근사치로 할지)은 이 단위 코드 계획에서 정한다.
  - 첫 묶음 세계 표로 헷갈리는 과제 비율을 계산하고 10% 미만이면 "사람 승인 대기"로 표시한 보고서(FR1.5, ADR-002).
  - 구멍 검사 추가(코드보다 먼저): 가까운 시험의 빼 둔 변형이 학습·사례 목록에 없는지, 공개 분할 정보에 봉인 시드가 없는지.
- **경계**: 모델 추론·학습은 하지 않는다. 판단 모델 이름은 설정 값으로만 받는다(ADR-005). U2(WorldSpec 본판) 코드는 쓰지 않는다: 접힘 6개·가까운 시험 분할은 U1이 정한 설정 형식의 종류 6개짜리 예시 설정과 작은 예시 세계 표로 검사한다.
- **구현 메모**: 역할별 파일 분리와 읽기 범위(ADR-006)를 지킨다.

## U4 — 조건 예측과 C 학습 (u4-conditions)

- **설명**: 조건 A·B·Claude B·C와 기준선 ①·②의 답을 내고, C용 LoRA 어댑터 21개를 학습한다.
- **책임**:
  - Predictor 본판: 같은 프롬프트 틀(FR4.1), B는 사례 목록을 맥락에 넣고 예시 순서 3가지로 3회(FR4.2), 기준선 ①·② 계산(FR4.3), Claude B(Sonnet 5.5) 비용 기록(FR4.4), 쌍둥이 두 답 저장(FR4.5), 가까운 시험 평가(FR4.6), 예측마다 context_case_hash·adapter_id 기록(ADR-008). 형식 오류는 지우지 않고 표시(NFR9).
  - JudgeTrainer 본판: B와 같은 사례 목록으로 LoRA 지도학습, 라벨은 실제 잰 결과만(FR5.1), 먼 시험 18 + 가까운 시험 3 = 21개, 이미 끝난 어댑터 건너뛰기, 위치·해시 기록(FR5.2, NFR6). 모델 크기 1.5B/3B 시험 실행 옵션(FR5.3).
  - 구멍 검사 추가(코드보다 먼저): Predictor 코드가 정답·봉인 시드 파일을 열지 않는지, 프롬프트 판단 규칙 문구 없음. "B/C 같은 사례" 구멍(ADR-008)은 U1이 만든 검사 하나를 이 단위가 예측별 context_case_hash 비교까지 넓힌다(같은 구멍, 같은 검사 파일 — 두 개로 나누지 않음).
- **경계**: 채점·판정은 하지 않는다(U5). Claude API 키는 `.env`에서만 읽고 출력하지 않는다(NFR7).
- **구현 메모**: 예측과 학습은 같은 단위지만 파일을 나눠(`rsi/judge/predict.py`, `rsi/judge/train.py` 형태) 계획을 읽기 쉽게 한다.

## U5 — 판정·단계 실행·공개 점검 (u5-verdict)

- **설명**: 동결 판정 기준으로 판정표를 만들고, 본 실행 단계들을 순서대로 이어 주는 진입점과 공개 전 점검을 둔다.
- **책임**:
  - Evaluator 본판: 쌍둥이 한 쌍 집계(FR4.5), 설정 쌍 단위 부트스트랩 95% CI(반복도 재표집)(FR6.1), 판정 순서 역방향 → 지지 → 반박 → 약한 효과(FR6.2), 보조 지표(FR6.3), 판정표·그래프(FR6.4). 실패한 접힘은 빼지 않고 표시.
  - RunOrchestrator 본판: 단계별 `python scripts/...` 진입점, 단계마다 IntegrityChecker 실행·실패 시 정지. 세계 표 단계 전에 (1) `world_size.json` 승인 확인 (2) 검정력 보고서 요약을 audit.md에 추가(U2 함수 호출) (3) 첫 묶음 실행 → 천장 보고서(U3)가 "사람 승인 대기"면 나머지 세계 표를 시작하지 않음.
  - ReleaseChecker: 현재 파일과 git 이력 전체에서 키 형태 문자열·`.env`·개인 정보 검사, 0건일 때만 "공개 가능"(FR8.1).
- **경계**: 판정 문턱 숫자와 해석은 동결 그대로 쓰고 코드에서 바꾸지 않는다(NFR3).
- **구현 메모**: RunOrchestrator는 U2(검정력·세계 크기·세계 표)에도 기대므로 U2에 의존한다(도메인 설계 때 남긴 메모 반영).
