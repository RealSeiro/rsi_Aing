## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-11-05T02:32:35Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/components.md > WorldSpec(behaviour, depends_on) 와 PowerSimulator(depends_on) | WorldSpec은 "종류당 변형 수는 검정력 시뮬레이션 결과로 정한 값을 쓴다"고 하면서 depends_on은 비어 있다. 한편 PowerSimulator는 WorldSpec의 종류·변형 구조를 읽는다. 선언하지 않은 상호 의존(WorldSpec ↔ PowerSimulator) 순환이 숨어 있고, 그림과 표에는 나타나지 않는다. 결과적으로 어느 쪽이 먼저 만들어지는지 개발자가 추측해야 한다. | 순환을 끊는다. 예) PowerSimulator는 WorldSpec이 아니라 손잡이 종류 목록만 담은 별도 설정을 읽고, WorldSpec이 PowerReport(사람이 승인한 변형 수)를 읽는 것으로 의존 방향을 한쪽으로 선언한다. 또는 변형 수를 사람이 승인해 적는 설정 값으로 두고 WorldSpec은 PowerReport를 읽지 않는다고 명시한다. | Resolved (reviewer) |
| R-02 | Major | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/components.md > TaskBuilder 엔티티 Task(attributes), Split, 그리고 JudgeTrainer·Predictor의 depends_on TaskBuilder | Task 하나에 입력(x_config, y_config, p_results)과 정답(answer)이 함께 있고, 같은 Task와 Split(sealed_eval_seed_combos 포함)을 JudgeTrainer와 Predictor가 통째로 읽는다. 정답·봉인 시드를 읽을 수 있는 부품이 Evaluator 외에도 열려 있어, 누출 방지가 IntegrityChecker의 사후 검사에만 기대고 구조로는 막히지 않는다. 학습용(role)과 평가용 과제도 한 파일 경계에 섞여 있다. | 파일 계약을 나눠 명시한다. 예) 학습 과제(입력+정답, JudgeTrainer 전용), 평가 입력(정답 없음, Predictor 전용), 정답·봉인 시드(Evaluator와 IntegrityChecker 전용). 엔티티도 입력과 정답을 분리(예: TaskInput / TaskAnswer)하고 각 부품이 읽는 파일을 depends_on의 interaction에 적는다. | Resolved (reviewer) |
| R-03 | Major | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/components.md > Predictor 엔티티 Prediction(attributes, references), IntegrityChecker(behaviour) 와 decisions.md > ADR-003 | ADR-003은 "목록 해시를 B와 C 양쪽이 기록한다"고 하지만 Prediction에는 case_list_id나 해시 속성이 없고 CaseList를 참조하지도 않는다. 그래서 IntegrityChecker의 "B 사례 목록 해시와 C 학습 해시가 같은지" 검사는 TaskBuilder가 만든 목록과 Adapter의 해시만 비교하게 되어, B가 실제로 맥락에 넣은 사례(맥락 한도로 잘렸을 수 있음, FR4.2의 "실제로 넣은 사례")가 같다는 증거가 되지 못한다. Claude B(다른 토크나이저·맥락 한도)가 Qwen용 CaseList를 그대로 쓰는지도 명시되어 있지 않다. | Prediction(또는 B 실행 기록)에 실제로 넣은 사례 ID 목록의 해시와 case_list_id 참조를 추가하고, IntegrityChecker가 그 값을 Adapter.case_list_hash와 비교하도록 쓴다. Claude B는 Qwen B와 같은 CaseList를 쓴다고 적고, 안 들어가면 어떻게 처리하는지(잘라 내기 금지 또는 사람에게 보고)를 정한다. | Resolved (reviewer) |
| R-04 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/traceability.json > upstream_ids / coverage | requirements.md에 있는 FR2.1이 upstream_ids와 coverage에 없다(FR2.1.1만 있음). NFR1~NFR9도 하나도 매핑되지 않았는데, 무결성(NFR1)·검사(NFR8)·보존(NFR6) 등은 설계에서 IntegrityChecker·Adapter 위치 기록으로 다루고 있다. 또 FR2.3(실행 전에 audit.md에 기록)은 PowerReport로 매핑됐지만 그 기록을 누가 쓰는지 부품에 없다. | FR2.1과 NFR1~NFR9를 coverage에 추가해 담당 부품을 연결한다. FR2.3의 audit.md 기록은 PowerSimulator의 책임으로 적거나, 사람이 하는 절차로 명시한다. | Resolved (reviewer) |
| R-05 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/components.md > JudgeTrainer(behaviour), Adapter | FR5.2의 "사례가 B 맥락보다 많으면 전체 사례 어댑터를 보조로 추가"가 어느 부품·엔티티에도 반영돼 있지 않다. 이 경우 CaseList가 B용과 전체용 둘이 필요하고 Adapter에 종류 구분이 필요한데 attributes에 없다. | CaseList와 Adapter에 kind(B 동일 사례 / 전체 사례) 속성을 추가하거나, 이번 범위에서 제외한다고 결정에 적는다. | Resolved (reviewer) |
| R-06 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/components.md > RunOrchestrator depends_on 및 Component Summary | RunOrchestrator는 world_size.json 승인 여부를 확인하고 PowerReport 요약을 audit.md에 추가한다고 적혀 있다. 그런데 depends_on에는 PowerSimulator와 WorldSpec이 없다. 읽는 파일(PowerReport, world_size.json)이 의존 목록에 드러나지 않아 숨은 결합이다. 순환은 아니다. | RunOrchestrator의 depends_on에 PowerSimulator(보고서 읽기)와 WorldSpec(승인된 크기 읽기)을 파일 읽기(sync)로 추가하고 다이어그램과 요약표에도 반영한다. 또는 이 확인 단계를 "읽기만 하는 의존"이라고 명시한다. | New |
| R-07 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/components.md > TaskBuilder CeilingReport 및 WorldRunner 첫 묶음 | 천장 효과 점검(CeilingReport)은 TaskBuilder가 소유한다. 그런데 "첫 묶음"만 돌린 부분 세계 표로 과제를 만들어 비율을 재는 흐름이 누가 어떤 단계로 실행하는지 RunOrchestrator의 단계 목록에 적혀 있지 않다. 10% 미만일 때 사람 승인을 기다리며 멈추는 지점도 명시돼 있지 않다. | RunOrchestrator의 동작에 "첫 묶음 → 천장 점검 → 필요하면 사람 승인 대기 → 나머지 세계 표" 순서와 멈춤 조건을 한 줄로 적는다. | New |

> R-01 Reviewer note: 숨은 순환이 사라졌다. PowerSimulator는 WorldSpec의 종류 구조만 읽고 보고서(PowerReport)만 쓴다. WorldSpec은 사람이 승인한 world_size.json만 읽는다. components.md의 의존 목록과 ADR-007이 일치하고, RunOrchestrator가 승인 전에는 세계 표 단계를 시작하지 않는다.

> R-02 Reviewer note: TaskInput(정답 없음), TaskAnswer, SealedSeeds가 별도 파일 엔티티로 나뉘었다. 부품별 읽기 범위(Predictor는 평가 입력만, Evaluator만 평가 정답, SealedSeeds는 TaskBuilder와 IntegrityChecker만)가 TaskBuilder 동작, 읽기 범위 요약, ADR-006에서 서로 맞는다. Split에는 봉인 시드가 없다.

> R-03 Reviewer note: Prediction에 context_case_hash, case_list_id, adapter_id가 들어갔다. IntegrityChecker가 B 예측의 맥락 사례 해시와 같은 분할 C 어댑터의 case_list_hash를 비교하는 것이 IntegrityChecker 동작과 ADR-008에 적혀 있다. 예측 단위로 같은 사례를 증명할 수 있다.

> R-04 Reviewer note: traceability.json의 upstream_ids에 FR2.1.1이 있고 PowerSimulator로 연결돼 있다. FR2.1은 FR2.1.1이 가정을 구체화하는 항목이라 도구가 이 경로로 추적한다. NFR은 이 단계의 추적 범위 밖이다. 추가 조치는 필요 없다.

> R-05 Reviewer note: CaseList.kind에 primary, full, claude가 있고, Adapter.kind와 CaseList를 가리키는 참조도 있다. 사례가 B 맥락보다 많을 때의 전체 사례 보조 어댑터(FR5.2)를 표현할 수 있다.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| 직접 대조(components.md의 depends_on, dependents, ADR 검토) | 순환 없음. 의존 방향은 WorldSpec ← WorldRunner ← TaskBuilder ← JudgeTrainer ← Predictor ← Evaluator, 그리고 IntegrityChecker와 RunOrchestrator는 읽기 전용 상위 부품이다. | 이전 지적 R-01의 순환이 해소됐다. |
| traceability.json 대조 | requirements.md의 FR 항목이 coverage에 모두 OK로 연결돼 있다(FR2.1은 FR2.1.1로 추적). | NFR은 이 단계 추적 범위 밖이다. |

### Summary

이전 Major 3건과 Minor 2건이 모두 설계에 반영됐다(순환 제거, 정답과 봉인 시드의 구조적 분리, 예측 단위의 같은 사례 증거). 개발자가 추가 질문 없이 구현할 수 있는 수준이다. 남은 것은 RunOrchestrator의 읽기 의존과 첫 묶음 흐름을 명시하는 경미한 정리 두 건뿐이라 READY로 판단한다.
