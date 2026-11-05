# 코드 생성 요약 — U1 첫 줄기 (u1-skeleton), 수정판 2

연구 책임자가 첫 판(19단계)에 Request Changes를 했다(2026-11-05). 이 문서는 승인된 수정판 2 계획(Steps 1–12)대로 고친 내용과 실제로 돌린 결과다.
실행 순서는 1–9, 12, 10, 11이다. 작업 브랜치 `unit/u1-skeleton`에서 했고, 커밋·병합·푸시는 하지 않았다.
첫 판의 요약(파일 목록, 구멍 검사 Red 출력, ITER-12 CPU 실행)은 git 이력과 `aidlc-docs/audit.md` ITER-12에 남아 있다. 아래에는 이번에 바뀐 것만 적는다.

## 무엇이 바뀌었나

| 무엇 | 전 | 후 |
|---|---|---|
| 채점 | 엄격 파서: `choice:` 줄과 `confidence:` 줄이 둘 다 있어야 읽음. C만 학습으로 이 형식을 배워, A·B는 형식 오류 100% | `lenient-v1`(Q1 A): A·B·C 공통 함수 하나. 첫 줄 `continue`/`switch` 또는 `choice:` 줄이면 그 선택. 확신이 없으면 "확신 없음"이지 형식 오류가 아님. 규칙 이름과 코드 해시를 `run_meta.json`에 기록 |
| 확신 라벨 | C 학습 목표·B 사례에 `1.0` 고정(지어낸 값) | `measured-pairwise-v1`(Q2 A): T 결과의 (X 시드, Y 시드) 짝 중 정답 쪽이 더 낮은 비율. 학습 과제만 계산하고, 평가 과제의 확신은 어떤 파일에도 쓰지 않음 |
| 판정표 | 정확도·형식 오류·비교만 | 맨 위에 "사람이 확인할 항목" 추가: 조건별 형식 오류, 확신 없음, "계속" 비율, 서로 다른 답 수, 입력과 무관한 답 표시, C 확신 분포, 확신 < 0.5 학습 과제 수, 천장 효과(헷갈리는 과제 비율·부분집합 정확도), 공통 부분집합 브라이어. 판정 문턱·순서는 그대로 |
| 장치 | CPU(`torch 2.15.0+cpu`) | GPU RTX 5070. `torch 2.15.0+cu132`, 세계 표·판단 모델 모두 cuda, 판단 모델 bf16. CUDA가 없으면 조용히 CPU로 바꾸지 않고 오류로 멈춤 |
| 실행 기록 | — | `scoring_rule`, `scoring_rule_sha256`, `confidence_label_rule`, `gpu`, `peak_vram_mb`, `judge_device`, `judge_dtype`, `world_values_sha256`(측정값만의 해시), `world_seed_sigma`, `determinism`, `hard_limit_seconds` |
| 모델 비교 | — | `configs/skeleton-1.5b.json`, `scripts/compare_skeleton.py`(Q3 B) |
| 큰 세계 | — | `configs/skeleton-large.json`(Step 12) |

## 만든 파일과 바꾼 파일 (수정판 2)

### 새로 만든 파일
| 경로 | 내용 |
|---|---|
| `configs/skeleton-1.5b.json` | `skeleton.json`과 판단 모델(`Qwen/Qwen2.5-1.5B-Instruct`)과 `name`만 다름 |
| `configs/skeleton-large.json` | Step 12: 손잡이 6종, 시드 8개, P=300/T=1200, 1.5B, B 맥락 16384토큰, LoRA `steps_per_case: 2` |
| `scripts/compare_skeleton.py` | 실행 폴더 2개 이상을 한 Markdown 표로(`experiments/skeleton-compare-<시각>.md`) |
| `tests/test_scoring.py` | 채점 규칙 9개(코드보다 먼저 씀) |
| `tests/test_confidence_label.py` | 확신 라벨 7개(코드보다 먼저 씀) |
| `tests/test_verdict_diagnostics.py` | 진단 칸 6개 |
| `tests/test_compare.py` | 비교표 3개 |

### 바꾼 파일
| 경로 | 바꾼 내용 |
|---|---|
| `rsi/judge/predict.py` | `parse_output`을 `lenient-v1`로 바꿈(`normalize_line`, `read_choice`, `read_confidence`). `SCORING_RULE`, `scoring_rule_source()`, `scoring_rule_sha256()` 추가 |
| `rsi/schema.py` | `TaskAnswer.confidence`(0~1 또는 없음) 추가. 없으면 `to_dict`에 칸 자체를 쓰지 않음 |
| `rsi/tasks/builder.py` | `pairwise_confidence`, `CONFIDENCE_LABEL_RULE` 추가. 학습 과제에만 확신을 넣고 사례 목록에도 같은 값을 넣음. `task_report`에 확신 라벨 규칙, 확신 < 0.5 학습 과제 수, 맥락에 못 들어간 학습 과제 수 추가 |
| `rsi/judge/prompt.py` | `LABEL_CONFIDENCE = "1.0"` 제거. `answer_text(answer, confidence)`는 실측 값만 받고, 없으면 오류 |
| `rsi/judge/train.py` | 학습 목표에 실측 확신을 씀(없으면 멈춤). 배치를 모델이 올라간 장치로 옮김. `lora_steps`(`steps_per_case`) 추가 |
| `rsi/judge/model.py` | `resolve_judge_device`, `HFJudge(device, dtype)` 추가. 모델과 입력을 cuda로 올리고, 끝나면 `empty_cache` |
| `rsi/integrity/answer_leak.py` | 금지 필드에 `confidence` 추가. 평가 정답 파일에 확신 값이 있으면 실패(`find_eval_confidence`) |
| `rsi/evaluate/verdict.py` | `human_check`(진단 칸)과 Markdown "사람이 확인할 항목" 추가. `task_report.json`은 개수만 읽음 |
| `rsi/run_meta.py` | 위 "실행 기록"의 새 칸과 `REQUIRED_FIELDS` 확장 |
| `scripts/skeleton.py` | 재현성 설정, 30분 절대 중단(종료 코드 4), 측정값 해시·시드 σ 기록, 판단 모델 장치·정밀도 전달 |
| `configs/skeleton.json` | 세계 표·판단 모델 장치를 `cuda`로, 판단 모델 bf16, `hard_limit_seconds: 1800`. 확인 명령 글자는 그대로 |
| `requirements.txt` | CUDA(cu132)·CPU 설치 방법을 둘 다 주석으로 적음. 고정 버전은 그대로 |
| `tests/test_judge.py` | 엄격 파서를 전제로 한 기대값 2개를 새 규칙에 맞춰 고침(아래). 학습 라벨 기대값을 실측 확신으로 바꿈. `lora_steps` 검사 1개 추가 |
| `aidlc/.../code-generation/traceability.json` | `aidlc engine sensor-traceability --stage code-generation --output-path … --write-upstream`으로 다시 만듦. 새 upstream NFR5.11·NFR9.3·NFR1.9를 OK로 표시. NFR4.8~4.10은 센서의 upstream 목록에 없어 `reverse`에 N/A와 근거로 적음 |
| `aidlc/.../code-generation/source-manifest.json` | 첫 판 경로를 유지하고 `scripts/compare_skeleton.py`, 새 검사 4개, `aidlc-docs/decision-log.md` 추가(실행 결과 폴더는 넣지 않음) |
| `tests/test_run_meta.py` | 새 칸 기록 검사 1개, cuda 요청에 CUDA가 없으면 멈추는지 보는 검사 1개 추가 |
| `tests/test_skeleton_pipeline.py` | 세계 장치를 검사 안에서 `cpu`로 둠(기본 설정이 이제 cuda). 진단 칸·새 기록 칸 확인 추가 |
| `aidlc-docs/audit.md` | ITER-13 추가만(실행 전 규칙·예측 → 0.5B·1.5B·large 실제 → 차이) |
| `aidlc-docs/decision-log.md` | 2026-11-05 오후 절 추가만 |

### 고친 기존 검사와 이유
- `tests/test_judge.py::test_parse_format_errors`: 예전에는 `choice: switch`(확신 없음)를 형식 오류로 기대했다. `lenient-v1`(연구 책임자 Q1 A, NFR9.3)에서는 확신이 없는 것이 형식 오류가 아니라 "확신 없음"이므로 `("switch", None, False)`로 바꿨다. 두 단어가 같이 있는 경우와 빈 답이 형식 오류인 것은 그대로 검사한다.
- `tests/test_judge.py::test_parse_confidence_out_of_range`: 예전에는 범위 밖 확신(1.5)을 형식 오류로 기대했다. 새 규칙에서는 선택은 그대로 읽고 확신만 "없음"이다.
- `tests/test_judge.py::test_training_labels_come_only_from_task_answers`, `cases()`: 학습 라벨과 B 사례의 확신을 `1.0` 고정에서 실측 값으로 바꿈(Q2 A, NFR1.9). 확신이 없는 사례는 이제 오류다.

## 검사 결과 (실제로 돌린 것)

### 바꾸기 전 기준
- CPU torch로 `.venv\Scripts\python.exe -m unittest discover -s tests`를 돌린 결과: `Ran 67 tests` / `OK`.
- CUDA torch로 바꾼 뒤 기존 12개 모듈을 다시 돌린 결과: `Ran 67 tests in 2.341s` / `OK`. CPU 경로가 그대로 재현됨.

### 측정을 지키는 검사를 먼저 쓴 순서 (Testing Contract: custom)
Step 3·4에서 `tests.test_scoring tests.test_confidence_label`을 구현 전에 돌린 결과: `Ran 16 tests` / `FAILED (failures=6, errors=6)`.
- 실패 예: `AssertionError: Tuples differ: (None, None, True) != ('continue', 0.9, False)`, `AttributeError: module 'rsi.judge.predict' has no attribute 'SCORING_RULE'`, `AttributeError: 'TaskAnswer' object has no attribute 'confidence'`, 누출 검사가 `confidence` 칸을 못 잡음.
- 구현 전에도 통과한 4개는 옛 파서와 동작이 같은 경우다: 다른 첫 줄 뒤의 `choice:` 줄, 첫 줄에 두 단어, `choice:` 줄 없음, 함수 시그니처.

Step 5·6 구현 뒤 같은 명령: `Ran 16 tests in 0.031s` / `OK`. 이때 전체는 `Ran 83 tests` / `OK`.

### Unit 검사 명령 (단위 검사 안내 그대로)
```
.venv\Scripts\python.exe -m unittest tests.test_integrity_core tests.test_integrity_answer_leak tests.test_integrity_pair_overlap tests.test_integrity_sealed_seeds tests.test_integrity_same_cases tests.test_world tests.test_tasks tests.test_judge tests.test_verdict tests.test_run_meta tests.test_skeleton_pipeline tests.test_check tests.test_scoring tests.test_confidence_label tests.test_verdict_diagnostics tests.test_compare -v
```
실제 출력 끝부분: `Ran 95 tests in 2.715s` / `OK`

| 검사 파일 | 개수 | 결과 |
|---|---|---|
| 기존 12개 모듈(첫 판 67개) | 67 + 3(test_judge 1, test_run_meta 2) | 통과 |
| test_scoring | 9 | 통과 |
| test_confidence_label | 7 | 통과 |
| test_verdict_diagnostics | 6 | 통과 |
| test_compare | 3 | 통과 |

측정을 기울일 수 있는 두 곳에는 "일부러 심은 결함을 잡는 검사"가 있다.
- 채점: 조건 인자가 끼어들면 시그니처 검사가 실패하고, 규칙 코드가 바뀌면 해시가 바뀐다.
- 확신 라벨: 상수 1.0이면 세계 표에서 다시 계산한 값과 달라 실패한다. 입력에 `confidence` 칸을 심으면 누출 검사가 잡는다. 확신이 없는 라벨은 거부된다.

### 병합 전 검사 (Step 10, 실제 출력)
- 단계별로 따로 돌린 결과:
  - `scripts\check.py` → `검사 끝: 링크 0개, 프롬프트 파일 1개, 문제 0개`
  - `unittest discover -s tests` → `Ran 95 tests in 3.014s` / `OK`
  - `black --check .` → `40 files would be left unchanged.`
  - `ruff check .` → `All checks passed!`
- 확인 명령 전체(글자 그대로, `cmd /c`)를 수정판 2 코드의 마지막 상태로 다시 돌림 → **종료 코드 0**.
  - 그 안의 첫 줄기 실행: `experiments/skeleton-20261105-1708/`, 58.42초, success true.
  - 세계 표 측정값 해시가 0.5B·1.5B 실행과 같음(GPU 재현).

### 실행하지 않은 검사
- 실제 Qwen 모델을 쓰는 단위 검사는 없다(검사는 대역만 쓴다). 실제 모델 경로는 아래 GPU 실행 3회로 확인했다.
- CUDA가 없을 때 멈추는 동작은 대역(`cuda_available=False`, `torch.cuda.is_available` 바꿔 끼우기)으로만 검사했다. 실제로 CUDA가 없는 컴퓨터에서 돌려 보지는 않았다.
- CI는 없다(관례). 병합 전 검사는 로컬에서 돌렸다.

## 실행 결과 (모두 RTX 5070, torch 2.15.0+cu132, 판단 모델 bf16)

시간은 모델 받기를 뺀 값이다. 받기 시간: 0.5B 53.1초(첫 판 기록), 1.5B 188.5초(`--download-only`, 리비전 989aa7980e4cf806f80c7fef2b1adb7bc71aa306).

| 항목 | 0.5B `skeleton-20261105-1611` | 1.5B `skeleton-1.5b-20261105-1647` | large `skeleton-large-20261105-1652` |
|---|---|---|---|
| 종료 코드 / success / over_budget | 0 / true / false | 0 / true / false | **3** / false / **true** |
| 전체 시간 | 57.39초 | 69.49초 | **942.38초**(예산 900) |
| 세계 · 과제 · C 학습 · 예측(초) | 40.6 · 1.2 · 4.3 · 11.3 | 43.6 · 1.1 · 6.5 · 18.3 | 809.0 · 1.9 · 18.5 · 112.7 |
| 최대 RAM / VRAM 할당·예약(MB) | 3146.3 / 1739.6·1884.0 | 5228.2 / 4080.9·4252.0 | 5246.1 / 4456.8·4742.0 |
| 세계 표 행 / 학습·평가 과제 | 40 / 24·12 | 40 / 24·12 | 192 / 520·48 |
| B·C 사례(토큰) / C 스텝 · 마지막 손실 | 9(1851) / 30 · 0.0644 | 9(1851) / 30 · 0.0488 | 78(16199) / 156 · 0.0849 |
| 형식 오류 A / B / C | 0 / 0 / 0 (각 12) | 0 / 0 / 0 (각 12) | 0 / 0 / 0 (각 48) |
| 확신 없음 A / B / C | 0 / 12 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| "계속" 비율 A / B / C | 100 / 100 / 100% | 100 / 100 / 100% | 100 / 100 / 100% |
| 서로 다른 답 A / B / C | 1 / 1 / 1 | 1 / 1 / 1 | 1 / **2** / 1 |
| 정확도 A / B / C | 0 / 0 / 0% | 0 / 0 / 0% | 0 / 0 / 0% |
| 기준선 ① / ② | 50 / 100% | 50 / 100% | 50 / 100% |
| 헷갈리는 평가 과제 | 0/12 | 0/12 | **0/48** |
| 학습 확신 라벨 1.0 미만 / 0.5 미만 | 0 / 0 (24개 모두 1.0) | 0 / 0 | **160 / 0** (520개 중) |
| 시드 σ 평균(P / T, bpc) | 0.0135 / 0.0117 | 같음 | 0.0126 / 0.0183 |
| 판정(의미 없음) | 반박 | 반박 | 반박 |

- 실제 답(과제마다 거의 같음):
  - 0.5B: A `continue\nconfidence: 0.9`, B `continue`, C `choice: continue\nconfidence: 1.0`
  - 1.5B: A·B `choice: continue\nconfidence: 0.9`, C `choice: continue\nconfidence: 1.0`
  - large: A `choice: continue\nconfidence: 0.9`(48개), B `choice: continue\nconfidence: 1.0`(37개)과 `…0.9375`(11개), C `choice: continue\nconfidence: 1.0`(48개)
- 세계 표 측정값 해시: 0.5B = 1.5B = 확인 명령 재실행 = `sha256:db6f6523…84cc5`. 같은 세계에서 판단 모델만 비교됐다. GPU 값과 ITER-12 CPU 값의 최대 차이는 3.5e-7 bpc다.
- 비교표: `experiments/skeleton-compare-20261105-1648.md`(0.5B·1.5B), `experiments/skeleton-compare-20261105-1708.md`(세 실행).
- 첫 판의 CPU 실행 `skeleton-20261105-1458`, `skeleton-20261105-1516`과 위 실행 모두 지우지 않았다. large의 over_budget도 그대로 남겼다.
- large 실행은 세계 크기·P/T를 정하지 않는다. U2·FR1.5의 입력으로만 쓴다.

## 계획과 다른 점과 이유

| 내용 | 이유 |
|---|---|
| torch 설치에 `--force-reinstall --no-deps`를 붙임 | 같은 버전 번호(2.15.0)의 CPU 빌드가 이미 있어 바꿔 깔아야 했다. 의존성은 이미 고정 버전으로 깔려 있다(`pip check` 이상 없음) |
| CUDA 빌드는 cu132 | PyTorch 공식 RELEASE.md 호환표에서 2.15의 안정 CUDA는 13.2(실험용 13.4)다. 2.15.0은 cu132·cu134 색인에만 있다 |
| 세계 표 비교에 파일 해시 대신 측정값 해시(`world_values_sha256`)를 더함 | parquet 파일 해시는 걸린 시간 칸 때문에 실행마다 늘 달라 "같은 세계인가"를 볼 수 없다 |
| `skeleton-1.5b.json`의 `name`도 다르게 함 | 실행 폴더 이름으로 두 결과를 구별하기 위해서. 계획은 "판단 모델 이름만 다름" |
| 0.5B 뒤, 1.5B 뒤에 멈추고 보고함 | 연구 책임자 지시(조정 담당이 전달) |
| Step 12 설정: B 맥락 16384토큰, LoRA 스텝 = ceil(2 × 사례 수) | 조정 담당 결정(decision-log). FR4.2와 사례 수 증가 때문. 그래서 `lora.steps_per_case` 칸과 `lora_steps()`를 더함 |
| 새 구멍 검사를 만들지 않고 확신 누출을 구멍 1(정답 누출) 검사에 넣음 | 계획 Step 4가 "누출 검사 확장"이라고 했고, 구멍 검사 수(4개)를 바꾸지 않기 위해서 |
| 계획 파일 체크 표시가 빈칸으로 남음 | Steps 1–6을 두 번 체크했지만 디스크에서 두 번 원래대로 돌아갔다(바깥 보호 장치로 보임). 맞서지 않고 보고했다 |

## 남은 우려 (연구 책임자 확인 필요)

1. **세 조건 모두 사실상 입력과 무관하게 "계속"이다**(0.5B·1.5B·large 모두 100%). 측정 구조(P3·P4)는 이제 이를 정확히 드러낸다. 하지만 판단 모델이 숫자를 읽고 판단한다는 증거는 아직 없다. 판정 숫자에는 의미가 없다.
2. **천장 효과가 그대로다.** 큰 세계에서도 헷갈리는 평가 과제가 0/48이고 기준선 ②가 100%다. 평가 손잡이(width) 쌍은 짧은 예산에서도 순위가 분명했다. FR1.5(10% 미만이면 P/T 조정 승인)에 해당하는 상황이라, U2·U3에서 연구 책임자의 결정이 필요하다. U1에서는 조정하지 않았다.
3. 확신 라벨은 large에서 처음으로 1.0이 아닌 값을 냈다(1.0 미만 30.8%). 0.5 미만(평균과 짝 다수가 어긋나는 경우)은 0개였다. 그 경우의 처리는 검사로만 확인했다.
4. large의 B는 맥락 사례에 있는 확신 값(0.9375)을 그대로 옮긴 답을 11개 냈다. 판단인지 따라 쓰기인지는 이 자료로는 구별할 수 없다.
5. large는 15분 예산을 42초 넘었다(세계 표 809초). U2에서 이 컴퓨터로 세계 표를 돌릴지 정할 때 참고할 속도 자료다(계획 가정 5).
6. 0.5B의 B는 확신을 한 번도 내지 않아, 공통 부분집합 브라이어를 계산할 수 없었다(공통 쌍 0/6). 1.5B·large에서는 모든 쌍에서 계산됐다.
7. 모든 실행은 미커밋 코드로 돌았다(`git_dirty: true`). 커밋 뒤 다시 돌려야 커밋 해시만으로 재현할 수 있다.
8. 계획 파일의 체크 표시가 디스크에서 되돌려져 지금 모두 빈칸이다(위 "계획과 다른 점" 참고).
