# 관찰 요구사항 — U1 첫 줄기 (u1-skeleton)

> 입력: `inception/requirements-analysis/requirements.md`(FR7.1, NFR4, NFR6, NFR9), team.md Deployment(GPU 스모크 검사).
> 대시보드·경보는 두지 않는다. 연구 책임자가 실행 폴더 하나만 열어 보면 **무엇이 돌았고 어디서 멈췄는지** 알 수 있어야 한다.
> 기능 설계 파일(`functional-spec.md`, `rules.md`)은 이 Unit에 없다. 요구사항·작업 단위 문서에서 직접 끌어왔다.

| ID | 요구사항 | 통과 기준 |
|---|---|---|
| NFR4.4 | 단계 로그 | 단계(세계 표 → 과제 → 구멍 검사 → A/B/C 예측 → C 학습 → 판정)마다 시작·끝·걸린 시간·결과를 한 줄씩 화면과 실행 폴더의 `log.txt`에 남긴다. |
| NFR4.5 | 구멍 검사 보고 | IntegrityChecker가 구멍별 통과/실패와 이유를 `check_report.json`으로 실행 폴더에 쓴다. |
| NFR4.6 | 판정표 모양 결과 | 실행 폴더에 판정표 모양 파일(조건별 정확도, C − B, CI 하한·상한, 기준선 비교, 형식 오류 수·비율, 판정 칸)이 생긴다. |
| NFR4.7 | 학습 기록 | C 학습의 스텝별 손실과 어댑터 해시를 실행 폴더에 남긴다. |
| NFR4.8 | 판단 진단 칸(u1-purpose P4) | 판정표에 조건(A·B·C)별 "계속" 비율, 서로 다른 답(선택, 확신) 수, 확신 없음 수를 적는다. 한 조건의 답이 모든 과제에서 같으면 "입력과 무관한 답"으로 표시한다. 판정 문턱·판정 순서는 바꾸지 않는다(진단일 뿐). |
| NFR4.9 | 천장 효과 진단 칸(u1-purpose P5, plan 구멍 3) | 판정표에 헷갈리는 과제 비율(P 평균이 낮은 쪽과 T 정답이 어긋나는 평가 과제 비율)과, 그 부분집합에서의 조건별 정확도를 적는다. 부분집합이 비면 "없음"으로 적는다. 조정(P/T 변경)은 하지 않는다 — FR1.5대로 U2·U3에서 사람 승인 뒤. |
| NFR4.10 | 모델 비교 요약(질문 Q3 B) | 0.5B와 1.5B 첫 줄기 결과를 한 표(시간, 메모리, 조건별 형식 오류·"계속" 비율·서로 다른 답 수)로 나란히 남긴다. |
| NFR9.2 | 형식 오류 표시 | 형식 오류 예측은 지우지 않고 표시해 남기고, 판정표에 개수를 적는다. |
| NFR6.5 | 성공 판단 | 첫 줄기 성공 = (1) 종료 코드 0, (2) `run_meta.json` 상태 `ok`, (3) 판정표 모양 파일의 칸이 모두 채워짐, (4) 전체 시간 900초 이하. 하나라도 어긋나면 실패로 남긴다. |

## Sources

- Initial description: `aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md` FR7.1 수락 기준, NFR4, NFR6, NFR9
- team.md Deployment(GPU 실행 성공 기준 4가지 — 첫 줄기용으로 줄인 판)
- `inception/units-generation/unit-of-work.md` U1 설명

## Assumptions & Open Questions

None.
