# 요구사항 분석 질문

> 입력: 동결 요구사항(`aidlc-docs/inception/01-requirements.md`), 의도 문서, 기획 결정 기록(D1~D21), 관례(`team-practices.md`). 이미 정한 것은 다시 묻지 않고, 요구사항으로 쓰기 전에 꼭 정해야 하는 것만 물어요.

## Q1. [연구 책임자] 동결 요구사항 문서(`aidlc-docs/inception/01-requirements.md`)에 이번에 바뀐 세 가지(가까운 시험, 검정력 시뮬레이션으로 세계 크기 결정, 성공 = 판정표 완성)를 어떻게 반영할까요?

A. 이번 단계의 공식 요구사항이 기준이 되고, 동결 문서는 내용을 그대로 두되 맨 위에 "공식 요구사항으로 대체됨, 변경 세 가지" 안내만 붙인다
B. 동결 문서 본문도 직접 고친다
C. 아무것도 바꾸지 않는다(공식 요구사항에만 적는다)
D. Not yet defined
X. Other (please specify)

[Answer]: B

## Q2. [연구 책임자] 검정력 시뮬레이션에서 세계 크기를 정하는 목표는 무엇인가요?

A. 진짜 차이가 5%p일 때 "지지"가 나올 확률 80% 이상이 되는 가장 작은 세계
B. 같은 조건에서 확률 50% 이상이 되는 가장 작은 세계
C. 정해진 GPU 예산 안에서 만들 수 있는 가장 큰 세계(확률은 결과로 보고)
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q3. [연구 책임자] Colab/Kaggle GPU에 쓸 시간 한도는 얼마인가요? (세계 표 + LoRA 합계)

A. 약 10시간 이하
B. 약 10~30시간
C. 한도 없음(필요한 만큼)
D. Not yet defined
X. Other (please specify)

[Answer]: B

## Q4. [연구 책임자] 판단 모델(B와 C에 같이 쓰는 작은 오픈 모델) 크기는?

A. Qwen 1.5B
B. Qwen 3B (T4에서 4비트 양자화 LoRA 필요)
C. 검정력 시뮬레이션과 첫 줄기에서 속도를 재 본 뒤 정한다
D. Not yet defined
X. Other (please specify)

[Answer]: C

## Q5. [연구 책임자] X와 Y의 순서를 바꿔 두 번 묻고, 답이 엇갈리면 오답으로 처리할까요? (위치 편향 제거)

A. 한다(모든 조건 A·B·C·Claude B에)
B. 하지 않는다
C. Not yet defined
X. Other (please specify)

[Answer]: A

## Q6. [연구 책임자] "가까운 시험"에서 빼 둘 변형은 어떻게 고를까요?

A. 손잡이 종류마다 변형 하나를 무작위(시드 고정)로 골라 실행 전에 기록
B. 손잡이 종류마다 가장 극단적인 변형(예: 가장 큰 학습률)
C. Not yet defined
X. Other (please specify)

[Answer]: A

## Q7. [연구 책임자] 참고 조건(Claude B)에 어떤 Claude 모델을 쓸까요?

A. Opus 5.5 (가장 강함, 비싼 편)
B. Sonnet 5.5 (절반 가격)
C. Haiku 5.5 (가장 쌈, 약함)
D. Not yet defined
X. Other (please specify)

[Answer]: B

## Q8. [연구 책임자] 코드와 결과를 공개할까요? (의도에서 "같은 문제의 연구자들"도 대상)

A. 12/15 발표 뒤 GitHub 저장소를 공개로 바꾼다
B. 판정표만 공개하고 코드는 비공개
C. 공개하지 않는다
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Requested Changes Feedback

검토 지적 R-01~R-08을 제안대로 반영한다(승인 게이트에서 Request Changes).

## Q9. [연구 책임자] (검토 R-03 후속) C가 B보다 확실히 나쁜 경우(C − B의 CI가 전부 0 아래, 차이 2%p 이상)는 어떻게 분류할까요?

A. "역방향"으로 따로 기록한다(지지·반박·약한 효과와 별개로 "C가 더 나쁨 = 맥락이 낫다"를 명확히 보고)
B. 반박에 포함한다
C. 약한 효과로 둔다
X. Other (please specify)

[Answer]: A

## Q10. [연구 책임자] (검토 R-02 후속) 시드 8개 고정, P/T는 파일럿값 300/1200스텝에서 시작하고 천장 효과(헷갈리는 과제 10% 미만)가 보이면 본 실행 전에 연구 책임자 승인으로 조정 — 이렇게 정할까요?

A. 그렇게 한다
B. 시드 수도 검정력 시뮬레이션 변수로
X. Other (please specify)

[Answer]: A
