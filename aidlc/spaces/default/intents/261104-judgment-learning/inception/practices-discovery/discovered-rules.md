# 발견한 강한 규칙

> 연구 책임자가 이미 직접 말한 강한 제약 가운데, 면담 Q10에서 C(가장 중요한 것만)로 고른 다섯 개만 남겼다.
> 나머지 강한 규칙(커밋은 요청 시에만, 키는 `.env`만, CPU 15분, audit 추가만 등)은 이미 `project.md`에 문장으로 있으므로 여기에 다시 올리지 않는다.

## Mandated

- ALWAYS 연구 책임자가 동결한 판정 문턱은 실행 전에 고정하고, 결과를 본 뒤에 바꾸지 않는다(바꾸려면 연구 책임자의 승인이 필요하다). — 출처: `project.md` > Testing Posture·Decided(사용자 확정 2026-11-04, 요청 2026-11-05), `CLAUDE.md` "연구 원칙", 면담 Q10

## Forbidden

- NEVER 판단 모델의 프롬프트나 보상에 방향 판단 단계·문턱·원리를 넣는다(1순위 원칙). — 출처: `project.md` > Way of Working(사용자 확정 2026-11-04), `CLAUDE.md` "1순위 원칙", 면담 Q10
- NEVER 긴 예산 결과나 정답이 과제 입력에 새어 들어가게 한다. — 출처: `aidlc-docs/construction/plan.md` "가짜 결과가 나올 구멍" 1번, 면담 Q10
- NEVER 모델이 스스로 보고한 숫자나 자기 생성 라벨을 정답으로 쓴다. — 출처: `project.md` > Way of Working(정직성, 사용자 요청 2026-11-04~05), `CLAUDE.md` "연구 원칙", 면담 Q10
- NEVER 결과를 골라서 보고하거나 빼고 보고한다(실패한 실행도 포함해 보고한다). — 출처: `project.md` > Way of Working(정직성), `CLAUDE.md` "연구 원칙", 면담 Q10
