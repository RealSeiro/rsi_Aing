## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-11-05T06:08:07Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | rsi/judge/predict.py > CHOICE_LINE, parse_output; experiments/skeleton-20261105-1458/verdict_table.md > 형식 오류 | A와 B는 형식 오류율이 100%(6/6)이고 C는 0%다. 형식 오류는 정확도에서 "오답"으로 세므로(rsi/evaluate/verdict.py > twin_outcome), 본 실행에서 이 구조가 그대로면 C − B 차이가 판단 능력이 아니라 "출력 형식을 배웠는가"를 재게 된다. 판정 문턱(5%p)보다 큰 차이가 형식 학습만으로 생길 수 있다. 첫 줄기 숫자에는 의미를 두지 않으므로 지금은 차단 사유가 아니지만, 이 상태로 U4에 들어가면 판정이 오염될 수 있다. | U4 시작 전에 연구 책임자가 정한다. 형식 안내나 파서 허용 범위를 바꿀지(바꿀 때 1순위 원칙 점검), 또는 형식 오류를 뺀 정확도를 보조 지표로 함께 보고할지 정한다. 결과를 본 뒤 파서를 바꾸는 것이므로 판정 전에 사람 승인과 audit 기록을 남긴다. | New |
| R-02 | Major | rsi/judge/prompt.py > answer_text; rsi/judge/train.py > build_training_examples; code-summary.md > 계획과 다른 점("확신 칸을 1.0으로 고정") | C 학습 목표의 `confidence`가 모든 사례에서 1.0으로 고정된다. 이는 실제로 잰 값이 아닌 상수 라벨이다. FR5.1은 "라벨은 실제로 잰 결과뿐"이라 하고 FR4.5·FR6.3의 브라이어 점수는 확신을 쓴다. 실제 실행에서 C가 12개 과제 모두 `continue`로 답한 모드 붕괴와 겹쳐 있는데 원인은 미확인이다(사례 9개·30스텝일 수도, 상수 확신일 수도 있다). | U4에서 확신 라벨을 실제 측정값(예: 시드별 T에서 이긴 비율)으로 정의하거나, 확신을 학습 목표에서 빼고 FR 문서에 그 결정을 기록한다. 모드 붕괴 원인은 U4 전에 한 번 따로 확인한다. | New |
| R-03 | Minor | scripts/check.py > FORBIDDEN_PROMPT_PATTERNS; prompts/judge_v1.txt | 프롬프트 파일은 직접 읽어 확인했고 설정 값, P 결과, 예산, 출력 형식 안내만 있어 방향 판단 규칙은 없다. 그러나 자동 검사의 금지 패턴이 거의 한국어(`문턱`, `의심하라` 등)이고 영어는 `threshold`, `doubt`, `trust the` 정도뿐이다. 영어 프롬프트에 "lower loss is better"나 "prefer X when ..." 같은 문장이 들어와도 `check.py`는 통과한다. | 영어 방향 판단 표현(prefer, better, should, if ... then 등)을 패턴에 추가하거나, 프롬프트 변경 시 사람이 직접 읽는 점검을 절차에 둔다. | New |
| R-04 | Minor | rsi/integrity/answer_leak.py > check, find_answer_leaks | 누출 검사는 `train_inputs`와 `eval_inputs`만 훑는다. B가 맥락에 넣는 `case_list.json`의 `cases`(정답 포함)와 프롬프트에 최종 조립된 텍스트는 훑지 않는다. 같은 자리수에서 P 값과 일치하는 숫자는 통과시키는 예외도 있어, T와 P가 우연히 같은 자리수로 일치하는 경우 누출을 놓칠 수 있다(요약 3번에 근거와 함께 기록돼 있음). | U4에서 사례 목록의 평가 쌍 포함 여부와 최종 프롬프트 텍스트도 검사 범위에 넣는다. 예외 규칙으로 놓칠 확률은 문서에 한 줄 남긴다. | New |
| R-05 | Minor | rsi/integrity/sealed_seeds.py > find_sealed_key_references | 봉인 정적 검사는 글자 `sealed_seeds`만 찾는다. 파일 안에 이미 적혀 있다시피 이름을 쪼개 만드는 우회는 못 잡는다. `rsi/` 밖(`scripts/`)은 검사 대상이 아니다. | 허용 범위 밖 읽기는 `scripts/`까지 확장하고, 우회 가능성은 한계로 계속 명시한다. | New |
| R-06 | Minor | experiments/skeleton-20261105-1458/run_meta.json > git_dirty; aidlc-docs/audit.md > ITER-12 | 이 실행은 `git_dirty: true`로 커밋 8414b2e 위에서 돌았다. 같은 커밋만으로는 재현할 수 없다(요약에 우려 3으로 정직하게 기록됨). 또 ITER-12 "예측"은 실행 뒤에 적었고 숫자 예측은 따로 없다고 항목에 명시했다. 연구 원칙의 "예측 → 실제 → 차이" 순서는 이번에는 지켜지지 못했다. | 연구 책임자가 병합·커밋한 뒤 같은 설정으로 한 번 더 돌려 해시를 고정한다. 다음 실행부터 실행 전에 숫자 예측을 audit.md에 먼저 추가한다. | New |

### 검증한 항목(발견 없음)

- 구멍 검사 4종은 심은 결함을 실제로 잡는다. 정답 누출은 T 평균·개별 시드 값·필드 이름 3종을, 쌍 겹침은 같은 쌍·빠진 종류가 학습에 섞임·쌍둥이 순서 바뀜을, 봉인은 학습에 쓴 봉인 조합·공개 분할의 봉인 값·허용 밖 코드 참조를, 같은 사례는 다른 해시·변조된 해시·기록 없음을 각각 테스트가 검사한다.
- 정답은 `rsi/tasks/builder.py`의 `_measured_values`와 `_better`에서 세계 표 T 시드 평균으로만 나오고, `rsi/judge/train.py`의 학습 라벨은 `TaskAnswer`에서만 읽는다(사례 목록의 answer는 쓰지 않음). 모델이 보고한 숫자는 정답으로 쓰이지 않는다. 단 위의 확신 상수는 예외다.
- `rsi/evaluate/verdict.py`의 문턱(`REVERSE_MAX_DIFF=-0.02`, `SUPPORT_MIN_DIFF=0.05`, `REFUTE_MAX_ABS_DIFF=0.02`)과 판정 순서(역방향, 지지, 반박, 약한 효과)는 요구사항 FR6.2의 1~4번과 정확히 같고, FR6.2 수락 기준의 두 사례(−3%p는 역방향, +6%p인데 기준선 ② 하한 ≤ 0이면 반박)도 `tests/test_verdict.py`가 확인한다. `aidlc-docs/inception/01-requirements.md`에 "역방향" 줄을 더한 것은 요구사항 NFR3("코드 생성 전에 동결 문서에도 반영한다")가 요구한 변경이며 다른 문턱 문구는 그대로다(git diff로 확인).
- `aidlc-docs/audit.md`는 git diff상 순수 추가(ITER-12)이며 기존 줄 변경이 없다.
- `code-summary.md`의 실행 결과 서술(A·B 형식 오류 6/6, C 0/6이고 모두 `continue`, 판정 `refute`, 126초)은 실제 `check_report.json`·`run_meta.json`·audit 항목과 일치하며 문제점을 숨기지 않고 "남은 우려"로 공개했다. `source-manifest.json`의 경로는 모두 이 단위와 관련 있고 무관한 경로는 없다.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `.venv/Scripts/python -m unittest tests.test_integrity_core ... tests.test_check -v` | `Ran 67 tests in 2.150s` / `OK` | 요약의 67개와 같다. 구멍 4종마다 심은 결함을 잡는 테스트가 있고 항상 통과하는 테스트는 보이지 않는다. |
| `.venv/Scripts/python scripts/check.py` | `검사 끝: 링크 0개, 프롬프트 파일 1개, 문제 0개` | 동결 문구(역방향 포함), 프롬프트 패턴, audit 추가 전용 검사를 통과한다. 다만 프롬프트 패턴이 영어에는 약하다(위 Minor). |

### Summary

첫 줄기는 요구된 구성(구멍 검사 4종, 동결 문턱, 실측 정답, 추가 전용 audit)을 근거 있게 구현했고 67개 검사와 `check.py`가 통과한다. 승인 전에 연구 책임자가 봐야 할 것은 A·B 형식 오류 100%가 C − B 비교를 오염시킬 수 있다는 점과 C 학습의 확신 라벨이 상수 1.0이라는 점이며, 둘 다 U4 시작 전에 정할 일이다.
