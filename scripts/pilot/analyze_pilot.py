"""파일럿 분석: 시드 sd, 수정별 효과(sd 단위), 짧은↔긴 순위 상관, best-of-k 부풀림 시뮬레이션."""
import json
import os
from collections import defaultdict

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(ROOT, "experiments", "pilot")


def read(name):
    path = os.path.join(P, name)
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path) if l.strip()]


def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


sig = {}
for tag in ["_s300", "_s1200"]:
    v = np.array([r["val_bpc"] for r in read(f"noise{tag}.jsonl")])
    if len(v):
        sig[tag] = v.std(ddof=1)
        print(f"noise{tag}: n={len(v)} mean={v.mean():.4f} sd={v.std(ddof=1):.4f} range={v.max()-v.min():.4f}")

tr = read("transfer.jsonl")
by = defaultdict(lambda: defaultdict(list))
for r in tr:
    by[r["steps"]][r["variant"]].append(r["val_bpc"])
steps = sorted(by)
if len(steps) == 2 and "base" in by[steps[0]]:
    s, l = steps
    names = [n for n in by[s] if n in by[l] and len(by[s][n]) == len(by[l][n])]
    print(f"\n{'variant':10s} {'d_short':>9s} {'d_short/sd':>9s} {'d_long':>9s} {'d_long/sd':>9s}")
    ds, dl = [], []
    for n in names:
        a = np.mean(by[s][n]) - np.mean(by[s]["base"])
        b = np.mean(by[l][n]) - np.mean(by[l]["base"])
        ds.append(np.mean(by[s][n])); dl.append(np.mean(by[l][n]))
        print(f"{n:10s} {a:9.4f} {a/sig.get('_s300', np.nan):9.2f} {b:9.4f} {b/sig.get('_s1200', np.nan):9.2f}")
    print(f"\nSpearman(short rank, long rank) over {len(names)} variants = {spearman(ds, dl):.3f}")
    print(f"best at short: {names[int(np.argmin(ds))]}, best at long: {names[int(np.argmin(dl))]}")
    # 단일 시드 기준 순위 상관 (에이전트가 실제로 보는 것: 1회 실행)
    for k in range(min(len(v) for n in names for v in (by[s][n], by[l][n]))):
        a1 = [by[s][n][k] for n in names]
        b1 = [by[l][n][k] for n in names]
        print(f"seed idx {k}: Spearman single-run short vs long = {spearman(a1, b1):.3f}")

# best-of-k 부풀림: 효과 0 후보 k개를 1회씩 돌려 최고를 고르면 기대 개선이 얼마나 보이나 (sd 단위)
rng = np.random.default_rng(0)
for k in [4, 8, 16, 32]:
    m = rng.standard_normal((100000, k)).min(1).mean()
    print(f"best-of-{k} null candidates: apparent gain = {-m:.2f} sd")
