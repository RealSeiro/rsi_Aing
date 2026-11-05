"""판단 모델 — 프롬프트 틀 채우기, 조건 A·B·C 예측과 기준선, 조건 C의 LoRA 학습.

실행: 직접 실행하지 않는다. `python scripts/skeleton.py`가 부른다.
결과 위치: `<run_dir>/predictions.jsonl`, `<run_dir>/adapter_record.json`,
           어댑터 파일은 `<run_dir>/adapters/`(git 밖).
"""
