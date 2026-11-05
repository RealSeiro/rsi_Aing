# 확장성 요구사항 — U1 첫 줄기 (u1-skeleton)

> 입력: `inception/requirements-analysis/requirements.md`(NFR5), `inception/units-generation/unit-of-work.md`(U1 책임: 파일 형식 정의, 종류 6개짜리 예시 설정).
> 이 프로젝트에는 사용자 부하가 없다. 여기서 확장성은 **첫 줄기에서 본 실행 규모로 키울 때 형식을 다시 만들지 않아도 되는가**를 뜻한다.
> 기능 설계 파일(`functional-spec.md`, `rules.md`)은 이 Unit에 없다. 요구사항·작업 단위 문서에서 직접 끌어왔다.

| ID | 요구사항 | 통과 기준 |
|---|---|---|
| NFR5.6 | 형식은 규모에 상관없이 같다 | `rsi/schema.py`의 손잡이 종류·변형 설정 형식이 종류 2개(첫 줄기)와 6개(본 실행)에서 **같은 형식**이다. 종류 6개짜리 예시 설정 파일이 같은 읽기 코드로 읽히는 검사가 있다. |
| NFR5.7 | 설정으로만 크기를 바꾼다 | 종류 수·변형 수·시드 수·예산(P, T)·스텝 수·모델 이름은 설정 값이다. 코드 안에 첫 줄기 크기를 박아 넣지 않는다. |
| NFR5.8 | 판단 모델 교체 | 판단 모델 이름은 설정 값 하나로 바꾼다(0.5B → 1.5B/3B, ADR-005). |
| NFR5.9 | 장치 독립 | 같은 스크립트가 CPU(첫 줄기)와 GPU(Colab/Kaggle T4, 본 실행)에서 장치 설정만 바꿔 돈다. |
| NFR5.10 | 첫 줄기 규모 상한 | 첫 줄기는 단일 프로세스로 돈다. 병렬화·이어 달리기 세부·6접힘·21어댑터는 넣지 않는다(U1 경계). |

## Sources

- Initial description: `aidlc/spaces/default/intents/261104-judgment-learning/inception/requirements-analysis/requirements.md` NFR5
- `inception/units-generation/unit-of-work.md` U1 책임·경계, U2~U4 경계
- `inception/domain-design/decisions.md` ADR-005(판단 모델 교체 가능)

## Assumptions & Open Questions

None.
