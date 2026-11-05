# RSI 연구 맥락 — 2026-11-05

이 파일은 사용자 관리 공유 지식이다. 생성된 workflow 상태·단계 승인·Unit 완료 기록이 아니다.

## 실제 사용자 요청

"이제 aidlc 너가 알아서 다 넣어줘 sound haptic 폴더 잘 참고하면서, 방향 괜찮은거같아" (2026-11-05).
이후 "내가 직접 승인하고 질문 하는 단계 전까지 알아서 다 해놔". 승인·질문 답은 사람이 직접 한다.

## 무엇을 하는 프로젝트인가

연구 프로젝트(아잉 시니어, 11/20 판정표 필수, 12/15 발표). 주장 하나·실험 하나:
같은 실험 경험을 **맥락에 넣는 것(B)** 과 같은 경험으로 **LoRA 학습한 것(C)** 중, 처음 보는 손잡이 종류에서
"계속/전환" 판단을 누가 더 잘하나. 정답은 긴 예산 실제 결과의 다중 시드 평균.

## 원본 위치 (원본이 우선)

- 동결 요구사항·판정 기준: `aidlc-docs/inception/01-requirements.md`
- 근거 사슬(맨 끝 "확정본"): `aidlc-docs/inception/02-bottleneck-chain.md`
- 관련 연구: `aidlc-docs/inception/03-related-work.md`
- 작업 단위 U0~U6: `aidlc-docs/construction/plan.md`
- 연구 예측·결과 기록(추가만): `aidlc-docs/audit.md`
- 정리본: `reports/RSI_논리사슬.html`, `reports/RSI_상세정리.html`

`knowledge/documents/`의 같은 이름 파일은 2026-11-05 시점 사본이다. 원본과 다르면 원본을 따르고 `knowledge sync`로 다시 맞춘다.

## 지켜야 할 경계

- 1순위 원칙: 판단 모델 프롬프트·보상에 방향 판단 단계·문턱·원리를 넣지 않는다(`scripts/check.py`가 `prompts/`를 검사).
- 판정 문턱은 실행 전에 고정돼 있다. 바꾸려면 사람 승인.
- 이 문서는 공식 단계 승인 기록이 아니다. 공식 단계 상태는 AI-DLC 기록만 따른다.
