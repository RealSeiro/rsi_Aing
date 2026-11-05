# 설계 결정 기록 (ADR)

## ADR-001: 단계별 스크립트 + 파일로 연결

- **Context** — GPU는 무료 Colab/Kaggle T4라 세션이 끊긴다. 세계 표 학습만 수 시간이다. 누출 검사는 단계 사이의 결과물을 들여다봐야 쉽다. (요구 FR1.3, NFR1, 도메인 Q1)
- **Decision** — 세계 표 → 과제 → C 학습 → 예측 → 판정을 단계마다 따로 실행하는 스크립트로 만들고, 단계 사이는 parquet 표와 JSON 파일로만 주고받는다.
- **Consequences** — 좋음: 끊겨도 그 단계부터 다시, 단계 결과를 바로 검사·보관, 단계별로 다른 기계(CPU/GPU)에서 실행 가능. 나쁨: 파일 형식이 단계 사이의 약속이 되어 형식 변경 시 함께 고쳐야 하고, 파일 관리가 늘어난다.
- **Alternatives Rejected** — 하나의 프로그램이 메모리로 이어서 도는 방식(끊기면 처음부터, 중간 결과 검사 어려움).

## ADR-002: 천장 효과는 GPU 첫 묶음으로 잰다

- **Context** — 짧은 결과가 거의 늘 맞으면 B와 C 차이가 안 난다. 파일럿은 설정·시드가 적어 부정확하고, 세계 표를 다 만든 뒤 조정하면 GPU를 다시 써야 한다. (요구 FR1.5, 검토 R-09, 도메인 Q2)
- **Decision** — 손잡이 종류 하나만 먼저 돌린 첫 묶음으로 헷갈리는 과제 비율을 재고, 10% 미만이면 나머지를 돌리기 전에 P/T 조정안을 사람에게 승인받는다.
- **Consequences** — 좋음: GPU 낭비 최소, 실제 세계로 판단. 나쁨: 종류 하나로 잰 비율이 전체를 대표하지 않을 수 있다(전체 표가 나온 뒤에도 비율을 다시 보고한다).
- **Alternatives Rejected** — 파일럿 결과로 지금 재기(부정확), 세계 표 완성 뒤 재기(조정 시 재실행).

## ADR-003: B/C 공용 사례 목록은 TaskBuilder가 소유

- **Context** — B와 C는 정확히 같은 사례를 써야 한다(공정성). 사례가 맥락 한도에 다 안 들어가면 B에 들어간 사례로 C도 학습해야 한다. 목록을 Predictor가 가지면 JudgeTrainer → Predictor → JudgeTrainer 순환이 생긴다. (요구 FR4.2, FR5.1)
- **Decision** — 판단 모델의 맥락 한도를 입력으로 받아 사례 목록을 만드는 일을 TaskBuilder가 하고, 목록 해시를 B와 C 양쪽이 기록한다.
- **Consequences** — 좋음: 단일 출처, 순환 없음, 해시 비교로 같은 사례 검사 가능. 나쁨: TaskBuilder가 판단 모델의 토큰 수 계산(토크나이저)을 알아야 한다.
- **Alternatives Rejected** — Predictor 소유(순환), B·C가 각자 목록을 만들기(어긋날 위험).

## ADR-004: 가짜 결과 구멍 검사를 IntegrityChecker로 모음

- **Context** — 관례상 구멍마다 검사가 하나 이상 있어야 하고, 그 검사는 해당 코드보다 먼저 쓴다. 검사가 흩어지면 빠진 구멍을 찾기 어렵다. (관례 Testing Posture, NFR1, NFR8)
- **Decision** — 누출·겹침·봉인·가까운 시험 제외·사례 해시·프롬프트 문구 검사를 한 부품에 모으고, RunOrchestrator가 단계마다 돌려 실패하면 다음 단계로 가지 않는다.
- **Consequences** — 좋음: 구멍 목록과 검사의 1:1 대응을 한곳에서 확인, 단계 사이 자동 차단. 나쁨: 여러 부품의 파일 형식을 알아야 해서 형식 변경에 같이 손이 간다.
- **Alternatives Rejected** — 각 부품 안에 검사를 흩어 두기(누락 확인 어려움), 검사 없이 사람이 눈으로 보기(재현성 없음).

## ADR-005: 판단 모델 자리는 교체 가능하게

- **Context** — 모델 크기(1.5B/3B)는 GPU 시험 뒤 정하고, 첫 줄기는 0.5B로 돈다. (요구 FR5.3, FR7.1)
- **Decision** — Predictor·JudgeTrainer·TaskBuilder(토큰 계산)는 모델 이름을 설정 값으로 받는다. 바꾸면 A·B·C 모두 같은 모델로 바뀐다.
- **Consequences** — 좋음: 첫 줄기와 본 실행이 같은 코드. 나쁨: 모델마다 맥락 한도와 사례 목록이 달라져 목록을 다시 만들어야 한다.
- **Alternatives Rejected** — 모델별 코드 분기(중복, 어긋날 위험).

## ADR-006: 과제 입력·정답·봉인 시드를 파일로 분리하고 부품별 읽기 범위를 정함

- **Context** — 과제 하나에 입력과 정답이 같이 있으면 예측 부품이 실수로 정답을 읽을 수 있다. 봉인 시드도 분할 정보와 같이 있으면 학습 쪽에 새기 쉽다. (요구 NFR1, FR3.3, 설계 검토 지적 2, 연구 책임자 선택 A)
- **Decision** — TaskInput(정답 없음), TaskAnswer, SealedSeeds를 서로 다른 파일로 쓴다. Predictor는 평가 TaskInput만, JudgeTrainer는 학습 TaskInput·TaskAnswer만, Evaluator만 평가 TaskAnswer를 읽는다. SealedSeeds는 TaskBuilder와 IntegrityChecker만 읽는다. IntegrityChecker는 Predictor 코드가 정답·봉인 파일을 열지 않는지도 검사한다.
- **Consequences** — 좋음: 누출을 구조로 막고 검사로 한 번 더 확인. 나쁨: 파일 수가 늘고, 읽기 범위를 어기지 않게 경로를 설정으로 나눠 관리해야 한다.
- **Alternatives Rejected** — 한 파일에 두고 검사로만 막기(사후 확인에 의존), 정답 파일 암호화(이 규모엔 과함).

## ADR-007: 세계 크기는 사람이 승인한 설정 파일로

- **Context** — WorldSpec이 검정력 결과를 읽고 PowerSimulator가 WorldSpec을 읽는 숨은 순환이 있었다. 의도 단계에서 "한도를 넘으면 사람이 정한다"고 했다. (요구 FR2.2, 의도 Q14, 설계 검토 지적 1, 연구 책임자 선택 A)
- **Decision** — PowerSimulator는 종류 구조만 읽고 보고서만 낸다. 연구 책임자가 보고서를 보고 승인한 변수 수를 world_size.json(승인자·시각 포함)에 적고, WorldSpec은 그 파일만 읽는다. 승인되지 않았으면 RunOrchestrator가 세계 표 단계를 시작하지 않는다.
- **Consequences** — 좋음: 순환 없음, 세계 크기 결정의 사람 승인 기록. 나쁨: 세계 표 전에 사람 확인이 한 번 꼭 필요하다(자동 진행 중에도 멈춤).
- **Alternatives Rejected** — PowerSimulator가 설정 파일을 직접 쓰기(사람 승인 없이 크기 결정).

## ADR-008: B가 실제로 넣은 사례를 예측마다 기록

- **Context** — 맥락 한도로 B에 넣으려던 사례가 잘릴 수 있는데, 목록만 기록하면 실제로 넣은 것을 확인할 수 없다. Claude는 맥락이 길어 사례가 다를 수 있다. (요구 FR4.2, FR4.4, 설계 검토 지적 3, 연구 책임자 선택 A)
- **Decision** — B·Claude B 예측마다 실제로 맥락에 들어간 사례 ID 해시(context_case_hash)를 기록하고, IntegrityChecker가 같은 분할 C 어댑터의 학습 사례 해시와 비교한다. Claude B는 별도 claude 목록을 쓰고, 주 비교는 같은 작은 모델의 primary 목록끼리 한다. 전체 사례 보조 어댑터는 full 목록으로 구분한다.
- **Consequences** — 좋음: B와 C의 "같은 사례"를 예측 단위로 증명. 나쁨: 예측 기록이 커지고 토큰 계산이 정확해야 한다.
- **Alternatives Rejected** — 처음부터 사례 수를 줄여 잘림을 없애기(C도 적은 사례로 학습해 비교가 약해짐).
