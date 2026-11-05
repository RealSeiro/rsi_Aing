# 관례 정하기 질문

> 초안: `team-practices.md`, `discovered-rules.md`, `evidence.md`. 보기는 초안의 제안이에요.

## Q1. [연구 책임자] 코드 작업을 어디서 할까요? (브랜치)

A. `main` 하나에서 바로 작업한다. 커밋은 요청할 때만
B. 작업 단위마다 따로 브랜치(작업 폴더)를 만들고, 끝나면 `main`에 하나로 합친다(합칠 때 커밋은 요청할 때만)
C. Not yet defined
X. Other (please specify)

[Answer]: B

## Q2. [연구 책임자] Colab/Kaggle에 코드를 어떻게 옮길까요?

A. 비공개 GitHub 저장소를 지금(코드 생성 전) 만들고 `git clone`한다
B. 비공개 GitHub 저장소를 GPU 실행 직전에 만든다
C. GitHub 없이 압축 파일을 올린다
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q3. [연구 책임자] GPU로 가기 전에 아주 작은 판을 CPU에서 처음부터 끝까지 한 번 돌려 볼까요? (첫 줄기 = 전체 흐름이 이어지는지 먼저 확인하는 최소판)

A. 한다 — 판단 모델 자리는 아주 작은 모델(예: Qwen 0.5B)로 몇 과제만
B. 한다 — 판단 모델 자리는 가짜 예측기(항상 같은 답 등)로 흐름만 확인
C. 하지 않는다 — 바로 GPU로
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q4. [연구 책임자] 테스트는 언제 쓸까요?

A. 구현한 뒤 쓴다(test-after)
B. "가짜 결과 구멍"(정답 누출, 같은 쌍의 학습·평가 겹침, 봉인 시드 등) 검사는 코드보다 먼저 쓰고, 나머지는 구현 뒤에(custom)
C. 모든 코드를 테스트 먼저(TDD)
D. Not yet defined
X. Other (please specify)

[Answer]: B

## Q5. [연구 책임자] 테스트가 코드를 얼마나 덮어야 하나요? (커버리지 하한)

A. 줄 커버리지 80% (classic 기본값, 커버리지 도구 설치 필요)
B. 커버리지 숫자 대신 "가짜 결과 구멍마다 검사 하나 이상"
C. A와 B 둘 다
D. Not yet defined
X. Other (please specify)

[Answer]: B

## Q6. [연구 책임자] 자동 검사 서버(CI)를 둘까요?

A. 두지 않는다 — 로컬에서 `python scripts/check.py`와 테스트 두 명령을 돌린다
B. GitHub Actions로 저장소에 올릴 때마다 자동 실행(동결 범위 밖 추가라 제안만)
C. Not yet defined
X. Other (please specify)

[Answer]: A

## Q7. [연구 책임자] GPU 실행이 "성공"했다고 보려면 무엇을 확인할까요? (select all that apply)

A. 결과 표의 행 수가 계획과 같고 빈 값이 없다
B. `run_meta.json`(커밋 해시, GPU, torch 버전, 표 해시)이 있다
C. 시드 간 흔들림(σ)이 파일럿 범위(약 0.03 bpc) 안에 있다
D. 실패한 실행도 지우지 않고 "실패"로 표시돼 있다
E. None
X. Other (please specify)

[Answer]: A, B, C, D

## Q8. [연구 책임자] 실험 결과물(세계 표 parquet, LoRA 어댑터, 실행 기록)은 어디에 둘까요?

A. 작은 것(표, 기록)은 git에, 큰 것(어댑터)은 git 밖(Drive 등)에
B. 모두 git 밖(Drive 등)에 두고 git에는 해시와 위치만
C. 모두 git에
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q9. [연구 책임자] 코드 자동 정리 도구(포매터 Black, 린터 Ruff)를 쓸까요?

A. 쓴다(설치 2개 추가)
B. 쓰지 않고 지금 관례(한국어 설명, snake_case, 타입 힌트)만 지킨다
C. Not yet defined
X. Other (please specify)

[Answer]: A

## Q10. [연구 책임자] 이미 프로젝트 규칙에 문장으로 있는 강한 규칙(정직성, 1순위 원칙, 키는 `.env`만 등)을 "필수/금지 규칙" 목록에 또 올릴까요?

A. 모두 올린다(같은 내용이 두 곳에 생기지만, 필수/금지 목록만 보는 도구도 알게 됨)
B. 올리지 않는다(이미 있는 문장으로 충분)
C. 가장 중요한 것만 올린다(X에 무엇인지 적기, 또는 추천에 맡기기)
D. Not yet defined
X. Other (please specify)

[Answer]: C (추천 목록: 1순위 원칙, 정답 누출 금지, 자기 생성 라벨 금지, 결과 골라 보고 금지, 판정 기준 사후 변경 금지)
