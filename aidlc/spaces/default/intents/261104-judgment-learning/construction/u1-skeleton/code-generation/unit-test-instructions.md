# 단위 검사 안내 — U1 첫 줄기 (u1-skeleton), 수정판 2

## 검사 도구와 설정

- 표준 라이브러리 `unittest`(team.md: pytest 미설치). 검사 파일은 `tests/` 아래 `test_*.py`.
- 실행 환경: 저장소 루트의 `.venv`. 명령은 저장소 루트에서 Windows 경로로 실행한다(확인 명령과 같은 형식).
- 실제 판단 모델(Qwen)과 네트워크는 검사에서 쓰지 않는다. 토크나이저·모델 자리는 결정적 대역으로 바꿔 끼운다.

## 이 Unit의 검사 실행 명령 (이 Unit 검사만)

```bash
.venv\Scripts\python.exe -m unittest tests.test_integrity_core tests.test_integrity_answer_leak tests.test_integrity_pair_overlap tests.test_integrity_sealed_seeds tests.test_integrity_same_cases tests.test_world tests.test_tasks tests.test_judge tests.test_verdict tests.test_run_meta tests.test_skeleton_pipeline tests.test_check tests.test_scoring tests.test_confidence_label tests.test_verdict_diagnostics tests.test_compare -v
```

- 측정을 지키는 검사만 먼저 돌릴 때(계획 Step 3·4, 구현보다 먼저 씀):

```bash
.venv\Scripts\python.exe -m unittest tests.test_scoring tests.test_confidence_label -v
```

  구현을 고치기 전에는 이 명령이 실패해야 한다(기존 파서는 엄격하고, 확신은 1.0 고정이므로). 통과한 것으로 표시하지 않는다.

## 기대 범위 (Standard)

| 부품 | 검사 파일 | 개수 |
|---|---|---|
| 기존(첫 판) | `tests/test_integrity_*`, `test_world`, `test_tasks`, `test_judge`, `test_verdict`, `test_run_meta`, `test_skeleton_pipeline`, `test_check` | 67 (유지; 엄격 파서를 전제로 한 검사는 새 규칙에 맞게 고치고 고친 이유를 code-summary에 적는다) |
| 채점 규칙 | `tests/test_scoring.py` | 약 10 |
| 확신 라벨 | `tests/test_confidence_label.py` | 약 7 |
| 판정 진단 칸 | `tests/test_verdict_diagnostics.py` | 약 6 |
| 실행 비교 표 | `tests/test_compare.py` | 약 3 |
| 실행 기록 새 칸 | `tests/test_run_meta.py`에 추가 | +2 |

## 커버리지 목표

- 줄 커버리지 숫자 하한은 없다(team.md Testing Posture, 연구 책임자 Q5 B).
- U1의 가짜 결과 구멍 4개 검사는 그대로 유지하고, 이번에 측정을 기울일 수 있는 두 곳(채점 규칙, 확신 라벨)에 "일부러 심은 결함을 잡는 검사"를 더한다. 항상 통과하는 검사는 쓰지 않는다.
- 병합 전 전체 검사(`python -m unittest discover -s tests`, `python scripts/check.py`, Black, Ruff)는 Build and Test가 전체 저장소에서 돌린다.

## 대역과 검사 데이터

- 채점 검사: 답 문자열을 직접 넣는다(첫 실행의 실제 답 3종 포함).
- 확신 라벨 검사: 검사 안에서 작은 세계 표(설정 2~3개 × 시드 3~4개)를 직접 만든다. 동률, 평균과 짝 다수가 어긋나는 경우를 일부러 넣는다.
- 진단 칸 검사: 손으로 만든 Prediction 목록(같은 답만, 섞인 답, 확신 없음 섞임)을 쓴다.
- 비교 표 검사: 임시 폴더에 가짜 `run_meta.json`·판정표 두 벌을 만든다(실제 첫 줄기 결과 아님).
- 검사가 만드는 파일은 `tempfile` 임시 폴더에만 쓰고 끝나면 지운다. `experiments/`에 쓰지 않는다.

## 첫 줄기 실행 (단위 검사와 별도)

```bash
.venv\Scripts\python.exe scripts\skeleton.py
```

```bash
.venv\Scripts\python.exe scripts\skeleton.py --config configs\skeleton-1.5b.json --download-only
```

```bash
.venv\Scripts\python.exe scripts\skeleton.py --config configs\skeleton-1.5b.json
```

```bash
.venv\Scripts\python.exe scripts\skeleton.py --config configs\skeleton-large.json
```

- 첫 줄기 실행은 전부 GPU(RTX 5070)다(연구 책임자 결정 2026-11-05). `skeleton-large`는 앞의 두 실행이 정상일 때만 돌린다.
- 단위 검사는 GPU 없이도 돈다(장치 선택 검사는 `cuda`가 없을 때를 대역으로 다룬다). GPU 실행은 위 첫 줄기 실행에서만 확인한다.
