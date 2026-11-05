"""작은 문자 GPT — 파일럿의 모델·학습·평가를 같은 동작으로 옮긴 것.

원본: `scripts/pilot/pilot_noise_transfer.py`.

목적: 설정 하나 × 시드 하나 × 고정 스텝으로 학습하고 val bpc(문자당 비트)를 잰다(FR1.2).
      파일럿과 다른 점: 장치(device)를 받는다(NFR5.9), 평가 글자 수(eval_chars)를 설정으로 받는다,
      스레드 수는 이 모듈이 바꾸지 않는다(실행기가 설정대로 정한다).
실행: 직접 실행하지 않는다. `rsi.world.runner`가 부른다.
결과 위치: 이 모듈은 파일을 쓰지 않는다.
          (데이터가 없을 때 `data/tinyshakespeare.txt`를 받는 것만 예외)
"""

from __future__ import annotations

import math
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F

DATA_URL = (
    "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"
)


@dataclass(frozen=True)
class Corpus:
    train: torch.Tensor
    val: torch.Tensor
    vocab_size: int


def corpus_from_text(text: str) -> Corpus:
    """파일럿과 같은 분할: 앞 90% 학습, 다음 5% 검증."""
    if len(text) < 100:
        raise ValueError(f"학습 글이 너무 짧음: {len(text)}자")
    chars = sorted(set(text))
    stoi = {c: i for i, c in enumerate(chars)}
    ids = torch.tensor([stoi[c] for c in text], dtype=torch.long)
    n = len(ids)
    return Corpus(ids[: int(0.9 * n)], ids[int(0.9 * n) : int(0.95 * n)], len(chars))


def load_corpus(path: Path) -> Corpus:
    """글 파일을 읽는다. 없으면 파일럿과 같은 주소에서 받는다(실패하면 이유와 함께 멈춤)."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            urllib.request.urlretrieve(DATA_URL, path)
        except OSError as exc:
            raise RuntimeError(f"학습 글을 받지 못함({DATA_URL} → {path}): {exc}") from exc
    return corpus_from_text(path.read_text(encoding="utf-8"))


class Block(nn.Module):
    def __init__(self, d: int, h: int, act: type[nn.Module]) -> None:
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.attn = nn.MultiheadAttention(d, h, batch_first=True)
        self.mlp = nn.Sequential(nn.Linear(d, 4 * d), act(), nn.Linear(4 * d, d))

    def forward(self, x: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
        a = self.ln1(x)
        x = x + self.attn(a, a, a, attn_mask=mask, need_weights=False)[0]
        return x + self.mlp(self.ln2(x))


class GPT(nn.Module):
    def __init__(self, vocab_size: int, cfg: dict[str, Any]) -> None:
        super().__init__()
        d, block = cfg["n_embd"], cfg["block"]
        act = nn.ReLU if cfg.get("act") == "relu" else nn.GELU
        self.tok, self.pos = nn.Embedding(vocab_size, d), nn.Embedding(block, d)
        self.blocks = nn.ModuleList([Block(d, cfg["n_head"], act) for _ in range(cfg["n_layer"])])
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, vocab_size, bias=False)
        if cfg.get("tie"):
            self.head.weight = self.tok.weight
        self.register_buffer("mask", torch.triu(torch.ones(block, block, dtype=torch.bool), 1))

    def forward(self, idx: torch.Tensor) -> torch.Tensor:
        length = idx.shape[1]
        x = self.tok(idx) + self.pos(torch.arange(length, device=idx.device))
        for b in self.blocks:
            x = b(x, self.mask[:length, :length])
        return self.head(self.ln(x))


@torch.no_grad()
def evaluate(model: GPT, val: torch.Tensor, block: int, eval_chars: int, device: str) -> float:
    """고정 평가: val 앞부분의 겹치지 않는 창 전부, 문자당 비트(파일럿과 같음)."""
    model.eval()
    n = (min(len(val), eval_chars) - 1) // block
    if n < 1:
        raise ValueError(f"검증 글이 창 하나({block}자)보다 짧음")
    x = val[: n * block].view(n, block).to(device)
    y = val[1 : n * block + 1].view(n, block).to(device)
    total = 0.0
    for i in range(0, n, 128):
        logits = model(x[i : i + 128])
        total += F.cross_entropy(
            logits.reshape(-1, logits.shape[-1]), y[i : i + 128].reshape(-1), reduction="sum"
        ).item()
    model.train()
    return total / (n * block) / math.log(2)


def train_model(
    cfg: dict[str, Any], seed: int, steps: int, corpus: Corpus, device: str = "cpu"
) -> GPT:
    """파일럿 train()과 같은 순서로 난수를 쓴다(같은 시드 → 같은 결과)."""
    torch.manual_seed(seed)
    g = torch.Generator().manual_seed(seed + 10_000)
    model = GPT(corpus.vocab_size, cfg).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=cfg["wd"])
    batch, block = cfg["batch"], cfg["block"]
    tr = corpus.train
    for s in range(steps):
        if cfg["sched"] == "cosine":
            warm = min(1.0, (s + 1) / (0.05 * steps))
            lr = cfg["lr"] * (warm * 0.5 * (1 + math.cos(math.pi * s / steps)))
            for pg in opt.param_groups:
                pg["lr"] = lr
        ix = torch.randint(len(tr) - block - 1, (batch,), generator=g)
        x = torch.stack([tr[i : i + block] for i in ix]).to(device)
        y = torch.stack([tr[i + 1 : i + block + 1] for i in ix]).to(device)
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, corpus.vocab_size), y.reshape(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    return model


def run_one(
    cfg: dict[str, Any], seed: int, steps: int, corpus: Corpus, eval_chars: int, device: str = "cpu"
) -> float:
    """설정 하나를 학습하고 val bpc를 돌려준다."""
    model = train_model(cfg, seed, steps, corpus, device)
    return evaluate(model, corpus.val, cfg["block"], eval_chars, device)
