# 코드 계획 — U1 첫 줄기 (u1-skeleton), 수정판 2

## Summary

- Builds: 같은 채점 규칙(A·B·C 공통), 실측 확신 라벨, 판단·천장 효과 진단 칸, 0.5B·1.5B 비교 실행으로 U1이 "믿을 수 있는 측정 구조"(u1-purpose P3~P6)를 증명하게 고친다
- Touches: `rsi/judge/predict.py`(채점), `rsi/judge/prompt.py`·`rsi/tasks/builder.py`·`rsi/judge/train.py`(확신 라벨), `rsi/evaluate/verdict.py`(진단 칸), `rsi/run_meta.py`, `scripts/skeleton.py`, 새 `scripts/compare_skeleton.py`, `configs/skeleton-1.5b.json`, 새·고친 `tests/`; 기록 `aidlc-docs/audit.md`(추가만), `aidlc-docs/decision-log.md`(추가만)
- Tests: 새 검사 약 28개(채점 규칙·확신 라벨 검사는 코드보다 먼저) + 기존 67개 유지; 실제 첫 줄기 전부 GPU(RTX 5070) 0.5B·1.5B 각 1회, 정상이면 본 실행에 가까운 세계로 천장 효과 확인 1회

> 연구 책임자 결정(2026-11-05): "가 로 가고 정상 실행 되면 나 까지 하자" — (가) 전부 GPU로 0.5B·1.5B 비교, (나) 정상이면 첫 줄기 세계를 본 실행에 가깝게 키워 천장 효과·판단 모델 능력 확인. "첫 줄기는 CPU"(team.md Walking Skeleton)는 GPU가 원격 Colab뿐일 때의 규칙이라, 로컬 GPU가 생긴 지금은 연구 책임자 결정으로 GPU로 바꾼다.

> 왜 다시 쓰나: 연구 책임자가 u1 첫 줄기에 Request Changes(2026-11-05). 첫 실행에서 A·B 형식 오류 100%, A는 입력과 무관한 같은 답, C는 전부 "계속", C 확신 1.0 고정, 기준선 ② 100% → 판단·채점 경로가 검증되지 않았다.
> 입력: `code-generation/u1-purpose.md`(큰 그림, 증명할 것 P1~P8 — 연구 책임자 "u1 큰 그림은 맞아"), `nfr-requirements/nfr-requirements-questions.md`(Q1 A·Q2 A·Q3 B), 수정된 `nfr-requirements/*`(NFR9.3, NFR1.9, NFR4.8~4.10, NFR5.11)와 그 검토(`nfr-requirements/reviews/review-02.md`), `inception/units-generation/unit-of-work.md`, `inception/requirements-analysis/requirements.md`.
> 첫 판(19단계)은 모두 끝났고 그 코드는 그대로 둔다. 이 계획은 그 위에 고칠 것만 적는다. 판정 문턱·판정 순서는 바꾸지 않는다. 프롬프트(`prompts/judge_v1.txt`)는 바꾸지 않는다.
> 기능 설계 파일(`functional-spec.md`, `rules.md`)은 없다: 기능 설계 단계는 승인된 작업 계획에서 SKIP이었고, 원격 저장소가 없으며 git 이력에도 없다(2026-11-05 확인).

## Testing Contract

```json
{
  "version": 1,
  "methodology": "custom",
  "source": "team",
  "ordering": "가짜 결과 구멍 검사(정답 누출, 학습·평가 쌍 겹침, 평가 시드 봉인, B/C 같은 사례 집합)는 그것이 지키는 코드보다 먼저 쓰고, 나머지 검사는 구현 뒤에 쓴다.",
  "scope": "classic",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra`, `classic` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: custom\n- **Methodology evidence**: 연구 책임자가 면담 Q4에서 B를 골랐다. 연구 코드는 무엇을 잴지가 실행하며 드러나는 경우가 많아 대부분은 구현 뒤에 검사를 붙이지만, 결과를 가짜로 만들 수 있는 구멍(`aidlc-docs/construction/plan.md` \"가짜 결과가 나올 구멍\" 표)은 코드가 생기기 전에 검사로 먼저 막아 두는 것이 안전하다.\n- **Ordering**: 가짜 결과 구멍 검사(정답 누출, 학습·평가 쌍 겹침, 평가 시드 봉인, B/C 같은 사례 집합)는 그것이 지키는 코드보다 먼저 쓰고, 나머지 검사는 구현 뒤에 쓴다.\n- 커버리지: **줄 커버리지 숫자 하한은 두지 않는다.** 대신 `plan.md`에 적힌 **가짜 결과 구멍마다 검사가 하나 이상** 있어야 한다. 이는 `org.md` classic 기본값(줄 커버리지 80%)보다 느슨한 기준이며, 연구 책임자가 면담 Q5에서 B로 직접 골랐다.\n- CI 서버는 두지 않는다. (Q6 A) 대신 **모든 병합 전에** 로컬에서 아래 명령을 돌리고 모두 통과해야 한다.\n  - `python scripts/check.py`\n  - `python -m unittest discover -s tests`\n  - 포매터·린터 검사(Black 형식 검사, Ruff 검사 — Code Style 참고)\n- 도구: 표준 라이브러리 `unittest`(pytest 미설치).\n- 연구 결과 비교는 항상 노이즈 크기와 함께 한다(다중 시드, 부트스트랩 CI). 판정 기준은 실행 전에 고정하고 결과를 보고 바꾸지 않는다(`project.md`).\n- 아직 없는 구현의 검사를 통과한 것으로 표시하지 않는다. 항상 통과하는 검사(`assert True`)는 쓰지 않는다."
    },
    {
      "layer": "project",
      "text": "- 사용자 요청(2026-11-05): 연구 결과 비교는 항상 노이즈 크기와 함께 한다(다중 시드, 부트스트랩 CI). 판정 기준은 실행 전에 고정하고 결과를 보고 바꾸지 않는다(바꾸려면 사람 승인).\n- 코드 검사는 `python scripts/check.py`(구조·문서 링크·동결 판정 문구·audit 추가 전용)와 `python -m unittest discover -s tests`(표준 라이브러리, pytest 미설치)로 한다. 아직 없는 구현의 테스트를 통과한 것으로 표시하지 않는다."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Keep the existing test suite green.",
      "This scope adds no extra new-test floor beyond the selected test strategy."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "custom",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Custom ordering - 가짜 결과 구멍 검사(정답 누출, 학습·평가 쌍 겹침, 평가 시드 봉인, B/C 같은 사례 집합)는 그것이 지키는 코드보다 먼저 쓰고, 나머지 검사는 구현 뒤에 쓴다.",
      "Implementation and tests - preserve that exact ordering; do not convert it to layer-local TDD.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:e5aba443bf3ea0e047cad64d721607faeb8a43886cf9be8126a1d1ca40761231",
  "contract_sha256": "sha256:c8e171e9d22826747a88540f0b39036899c9e691ee6980cde884d0ad9f154070"
}
```

## 정한 규칙 (코드보다 먼저 고정 — 실행 전 `audit.md`에 기록)

### 채점 규칙 `lenient-v1` (질문 Q1 A, NFR9.3, 검토 review-02 Major 2)

조건(A·B·C)을 구분하는 인자가 없는 함수 하나(`parse_output`)로 모든 답을 읽는다.

1. 줄마다 정규화: 앞뒤 공백 제거 → 소문자 → 앞뒤의 `*`, `_`, `` ` ``, `"`, `'`, `.`, `!`, `:` 제거(줄 안쪽은 그대로).
2. **선택**: 빈 줄을 뺀 첫 줄이 정확히 `continue`나 `switch`이거나, 어느 줄이든 `choice: continue|switch`(콜론 앞뒤 공백 허용) 꼴이면 그 값. 첫 줄에 두 단어가 모두 있거나, 첫 줄이 다른 문장이고 `choice:` 줄도 없으면 **형식 오류**(선택 없음).
3. **확신**: 어느 줄이든 `confidence: <0~1의 숫자>`이면 그 값. 없거나 0~1 밖이면 "확신 없음"(형식 오류 아님).
4. 규칙 이름 `lenient-v1`과 이 규칙 코드의 sha256을 `run_meta.json`에 기록.
5. 기록할 사실: 이 규칙은 **첫 줄기 첫 실행의 출력을 본 뒤에** 정했다. 본 실행(U4·U5) 기준으로는 실행 전이지만, U1 재실행에는 사후에 정한 규칙이다.

### 확신 라벨 `measured-pairwise-v1` (질문 Q2 A, NFR1.9, 검토 review-02 Major 1)

- 정답(answer)은 그대로 T 시드 **평균** 비교(FR3.1, 동결).
- 확신 = T 결과의 **모든 (X 시드, Y 시드) 짝** 중 정답 쪽 손실이 더 낮은 짝의 비율. 같으면 0.5로 센다. 소수 4자리.
- 평균과 짝별 다수가 어긋나 확신이 0.5 미만이 되는 과제는 **값을 고치지 않고 그대로 쓰며**, 그 수를 과제 보고서와 판정표에 센다(정직한 측정). — 아래 "승인 때 확인할 것" 1.
- 학습 쪽 과제만 계산한다. 평가 과제의 확신 값은 어떤 파일에도 쓰지 않는다(누출 방지). C 학습 목표와 B 맥락 사례에 같은 값을 쓴다.

## 단계 (순서대로, 끝나면 체크)

### 준비와 실행 전 기록

- [ ] **Step 1 — 브랜치·환경 확인과 GPU 준비** (NFR8, NFR5.9)
  - 지금 브랜치 `unit/u1-skeleton`에서 계속한다. 커밋·병합은 연구 책임자 요청 때만.
  - 기존 검사(`.venv\Scripts\python.exe -m unittest discover -s tests`)가 67개 모두 통과하는지 먼저 확인.
  - **이 컴퓨터의 GPU(연구 책임자 알림 2026-11-05, 직접 확인)**: NVIDIA GeForce RTX 5070, VRAM 12227MiB, 드라이버 610.88, RAM 32GB. 지금 `.venv`의 torch는 `2.15.0+cpu`라 GPU를 못 쓴다(`torch.cuda.is_available()` = False).
  - 같은 torch 버전(2.15.0)의 PyTorch 공식 CUDA 빌드 중 RTX 5070(Blackwell)을 지원하는 것으로 `.venv`의 torch를 바꾼다(`pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cu<버전>`; 버전은 설치 때 PyTorch 공식 안내로 정하고 실제 값을 code-summary에 적는다). 확인: `torch.cuda.is_available()` = True, GPU에서 작은 행렬 곱. CPU 실행 결과는 그대로 재현돼야 한다(기존 67개 검사 재실행).
  - `requirements.txt`에 CPU용·CUDA용 설치 방법을 둘 다 주석으로 적는다(Colab/Kaggle에서도 같은 파일 사용).
- [ ] **Step 2 — 실행 전 기록** (연구 원칙: 예측 → 실제 → 차이, 검토 지적 "예측을 실행 뒤에 적음")
  - `aidlc-docs/audit.md`에 ITER-13 항목을 **추가만**: 위 두 규칙(채점 `lenient-v1`, 확신 `measured-pairwise-v1`)과 "채점 규칙은 첫 실행 출력을 본 뒤 정했다"는 사실, 그리고 실행 전 숫자 예측(0.5B·1.5B 각각: 전체 시간, 형식 오류율, 조건별 "계속" 비율, 서로 다른 답 수, 헷갈리는 과제 비율).
  - `aidlc-docs/decision-log.md`에 2026-11-05 오후 결정(Request Changes, Q1~Q3 답, GitHub 확인 결과, 이 계획의 가정)을 **추가만**.

### 측정을 지키는 검사 — 코드보다 먼저

- [ ] **Step 3 — 채점 규칙 검사 먼저** (NFR9.3) — `tests/test_scoring.py`(약 10개)
  - 첫 실행의 실제 답 3종(`continue\nconfidence: 0.9` / `continue` / `choice: continue\nconfidence: 1.0`)이 모두 선택 continue로 읽힘.
  - 정규화 경계: `Continue.`, `**switch**`, `"continue"`, `CHOICE : Switch`.
  - 형식 오류: 첫 줄에 두 단어(`continue or switch`), 첫 줄이 다른 문장이고 `choice:` 없음, 빈 답.
  - 확신: 없음 → 확신 없음(형식 오류 아님), 1.5 → 확신 없음, `confidence: .7` → 0.7.
  - 조건 인자가 없음(함수 시그니처 검사)과 규칙 해시가 코드 변경 시 바뀜.
  - 이 시점에 돌려 새 규칙 검사가 실패하는 것을 확인(기존 파서는 엄격하므로).
- [ ] **Step 4 — 확신 라벨 검사 먼저** (NFR1.9, 1순위 원칙·자기 생성 라벨 금지) — `tests/test_confidence_label.py`(약 7개)
  - 손으로 만든 작은 세계 표에서 짝 비율 계산(동률 0.5 포함)이 맞음.
  - 평균과 짝 다수가 어긋나는 경우 값이 0.5 미만 그대로 나오고 그 수가 세어짐.
  - 학습 데이터·B 사례의 확신이 세계 표에서 다시 계산한 값과 같음, 상수(모두 1.0)면 검사가 실패.
  - 평가 과제 입력·사례 목록 어디에도 평가 과제의 확신 값이 없음(누출 검사 확장, NFR1.1).
  - 이 시점에 돌려 실패를 확인.

### 구현

- [ ] **Step 5 — 채점 구현** — `rsi/judge/predict.py`의 `parse_output`을 위 규칙으로 바꾸고 `SCORING_RULE = "lenient-v1"`·규칙 해시 함수 추가. Step 3 검사 통과.
- [ ] **Step 6 — 확신 라벨 구현** — `rsi/tasks/builder.py`가 학습 과제마다 `confidence`를 계산해 `train_answers.jsonl`과 사례 목록에 넣음(평가 쪽은 넣지 않음). `rsi/judge/prompt.py`의 `LABEL_CONFIDENCE = "1.0"` 제거, `answer_text`가 실측 값을 씀. `rsi/judge/train.py`가 같은 값으로 학습. `rsi/schema.py`의 `TaskAnswer`에 `confidence` 칸 추가. Step 4 검사 통과.
- [ ] **Step 7 — 진단 칸** (NFR4.8, NFR4.9, 검토 Minor "사람이 확인할 항목") — `rsi/evaluate/verdict.py`
  - 판정표 맨 위 "사람이 확인할 항목"(자동 성공 판정에는 넣지 않음): 조건별 형식 오류 수, 확신 없음 수, "계속" 비율, 서로 다른 (선택, 확신) 답 수, 모든 과제에 같은 답이면 "입력과 무관한 답" 표시, C 확신 분포, 확신 < 0.5 학습 과제 수.
  - 천장 효과: 헷갈리는 평가 과제 비율(기준선 ②가 틀린 과제 = P 평균이 낮은 쪽과 T 정답이 어긋남)과 그 부분집합의 조건별 정확도(비면 "없음").
  - 브라이어: 모든 LLM 조건이 확신을 낸 쌍둥이 쌍에서만 계산하고 그 쌍 수를 함께 적음(조건마다 다른 부분집합 비교 방지).
  - 판정 문턱·판정 순서는 그대로.
  - 검사 `tests/test_verdict_diagnostics.py`(약 6개): 같은 답 표시, 계속 비율, 헷갈리는 과제 비율·부분집합, 공통 부분집합 브라이어, 진단이 판정 결과를 바꾸지 않음.
- [ ] **Step 8 — 실행 기록·모델 비교** (NFR5.11, NFR4.10)
  - `rsi/run_meta.py`: `scoring_rule`, `scoring_rule_sha256`, `confidence_label_rule` 기록.
  - `configs/skeleton.json`의 세계 표·판단 모델 장치를 `cuda`로 바꾼다(기본 설정 = GPU, 확인 명령 글자는 그대로). CUDA가 없으면 조용히 CPU로 바꾸지 않고 오류로 멈춘다.
  - `configs/skeleton-1.5b.json`: `configs/skeleton.json`과 판단 모델 이름(`Qwen/Qwen2.5-1.5B-Instruct`)만 다름.
  - GPU 재현성: 시드 고정 + `torch.use_deterministic_algorithms(True)`(경고 모드) + `CUBLAS_WORKSPACE_CONFIG` 설정. 두 실행의 세계 표 해시를 비교표에 적어, 같은 세계·과제에서 판단 모델만 비교됐는지 확인한다(다르면 다르다고 적는다).
  - 판단 모델은 `cuda`에서 bf16으로 불러오고, 장치·정밀도·GPU 이름·VRAM 최대 사용량을 `run_meta.json`에 쓴다.
  - `scripts/skeleton.py --config <경로>` 옵션(기본 `configs/skeleton.json`, 확인 명령은 그대로). 1.5B 실행용 절대 중단 시각(아래 확인 2).
  - `scripts/compare_skeleton.py <실행폴더1> <실행폴더2>`: 두 실행의 시간·메모리·조건별 진단을 한 표(`experiments/skeleton-compare-<시각>.md`)로.
  - 검사 `tests/test_compare.py`(약 3개)와 `tests/test_run_meta.py`에 새 칸 검사 추가.

### 실행과 마무리

- [ ] **Step 9 — 실제 실행** (FR7.1, NFR5.1, NFR5.11)
  - `.venv\Scripts\python.exe scripts\skeleton.py` (0.5B, 전부 GPU — 확인 명령과 같음).
  - `.venv\Scripts\python.exe scripts\skeleton.py --config configs\skeleton-1.5b.json --download-only` (1.5B 약 3GB, 시간 따로 기록) 뒤 같은 명령에서 `--download-only` 없이 실행.
  - `.venv\Scripts\python.exe scripts\compare_skeleton.py <0.5B 폴더> <1.5B 폴더>`.
  - 실패·한도 초과도 지우지 않고 남긴다.
  - **정상 실행의 뜻**(다음 Step 12로 넘어가는 조건): 두 실행 모두 종료 코드 0, 구멍 검사 통과, 판정표·진단 칸이 모두 채워짐, A·B·C 모두 채점 규칙으로 읽힌 답이 있음. 판단 모델이 입력과 무관한 답을 하는 것은 정상 실행을 막지 않는다(그 자체가 측정 결과다).
- [ ] **Step 12 — (나) 본 실행에 가까운 세계로 천장 효과·판단 능력 확인** (plan 구멍 3, FR1.5의 측정 부분, 연구 책임자 결정 "정상 실행 되면 나 까지")
  - `configs/skeleton-large.json`: 손잡이 6종(폭·깊이·학습률·학습률 일정·배치·규제, `configs/example_six_knobs.json`의 변형), 시드 8개, 파일럿 예산 P = 300 / T = 1200, 판단 모델 1.5B, 먼 시험 접힘 1개. 전부 GPU.
  - 실행 전 `aidlc-docs/audit.md`에 예측(헷갈리는 과제 비율, 기준선 ② 정확도, 1.5B의 A·B·C 형식 오류·"계속" 비율, 걸린 시간)을 **추가만**.
  - 실행 뒤 헷갈리는 과제 비율과 그 부분집합 정확도, 시드 간 σ(파일럿 약 0.03 bpc와 비교), 걸린 시간·VRAM을 보고.
  - 이 실행은 **세계 크기·P/T를 정하지 않는다.** 결과는 U2(검정력 시뮬레이션·`world_size.json` 승인)와 FR1.5(10% 미만이면 P/T 조정 승인)의 입력으로만 쓴다.
  - 15분 한도·30분 강제 중단은 그대로 적용한다. 넘으면 기록한다.
- [ ] **Step 10 — 병합 전 검사** (NFR8.1) — check.py, unittest 전체, Black, Ruff 모두 통과.
- [ ] **Step 11 — 기록과 추적**
  - `aidlc-docs/audit.md` ITER-13에 실제·차이를 **추가만**.
  - `aidlc-docs/decision-log.md`에 실행 중 개발 담당이 내린 판단을 **추가만**.
  - `code-summary.md`, `traceability.json`, `source-manifest.json` 갱신(실행 결과 폴더는 매니페스트에 넣지 않음).

## 요구사항 ↔ 단계

| 요구사항 | 단계 |
|---|---|
| NFR9.3(채점 규칙), FR4.5 | 3, 5 |
| NFR1.9(실측 확신), NFR1.1 확장, FR5.1 | 4, 6 |
| NFR4.8·4.9(진단), FR6.3 일부 | 7 |
| NFR5.11·4.10(모델 비교), 요구사항 Q4 C 근거 | 8, 9 |
| NFR4.1(실행 기록) | 8 |
| FR7.1, NFR5.1 | 9 |
| NFR8 | 1, 10 |

## 승인 때 확인할 것 (가정 — 다르면 말씀해 주세요)

1. [assumption] 확신 라벨이 0.5 미만이 되는 과제(평균은 X가 낫지만 시드 짝 다수는 Y)는 값을 그대로 쓰고 수를 보고한다. 다른 선택지: 그런 과제를 학습·사례에서 빼기(정보 손실), 확신을 0.5로 자르기(측정값 변형).
2. [assumption] 모든 실행은 이 컴퓨터의 GPU(RTX 5070 12GB)에서 돌린다(연구 책임자 결정). 모든 실행에 15분 한도(`over_budget` 기록)를 적용하고, 30분이 넘으면 강제로 멈추고 `failed`(사유: 시간 초과)로 남긴다.
5. [assumption] 로컬 GPU가 생겨 U2(세계 표)·U4(LoRA 21개)를 Colab/Kaggle 대신 이 컴퓨터에서 돌릴 수 있다. 이것은 U1에서 정하지 않는다 — GPU 경로 확인 결과(속도·VRAM)를 기록해 두고, U2 시작 때 연구 책임자가 정한다(team.md Deployment가 지금은 Colab/Kaggle 기준).
3. [assumption] B 맥락 한도는 첫 줄기 설정의 2048토큰 그대로(CPU 시간 때문). 본 실행에서는 FR4.2대로 모델 맥락 한도까지 채운다(U3·U4). 맥락에 못 들어간 학습 과제 수를 과제 보고서에 적는다.
4. [assumption] 천장 효과가 다시 보여도(기준선 ② 100%) U1에서는 조정하지 않는다. 조정은 FR1.5·도메인 설계 Q2 A대로 U2·U3에서 사람 승인 뒤.
