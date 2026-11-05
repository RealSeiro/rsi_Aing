# 요구사항 ↔ 작업 단위 연결표

> 사용자 이야기(stories) 단계는 이 계획에서 건너뛰었으므로, 요구사항 하위 번호(FR{n}.{m})로 연결한다. FR2.1은 하위 FR2.1.1로 연결한다.
> 한 행에 여러 단위가 있으면 그 단위들이 모두 그 요구의 일부를 구현한다.

| ID | Unit ID | Directory | 내용 요약 |
|---|---|---|---|
| FR1.1 | U2 | u2-world | 손잡이 종류 6개·변형을 설정 값으로만 정의 |
| FR1.2 | U2 | u2-world | 설정 × 시드 8 × 예산(P, T) 세계 표 |
| FR1.3 | U2 | u2-world | 이어 달리기 |
| FR1.4 | U1; U2 | u1-skeleton; u2-world | `run_meta.json`(첫 줄기 판 → 본판) |
| FR1.5 | U2; U3; U5 | u2-world; u3-tasks; u5-verdict | 첫 묶음 실행(U2) → 헷갈리는 과제 비율(U3) → 승인 전 정지(U5) |
| FR2.1.1 | U2 | u2-world | 검정력 시뮬레이션 계산(FR2.1)과 그 가정 기록 |
| FR2.2 | U2 | u2-world | 80% 최소 크기·GPU 시간 추정·사람 결정 표시 |
| FR2.3 | U2; U5 | u2-world; u5-verdict | audit.md 요약 추가 함수(U2), 세계 표 전에 호출(U5) |
| FR3.1 | U3 | u3-tasks | 과제와 정답 |
| FR3.2 | U3 | u3-tasks | 먼 시험 6접힘 + 가까운 시험 분할 |
| FR3.3 | U3 | u3-tasks | 평가 시드 조합 봉인 |
| FR3.4 | U3 | u3-tasks | 쌍둥이 과제 |
| FR4.1 | U4 | u4-conditions | 같은 프롬프트 틀, 판단 규칙 없음 |
| FR4.2 | U3; U4 | u3-tasks; u4-conditions | 사례 목록(U3), B 맥락 넣기·순서 3가지(U4) |
| FR4.3 | U4 | u4-conditions | 기준선 ①·② |
| FR4.4 | U4 | u4-conditions | Claude B와 비용 |
| FR4.5 | U4; U5 | u4-conditions; u5-verdict | 쌍둥이 두 답 저장(U4), 엇갈리면 오답 집계(U5) |
| FR4.6 | U3; U4 | u3-tasks; u4-conditions | 가까운 시험 사례 목록(U3)과 평가(U4) |
| FR5.1 | U4 | u4-conditions | B와 같은 사례로 LoRA 지도학습 |
| FR5.2 | U4 | u4-conditions | 어댑터 21개 |
| FR5.3 | U4 | u4-conditions | 1.5B/3B 시험 실행 옵션 |
| FR6.1 | U5 | u5-verdict | 정확도와 부트스트랩 CI |
| FR6.2 | U5 | u5-verdict | 동결 판정 순서 |
| FR6.3 | U5 | u5-verdict | 보조 지표 |
| FR6.4 | U5 | u5-verdict | 판정표·그래프 |
| FR7.1 | U1 | u1-skeleton | CPU 첫 줄기 |
| FR8.1 | U5 | u5-verdict | 공개 전 점검 |

## 여러 단위에 걸친 관심사

| 관심사 | 단위 | 방법 |
|---|---|---|
| NFR1 누출 0건 | U1, U3, U4 | 구멍별 검사 파일을 그 구멍을 만드는 단위가 코드보다 먼저 쓴다 |
| NFR2 노이즈와 함께 비교 | U2, U5 | 다중 시드 세계 표, 부트스트랩 CI |
| NFR3 판정 기준 고정 | U1, U5 | 동결 문구 검사(check.py), 판정 코드는 동결 문턱 그대로 |
| NFR4 재현성 | U1, U2, U4 | `run_meta.json`, 커밋 해시, 어댑터 해시 |
| NFR5 자원 한도 | U1, U2, U4 | 첫 줄기 CPU 15분, GPU 시간 추정 |
| NFR6 결과 보존 | 전부 | 실패 실행 표시·보존, 어댑터 위치·해시 기록 |
| NFR7 보안 | U4, U5 | 키는 `.env`만, 공개 전 점검 |
| NFR8 검사 통과 | 전부 | 병합 전 check.py·unittest·Black·Ruff |
| NFR9 형식 오류율 | U4, U5 | 형식 오류 표시(U4)와 비율 보고(U5) |

## 단위 안 구현 순서

모든 단위 공통(team.md 관례를 옮긴 것, 단위 사이 순서 추천 아님): (1) 그 단위가 만드는 가짜 결과 구멍의 검사 → (2) 파일 형식·설정 → (3) 부품 코드 → (4) 나머지 검사 → (5) `python scripts/...` 진입점과 병합 전 검사.

## 확인

- 27개 하위 요구(FR1.1~FR8.1)가 모두 한 단위 이상에 연결됨.
- 단위마다 행이 있음: U1(FR1.4, FR7.1), U2(8행), U3(8행), U4(10행), U5(9행).
