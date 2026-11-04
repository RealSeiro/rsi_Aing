"""파일럿 (ITER-2): 작은 문자 GPT에서 시드 노이즈, 수정 효과 크기, 짧은↔긴 학습 순위 전이를 잰다.

본 구현 코드가 아니다. 병목 사슬의 고리가 실제로 나타나는지 보는 일회용 측정이다.
사용: python scripts/pilot/pilot_noise_transfer.py --phase speed|noise|transfer
결과: experiments/pilot/*.jsonl
"""
import argparse
import json
import math
import os
import time
import urllib.request

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data", "tinyshakespeare.txt")
OUT = os.path.join(ROOT, "experiments", "pilot")
URL = "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"

torch.set_num_threads(int(os.environ.get("PILOT_THREADS", "8")))


def load():
    if not os.path.exists(DATA):
        os.makedirs(os.path.dirname(DATA), exist_ok=True)
        urllib.request.urlretrieve(URL, DATA)
    text = open(DATA, encoding="utf-8").read()
    chars = sorted(set(text))
    stoi = {c: i for i, c in enumerate(chars)}
    ids = torch.tensor([stoi[c] for c in text], dtype=torch.long)
    n = len(ids)
    return ids[: int(0.9 * n)], ids[int(0.9 * n): int(0.95 * n)], len(chars)


class Block(nn.Module):
    def __init__(self, d, h, act):
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.attn = nn.MultiheadAttention(d, h, batch_first=True)
        self.mlp = nn.Sequential(nn.Linear(d, 4 * d), act(), nn.Linear(4 * d, d))

    def forward(self, x, mask):
        a = self.ln1(x)
        x = x + self.attn(a, a, a, attn_mask=mask, need_weights=False)[0]
        return x + self.mlp(self.ln2(x))


class GPT(nn.Module):
    def __init__(self, V, cfg):
        super().__init__()
        d, T = cfg["n_embd"], cfg["block"]
        act = nn.ReLU if cfg.get("act") == "relu" else nn.GELU
        self.tok, self.pos = nn.Embedding(V, d), nn.Embedding(T, d)
        self.blocks = nn.ModuleList([Block(d, cfg["n_head"], act) for _ in range(cfg["n_layer"])])
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, V, bias=False)
        if cfg.get("tie"):
            self.head.weight = self.tok.weight
        self.register_buffer("mask", torch.triu(torch.ones(T, T, dtype=torch.bool), 1))

    def forward(self, idx):
        T = idx.shape[1]
        x = self.tok(idx) + self.pos(torch.arange(T))
        for b in self.blocks:
            x = b(x, self.mask[:T, :T])
        return self.head(self.ln(x))


BASE = dict(n_layer=2, n_embd=64, n_head=4, block=64, batch=32, lr=3e-3, wd=0.0, sched="const", act="gelu", tie=False)

VARIANTS = {
    "base": {},
    "lr_x2": {"lr": 6e-3},
    "lr_half": {"lr": 1.5e-3},
    "wide96": {"n_embd": 96},
    "deep3": {"n_layer": 3},
    "wd0.1": {"wd": 0.1},
    "cosine": {"sched": "cosine"},
    "batch64": {"batch": 64},
    "relu": {"act": "relu"},
    "tie": {"tie": True},
}


@torch.no_grad()
def evaluate(model, val, block):
    # 고정 평가: val 앞부분의 겹치지 않는 창 전부, 문자당 비트
    model.eval()
    n = (min(len(val), 40000) - 1) // block
    x = val[: n * block].view(n, block)
    y = val[1: n * block + 1].view(n, block)
    tot = 0.0
    for i in range(0, n, 128):
        logits = model(x[i: i + 128])
        tot += F.cross_entropy(logits.reshape(-1, logits.shape[-1]), y[i: i + 128].reshape(-1), reduction="sum").item()
    model.train()
    return tot / (n * block) / math.log(2)


def train(cfg, seed, steps, tr, V):
    torch.manual_seed(seed)
    g = torch.Generator().manual_seed(seed + 10_000)
    model = GPT(V, cfg)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=cfg["wd"])
    B, T = cfg["batch"], cfg["block"]
    for s in range(steps):
        if cfg["sched"] == "cosine":
            lr = cfg["lr"] * (min(1.0, (s + 1) / (0.05 * steps)) * 0.5 * (1 + math.cos(math.pi * s / steps)))
            for pg in opt.param_groups:
                pg["lr"] = lr
        ix = torch.randint(len(tr) - T - 1, (B,), generator=g)
        x = torch.stack([tr[i: i + T] for i in ix])
        y = torch.stack([tr[i + 1: i + T + 1] for i in ix])
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, V), y.reshape(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    return model


def run(name, seed, steps, tr, va, V, f):
    cfg = {**BASE, **VARIANTS[name]}
    t0 = time.time()
    m = train(cfg, seed, steps, tr, V)
    bpc = evaluate(m, va, cfg["block"])
    rec = dict(variant=name, seed=seed, steps=steps, val_bpc=bpc, sec=round(time.time() - t0, 1))
    f.write(json.dumps(rec) + "\n")
    f.flush()
    print(rec, flush=True)
    return bpc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["speed", "noise", "transfer"])
    ap.add_argument("--short", type=int, default=400)
    ap.add_argument("--long", type=int, default=1600)
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--tseeds", type=int, default=2)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    tr, va, V = load()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"{a.phase}{a.tag}.jsonl"), "a") as f:
        if a.phase == "speed":
            run("base", 0, 100, tr, va, V, f)
        elif a.phase == "noise":
            for s in range(a.seeds):
                run("base", 1000 + s, a.short, tr, va, V, f)
        else:
            for name in VARIANTS:
                for s in range(a.tseeds):
                    run(name, 2000 + s, a.short, tr, va, V, f)
                    run(name, 2000 + s, a.long, tr, va, V, f)


if __name__ == "__main__":
    main()
