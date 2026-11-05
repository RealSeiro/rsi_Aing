# 부품 목록 (도메인 설계)

> 입력: 요구사항(`inception/requirements-analysis/requirements.md`, FR1~FR8·NFR1~NFR9), 관례(`inception/practices-discovery/team-practices.md`), 이 단계 질문(Q1 단계별 스크립트 + 파일 연결, Q2 천장 효과는 GPU 첫 묶음으로).
> 부품 = 우리가 직접 쓰는 코드 덩어리. Colab/Kaggle GPU, Google Drive, Hugging Face 모델, Claude API는 부품이 아니라 바깥 의존성이다.
> 모든 부품 사이의 주고받기는 **파일**(parquet 표, JSON 목록·결과)로만 한다(Q1). 그래서 "호출"은 "앞 부품이 쓴 파일을 읽는다"는 뜻이고 형식은 `sync`로 적었다.

```yaml
components:
  - name: WorldSpec
    summary: 손잡이 종류 6개와 변형들의 설정 값 정의
    behaviour: >
      기준 설정 하나와, 기준에서 손잡이 하나만 바꾼 변형들을 설정 값으로만 정의한다(손잡이의 성질 설명 금지, 1순위 원칙).
      종류당 변형 수는 연구 책임자가 검정력 보고서를 보고 승인한 설정 파일(world_size.json, 승인자·승인 시각 포함)에서만 읽는다.
      PowerSimulator의 결과를 직접 읽지 않는다(순환 없음). 정의가 바뀌면 설정 해시가 바뀐다.
    responsibilities:
      - 손잡이 종류·변형 목록과 설정 해시
    depends_on: []
    dependents:
      - component: WorldRunner
        interaction: 학습할 설정 목록을 읽는다
      - component: PowerSimulator
        interaction: 종류·변형 구조를 읽어 가짜 세계를 만든다
      - component: TaskBuilder
        interaction: 손잡이 종류로 접힘과 가까운 시험 분할을 만든다
    entities:
      - name: KnobVariant
        identifier: config_id
        attributes: [knob_type, value, is_base, spec_hash]
      - name: WorldSize
        identifier: world_size_id
        attributes: [variants_per_knob, approved_by, approved_at, power_report_ref]

  - name: WorldRunner
    summary: 작은 문자 GPT를 설정 × 시드 8 × 예산(P, T)으로 학습해 세계 표를 만든다
    behaviour: >
      고정 스텝(P=300, T=1200 시작값)으로 학습하고 val 손실·스텝 수·시드·상태를 행으로 쓴다.
      이미 끝난 행은 건너뛴다(이어 달리기). 실패한 실행은 지우지 않고 status=failed로 남긴다.
      실행마다 run_meta(커밋 해시, GPU, torch 버전, 표 해시)를 쓴다. "첫 묶음"(손잡이 종류 하나)만 따로 돌릴 수 있다.
    responsibilities:
      - 세계 표(parquet) 생성과 이어 달리기
      - 실행 기록 run_meta
    depends_on:
      - component: WorldSpec
        interaction: 학습할 설정 목록
        style: sync
    dependents:
      - component: TaskBuilder
        interaction: 세계 표를 읽어 과제와 정답을 만든다
      - component: RunOrchestrator
        interaction: 세계 표 생성 단계를 실행시킨다
    external_dependencies:
      - name: Colab/Kaggle T4 GPU
        kind: other
        purpose: 본 실행 학습
      - name: PyTorch
        kind: other
        purpose: 작은 문자 GPT 학습
    entities:
      - name: RunRecord
        identifier: run_id
        attributes: [config_id, seed, budget, steps, val_loss, status]
        references:
          - entity: KnobVariant
            owned_by: WorldSpec
            relationship: 각 실행은 설정 하나를 학습한 결과다
      - name: RunMeta
        identifier: run_meta_id
        attributes: [commit_hash, gpu, torch_version, table_hash, started_at]

  - name: PowerSimulator
    summary: 실행 전에 세계 크기별 "지지가 나올 확률"을 계산
    behaviour: >
      파일럿 노이즈(약 0.03 bpc)로 가짜 세계를 만들어, 종류당 변형 수만 바꿔 가며 지지 조건 전체(FR6.2)를 만족할 확률을 잰다.
      가정(B = 기준선 ②, C = B + 5%p, 답 갈림 20%·30%)을 함께 기록한다. 80% 이상이 되는 가장 작은 크기와 GPU 시간 추정을 낸다.
      추정 시간이 30시간을 넘으면 자동으로 줄이지 않고 사람에게 묻도록 결과에 표시한다.
      종류 구조(손잡이 종류 수, 후보 변형 수 범위)만 입력으로 받고 결과는 보고서 파일로만 낸다. 세계 크기 설정 파일은 쓰지 않는다.
      보고서 요약을 연구 기록 aidlc-docs/audit.md에 추가하는 일은 RunOrchestrator가 세계 표 실행 전에 한다(FR2.3).
    responsibilities:
      - 검정력 표, 추천 세계 크기, GPU 시간 추정
    depends_on:
      - component: WorldSpec
        interaction: 손잡이 종류 구조
        style: sync
    dependents: []
    entities:
      - name: PowerReport
        identifier: report_id
        attributes: [variants_per_knob, support_probability, assumptions, gpu_hours_estimate, needs_human_decision]

  - name: TaskBuilder
    summary: 세계 표에서 과제·정답·분할·사례 목록을 만든다
    behaviour: >
      설정 쌍마다 P 결과 2~3개를 시드에서 뽑아 과제를 만들고 정답은 T 시드 평균으로 정한다.
      먼 시험 6접힘과 가까운 시험 분할 1개(종류마다 변형 하나, 시드 고정)를 실행 전에 파일로 기록한다.
      평가용 시드 조합을 봉인하고, X·Y 순서를 바꾼 쌍둥이 과제를 만든다.
      판단 모델의 맥락 한도에 맞춰 B에 넣을 사례 ID 목록(접힘별·가까운 시험별)을 만들고 해시를 남긴다(B와 C가 같은 사례를 쓰게 하는 단일 출처).
      목록 종류(kind): primary(작은 모델 B와 C 주 비교용), full(전체 사례 — 보조 C 어댑터용, B 맥락보다 사례가 많을 때만), claude(Claude B용 별도 목록).
      GPU 첫 묶음으로 헷갈리는 과제 비율을 재서 10% 미만이면 조정안을 사람 승인 대기로 표시한다(Q2).
      과제 입력에는 T 결과나 정답이 절대 들어가지 않는다.
      파일 분리와 읽기 범위: 과제 입력(TaskInput, 정답 없음)·정답(TaskAnswer)·봉인 시드 목록(SealedSeeds)을 서로 다른 파일로 쓴다.
      JudgeTrainer는 학습 역할의 TaskInput과 TaskAnswer만, Predictor는 평가 역할의 TaskInput만, Evaluator만 평가 역할의 TaskAnswer를 읽는다.
      SealedSeeds는 TaskBuilder와 IntegrityChecker만 읽는다. 공개 분할 정보(Split)에는 봉인 시드가 들어가지 않는다.
    responsibilities:
      - 과제·정답·쌍둥이 과제
      - 먼 시험 접힘·가까운 시험 분할·봉인 시드
      - B/C 공용 사례 ID 목록
      - 천장 효과 점검
    depends_on:
      - component: WorldSpec
        interaction: 손잡이 종류로 분할
        style: sync
      - component: WorldRunner
        interaction: 세계 표 읽기
        style: sync
    dependents:
      - component: JudgeTrainer
        interaction: 학습 역할의 TaskInput·TaskAnswer와 사례 ID 목록만 읽는다
      - component: Predictor
        interaction: 평가 역할의 TaskInput과 사례 목록만 읽는다(정답 파일은 읽지 않음)
      - component: Evaluator
        interaction: 평가 역할의 TaskAnswer와 분할 정보를 읽는다
      - component: IntegrityChecker
        interaction: 누출·겹침·봉인 검사 대상
      - component: RunOrchestrator
        interaction: 과제 생성 단계를 실행시킨다
    entities:
      - name: TaskInput
        identifier: task_id
        attributes: [x_config, y_config, p_results, twin_id, split_id, role]
        references:
          - entity: RunRecord
            owned_by: WorldRunner
            relationship: 과제의 P 결과는 세계 표의 짧은 예산 실행들에서 나온다
      - name: TaskAnswer
        identifier: answer_id
        attributes: [task_id, answer, split_id, role]
        references:
          - entity: RunRecord
            owned_by: WorldRunner
            relationship: 정답은 세계 표의 긴 예산 실행 시드 평균에서 나온다
      - name: Split
        identifier: split_id
        attributes: [kind, held_out, train_seed_combos, split_seed]
      - name: SealedSeeds
        identifier: sealed_id
        attributes: [split_id, eval_seed_combos, file_hash]
      - name: CaseList
        identifier: case_list_id
        attributes: [split_id, kind, model, task_ids, token_count, list_hash]
      - name: CeilingReport
        identifier: ceiling_id
        attributes: [first_batch_knob, confusing_ratio, needs_human_decision]

  - name: JudgeTrainer
    summary: 조건 C — 사례 목록으로 LoRA 지도학습
    behaviour: >
      분할마다 CaseList와 같은 사례(입력 → 실제 정답 + 확신)로 LoRA를 시드 3개로 학습한다(먼 시험 18 + 가까운 시험 3 = 21개).
      라벨은 실제로 잰 결과뿐이다. 학습 로그에 사례 목록 해시를 남긴다. 끝난 어댑터는 다시 학습하지 않는다.
      어댑터 파일은 git 밖(Drive)에 두고 위치와 해시를 기록한다.
    responsibilities:
      - LoRA 어댑터 학습과 기록
    depends_on:
      - component: TaskBuilder
        interaction: 학습 과제와 사례 목록
        style: sync
    dependents:
      - component: Predictor
        interaction: C 추론에 어댑터를 쓴다
      - component: IntegrityChecker
        interaction: 사례 목록 해시 일치 검사
      - component: RunOrchestrator
        interaction: C 학습 단계를 실행시킨다
    external_dependencies:
      - name: Hugging Face Qwen 모델 (0.5B·1.5B·3B)
        kind: third-party-api
        purpose: 판단 모델 가중치
      - name: transformers + peft
        kind: other
        purpose: LoRA 학습
      - name: Google Drive
        kind: object-store
        purpose: 어댑터 보관
    entities:
      - name: Adapter
        identifier: adapter_id
        attributes: [split_id, kind, lora_seed, model, case_list_hash, location, file_hash, status]
        references:
          - entity: CaseList
            owned_by: TaskBuilder
            relationship: 어댑터 하나는 사례 목록 하나로 학습한다

  - name: Predictor
    summary: 조건 A·B·C·Claude B와 기준선의 답을 낸다
    behaviour: >
      같은 프롬프트 틀(설정 값 + P 결과 + 출력 형식)만 쓰고 방향 판단 단계·문턱·원리를 넣지 않는다(프롬프트 파일은 prompts/에 두어 check.py가 검사).
      B는 사례 목록을 맥락에 넣고 예시 순서 3가지로 3회 돌린다. C는 어댑터로, Claude B는 Sonnet 5.5로 같은 사례를 넣어 돌리고 비용을 기록한다.
      쌍둥이 과제의 두 답을 함께 저장한다. 형식 오류는 지우지 않고 표시한다. 기준선 ①·②는 계산으로 낸다.
      B·Claude B 예측마다 실제로 맥락에 들어간 사례 ID의 해시(context_case_hash)를, C 예측마다 쓴 어댑터를 기록한다.
      Claude B는 claude 목록을 쓰며, 주 비교(B와 C)는 같은 작은 모델의 primary 목록끼리 한다.
    responsibilities:
      - 프롬프트 틀
      - 조건별 예측 결과와 비용
    depends_on:
      - component: TaskBuilder
        interaction: 평가 과제와 B 사례 목록
        style: sync
      - component: JudgeTrainer
        interaction: C 어댑터
        style: sync
    dependents:
      - component: Evaluator
        interaction: 예측을 채점한다
      - component: IntegrityChecker
        interaction: 프롬프트·입력 검사
      - component: RunOrchestrator
        interaction: 예측 단계를 실행시킨다
    external_dependencies:
      - name: Claude API (Sonnet 5.5)
        kind: third-party-api
        purpose: 참고 조건 Claude B
      - name: Hugging Face Qwen 모델
        kind: third-party-api
        purpose: A·B·C 추론
    entities:
      - name: PromptTemplate
        identifier: template_id
        attributes: [path, version, file_hash]
      - name: Prediction
        identifier: prediction_id
        attributes: [task_id, condition, repeat, order, choice, confidence, format_ok, cost_usd, case_list_id, context_case_hash, adapter_id]
        references:
          - entity: TaskInput
            owned_by: TaskBuilder
            relationship: 예측 하나는 과제 입력 하나에 대한 답이다
          - entity: CaseList
            owned_by: TaskBuilder
            relationship: B·Claude B 예측은 사례 목록 하나를 맥락에 넣는다
          - entity: Adapter
            owned_by: JudgeTrainer
            relationship: C 예측은 어댑터 하나로 낸다

  - name: Evaluator
    summary: 판정표와 보조 지표
    behaviour: >
      쌍둥이 과제를 한 쌍으로 세는 집계 규칙(FR4.5)으로 정확도를 내고, 설정 쌍 단위 부트스트랩 95% CI(반복도 재표집)를 계산한다.
      FR6.2 순서(역방향 → 지지 → 반박 → 약한 효과)로 판정한다. 보조: 이득 지표, 반복 간 분산, 브라이어, 모드 붕괴, 헷갈리는 과제 부분집합, 가까운 시험, Claude B 비교.
      실패한 접힘은 빼지 않고 표시한다.
    responsibilities:
      - 판정표·그래프·보조 지표
    depends_on:
      - component: TaskBuilder
        interaction: 정답·분할
        style: sync
      - component: Predictor
        interaction: 예측 결과
        style: sync
    dependents:
      - component: RunOrchestrator
        interaction: 판정 단계를 실행시킨다
    entities:
      - name: Verdict
        identifier: verdict_id
        attributes: [label, c_minus_b, ci_low, ci_high, baseline1_ci_low, baseline2_ci_low, failed_splits]
      - name: MetricReport
        identifier: metric_id
        attributes: [gain_vs_a, repeat_spread, brier, continue_ratio, switch_hit_rate, confusing_subset_acc, near_test_acc, claude_b_compare]

  - name: IntegrityChecker
    summary: 가짜 결과 구멍 검사(누출·겹침·봉인·같은 사례·1순위 원칙)
    behaviour: >
      과제 입력에 T 결과·정답이 없는지, 학습·평가 쌍과 시드 조합이 겹치지 않는지, 가까운 시험의 빼 둔 변형이 학습에 없는지,
      B 예측의 실제 맥락 사례 해시와 같은 분할 C 어댑터의 학습 사례 해시가 같은지, Predictor 코드가 정답·봉인 시드 파일을 열지 않는지,
      프롬프트에 판단 규칙 문구가 없는지 검사한다. 구멍마다 검사가 하나 이상 있다(관례).
      검사는 해당 코드보다 먼저 쓴다(관례 Methodology custom).
    responsibilities:
      - 구멍별 검사와 결과 기록
    depends_on:
      - component: TaskBuilder
        interaction: 과제·분할·사례 목록 검사
        style: sync
      - component: Predictor
        interaction: 프롬프트·입력 검사
        style: sync
      - component: JudgeTrainer
        interaction: 학습 사례 해시 검사
        style: sync
    dependents:
      - component: RunOrchestrator
        interaction: 단계마다 검사를 돌린다
    entities:
      - name: CheckReport
        identifier: check_id
        attributes: [hole, status, details, checked_at]

  - name: RunOrchestrator
    summary: 단계별 실행 진입점(첫 줄기 포함)
    behaviour: >
      단계마다 `python scripts/...` 한 줄로 실행하는 진입점을 둔다. 첫 줄기 모드는 아주 작은 세계와 아주 작은 실제 모델로 전 단계를
      CPU 15분 안에 돌려 판정표 모양 결과와 run_meta를 낸다. 각 단계 뒤에 IntegrityChecker를 돌리고 실패하면 다음 단계로 가지 않는다.
      세계 표 실행 전에 검정력 보고서 요약을 aidlc-docs/audit.md에 추가하고, world_size.json이 승인되지 않았으면 세계 표 단계를 시작하지 않는다.
    responsibilities:
      - 단계 실행 순서와 첫 줄기
    depends_on:
      - component: WorldRunner
        interaction: 세계 표 단계
        style: sync
      - component: TaskBuilder
        interaction: 과제 단계
        style: sync
      - component: JudgeTrainer
        interaction: C 학습 단계
        style: sync
      - component: Predictor
        interaction: 예측 단계
        style: sync
      - component: Evaluator
        interaction: 판정 단계
        style: sync
      - component: IntegrityChecker
        interaction: 단계별 검사
        style: sync
    dependents: []
    entities:
      - name: StageRun
        identifier: stage_run_id
        attributes: [stage, mode, status, started_at, finished_at]

  - name: ReleaseChecker
    summary: 공개 전 키·개인 정보 점검(git 이력 전체)
    behaviour: >
      현재 파일과 git 이력 전체에서 API 키 형태 문자열, .env 파일, 이메일 같은 개인 정보를 찾는다. 0건일 때만 "공개 가능"을 낸다.
    responsibilities:
      - 공개 가능 여부 판단
    depends_on: []
    dependents: []
    entities:
      - name: ReleaseReport
        identifier: release_id
        attributes: [scope, findings, verdict]
```

## Component Diagram

```mermaid
graph LR
  WorldRunner -->|설정 목록| WorldSpec
  PowerSimulator -->|종류 구조| WorldSpec
  TaskBuilder -->|분할| WorldSpec
  TaskBuilder -->|세계 표| WorldRunner
  JudgeTrainer -->|학습 과제·사례 목록| TaskBuilder
  Predictor -->|평가 과제·B 사례| TaskBuilder
  Predictor -->|C 어댑터| JudgeTrainer
  Evaluator -->|정답·분할| TaskBuilder
  Evaluator -->|예측| Predictor
  IntegrityChecker -->|과제 검사| TaskBuilder
  IntegrityChecker -->|프롬프트 검사| Predictor
  IntegrityChecker -->|해시 검사| JudgeTrainer
  RunOrchestrator --> WorldRunner
  RunOrchestrator --> TaskBuilder
  RunOrchestrator --> JudgeTrainer
  RunOrchestrator --> Predictor
  RunOrchestrator --> Evaluator
  RunOrchestrator --> IntegrityChecker
```

텍스트로: WorldSpec ← WorldRunner ← TaskBuilder ← JudgeTrainer ← Predictor ← Evaluator. PowerSimulator는 WorldSpec만 읽고, IntegrityChecker는 과제·예측·어댑터를 읽고, RunOrchestrator가 단계를 순서대로 실행한다. ReleaseChecker는 독립.

## Component Summary

| Component | Purpose | Depends On | Dependents | Entities Owned |
|---|---|---|---|---|
| WorldSpec | 손잡이·변형 설정 값, 승인된 세계 크기 | — | WorldRunner, PowerSimulator, TaskBuilder | KnobVariant, WorldSize |
| WorldRunner | 세계 표 학습 | WorldSpec | TaskBuilder, RunOrchestrator | RunRecord, RunMeta |
| PowerSimulator | 검정력·세계 크기 | WorldSpec | — | PowerReport |
| TaskBuilder | 과제 입력·정답·분할·봉인 시드·사례 목록·천장 점검 | WorldSpec, WorldRunner | JudgeTrainer, Predictor, Evaluator, IntegrityChecker, RunOrchestrator | TaskInput, TaskAnswer, Split, SealedSeeds, CaseList, CeilingReport |
| JudgeTrainer | C LoRA 학습 | TaskBuilder | Predictor, IntegrityChecker, RunOrchestrator | Adapter |
| Predictor | A·B·C·Claude B·기준선 답 | TaskBuilder, JudgeTrainer | Evaluator, IntegrityChecker, RunOrchestrator | PromptTemplate, Prediction |
| Evaluator | 판정·보조 지표 | TaskBuilder, Predictor | RunOrchestrator | Verdict, MetricReport |
| IntegrityChecker | 가짜 결과 구멍 검사 | TaskBuilder, Predictor, JudgeTrainer | RunOrchestrator | CheckReport |
| RunOrchestrator | 단계 실행·첫 줄기 | WorldRunner, TaskBuilder, JudgeTrainer, Predictor, Evaluator, IntegrityChecker | — | StageRun |
| ReleaseChecker | 공개 전 점검 | — | — | ReleaseReport |

## Entity Ownership

| Entity | Owning Component | Identifier | Attributes | References |
|---|---|---|---|---|
| KnobVariant | WorldSpec | config_id | knob_type, value, is_base, spec_hash | — |
| WorldSize | WorldSpec | world_size_id | variants_per_knob, approved_by, approved_at, power_report_ref | — |
| RunRecord | WorldRunner | run_id | config_id, seed, budget, steps, val_loss, status | KnobVariant |
| RunMeta | WorldRunner | run_meta_id | commit_hash, gpu, torch_version, table_hash, started_at | — |
| PowerReport | PowerSimulator | report_id | variants_per_knob, support_probability, assumptions, gpu_hours_estimate, needs_human_decision | — |
| TaskInput | TaskBuilder | task_id | x_config, y_config, p_results, twin_id, split_id, role | RunRecord |
| TaskAnswer | TaskBuilder | answer_id | task_id, answer, split_id, role | RunRecord |
| Split | TaskBuilder | split_id | kind, held_out, train_seed_combos, split_seed | — |
| SealedSeeds | TaskBuilder | sealed_id | split_id, eval_seed_combos, file_hash | — |
| CaseList | TaskBuilder | case_list_id | split_id, kind, model, task_ids, token_count, list_hash | — |
| CeilingReport | TaskBuilder | ceiling_id | first_batch_knob, confusing_ratio, needs_human_decision | — |
| Adapter | JudgeTrainer | adapter_id | split_id, kind, lora_seed, model, case_list_hash, location, file_hash, status | CaseList |
| PromptTemplate | Predictor | template_id | path, version, file_hash | — |
| Prediction | Predictor | prediction_id | task_id, condition, repeat, order, choice, confidence, format_ok, cost_usd, case_list_id, context_case_hash, adapter_id | TaskInput, Adapter, CaseList |
| Verdict | Evaluator | verdict_id | label, c_minus_b, ci_low, ci_high, baseline1_ci_low, baseline2_ci_low, failed_splits | — |
| MetricReport | Evaluator | metric_id | gain_vs_a, repeat_spread, brier, continue_ratio, switch_hit_rate, confusing_subset_acc, near_test_acc, claude_b_compare | — |
| CheckReport | IntegrityChecker | check_id | hole, status, details, checked_at | — |
| StageRun | RunOrchestrator | stage_run_id | stage, mode, status, started_at, finished_at | — |
| ReleaseReport | ReleaseChecker | release_id | scope, findings, verdict | — |

## External Dependencies

| Component | Dependency | Kind | Purpose |
|---|---|---|---|
| WorldRunner | Colab/Kaggle T4 GPU | other | 본 실행 학습 |
| WorldRunner | PyTorch | other | 작은 문자 GPT 학습 |
| JudgeTrainer | Hugging Face Qwen 모델 | third-party-api | 판단 모델 가중치 |
| JudgeTrainer | transformers + peft | other | LoRA 학습 |
| JudgeTrainer | Google Drive | object-store | 어댑터 보관 |
| Predictor | Claude API (Sonnet 5.5) | third-party-api | Claude B |
| Predictor | Hugging Face Qwen 모델 | third-party-api | A·B·C 추론 |

## Rationale

| Component | 왜 따로인가 |
|---|---|
| WorldSpec | 설정 정의는 "성질 설명 금지"(1순위 원칙)를 지켜야 하는 곳이라 따로 두고 해시로 고정 |
| WorldRunner | GPU에서 가장 오래 도는 단계, 이어 달리기·실패 보존이라는 다른 수명 |
| PowerSimulator | 실행 전에 CPU에서 한 번 도는 별도 계산, 세계 크기 결정의 근거 |
| TaskBuilder | 정답·분할·봉인·사례 목록 = 누출을 막는 경계. B와 C가 같은 사례를 쓰게 하는 단일 출처 |
| JudgeTrainer | GPU 학습, 어댑터라는 큰 바깥 저장물을 가진 다른 수명 |
| Predictor | 바깥 모델·API 호출과 비용이 몰린 곳, 프롬프트(1순위 원칙 검사 대상) 소유 |
| Evaluator | 판정 규칙(동결) 적용만 하는 곳, 다른 부품 결과를 읽기만 함 |
| IntegrityChecker | 구멍 검사를 해당 코드보다 먼저 쓰는 관례 때문에 독립 |
| RunOrchestrator | 단계 순서·첫 줄기·검사 연결만 담당 |
| ReleaseChecker | 공개 직전에만 쓰는 독립 점검 |

**보조 관점 반영**: 플랫폼 관점 — 서버 인프라는 없고, GPU는 Colab/Kaggle 세션, 큰 결과는 Drive, 비밀 값은 `.env`. 끊김에 대비해 단계별 파일 연결과 이어 달리기를 택했다(Q1). 디자인 관점 — 화면이 없는 연구 도구라 사용자 화면 부품은 없다. 사람이 보는 결과는 판정표·그래프 파일이다.

**읽기 범위 요약**: Predictor = 평가 TaskInput + CaseList + Adapter / JudgeTrainer = 학습 TaskInput·TaskAnswer + CaseList / Evaluator = 평가 TaskAnswer + Prediction / TaskBuilder·IntegrityChecker = 전부(봉인 시드 포함).

**Alternatives Rejected**: (1) 하나의 프로그램이 메모리로 이어서 도는 방식 — Colab 세션이 끊기면 처음부터라 기각(Q1). (2) 사례 목록을 Predictor가 소유 — Predictor와 JudgeTrainer가 서로를 읽는 순환이 생겨 TaskBuilder로 옮김(ADR-003). (3) 정답을 과제와 한 파일에 두고 검사로만 막기, 정답 암호화 — 앞은 구조로 못 막고 뒤는 과함(ADR-006). (4) 검정력 계산이 세계 크기를 직접 쓰기 — 사람 승인 없이 크기가 정해져 기각(ADR-007). (5) 검사를 각 부품 안에 흩어 두기 — "구멍마다 검사 하나 이상"을 한곳에서 확인하기 어려워 IntegrityChecker로 모음(ADR-004).
