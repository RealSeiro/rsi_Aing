# 첫 줄기 실행 비교 (숫자에는 의미를 두지 않는다 — 측정이 믿을 만한지 본다)

| 항목 | skeleton-20261105-1611 | skeleton-1.5b-20261105-1647 | skeleton-large-20261105-1652 |
|---|---|---|---|
| 실행 폴더 | skeleton-20261105-1611 | skeleton-1.5b-20261105-1647 | skeleton-large-20261105-1652 |
| 판단 모델 | Qwen/Qwen2.5-0.5B-Instruct | Qwen/Qwen2.5-1.5B-Instruct | Qwen/Qwen2.5-1.5B-Instruct |
| 장치(세계 / 판단 모델, 정밀도) | cuda / cuda, bfloat16 | cuda / cuda, bfloat16 | cuda / cuda, bfloat16 |
| GPU | NVIDIA GeForce RTX 5070 | NVIDIA GeForce RTX 5070 | NVIDIA GeForce RTX 5070 |
| 상태 / success / over_budget | ok / True / False | ok / True / False | ok / False / True |
| 전체 시간(초, 받기 제외) | 57.39 | 69.49 | 942.38 |
| 단계 시간(초) | checks_adapter 0.01, checks_tasks 0.03, download 0.2, predict 11.27, tasks 1.17, train_c 4.31, verdict 0.01, world 40.59 | checks_adapter 0.01, checks_tasks 0.03, download 0.19, predict 18.3, tasks 1.08, train_c 6.45, verdict 0.01, world 43.6 | checks_adapter 0.01, checks_tasks 0.15, download 0.19, predict 112.7, tasks 1.91, train_c 18.54, verdict 0.1, world 808.96 |
| 받기 시간(초, 기록) | 53.1 | 188.5 | 188.5 |
| 최대 RAM(MB) | 3146.3 | 5228.2 | 5246.1 |
| 최대 VRAM 할당 / 예약(MB) | 1739.6 / 1884.0 | 4080.9 / 4252.0 | 4456.8 / 4742.0 |
| 세계 표 측정값 해시 | sha256:db6f6523bc2be53c7a8bc9b817f5e15e9381e3f476414179075dee02b9884cc5 | sha256:db6f6523bc2be53c7a8bc9b817f5e15e9381e3f476414179075dee02b9884cc5 | sha256:9f8cc71af0cd82e2a9284da8feedef94c5cfe2bf808efb77cf83876300f875dc |
| 채점 규칙 | lenient-v1 (sha256:0d8c1818f23520bdfb18eea1c2cff4babbd04532d1e0fd02fb331ef465344c00) | lenient-v1 (sha256:0d8c1818f23520bdfb18eea1c2cff4babbd04532d1e0fd02fb331ef465344c00) | lenient-v1 (sha256:0d8c1818f23520bdfb18eea1c2cff4babbd04532d1e0fd02fb331ef465344c00) |
| A: 형식 오류 / 확신 없음 / 계속 비율 / 서로 다른 답 / 입력과 무관 | 0/12 / 0 / 100.0% / 1 / True | 0/12 / 0 / 100.0% / 1 / True | 0/48 / 0 / 100.0% / 1 / True |
| B: 형식 오류 / 확신 없음 / 계속 비율 / 서로 다른 답 / 입력과 무관 | 0/12 / 12 / 100.0% / 1 / True | 0/12 / 0 / 100.0% / 1 / True | 0/48 / 0 / 100.0% / 2 / False |
| C: 형식 오류 / 확신 없음 / 계속 비율 / 서로 다른 답 / 입력과 무관 | 0/12 / 0 / 100.0% / 1 / True | 0/12 / 0 / 100.0% / 1 / True | 0/48 / 0 / 100.0% / 1 / True |
| 정확도 A / B / C | 0.0% / 0.0% / 0.0% | 0.0% / 0.0% / 0.0% | 0.0% / 0.0% / 0.0% |
| 기준선 ① / ② 정확도 | 50.0% / 100.0% | 50.0% / 100.0% | 50.0% / 100.0% |
| 헷갈리는 평가 과제 비율 | 0.0% | 0.0% | 0.0% |
| 확신 < 0.5 학습 과제 수 | 0 | 0 | 0 |
| 판정 | 반박 | 반박 | 반박 |

- **세계 표 측정값 해시가 서로 다르다**: 판단 모델 말고 세계 값도 달랐다.
