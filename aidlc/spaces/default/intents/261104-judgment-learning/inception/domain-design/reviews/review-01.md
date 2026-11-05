## Review

**Verdict:** NOT-READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-11-05T02:19:54Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/components.md > WorldSpec(behaviour, depends_on) 와 PowerSimulator(depends_on) | WorldSpec은 "종류당 변형 수는 검정력 시뮬레이션 결과로 정한 값을 쓴다"고 하면서 depends_on은 비어 있다. 한편 PowerSimulator는 WorldSpec의 종류·변형 구조를 읽는다. 선언하지 않은 상호 의존(WorldSpec ↔ PowerSimulator) 순환이 숨어 있고, 그림과 표에는 나타나지 않는다. 결과적으로 어느 쪽이 먼저 만들어지는지 개발자가 추측해야 한다. | 순환을 끊는다. 예) PowerSimulator는 WorldSpec이 아니라 손잡이 종류 목록만 담은 별도 설정을 읽고, WorldSpec이 PowerReport(사람이 승인한 변형 수)를 읽는 것으로 의존 방향을 한쪽으로 선언한다. 또는 변형 수를 사람이 승인해 적는 설정 값으로 두고 WorldSpec은 PowerReport를 읽지 않는다고 명시한다. | New |
| R-02 | Major | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/components.md > TaskBuilder 엔티티 Task(attributes), Split, 그리고 JudgeTrainer·Predictor의 depends_on TaskBuilder | Task 하나에 입력(x_config, y_config, p_results)과 정답(answer)이 함께 있고, 같은 Task와 Split(sealed_eval_seed_combos 포함)을 JudgeTrainer와 Predictor가 통째로 읽는다. 정답·봉인 시드를 읽을 수 있는 부품이 Evaluator 외에도 열려 있어, 누출 방지가 IntegrityChecker의 사후 검사에만 기대고 구조로는 막히지 않는다. 학습용(role)과 평가용 과제도 한 파일 경계에 섞여 있다. | 파일 계약을 나눠 명시한다. 예) 학습 과제(입력+정답, JudgeTrainer 전용), 평가 입력(정답 없음, Predictor 전용), 정답·봉인 시드(Evaluator와 IntegrityChecker 전용). 엔티티도 입력과 정답을 분리(예: TaskInput / TaskAnswer)하고 각 부품이 읽는 파일을 depends_on의 interaction에 적는다. | New |
| R-03 | Major | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/components.md > Predictor 엔티티 Prediction(attributes, references), IntegrityChecker(behaviour) 와 decisions.md > ADR-003 | ADR-003은 "목록 해시를 B와 C 양쪽이 기록한다"고 하지만 Prediction에는 case_list_id나 해시 속성이 없고 CaseList를 참조하지도 않는다. 그래서 IntegrityChecker의 "B 사례 목록 해시와 C 학습 해시가 같은지" 검사는 TaskBuilder가 만든 목록과 Adapter의 해시만 비교하게 되어, B가 실제로 맥락에 넣은 사례(맥락 한도로 잘렸을 수 있음, FR4.2의 "실제로 넣은 사례")가 같다는 증거가 되지 못한다. Claude B(다른 토크나이저·맥락 한도)가 Qwen용 CaseList를 그대로 쓰는지도 명시되어 있지 않다. | Prediction(또는 B 실행 기록)에 실제로 넣은 사례 ID 목록의 해시와 case_list_id 참조를 추가하고, IntegrityChecker가 그 값을 Adapter.case_list_hash와 비교하도록 쓴다. Claude B는 Qwen B와 같은 CaseList를 쓴다고 적고, 안 들어가면 어떻게 처리하는지(잘라 내기 금지 또는 사람에게 보고)를 정한다. | New |
| R-04 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/traceability.json > upstream_ids / coverage | requirements.md에 있는 FR2.1이 upstream_ids와 coverage에 없다(FR2.1.1만 있음). NFR1~NFR9도 하나도 매핑되지 않았는데, 무결성(NFR1)·검사(NFR8)·보존(NFR6) 등은 설계에서 IntegrityChecker·Adapter 위치 기록으로 다루고 있다. 또 FR2.3(실행 전에 audit.md에 기록)은 PowerReport로 매핑됐지만 그 기록을 누가 쓰는지 부품에 없다. | FR2.1과 NFR1~NFR9를 coverage에 추가해 담당 부품을 연결한다. FR2.3의 audit.md 기록은 PowerSimulator의 책임으로 적거나, 사람이 하는 절차로 명시한다. | New |
| R-05 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/domain-design/components.md > JudgeTrainer(behaviour), Adapter | FR5.2의 "사례가 B 맥락보다 많으면 전체 사례 어댑터를 보조로 추가"가 어느 부품·엔티티에도 반영돼 있지 않다. 이 경우 CaseList가 B용과 전체용 둘이 필요하고 Adapter에 종류 구분이 필요한데 attributes에 없다. | CaseList와 Adapter에 kind(B 동일 사례 / 전체 사례) 속성을 추가하거나, 이번 범위에서 제외한다고 결정에 적는다. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| 수동 구조 점검(이름 유일성, depends_on과 dependents 대칭, 엔티티 단일 소유, references 선언, 순환) | 이름 10개 모두 유일. depends_on과 dependents 모두 대칭. 엔티티 16개 모두 소유 부품 하나. references 3건(Task→RunRecord, Adapter→CaseList, Prediction→Task/Adapter) 모두 해소됨. 선언된 의존만 보면 비순환. | 선언된 구조는 정상이다. 다만 WorldSpec이 PowerReport 결과를 읽는 선언 안 된 의존이 있다(첫 번째 finding). |
| traceability.json 대조 | FR 27개 모두 실제 부품·엔티티로 해소됨. FR2.1과 NFR 전부 누락. | 대상 이름은 모두 유효. 누락만 Minor. |

### Summary

선언된 부품·엔티티 구조는 일관되고 비순환이지만, 연구 무결성의 핵심인 "B와 C가 같은 사례를 쓰고, 정답·봉인 시드가 새지 않는다"는 점이 구조가 아니라 사후 검사에 기대고 있다(B 쪽 실제 사례 해시 미기록, 입력과 정답이 한 엔티티). 여기에 WorldSpec과 PowerSimulator 사이의 선언되지 않은 순환이 있어, Major 3건으로 NOT-READY다. 모두 파일 계약과 의존 선언을 고치는 작은 수정이다.
