# 기술 선택 — U1 첫 줄기 (u1-skeleton)

> 입력: `inception/requirements-analysis/requirements.md`(NFR4, NFR5, NFR8), project.md Tech Stack(사용자 확정 2026-11-04), team.md Code Style·Testing Posture.
> 큰 선택(Python, PyTorch, transformers + peft, Qwen 계열)은 이미 사용자가 확정했다. 이 문서는 첫 줄기에 필요한 세부만 적는다.
> 기능 설계 파일(`functional-spec.md`, `rules.md`)은 이 Unit에 없다.

| 영역 | 선택 | 이유 | 고려한 다른 방법 |
|---|---|---|---|
| 언어 | Python **3.12** | torch·transformers·peft가 모두 지원하는 안정 버전. 3.13은 일부 휠이 늦게 나온다. | 3.11(가능, 차이 작음), 3.13(호환 위험) |
| 작은 세계 | PyTorch(CPU 빌드) | 사용자 확정. 파일럿(`scripts/pilot/`)과 같은 방식. | — |
| 판단 모델 | `Qwen/Qwen2.5-0.5B-Instruct`(첫 줄기 기본) + `Qwen/Qwen2.5-1.5B-Instruct`(비교 실행), 각각 고정 리비전 | 0.5B는 관례 정리 Q3(A, 연구 책임자). 1.5B 비교는 질문 Q3(B, 2026-11-05): 첫 실행에서 0.5B가 입력과 무관한 같은 답을 해서, 본 실행 기본값으로 "입력을 보고 답하는가"와 CPU 속도를 함께 잰다(요구사항 Q4 C의 근거). | 1.5B로만 바꾸기(0.5B와 비교 없음), 0.5B만(판단 경로 확인이 GPU로 미뤄짐) |
| LoRA | transformers + peft | 사용자 확정. | 직접 구현(검증 부담 큼) |
| 표 형식 | parquet(pandas + pyarrow), 작은 기록은 JSON | 세계 표는 parquet(unit-of-work.md U2 메모), 형식을 지금 맞춰 둔다. | CSV(형 정보 손실) |
| 비밀 값 | python-dotenv | team.md Code Style. U1은 키를 쓰지 않지만 읽기 경로는 하나로 통일. | — |
| 검사 | 표준 `unittest` | team.md(pytest 미설치). | pytest |
| 형식·린트 | Black + Ruff, 설정은 `pyproject.toml` | team.md Code Style Q9. | — |
| 의존성 고정 | `requirements.txt`에 버전 고정(CPU용) | 재현성(NFR4). GPU 노트북에서도 같은 파일로 설치하되 torch는 노트북 기본 CUDA 빌드를 쓴다. | 버전 미고정(재현성 깨짐) |

## 이 컴퓨터의 현재 상태 (2026-11-05 직접 확인)

- Python 3.12.10과 `.venv`는 첫 코드 단계에서 설치됨(winget, 계획 승인). 판단 모델 0.5B는 `hf-cache/`에 있음. 1.5B는 아직 받지 않음(약 3GB).
- 원격 저장소가 연결돼 있지 않다(`git remote -v` 비어 있음). team.md는 "코드 생성 전 비공개 GitHub 저장소를 만든다"고 했으므로 GPU 실행 전에 연구 책임자가 만들거나 허락해야 한다.
- RAM 약 31GB, 논리 CPU 24개: 첫 줄기 한도(NFR5.1, NFR5.4)에 충분하다고 본다(실제 실행으로 확인 필요).

## Sources

- Initial description: `aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md` NFR4, NFR5, NFR8
- project.md Tech Stack(사용자 확정 2026-11-04), team.md Code Style·Testing Posture·Walking Skeleton
- `inception/domain-design/decisions.md` ADR-005
- 2026-11-05 직접 확인: Python 미설치, RAM 31.4GB, CPU 24

## Assumptions & Open Questions

- [assumption] Python 3.12를 쓴다.
- [assumption] 판단 모델의 정확한 저장소 이름·리비전은 코드 계획에서 고정한다.
- 열린 질문: Python과 의존성 설치를 누가 언제 할지 — 코드 계획 승인 때 함께 정한다.
