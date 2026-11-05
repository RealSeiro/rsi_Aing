# 보안·무결성 요구사항 — U1 첫 줄기 (u1-skeleton)

> 입력: `inception/requirements-analysis/requirements.md`(NFR1, NFR3, NFR7), `inception/units-generation/unit-of-work.md`(U1 책임), 도메인 설계 ADR-004·ADR-006·ADR-008, `aidlc-docs/construction/plan.md` "가짜 결과가 나올 구멍" 표, project.md Forbidden.
> 이 프로젝트에서 가장 큰 위협은 외부 공격자가 아니라 **결과가 가짜로 좋아 보이는 것**이다. 그래서 "보안"을 키 보호와 결과 무결성 두 갈래로 다룬다.
> 기능 설계 파일(`functional-spec.md`, `rules.md`)은 이 Unit에 없다. 요구사항·작업 단위 문서에서 직접 끌어왔다.

## 1. 결과 무결성 (가짜 결과 구멍)

U1은 IntegrityChecker 본체와 첫 구멍 검사 4개를 소유한다(ADR-004). 각 검사는 **그 검사가 지키는 코드보다 먼저** 쓴다(team.md Testing Posture Ordering).

| ID | 요구사항 | 통과 기준 | 구멍(plan.md) |
|---|---|---|---|
| NFR1.1 | 정답 누출 0건 | 학습·평가용 TaskInput 파일 어디에도 T(긴 예산) 결과 값·정답 라벨이 없다. 검사는 TaskAnswer 값이 TaskInput 직렬화 문자열에 나타나는지까지 본다. | 1 |
| NFR1.2 | 학습·평가 쌍 겹침 0건 | 학습 분할과 평가 분할의 (설정 쌍, 시드 조합)이 겹치지 않는다. 빼기 단위는 손잡이 종류다. | 2 |
| NFR1.3 | 평가 시드 봉인 | 봉인 시드 파일은 TaskBuilder 외 부품이 열지 않는다(ADR-006 읽기 범위). 공개 분할 정보에 봉인 시드 값이 없다. | 2 |
| NFR1.4 | B/C 같은 사례 집합 | B가 맥락에 넣은 사례 ID 목록 해시와 C 학습에 쓴 사례 ID 목록 해시가 같다(ADR-003·ADR-008). U1은 목록 단위 비교만 한다. 예측별 `context_case_hash` 비교는 U4가 같은 검사 파일을 넓힌다. | 4b |
| NFR1.5 | 검사 실패 시 정지 | 어떤 구멍 검사라도 실패하면 첫 줄기는 그 자리에서 0이 아닌 종료 코드로 멈추고, 어떤 검사가 왜 실패했는지 CheckReport에 남긴다. 실패 실행도 지우지 않는다(NFR6). | — |
| NFR1.6 | 검사가 진짜로 잡는지 | 구멍마다 "일부러 누출시킨 입력"을 넣으면 실패하는 검사가 하나 이상 있다. 항상 통과하는 검사(`assert True`)는 금지. | — |

## 2. 판정 기준 고정

| ID | 요구사항 | 통과 기준 |
|---|---|---|
| NFR3.1 | 동결 문구 검사 유지 | `python scripts/check.py`가 동결 문서(`aidlc-docs/inception/01-requirements.md`)의 판정 문턱 문구 변경을 잡는다. |
| NFR3.2 | "역방향" 판정 반영 | 동결 문서에 요구사항 FR6.2 1번 문장(연구 책임자 선택: 요구사항 질문 Q9 A)을 그대로 넣고 check.py의 동결 문구 검사(`C − B ≤ −2%p`)에 추가한다. 첫 코드 단계에서 반영됨(2026-11-05). 문구를 새로 지어내지 않는다. |

## 3. 1순위 원칙 (사람 구조 주입 금지)

| ID | 요구사항 | 통과 기준 |
|---|---|---|
| NFR1.7 | 프롬프트에 방향 판단 규칙 없음 | `prompts/`의 첫 프롬프트 틀은 설정 값 + P(짧은 예산) 결과 + 출력 형식만 담는다. `scripts/check.py`의 `prompts/` 검사가 통과한다. (project.md Forbidden 1번) |
| NFR1.8 | 정답은 실제로 잰 값만 | C 학습 라벨과 판정의 정답은 세계 표의 T 실측 다중 시드 평균만 쓴다. 모델이 스스로 낸 숫자·라벨은 정답으로 쓰지 않는다. (project.md Forbidden 3번) |
| NFR1.9 | 확신 라벨도 실제로 잰 값(질문 Q2 A) | C 학습 목표와 B 맥락 사례의 확신 칸은 **T 시드 중 정답 쪽이 이긴 비율**(실측)이다. 상수(예: 1.0)를 쓰지 않는다. 검사: 일부러 상수 확신을 넣은 학습 데이터를 거부하고, 세계 표에서 계산한 비율과 학습 데이터의 확신이 같은지 본다. |

## 4. 비밀 값과 공급망

| ID | 요구사항 | 통과 기준 |
|---|---|---|
| NFR7.1 | API 키 없음 | U1은 Claude API를 부르지 않는다. 키가 필요 없고, 코드·설정·결과 어디에도 키가 없다. `.env`는 `.gitignore`에 있다(2026-11-05 확인). |
| NFR7.2 | 키 검사 통과 | `python scripts/check.py`의 키 검사가 통과한다. |
| NFR4.3 | 모델 출처 고정 | 판단 모델은 Hugging Face의 이름 + **고정 리비전(커밋 해시)** 으로 받고, 둘 다 `run_meta.json`에 남긴다. 가중치는 safetensors 형식만 읽고, `trust_remote_code`는 쓰지 않는다. |

## 위협 정리 (STRIDE 간단판)

| 위협 | 이 프로젝트에서의 모습 | 막는 요구 |
|---|---|---|
| 변조(Tampering) | 정답·봉인 시드가 입력에 섞임, 판정 문턱을 결과 보고 바꿈 | NFR1.1~1.4, NFR3.1~3.2 |
| 부인(Repudiation) | 어떤 코드·모델로 나온 결과인지 모름 | NFR4.3, 신뢰성 문서 NFR4.1 |
| 정보 노출 | API 키 유출 | NFR7.1~7.2 |
| 권한 상승 | 원격 코드가 섞인 모델 로드 | NFR4.3 |

## Sources

- Initial description: `aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md` NFR1, NFR3, NFR4, NFR7
- `inception/units-generation/unit-of-work.md` U1 책임(구멍 검사 첫 4개, 역방향 반영, prompts/)
- `inception/domain-design/decisions.md` ADR-003, ADR-004, ADR-006, ADR-008
- `aidlc-docs/construction/plan.md` "가짜 결과가 나올 구멍과 막는 법" 1, 2, 4b
- project.md Forbidden, team.md Testing Posture
- 2026-11-05 직접 확인: `01-requirements.md`에 "역방향" 문구 없음, `.gitignore`에 `.env` 있음, `prompts/` 폴더 아직 없음

## Assumptions & Open Questions

- [assumption] "역방향" 승인 문구(R-03)는 요구사항 단계 검토 기록에 있다. 코드 생성에서 그 기록을 찾아 그대로 옮긴다.
- [assumption] U1의 B/C 같은 사례 검사(NFR1.4)는 사례 목록 해시 비교까지만 한다. 예측별 비교 확장은 U4의 일이다(unit-of-work.md U4).
