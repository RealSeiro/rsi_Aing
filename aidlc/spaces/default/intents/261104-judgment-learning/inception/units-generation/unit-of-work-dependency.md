# 작업 단위 의존 관계

> "A가 B에 기댄다" = A의 코드나 검사가 B의 코드 없이 만들어지거나 통과할 수 없다. 이 문서는 모양(위상)만 적고, 무엇을 먼저 만들지는 정하지 않는다.

```yaml
units:
  - name: u1-skeleton
    kind: service
    depends_on: []
  - name: u2-world
    kind: service
    depends_on: [u1-skeleton]
  - name: u3-tasks
    kind: service
    depends_on: [u1-skeleton]
  - name: u4-conditions
    kind: service
    depends_on: [u3-tasks]
  - name: u5-verdict
    kind: service
    depends_on: [u2-world, u3-tasks, u4-conditions]
```

```mermaid
graph TD
  U1[U1 첫 줄기] --> U2[U2 세계]
  U1 --> U3[U3 과제 생성]
  U3 --> U4[U4 조건 예측과 C 학습]
  U2 --> U5[U5 판정·단계 실행·공개 점검]
  U3 --> U5
  U4 --> U5
```

텍스트로: U2와 U3은 U1에 기댄다. U4는 U3에 기댄다(U1은 U3을 거쳐). U5는 U2·U3·U4에 기댄다. 순환 없음.

## 의존 근거

| 기대는 단위 | 기대는 대상 | 이유 |
|---|---|---|
| U2 | U1 | 세계 표 행 형식·`run_meta.json` 형식·설정 구조가 U1의 `rsi/schema.py`에 있다 |
| U3 | U1 | 과제·분할·사례 목록 형식, 손잡이 설정 형식과 종류 6개짜리 예시 설정, 첫 구멍 검사 4개, 역할별 파일 경로 설정이 U1에 있다. 접힘·가까운 시험 분할은 그 예시 설정과 작은 예시 세계 표로 검사하므로 U2 코드는 필요 없다 |
| U4 | U3 | 사례 목록(primary·full·claude)과 역할별 TaskInput·TaskAnswer 파일을 읽는다. 같은 사례 해시 검사가 U3의 목록 해시를 쓴다 |
| U5 | U2 | 단계 실행이 world_size 승인 확인, 검정력 요약 기록, 첫 묶음 실행을 부른다 |
| U5 | U3 | 판정이 평가 역할 정답·분할을 읽고, 단계 실행이 천장 보고서를 확인한다 |
| U5 | U4 | 판정이 예측 결과(쌍둥이 두 답, 반복, 어댑터)를 읽고, 단계 실행이 예측·학습 단계를 부른다 |

## 통합 지점 (단위 사이 약속)

| 지점 | 만드는 쪽 | 읽는 쪽 | 형태 |
|---|---|---|---|
| 파일 형식 정의 | U1 | U2~U5 | Python 모듈(`rsi/schema.py` 형태) |
| 세계 표 + `run_meta.json` | U2 (첫 줄기는 U1) | U3, U5 | parquet + JSON |
| `world_size.json`(사람 승인) | 연구 책임자 | U2(WorldSpec), U5 | JSON |
| 검정력 보고서 | U2 | 연구 책임자, U5 | JSON + 요약 문장 |
| TaskInput·TaskAnswer(역할별)·Split·SealedSeeds·CaseList | U3 | U4(학습/평가 입력·목록만), U5(평가 정답), 구멍 검사 | parquet + JSON |
| 천장 보고서 | U3 | U5 | JSON |
| 어댑터 기록(위치·해시) | U4 | U4(Predictor), U5, 구멍 검사 | JSON(어댑터 파일 자체는 Drive) |
| 예측 결과 | U4 | U5 | parquet |
| 구멍 검사 결과 | U1·U3·U4의 검사 | U5(단계 실행) | JSON |

## 동시에 만들 수 있는 묶음

- U1이 끝나면 **U2와 U3은 서로 기대지 않는다** — 따로 만들 수 있다(U3은 U1의 종류 6개 예시 설정으로 검사). 고치는 파일: U2는 `rsi/world/`·`rsi/power/`·`tests/test_world*`·`tests/test_power*`, U3은 `rsi/tasks/`·`rsi/integrity/`의 자기 구멍 파일·`tests/test_tasks*`.
- 공용 파일 규칙: `rsi/schema.py`·`scripts/check.py`·IntegrityChecker 본체는 U1이 만들고, 뒤 단위는 형식을 **추가만** 한다(기존 정의 변경 금지). 추가가 겹치면 나중에 합치는 쪽이 맞춘다.
- **U2와 U4도 서로 기대지 않는다** — U3 뒤에 U4를 만드는 동안 U2를 따로 만들 수 있다.
- 유효한 위상 순서는 여러 개다(예시일 뿐, 만드는 순서 추천이 아님): U1→U2→U3→U4→U5, U1→U3→U2→U4→U5, U1→U3→U4→U2→U5.

## 첫 줄기

관례상 첫 줄기 단위를 둔다(team.md Walking Skeleton). 위상 순서의 첫 단위 **U1(u1-skeleton)** 이 그 통합 조각이다. U1은 다른 단위 없이 혼자서 아주 작은 세계 → 과제 → A/B/C 예측(Qwen 0.5B, 실제 LoRA) → 판정표 모양 결과 + `run_meta.json`까지 CPU 15분 안에 돈다. 뒤 단위들은 U1이 만든 부품의 얇은 판을 본 실행 수준으로 키운다. 확인 명령 후보: `python scripts/skeleton.py` + 병합 전 검사(check.py, unittest, Black, Ruff). 확인 명령은 구성 단계에서 연구 책임자가 승인한다.
