# -*- coding: utf-8 -*-
"""
[rf142c] rf142a RF8 の自己検査 — 同値の解き方は「検定」も壊すのか、
それとも「効果量の数値」だけを動かすのか。

RF8 は midrank T1 (+0.0989) とランダム同値解き平均 (+0.0772) が 28% ずれることを示した。
しかし帰無 sd も同じ規約で計算されている。もし分子と帰無 sd が同率で縮むなら
obs/sd は規約不変 ⇒ RF8 は検定の反証にならず、「効果量を他所と比較するときだけ効く」話になる。
ここを測らずに findings に書かないための検査。
"""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, DATA, LANES
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
FREEZE = "2026-12-24 12:30:00"; SEED = 20261227

def cw(vals, groups):
    c = np.zeros(len(vals))
    for g in groups:
        if len(g) >= 2:
            r = rankdata(vals[g]); c[g] = r - r.mean()
    return c

def stat(cX, cY):
    den = math.sqrt(float((cX*cX).sum())*float((cY*cY).sum()))
    return float((cX*cY).sum()/den) if den > 0 else np.nan

def nsd(cX, cY, groups):
    nv = sxx = syy = 0.0
    for g in groups:
        if len(g) < 2: continue
        a = float((cX[g]**2).sum()); b = float((cY[g]**2).sum())
        nv += a*b/(len(g)-1.0); sxx += a; syy += b
    return math.sqrt(nv)/math.sqrt(sxx*syy)

OUT = {}
for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday); ok = np.isfinite(o["R"])
    R = o["R"][ok]; DAY = o["DAY"][ok]; ORD = o["ORD"][ok].astype(float)
    groups = [np.where(DAY == d)[0] for d in sorted(set(DAY.tolist()))]
    cO = cw(ORD, groups)
    t_mid = stat(cO, cw(R, groups)); sd_mid = nsd(cO, cw(R, groups), groups)
    rng = np.random.default_rng(SEED + 91)
    ts, sds, ratios = [], [], []
    for _ in range(400):
        cY = cw(R + rng.uniform(-1e-6, 1e-6, size=len(R)), groups)
        t = stat(cO, cY); s = nsd(cO, cY, groups)
        ts.append(t); sds.append(s); ratios.append(t/s)
    ts = np.array(ts); sds = np.array(sds); ratios = np.array(ratios)
    OUT[tag] = dict(
        midrank_T1=t_mid, midrank_sd=sd_mid, midrank_ratio=t_mid/sd_mid,
        tb_T1_mean=float(ts.mean()), tb_sd_mean=float(sds.mean()),
        tb_ratio_mean=float(ratios.mean()), tb_ratio_sd=float(ratios.std()),
        tb_ratio_range=[float(ratios.min()), float(ratios.max())],
        T1_shrink_pct=float(ts.mean()/t_mid - 1), sd_shrink_pct=float(sds.mean()/sd_mid - 1),
        ratio_shift_pct=float(ratios.mean()/(t_mid/sd_mid) - 1))
    print(f"{tag}: midrank T1={t_mid:+.4f} sd={sd_mid:.4f} obs/sd={t_mid/sd_mid:.3f}")
    print(f"     同値を解くと T1={ts.mean():+.4f}({OUT[tag]['T1_shrink_pct']*100:+.1f}%) "
          f"sd={sds.mean():.4f}({OUT[tag]['sd_shrink_pct']*100:+.1f}%) "
          f"obs/sd={ratios.mean():.3f}+-{ratios.std():.3f} "
          f"[{ratios.min():.2f},{ratios.max():.2f}] ({OUT[tag]['ratio_shift_pct']*100:+.1f}%)")
print("\n=> 分子と帰無 sd が同率で縮むなら obs/sd はほぼ不変 ⇒ RF8 は検定の反証ではない")
with open(os.path.join(DATA, "rf142c_tie_invariance.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("[done]")
