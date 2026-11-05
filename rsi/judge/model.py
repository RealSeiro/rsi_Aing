"""판단 모델 불러오기·추론·LoRA 학습 연결(ADR-005, NFR4.3, NFR5.3, NFR6.4).

목적: 모델 이름·리비전을 설정에서 받아 Hugging Face에서 받는다(캐시 `hf-cache/`, safetensors 파일만,
      `trust_remote_code` 끔). 리비전이 설정에 없으면 받을 때의 커밋 해시로 고정해 기록한다.
      받기 실패는 다시 시도할 수 있는 오류로 보고 3번까지 시도한 뒤 이유와 함께 멈춘다.
      실행 중(시간 측정 중)에는 네트워크 없이 로컬 캐시만 쓴다.
      `HFJudge`는 첫 줄기 스크립트가 쓰는 판단 모델 자리(count_tokens, generate, train_adapter)다.
      장치·정밀도는 설정(judge.device, judge.dtype)으로 받는다(기본 cpu·float32,
      수정판 2의 첫 줄기는 cuda·bfloat16). cuda를 달라고 했는데 CUDA가 없으면
      조용히 CPU로 바꾸지 않고 멈춘다(NFR5.9).
실행: 미리 받기만 하려면 `python scripts/skeleton.py --download-only`.
결과 위치: 가중치는 `hf-cache/`(git 밖), 받은 기록은 `hf-cache/download_record.json`.
"""

from __future__ import annotations

import datetime as dt
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rsi.paths import HF_CACHE_DIR
from rsi.schema import read_json, write_json

ALLOW_PATTERNS = ["*.json", "*.safetensors", "*.txt", "*.model"]
DOWNLOAD_RECORD = "download_record.json"
DOWNLOAD_ATTEMPTS = 3


@dataclass(frozen=True)
class ModelFiles:
    model_name: str
    revision: str
    snapshot_dir: Path
    download_seconds: float


def ensure_model(
    model_name: str, revision: str | None, cache_dir: Path = HF_CACHE_DIR
) -> ModelFiles:
    """캐시에 있으면 그대로 쓰고(0초), 없으면 받는다(걸린 시간 기록). 리비전은 커밋 해시로 고정."""
    from huggingface_hub import snapshot_download
    from huggingface_hub.errors import LocalEntryNotFoundError

    wanted = revision or _recorded_revision(model_name, cache_dir)
    try:
        path = snapshot_download(
            model_name,
            revision=wanted,
            cache_dir=cache_dir,
            allow_patterns=ALLOW_PATTERNS,
            local_files_only=True,
        )
        return ModelFiles(model_name, Path(path).name, Path(path), 0.0)
    except LocalEntryNotFoundError:
        pass
    started = time.perf_counter()
    last_error: Exception | None = None
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        try:
            path = snapshot_download(
                model_name, revision=wanted, cache_dir=cache_dir, allow_patterns=ALLOW_PATTERNS
            )
            break
        except Exception as exc:  # noqa: BLE001 — 받기 오류는 다시 시도, 3번 뒤 이유와 함께 멈춤
            last_error = exc
            time.sleep(5 * attempt)
    else:
        raise RuntimeError(f"모델 {model_name} 받기 {DOWNLOAD_ATTEMPTS}번 실패: {last_error}")
    seconds = round(time.perf_counter() - started, 1)
    files = ModelFiles(model_name, Path(path).name, Path(path), seconds)
    _write_download_record(files, cache_dir)
    return files


def read_download_record(model_name: str, cache_dir: Path = HF_CACHE_DIR) -> dict[str, Any] | None:
    path = cache_dir / DOWNLOAD_RECORD
    if not path.exists():
        return None
    return read_json(path).get(model_name)


def _recorded_revision(model_name: str, cache_dir: Path) -> str | None:
    record = read_download_record(model_name, cache_dir)
    return record["revision"] if record else None


def _write_download_record(files: ModelFiles, cache_dir: Path) -> None:
    path = cache_dir / DOWNLOAD_RECORD
    records = read_json(path) if path.exists() else {}
    records[files.model_name] = {
        "revision": files.revision,
        "download_seconds": files.download_seconds,
        "finished_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    write_json(path, records)


def _physical_cores() -> int:
    import os

    try:
        import psutil

        return psutil.cpu_count(logical=False) or os.cpu_count() or 1
    except ImportError:
        return os.cpu_count() or 1


DTYPES = ("float32", "bfloat16", "float16")


def resolve_judge_device(requested: str, cuda_available: bool | None = None) -> str:
    """설정 장치를 그대로 쓴다. cuda인데 CUDA가 없으면 오류(조용히 CPU로 바꾸지 않음)."""
    if requested.startswith("cuda"):
        if cuda_available is None:
            import torch

            cuda_available = torch.cuda.is_available()
        if not cuda_available:
            raise RuntimeError(f"판단 모델 장치가 {requested}인데 CUDA를 쓸 수 없음")
    elif requested != "cpu":
        raise ValueError(f"모르는 판단 모델 장치: {requested}")
    return requested


class HFJudge:
    """판단 모델 자리(실제 모델). 검사에서는 쓰지 않는다(검사는 결정적 대역을 쓴다)."""

    def __init__(
        self,
        files: ModelFiles,
        max_new_tokens: int,
        threads: int | None = None,
        device: str = "cpu",
        dtype: str = "float32",
    ) -> None:
        if dtype not in DTYPES:
            raise ValueError(f"판단 모델 정밀도는 {DTYPES} 중 하나: {dtype}")
        self.model_name = files.model_name
        self.revision = files.revision
        self.device = resolve_judge_device(device)
        self.dtype = dtype
        self._dir = files.snapshot_dir
        self._max_new_tokens = max_new_tokens
        self._tokenizer: Any = None
        # 설정이 비어 있으면 물리 코어 수.
        # 세계 단계가 스레드 수를 바꾸므로 판단 모델 단계마다 다시 맞춘다.
        self.threads = threads or _physical_cores()

    def _use_threads(self) -> None:
        import torch

        torch.set_num_threads(self.threads)

    @property
    def tokenizer(self) -> Any:
        if self._tokenizer is None:
            from transformers import AutoTokenizer

            self._tokenizer = AutoTokenizer.from_pretrained(
                self._dir, local_files_only=True, trust_remote_code=False
            )
        return self._tokenizer

    def count_tokens(self, text: str) -> int:
        return len(self.tokenizer(text, add_special_tokens=False)["input_ids"])

    def chat_text(self, prompt: str) -> str:
        messages = [{"role": "user", "content": prompt}]
        return self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )

    def load_base_model(self) -> Any:
        import torch
        from transformers import AutoModelForCausalLM

        model = AutoModelForCausalLM.from_pretrained(
            self._dir,
            dtype=getattr(torch, self.dtype),
            use_safetensors=True,
            trust_remote_code=False,
            local_files_only=True,
        )
        model.to(self.device)
        model.eval()
        return model

    def _release(self) -> None:
        if self.device.startswith("cuda"):
            import torch

            torch.cuda.empty_cache()

    def generate(self, prompts: list[str], adapter_dir: Path | None) -> list[str]:
        """탐욕 해석으로 짧게 답한다. adapter_dir가 있으면 그 LoRA를 붙인 모델로."""
        import torch

        self._use_threads()
        model = self.load_base_model()
        if adapter_dir is not None:
            from peft import PeftModel

            model = PeftModel.from_pretrained(model, str(adapter_dir))
            model.eval()
        outputs: list[str] = []
        tok = self.tokenizer
        for prompt in prompts:
            encoded = tok(self.chat_text(prompt), return_tensors="pt", add_special_tokens=False)
            encoded = encoded.to(self.device)
            with torch.no_grad():
                generated = model.generate(
                    **encoded,
                    max_new_tokens=self._max_new_tokens,
                    do_sample=False,
                    temperature=None,
                    top_p=None,
                    top_k=None,
                    repetition_penalty=1.0,
                    pad_token_id=tok.pad_token_id or tok.eos_token_id,
                )
            new_tokens = generated[0, encoded["input_ids"].shape[1] :]
            outputs.append(tok.decode(new_tokens, skip_special_tokens=True))
        del model
        self._release()
        return outputs

    def train_adapter(
        self, examples: list[tuple[str, str]], out_dir: Path, lora: dict[str, Any], seed: int
    ) -> list[float]:
        from rsi.judge.train import train_lora

        self._use_threads()
        model = self.load_base_model()
        try:
            return train_lora(model, self.tokenizer, self.chat_text, examples, out_dir, lora, seed)
        finally:
            del model
            self._release()
