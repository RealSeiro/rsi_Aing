# 성능 요구사항 — U1 첫 줄기 (u1-skeleton)

> 입력: `inception/requirements-analysis/requirements.md`(FR7.1, NFR5, NFR9), `inception/units-generation/unit-of-work.md`(U1 설명·구현 메모), team.md Walking Skeleton.
> 이 Unit의 기능 설계 파일(`construction/u1-skeleton/functional-design/functional-spec.md`, `rules.md`)은 이번 흐름에서 만들어지지 않았다. 없는 내용을 지어내지 않고, 요구사항과 작업 단위 문서에서 직접 끌어왔다.
> 첫 줄기의 숫자에는 의미를 두지 않는다. 여기 목표는 "조각이 이어지고 한도 안에 끝나는가"만 잰다.

| ID | 요구사항 | 목표(측정 가능) | 재는 법 |
|---|---|---|---|
| NFR5.1 | CPU 첫 줄기 전체 시간 | `python scripts/skeleton.py` 한 번(판단 모델 하나)이 **15분(900초) 이하**로 끝난다. 모델 다운로드 시간은 포함하지 않는다(미리 받아 둔 상태에서 잼). | 스크립트가 시작·끝 시각과 단계별 걸린 시간을 `run_meta.json`에 쓴다. 900초를 넘으면 실행은 끝까지 가되 `run_meta.json`에 `over_budget: true`(참/거짓 칸 하나)로 남기고, 첫 줄기 성공 조건 실패로 본다. |
| NFR5.11 | 판단 모델 크기 비교(질문 Q3 B) | 같은 첫 줄기를 0.5B와 1.5B(`Qwen/Qwen2.5-1.5B-Instruct`)로 **각각 한 번씩** 돌린다. 실행마다 따로 15분 한도를 적용한다. 1.5B 실행 시간·메모리는 요구사항 Q4(C)의 "첫 줄기에서 속도를 재 본 뒤 크기를 정한다"의 근거로 기록한다. | 두 실행 폴더의 `run_meta.json`. 1.5B가 15분을 넘으면 숨기지 않고 `over_budget: true`로 남긴다. |
| NFR5.2 | 단계별 시간 배분 상한(안내값) | 세계 표 ≤ 4분, 과제 생성 ≤ 1분, LoRA 학습(C) ≤ 6분, 추론(A·B·C) ≤ 3분, 판정 ≤ 1분. 합계 15분. | 단계별 시간 기록. 안내값을 넘은 단계는 경고로만 표시(실패 아님). 합계 한도(NFR5.1)만 실패 기준이다. |
| NFR5.3 | 모델 다운로드 시간 분리 | 모델이 로컬 캐시에 없으면 첫 줄기 시간 측정을 시작하기 **전에** 따로 받고, 그 시간은 `run_meta.json`의 `download_seconds`로 따로 적는다. | 다운로드 단계와 실행 단계를 나눠 기록. |
| NFR5.4 | 메모리 | 최대 메모리(RSS) **12GB 이하**. 이 컴퓨터는 RAM 약 31GB, 논리 CPU 24개. | `run_meta.json`에 최대 메모리 기록. |
| NFR5.5 | 학습 규모 상한 | 첫 줄기 LoRA는 아주 작은 모델(Qwen 계열 0.5B) + 짧은 스텝(수십 스텝 이하)으로 **실제 학습**한다. 가짜 예측기는 쓰지 않는다. | 어댑터 파일과 학습 손실 기록이 실제로 생기는지 확인. |
| NFR9.1 | 형식 오류율 기록 | 첫 줄기에서는 형식 오류율을 **세어서 기록만** 한다. 5% 미만 문턱(NFR9)은 본 실행(U4·U5)에 적용한다. 형식 오류의 정의는 NFR9.3의 채점 규칙을 따른다. | 판정표 모양 파일에 조건별 형식 오류 개수·비율 칸이 있다. |
| NFR9.3 | 같은 채점 규칙(질문 Q1 A) | A·B·C 모두 같은 규칙으로 읽는다: 답의 첫 줄이 `continue`/`switch`이거나 `choice: continue|switch`이면 그 선택으로 읽는다. 선택을 읽을 수 없을 때만 형식 오류다. 확신은 `confidence:` 줄(0~1)이 있을 때만 읽고, 없으면 "확신 없음"으로 따로 센다(정확도에는 영향 없음, 브라이어 점수에서만 빠짐). 프롬프트는 바꾸지 않는다. 이 규칙은 본 실행 전에 정하고 `aidlc-docs/audit.md`에 실행 전 기록한다. | 첫 실행의 실제 답(`continue\nconfidence: 0.9`, `continue`, `choice: continue\nconfidence: 1.0`)이 모두 같은 선택으로 읽히는 검사. |

## Sources

- Initial description: `aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md` FR7.1, NFR5, NFR9
- `inception/units-generation/unit-of-work.md` U1 구현 메모("로컬 CPU 합계 15분 이하", "다운로드는 넣지 않고 따로 잰다")
- team.md Walking Skeleton, project.md Way of Working(로컬 CPU 15분)
- 이 컴퓨터 사양: 2026-11-05 직접 확인(RAM 31.4GB, 논리 CPU 24)

## Assumptions & Open Questions

- [assumption] 단계별 배분(NFR5.2)은 안내값이다. 실제 첫 실행 뒤 숫자를 보고 코드 계획에서 조정할 수 있으나, 합계 15분 한도는 바꾸지 않는다.
- [assumption] 메모리 상한 12GB는 0.5B 모델 fp32 학습(가중치 약 2GB + 옵티마이저·활성값)을 여유 있게 덮는 값이다.
