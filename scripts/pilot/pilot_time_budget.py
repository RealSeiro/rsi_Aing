"""파일럿 2 (ITER-3): 고정 시간 예산에서 모델 크기 순위가 예산 길이에 따라 뒤집히나?

가설: 짧은 시간 예산은 '그 예산에 최적인' 작은 모델을 고르게 만들고, 긴 예산에서는 순위가 바뀐다 (프록시 편향).
사용: python scripts/pilot/pilot_time_budget.py --budgets 20 120 --seeds 2
"""
import argparse
import json
import os
import sys
import time

import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pilot_noise_transfer import BASE, GPT, OUT, evaluate, load  # noqa: E402

CONFIGS = {
    "e32": {"n_embd": 32},
    "e64": {},
    "e128": {"n_embd": 128},
    "L4": {"n_layer": 4},
    "e64_lr2": {"lr": 6e-3},
}


def train_for(cfg, seed, budget, tr, V):
    torch.manual_seed(seed)
    g = torch.Generator().manual_seed(seed + 10_000)
    model = GPT(V, cfg)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=cfg["wd"])
    B, T = cfg["batch"], cfg["block"]
    t0, steps = time.time(), 0
    while time.time() - t0 < budget:
        ix = torch.randint(len(tr) - T - 1, (B,), generator=g)
        x = torch.stack([tr[i: i + T] for i in ix])
        y = torch.stack([tr[i + 1: i + T + 1] for i in ix])
        loss = F.cross_entropy(model(x).reshape(-1, V), y.reshape(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        steps += 1
    return model, steps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", type=float, nargs="+", default=[20, 120])
    ap.add_argument("--seeds", type=int, default=2)
    a = ap.parse_args()
    tr, va, V = load()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "time_budget.jsonl"), "a") as f:
        for budget in a.budgets:
            for name, over in CONFIGS.items():
                for s in range(a.seeds):
                    cfg = {**BASE, **over}
                    m, steps = train_for(cfg, 3000 + s, budget, tr, V)
                    rec = dict(variant=name, seed=3000 + s, budget=budget, steps=steps,
                               params=sum(p.numel() for p in m.parameters()), val_bpc=evaluate(m, va, cfg["block"]))
                    f.write(json.dumps(rec) + "\n")
                    f.flush()
                    print(rec, flush=True)


if __name__ == "__main__":
    main()
