# 신뢰성·재현성 요구사항 — U1 첫 줄기 (u1-skeleton)

> 입력: `inception/requirements-analysis/requirements.md`(NFR2, NFR4, NFR6, NFR8), team.md Deployment·Testing Posture.
> 서비스가 아니므로 가용성(SLA) 목표는 없다. 여기서 신뢰성은 **같은 입력이면 같은 결과가 나오고, 실패해도 기록이 남는가**를 뜻한다.
> 기능 설계 파일(`functional-spec.md`, `rules.md`)은 이 Unit에 없다. 요구사항·작업 단위 문서에서 직접 끌어왔다.

| ID | 요구사항 | 통과 기준 |
|---|---|---|
| NFR4.1 | `run_meta.json` 필수 항목 | 실행마다 `experiments/skeleton-<YYYYMMDD-HHMM>/run_meta.json`에 다음을 쓴다: git 커밋 해시와 미커밋 변경 여부, Python·torch·transformers·peft 버전, 장치(CPU/GPU 이름), 모델 이름·리비전, 설정 파일 해시, 세계 표 해시, 사용한 시드, 시작·끝 시각, 단계별 시간, `download_seconds`, 최대 메모리, 결과 상태 `status`(`ok`/`failed`)와 별도의 참/거짓 칸 `over_budget`(900초 초과 여부, 참이면 첫 줄기 성공 조건 실패), 판단 모델 이름·리비전, 채점 규칙 이름(NFR9.3). |
| NFR4.2 | 같은 설정이면 같은 결과 | 모든 난수(Python, numpy, torch)는 설정의 시드에서 시작한다. 같은 커밋·같은 설정으로 두 번 돌리면 과제·분할·사례 목록 파일의 해시가 같다. 학습 손실·예측 값은 CPU에서도 작은 차이가 날 수 있으므로 비교 대상이 아니다. |
| NFR6.1 | 실패도 지우지 않는다 | 어느 단계에서 실패해도 그 실행 폴더와 지금까지의 출력을 남기고, `run_meta.json`에 실패 단계·오류 메시지·상태 `failed`를 쓴다. |
| NFR6.2 | 결과물 보관 구분 | 작은 결과(세계 표, 과제, 판정표, `run_meta.json`, 로그)는 git에 넣는다. LoRA 어댑터 파일은 git 밖에 두고, 위치와 sha256 해시를 git에 들어가는 기록 파일에 쓴다. `.gitignore`를 이 구분에 맞게 고친다(2026-11-05 현재 어댑터 구분 없음). |
| NFR6.3 | 덮어쓰지 않는다 | 실행 폴더 이름에 시각을 넣어, 다시 돌려도 이전 실행을 덮어쓰지 않는다. |
| NFR2.1 | 비교 형식은 노이즈와 함께 | 첫 줄기 판정표도 본 실행과 같은 칸(차이, CI 하한·상한, 시드 수)을 가진다. 첫 줄기 숫자는 의미를 두지 않지만, 칸이 비어 있으면 실패다. |
| NFR8.1 | 병합 전 검사 | `python scripts/check.py`, `python -m unittest discover -s tests`, Black 형식 검사, Ruff 검사가 모두 통과해야 U1을 `main`에 합친다. Black·Ruff 설정은 `pyproject.toml`에 둔다. |
| NFR8.2 | 구멍마다 검사 | U1이 맡은 구멍 4개(보안 문서 NFR1.1~1.4)마다 검사가 하나 이상 있다. |
| NFR6.4 | 오류 처리 경계 | 파일 읽기·쓰기, 모델 다운로드·로드에서 생기는 오류는 숨기지 않고 단계 이름과 함께 기록하고 멈춘다. 모델 다운로드 실패는 다시 시도할 수 있는 오류로, 구멍 검사 실패는 바로 멈추는 오류로 다룬다. |

## Sources

- Initial description: `aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md` NFR2, NFR4, NFR6, NFR8, FR1.4
- team.md Deployment(결과물 보관, 되돌리기), Testing Posture(병합 전 명령)
- phases/construction.md Error Handling
- 2026-11-05 직접 확인: `.gitignore`에 `*.pt`만 있고 어댑터 구분 없음

## Assumptions & Open Questions

- [assumption] 어댑터 git 밖 보관 위치는 첫 줄기에서는 로컬 폴더(git 무시)로 충분하다. Drive 보관은 GPU 본 실행(U4)부터다.
