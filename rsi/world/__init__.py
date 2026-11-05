"""세계 — 작은 문자 GPT(파일럿 이식)와 세계 표 실행기.

목적: `model`은 파일럿(`scripts/pilot/pilot_noise_transfer.py`)의 작은 GPT·학습·평가를
      같은 동작으로 옮기고,
      `runner`는 설정 × 시드 × 예산(P, T)을 돌려 세계 표(world.parquet)를 쓴다.
실행: 직접 실행하지 않는다. `python scripts/skeleton.py`가 부른다.
결과 위치: `<run_dir>/world.parquet`.
"""
