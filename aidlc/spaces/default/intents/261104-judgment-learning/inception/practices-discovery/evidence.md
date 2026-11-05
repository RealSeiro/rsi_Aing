# 증거 기록

> 리드(aidlc-pipeline-deploy-agent) 혼자 작성했다. 협업자(지원 에이전트)는 이 범위에서 꺼져 있어 기여 파일이 없다.
> 저장소를 직접 살펴본 초안 뒤에, 연구 책임자의 면담 답(`practices-discovery-questions.md`)으로 최종 통합했다.

## 살펴본 것

| 무엇 | 본 내용 | 쓴 곳 |
|---|---|---|
| `git log` | 커밋 1개(`e7db058`, 2026-11-04, `chore: initial commit with official AI-DLC 2.11.2`), 브랜치 `main` 하나, 원격 없음 | Way of Working |
| 작업 트리 상태 | 커밋 안 된 변경 다수(문서 수정, `scripts/check.py`, `tests/`, `aidlc/spaces/default/intents/` 등 추적 안 됨) | Way of Working(커밋은 요청 시에만이라는 관행과 일치) |
| `.github/`, CI 설정 | 없음 | Testing Posture(CI 서버 없음), Deployment |
| `scripts/check.py` | 표준 라이브러리만. 필수 파일, 문서 링크, 동결 판정 문구, audit 추가 전용, `prompts/`의 1순위 원칙 금지 문구, `.env` 비추적을 검사 | Testing Posture, Code Style, discovered-rules |
| `tests/test_check.py` | `unittest` 검사 9개, 임시 폴더에 가짜 저장소를 만들어 정상·오류 경우를 확인 | Testing Posture(unittest) |
| `scripts/pilot/*.py` | 일회용 파일럿 측정 스크립트, 한국어 독스트링(목적·사용법·결과 위치), 결과는 `experiments/pilot/*.jsonl`, 저장소 루트 기준 경로 | Code Style, Deployment |
| `scripts/loop.ps1`, `scripts/loop.sh` | 예전 자체 반복 절차(보관용, `CLAUDE.md`) | 참고만 |
| `.gitignore` | `.env`, `data/`, `logs/`, `__pycache__/`, `*.pt`, `.venv/` 무시. `experiments/`, `worlds/`는 무시 안 됨 | Deployment(결과물 보관) |
| `.gitattributes` | `* text=auto eol=lf`, `*.parquet`·`*.pt`·이미지는 binary | Code Style |
| 포매터·린터 설정 | `pyproject.toml`, `ruff.toml`, `setup.cfg`, `requirements.txt` 모두 없음 | Code Style |
| `aidlc-docs/construction/plan.md` | U0~U6 작업 단위, "GPU에서 돌리는 방법", "가짜 결과가 나올 구멍" 표(1~10, 4b·4c 포함) | Walking Skeleton, Deployment, Testing Posture, discovered-rules |
| `ideation/approval-handoff/decision-log.md` | D14(성공 = 11/20 판정표 완성), D16(무료 Colab/Kaggle T4), D17(주 5~15시간), D18(Claude API 크레딧 사용) | Deployment, Walking Skeleton |
| `CLAUDE.md` | 연구 원칙, 1순위 원칙, 명령·실행 규칙, 금지 목록 | discovered-rules, 각 절 |
| `memory/org.md` | 다섯 절의 기본값(트렁크 + 스쿼시 병합, 스켈레톤 의식, test-after, 병합 시 스테이징 배포, 프로젝트 설정 따름) | 모든 절의 출발점 |
| `memory/project.md` | 사람이 이미 말한 규칙(연구 기록 분리, 정직성, 1순위 원칙, 커밋은 요청 시, 키는 `.env`, CPU 15분, 노이즈와 함께 비교, 동결 판정, 검사 명령, 질문 하나씩) | discovered-rules, 각 절 |
| `memory/team.md` | 빈 틀(처음 실행) | 재실행 기준 없음 |
| 면담 | `practices-discovery-questions.md` Q1~Q10, 연구 책임자 답 | 모든 절의 최종 결정 |

## 면담 결정

| 질문 | 답 | 반영 |
|---|---|---|
| Q1 브랜치 | B — 작업 단위마다 브랜치(작업 폴더)를 만들고, 끝나면 `main`에 커밋 하나로 합친다. 병합 커밋·푸시는 연구 책임자 확인 뒤에만 | Way of Working |
| Q2 원격 저장소 | A — 비공개 GitHub 저장소를 지금(코드 생성 전) 만들고 Colab/Kaggle에서 `git clone`/pull. 푸시는 승인 뒤에만 | Way of Working, Deployment |
| Q3 첫 줄기 | A — CPU 15분 안에 아주 작은 실제 모델(예: Qwen 0.5B)로 몇 과제만, 실제 LoRA + 추론, 판정표 모양 결과와 `run_meta.json`이 나와야 GPU로 간다 | Walking Skeleton |
| Q4 검사 시점 | B — `custom`: 가짜 결과 구멍 검사(정답 누출, 학습·평가 쌍 겹침, 평가 시드 봉인, B/C 같은 사례 집합)는 코드보다 먼저, 나머지는 구현 뒤 | Testing Posture |
| Q5 커버리지 | B — 줄 커버리지 숫자 없음. `plan.md`의 가짜 결과 구멍마다 검사 하나 이상. classic 기본(80%)보다 느슨하며 연구 책임자가 직접 고름 | Testing Posture |
| Q6 CI | A — CI 서버 없음. 모든 병합 전에 `python scripts/check.py`, `python -m unittest discover -s tests`, 포매터·린터 검사를 로컬에서 실행 | Testing Posture |
| Q7 GPU 실행 성공 | A, B, C, D — 행 수가 계획과 같고 빈 값 없음, `run_meta.json` 있음, 시드 σ가 파일럿 범위(약 0.03 bpc) 안이고 0이 아님, 실패한 실행도 "실패"로 표시해 남김 | Deployment |
| Q8 결과물 보관 | A — 작은 것(세계 표, 실행 기록)은 git에, 큰 것(LoRA 어댑터)은 git 밖(Drive 등)에 두고 위치·해시를 git에 기록 | Deployment |
| Q9 포매터·린터 | A — Black과 Ruff를 쓰고 병합 전 명령에 넣는다 | Code Style, Testing Posture |
| Q10 강한 규칙 중복 | C — 가장 중요한 다섯 개만 올린다(1순위 원칙, 정답 누출 금지, 자기 생성 라벨 금지, 결과 골라 보고 금지, 판정 기준 사후 변경 금지) | discovered-rules |

## 추론한 것 (사실이 아니라 추정)

- 혼자 하는 연구 저장소이므로 `org.md`의 "스테이징 자동 배포, 운영 수동 승인" 모델은 맞지 않는다고 보고, 배포를 "GPU에서 실험 실행 + 결과 회수"로 바꿔 썼다. 면담에서 이 틀 위의 성공 기준(Q7)과 보관 방식(Q8)이 정해졌다.
- 커밋 메시지 접두어(`chore:`)는 커밋 하나에서 본 것이라 관례라고 하기엔 약하다.
- 첫 줄기의 0.5B 모델 + 실제 LoRA가 CPU 15분 안에 끝나는지는 아직 재 보지 않았다. 구성 단계에서 실제로 재야 한다.

## 남은 불확실성

- 협업자가 꺼져 있어 품질·개발·보안 관점의 독립 검토가 없다. 특히 비밀 값 검사(`scripts/check.py`의 `.env` 비추적 외)는 아무도 따로 보지 않았다.
- `requirements.txt`가 아직 없어 의존성 버전 고정 방식(정확한 버전 vs 범위)은 정해지지 않았다. Black·Ruff도 버전을 함께 정해야 한다.
- 지금 `.gitignore`는 `*.pt`만 막고 LoRA 어댑터 형식(예: `*.safetensors`)이나 큰 결과물 구분을 반영하지 않는다. Q8 결정에 맞게 코드 생성 단계에서 고쳐야 한다.
- 역공학 단계가 SKIP이라 코드 구조·의존성 분석 산출물이 없다. 위 내용은 저장소를 직접 본 결과뿐이다.
