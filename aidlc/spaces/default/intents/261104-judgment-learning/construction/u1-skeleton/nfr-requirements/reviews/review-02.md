## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-11-05T06:33:37Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/security-requirements.md > NFR3.2 | 이 항목은 "연구 책임자가 승인한 문구(요구 검토 R-03)"를 코드 생성에서 찾아 넣으라고 한다. 그런데 요구사항 검토 기록의 R-03은 검토자 메모일 뿐 승인된 문구가 아니다. 실제 문구는 requirements.md FR6.2 1번("역방향": C − B의 95% CI 상한 < 0이고 C − B ≤ −2%p)과 Q9 답 A에 있다. 또 requirements.md NFR3은 이 반영을 "코드 생성 전"에 하라고 하는데, 이 문서는 시점을 코드 생성 안으로 미뤘다. 지금 상태로는 코드 단계가 문구를 찾지 못해 멈추거나 문구를 새로 만들 위험이 있다. | 출처를 FR6.2 1번과 Q9 답 A로 바로잡아 적고, 동결 문서 반영 시점이 "코드 생성 전(코드 계획 승인 때 연구 책임자 확인)"임을 맞춰 쓴다. 문구는 그 두 곳에서 그대로 옮긴다고 명시한다. | New |
| R-02 | Major | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/security-requirements.md > NFR1.1 | "TaskAnswer 값이 TaskInput 직렬화 문자열에 나타나는지"를 보라고 하지만, 정답이 계속/전환 같은 작은 라벨이면 문자열 일치는 거의 항상 우연히 걸리거나(오탐), 형식만 바꿔 새면 못 잡는다(미탐). NFR1.6의 "일부러 누출시킨 입력이 실패한다"는 기준도 어떤 누출을 심는지 정해져 있지 않다. 가장 중요한 구멍(plan.md 1번)의 검사가 구현 가능한 수준으로 정해지지 않았다. | 라벨 문자열이 아니라 T 실측 값(수치, 반올림 형태 포함)과 정답 라벨의 파생값이 입력에 있는지 보도록 통과 기준을 고친다. NFR1.6에 심을 누출 유형(수치 그대로, 반올림, 라벨 직접 기재)을 최소 목록으로 적는다. | New |
| R-03 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/performance-requirements.md > NFR5.1 vs reliability-requirements.md > NFR4.1 | 한도 초과 표기가 두 문서에서 다르다. 성능 문서는 `over_budget: true` 불리언이라 하고, 신뢰성 문서는 결과 상태 값 `ok`/`failed`/`over_budget`이라 한다. 또 "합계 한도만 실패 기준"이라면서 초과 실행은 끝까지 가게 두므로 초과가 성공인지 실패인지 모호하다. 프로젝트의 15분 한도는 CLAUDE.md의 하드 규칙이다. | 표기를 하나로 통일하고(예: 상태 값 `over_budget`), 초과 시 판정(실패로 표시하되 산출물은 남김)을 명시한다. 단계 상한 합이 정확히 15분이라 여유가 없으니 시작·모델 로드 여유 시간도 적는다. | New |
| R-04 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/security-requirements.md > NFR1.3 | "TaskBuilder 외 부품이 봉인 시드 파일을 열지 않는다"는 같은 프로세스 안의 Python 코드에서 어떻게 확인하는지 정해져 있지 않다. 지금은 통과 기준으로 측정할 수 없다. | 확인 방법을 한 줄로 적는다(예: 열기 경로를 한 함수로 모으고 호출자를 정적 검사하거나, 다른 부품 실행 중 열기 시도가 예외가 되는지 시험). | New |
| R-05 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/traceability.json > upstream_ids/coverage | upstream_ids가 NFR1, NFR3, NFR4, NFR5뿐이다. 그런데 산출물은 NFR2, NFR6, NFR7, NFR8, NFR9도 다루고(예: NFR7.1, NFR6.1~6.4, NFR8.1, NFR9.1, NFR2.1) 있어 추적 표에서 빠졌다. 그리고 NFR4.4~4.7, NFR5.6~5.10은 보안·성능·신뢰성 문서가 아니라 관측성·확장성 문서에 정의돼 있다(확인함, 해석은 됨). | upstream_ids와 coverage에 NFR2, NFR6, NFR7, NFR8, NFR9를 추가한다. | New |
| R-06 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/tech-stack-decisions.md > 이 컴퓨터의 현재 상태 | Python이 설치돼 있지 않아 NFR5.1·NFR5.4 같은 수치 목표는 아직 한 번도 검증되지 않았고, 설치 담당·시점이 열린 질문으로 남아 있다. 코드 계획 승인 전까지 정해지지 않으면 첫 줄기 검증이 막힌다. | 코드 계획 승인 때 설치 담당과 명령(Python 3.12, `requirements.txt` 설치)을 정한다고 승인 항목에 올린다. | New |
| R-07 | Major | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/security-requirements.md > NFR1.9 | 확신 라벨 "T 시드 중 정답 쪽이 이긴 비율"의 정의가 비어 있고 정답 정의와 어긋날 수 있다. 정답은 요구사항 FR3.1에서 "T 시드 평균 비교"로 정해지는데, 확신은 "시드별로 이긴 비율"이다. 평균은 X가 낫지만 시드 과반은 Y가 이기는 경우, 정답 쪽 확신이 0.5 미만(예: 0.25)이 된다. 그러면 C는 "정답 쪽을 고르되 확신 0.25"를 배우게 되어, 브라이어 점수에서 확신의 뜻(고른 쪽이 맞을 확률)이 깨진다. 또 시드를 쌍으로 묶는지(X의 i번째 시드 대 Y의 i번째 시드), 동률은 어떻게 세는지, 첫 줄기에서 시드가 적을 때(2~3개) 값이 0.5/1.0 같은 몇 개 값으로만 나오는 것도 적혀 있지 않다. 이 라벨은 C의 학습 목표이자 B의 맥락 사례이므로 B와 C 모두에 걸린다. | NFR1.9에 라벨 계산식을 못 박는다: 시드 쌍 규칙, 동률 처리, 정답 쪽 비율이 0.5 미만일 때의 처리(그대로 쓸지, 정답 정의를 시드 과반으로 맞출지)를 정한다. 어느 쪽이든 정답과 확신이 서로 모순되지 않게 한다. 결정이 연구 책임자의 몫이면 코드 계획 승인 때 한 줄로 묻는다. 누출 검사(NFR1.1)에는 평가 종류 과제의 확신 값이 입력 어디에도 없다는 항목과, 학습·맥락 사례에 평가 종류의 T 시드가 섞이지 않았다는 항목을 더한다. | New |
| R-08 | Major | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/performance-requirements.md > NFR9.3 | 너그러운 채점 규칙이 A·B·C에 같은 코드로 적용된다는 점은 맞지만, 규칙의 틈이 남아 있고 사후 조작이 아니라는 근거가 부정확하다. (1) "첫 줄이 continue/switch"의 대소문자, 따옴표, 마침표, 굵은 글씨, "Continue."처럼 군더더기가 붙은 줄, 첫 줄은 문장이고 뒤에 단어가 나오는 경우가 정해져 있지 않다. 틈이 곧 연구자의 선택 폭이다. 검사도 첫 실행에서 본 답 3가지만 덮는다. (2) 확신이 없는 답은 정확도에는 그대로 두고 브라이어에서만 뺀다고 했는데, C는 늘 확신을 내고 A·B는 자주 못 내므로 브라이어가 조건마다 서로 다른 과제 부분집합에서 계산되어 B 대 C 비교가 기울어진다(FR6.3 보조 지표). 쌍둥이 두 답 중 한쪽만 확신이 있을 때의 평균(FR4.5)도 정해져 있지 않다. (3) 이 규칙은 첫 실행의 A·B·C 출력을 본 뒤에 정했다. "본 실행 전에 정하므로 사후 조작이 아니다"는 본 실행(U4·U5)에는 맞지만 U1 재실행에는 해당하지 않으므로, 그 사실을 기록에 그대로 적어야 한다. | NFR9.3에 정규화 순서(공백 제거, 소문자, 앞뒤 따옴표·마침표·굵은 글씨 제거 등)와 모호한 경우의 처리(두 단어가 모두 나오는 줄 등)를 문장으로 정하고, 경계 사례 검사를 늘린다. 채점 함수는 조건 구분 인자를 받지 않는 하나만 두고, 그 규칙의 해시를 `run_meta.json`에 쓴다(지금은 이름만). 브라이어는 모든 조건에 공통으로 확신이 있는 과제에서만 비교하거나, 확신 없음 수를 조건별로 같이 적어 비교 대상이 다름을 판정표에 표시한다. `audit.md`의 실행 전 기록에는 규칙이 첫 줄기 출력을 본 뒤 정해졌다는 점을 함께 적는다. | New |
| R-09 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/performance-requirements.md > NFR5.5, NFR5.2, NFR5.4, NFR5.11 | 1.5B 실행에 대한 한도가 0.5B 기준으로만 쓰여 있다. NFR5.5는 LoRA 학습을 "Qwen 계열 0.5B"로 쓰는데 NFR5.11은 1.5B도 실제 LoRA로 돌린다고 한다. 단계별 배분(학습 6분, 추론 3분)과 메모리 12GB 근거("0.5B fp32")도 0.5B 기준이고, 1.5B는 가중치만 fp32로 약 6GB다. 900초를 넘어도 "끝까지 간다"고만 되어 있어 중단 상한이 없다. 연구 책임자가 질문 Q3에서 "넘으면 기록"을 받아들였지만, CLAUDE.md의 "로컬 CPU 합계 15분 넘기지 않는다"와는 상한 없이 충돌할 수 있다. | NFR5.5의 모델 표기를 "설정의 판단 모델"로 고친다. 1.5B용 단계 배분·메모리 한도는 "미확인, 실측 후 기록"으로 따로 쓰고, 12GB 근거 문구에서 0.5B 전제를 뺀다. 1.5B 실행에는 절대 중단 시각(예: 900초의 2배)을 정하고 넘으면 `failed`(사유: 시간 초과)로 남기게 하거나, 상한 없음을 연구 책임자에게 한 줄로 확인받는다. | New |
| R-10 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/observability-requirements.md > NFR4.8, NFR4.9, NFR6.5 | 진단 칸이 동결 문턱·판정 순서를 건드리지 않는다는 점은 확인됐다(진단은 "표시만", 조정은 U2·U3에서 사람 승인). 다만 첫 줄기 성공 조건(NFR6.5)에는 P3~P6 중 어느 것도 들어 있지 않아서, 연구 책임자가 반려한 원인(A가 같은 답만 냄, C가 전부 "계속", 확신 상수)이 다시 나와도 시스템은 "성공"으로 끝날 수 있다. 사람이 판정표를 읽고 판단한다는 흐름은 맞지만 그 읽는 기준이 어디에도 적혀 있지 않다. 또 "입력과 무관한 답" 표시는 과제 12개 안팎에서는 우연히도 켜질 수 있다. | NFR6.5 뒤에 "자동 성공 판정과 별도로, 사람이 확인할 항목" 목록(조건별 서로 다른 답 수, C의 "계속" 비율, 확신 값 분포, 형식 오류 수)을 판정표 머리에 고정으로 출력하도록 적는다. 이 목록이 자동 성공 판정에 들어가지 않음을 명시해 문턱을 건드리지 않는다. | New |
| R-11 | Minor | aidlc/spaces/default/intents/261104-judgment-learning/construction/u1-skeleton/nfr-requirements/security-requirements.md > NFR1.4 | B/C 같은 사례 집합 검사가 "B가 맥락에 넣은 사례 ID 해시"를 쓰는데, 맥락 길이가 모자라 B가 사례를 잘라 넣는 경우의 규칙이 없다. 잘라 넣으면 해시가 C와 달라져 검사는 실패로 멈추지만, 그것이 의도된 정지인지 설정 오류인지 구분되지 않는다. 0.5B와 1.5B는 맥락 한도가 같지 않을 수 있다. | NFR1.4에 "맥락 한도 안에 전부 들어가는지"를 먼저 확인하고, 안 들어가면 그 이유를 `check_report.json`에 명시해 멈추도록 쓴다. | New |

> R-01 Not re-checked this round

> R-02 Not re-checked this round

> R-03 Not re-checked this round

> R-04 Not re-checked this round

> R-05 Not re-checked this round

> R-06 Not re-checked this round

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| (none listed for this stage) | not run | NFR 단계는 검증 도구가 지정돼 있지 않다. 문서 간 직접 대조만 했다: NFR1.9, NFR9.3, NFR4.8~4.10, NFR5.11이 `traceability.json`에 모두 있음을 확인했다. |

### Summary

수정된 NFR은 채점 규칙, 측정 확신, 진단 칸, 모델 비교 모두 동결 문턱과 판정 순서를 건드리지 않고, 연구 책임자의 Q1~Q3 답과도 모순되지 않는다. 다만 확신 라벨의 계산식이 정답 정의(시드 평균)와 어긋날 수 있다는 점과, 채점 파서의 틈 및 브라이어 비교 대상이 조건마다 달라지는 점은 코드 계획 승인 전에 연구 책임자가 확인할 만하다.
