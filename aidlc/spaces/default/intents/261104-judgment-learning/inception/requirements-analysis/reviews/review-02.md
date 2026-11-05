## Review

**Verdict:** READY
**Reviewer:** aidlc-product-lead-agent
**Date:** 2026-11-05T02:04:27Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md > FR3.2, FR5.1~FR5.2, FR6.3 (가까운 시험) | 가까운 시험은 정의(FR3.2)와 보고 항목(FR6.3)에만 나오고, 이를 돌리려면 필요한 일이 요구사항에 없다. 변형 하나를 뺀 학습 사례로 B 맥락과 C 어댑터를 따로 준비해야 하는데, FR5.2의 어댑터 18개(6접힘 × 3시드)에는 포함되지 않는다. 빼 둔 변형이 들어간 과제를 학습 쪽에서 제외한다는 누출 수락 기준도 없고, 필요한 GPU 시간이 검정력 시뮬레이션(FR2.2)과 NFR5의 10~30시간 한도에 들어가는지도 불분명하다. | 가까운 시험용 B 사례 목록과 C 어댑터(개수, 시드)를 FR4/FR5에 명시한다. 빼 둔 변형이 학습 과제에 없다는 Given/When/Then을 FR3에 추가한다. 이 추가분을 FR2.2의 시간 추정과 NFR5 한도 계산에 넣을지 밝힌다. | Resolved (reviewer) |
| R-02 | Major | aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md > FR1.2, FR2.1, FR3.3 (시드 수, 예산 P·T) | 동결 문서에는 시드 6~8개, T=4P, 설정 약 37개가 있었는데 새 요구사항에는 시드 수와 P·T 스텝 값이 없다. 행 수 수락 기준("설정 × 시드 × 2예산")과 평가 시드 봉인(FR3.3)이 분모 없이 쓰였다. 시드 수는 검정력에 직접 영향을 주므로 시뮬레이션 변수인지 고정값인지도 정해져 있지 않다. 개발자가 시드를 몇 개로 만들지 추측해야 한다. | 시드 수(또는 범위)와 학습용·평가용 분할 개수, P·T 스텝 값 또는 정하는 방법을 요구사항에 적는다. 검정력 시뮬레이션이 이를 변수로 다루는지 고정값으로 쓰는지 밝힌다. | Resolved (reviewer) |
| R-03 | Major | aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md > FR6.2 (판정 규칙) | 판정 규칙에 빈틈이 있다. C가 B보다 유의하게 나쁜 경우(C − B의 CI가 전부 음수이고 차이가 2%p 이상)는 지지도 반박도 아니라서 "그 사이: 약한 효과"로 분류된다. 이는 이 연구가 가장 중요하게 다룰 결과(C 패배)를 약한 효과로 읽히게 한다. "기준선 ②를 못 이김"도 CI가 0을 포함하는 경우와 점추정이 더 낮은 경우 중 어느 쪽인지 정해져 있지 않다. 문턱은 동결이라 바꾸지 말고 해석만 고정해야 한다. | 문턱은 바꾸지 않은 채, 위 경우를 판정표에 어떻게 분류·표기할지(예: "약한 효과" 안의 하위 표기)와 "못 이김"의 정확한 뜻을 연구 책임자 확인을 거쳐 FR6.2에 명시하고, 그 경우를 수락 기준으로 추가한다. | Resolved (reviewer) |
| R-04 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md > FR2.1, FR2.2 | 검정력 시뮬레이션이 무엇을 가정해 가짜 세계를 만드는지가 비어 있다. 지지는 C − B ≥ 5%p, CI > 0, 기준선 ①·② 모두 이김의 합이다. 시뮬레이션이 이 세 조건을 모두 쓰는지, B·C·기준선의 정확도를 어떻게 가정하는지(예: 시드 노이즈 0.03 bpc가 정답 뒤집힘 확률로 바뀌는 방식) 적혀 있지 않다. | "지지 확률"이 FR6.2의 지지 정의 전체를 쓴다고 명시한다. 시뮬레이션 입력(노이즈, 가정한 정확도, 반복 횟수)과 보고 항목을 적는다. | Resolved (reviewer) |
| R-05 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md > FR5.3, 열린 질문 | 1.5B에서 3B로 바꾸는 조건이 "속도·메모리가 한도 안"인데, 한도 값이 없어 통과 여부를 가를 수 없다. 모델이 바뀌면 FR2.2의 GPU 시간 추정도 바뀌는데, 시뮬레이션·첫 줄기·모델 선택 중 무엇이 먼저인지 순서가 없다. | 모델 선택의 측정 항목과 수치 기준(예: T4 메모리·LoRA 1회 소요 시간 상한), 그리고 선택 시점이 시뮬레이션 전인지 후인지를 적는다. | Resolved (reviewer) |
| R-06 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md > FR4.5, FR4.4, FR6.3 | X·Y 순서를 바꾼 쌍둥이 과제에서 두 번의 답을 어떻게 합치는지가 빠져 있다. 정확도 분모(쌍 단위인지 개별 답 단위인지), 확신 p(브라이어 점수에 쓰는 값)를 어느 답에서 쓰는지, 형식 오류가 한쪽만 난 경우의 처리가 없다. 기준선 ①·②와 Claude B에도 쌍둥이를 적용하는지 불분명하다. | 쌍 단위 집계 규칙(분모, 확신 p, 한쪽 형식 오류)을 FR4.5에 적고, 기준선과 Claude B에 적용 여부를 밝힌다. | Resolved (reviewer) |
| R-07 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md > FR8.1 | "점검을 둔다"는 통과·실패 기준이 없다. 공개 대상(Q8 A)이면 git 이력 전체가 공개되는데, 현재 저장소에는 추적되지 않은 PDF 등도 있다. 어디까지 검사하는지(작업 트리만인지 이력도인지), 무엇을 키·개인 정보로 보는지가 정해져 있지 않다. | 검사 범위(이력 포함 여부), 검사 대상(키 패턴, `.env`, 개인 정보 후보 파일)과 "발견 0건이면 통과" 같은 판정 기준을 수락 기준으로 적는다. | Resolved (reviewer) |
| R-08 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md > 의도 분석 > 성공, 입력 | 의도 문서의 성공 기준 문장은 D14로 대체되었고, 의도의 "동결 문서와 결정 기록에 반영한다"는 후속 작업(D8, D11, D14)의 완료 여부를 요구사항이 추적하지 않는다. 동결 문서 본문은 Q1 B로 이미 수정되었으나, NFR3이 말하는 `scripts/check.py`의 동결 문구 검사가 수정된 본문과 일치하는지는 요구사항 어디에도 확인 기준이 없다. | NFR3 또는 NFR8의 수락 기준에 "수정된 동결 문서로 `python scripts/check.py`가 통과한다"를 추가하고, 결정 기록 반영 여부를 한 줄로 밝힌다. | Resolved (reviewer) |
| R-09 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md > FR1.5 | 천장 효과 점검("본 실행 전에" 헷갈리는 과제 비율 10% 미만 확인)은 세계 표로 재야 하는데, 세계 표 생성이 본 실행(FR1.2)이다. 어느 데이터로 언제 재는지 불분명하다. | 비율을 파일럿 결과로 재는지, 첫 줄기나 세계 표 일부 실행 뒤에 재는지 한 줄로 밝힌다. | New |

> R-01 Reviewer note: FR3.2는 가까운 시험 분할과 누출 기준(빼 둔 변형이 학습 쪽에 없음)을, FR4.6은 B 사례 목록을, FR5.2는 어댑터 3개(합계 21개)를, FR2.2와 NFR5는 GPU 예산 포함 범위를 명시한다. 수락 기준도 있다.

> R-02 Reviewer note: FR1.2에 시드 8개와 P=300, T=1200이 적혀 있고, FR1.5가 천장 효과(10% 미만) 때 사람 승인으로 조정하는 절차를 둔다. Q10 답(A)과 일치한다.

> R-03 Reviewer note: FR6.2가 역방향·지지·반박·약한 효과를 순서대로 정의하고 "기준선 ②를 못 이김"을 CI 하한 ≤ 0으로 풀었다. 수락 기준에 −3%p 사례와 +6%p인데 기준선 ② 하한이 −0.5%p인 사례가 있다. Q9 답(A)과 일치한다.

> R-04 Reviewer note: FR2.1.1이 B=기준선 ②, C=B+5%p, 갈리는 비율 20%·30%, 반복 흔들림 가정을 실행 전에 적어 두게 하고 다른 가정의 결과도 함께 보고하게 한다.

> R-05 Reviewer note: FR5.3이 3B 전환 조건(3B 어댑터 1개 × 21 + 추론 + 세계 표 ≤ 30시간, T4 16GB 안에서 학습 가능)과 순서를 수치로 적었다.

> R-06 Reviewer note: FR4.5가 쌍둥이 과제의 분모(한 쌍 = 1개), 형식 오류 처리, 브라이어 확신 평균, 기준선 ①·② 제외를 규정했다.

> R-07 Reviewer note: FR8.1이 점검 범위(현재 파일과 git 이력 전체)와 통과 기준(0건)과 실패 시 조치를 명시한다.

> R-08 Reviewer note: NFR3이 동결 문서 반영 후 check.py 통과를 확인 기준으로 적었고, 역방향 분류를 코드 생성 전에 동결 문서에 반영한다는 추적 항목을 넣었다.

### Summary

이전 지적 R-01~R-08이 모두 해소됐다. 판정 해석, 시드·예산 값, 근접 시험 범위가 구현자가 되묻지 않고 만들 수 있을 만큼 구체적이며, 새 지적은 FR1.5 시점 설명 하나뿐이고 차단 사유가 아니다.
