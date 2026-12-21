# -*- coding: utf-8 -*-
"""c127c — POST-HOC: the coded counter-argument to c127's own A1 (CHARTER supp. C).

A1 found ICC_quarter(mean R) = 0. But a one-way ICC decomposes the MEAN only, and R is
fat-tailed (skew 0.93, kurt 3.95) -- supp. D says the edge rides a few big winners.
So: run the same ICC on tail indicators and on scale functionals of R.
READ-ONLY. No scan, no MT5, no orders.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf126_common import ROOT, qkey, rankdata

RNG = np.random.default_rng(7)
L = []; OUT = {}
def say(s=""):
    print(s); L.append(s)

d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
R  = np.array([t["R"] for t in tr], float)
et = np.array([t["entry_time"] for t in tr], np.int64)
q  = np.array([qkey(t) for t in et])

def icc(y, g, minn=30, B=200):
    m = np.isfinite(y); yy, gg = y[m], g[m]
    u, inv = np.unique(gg, return_inverse=True); n = np.bincount(inv).astype(float)
    sel = np.where(n >= minn)[0]; k2 = np.isin(inv, sel); yy, inv = yy[k2], inv[k2]
    u, inv = np.unique(inv, return_inverse=True); n = np.bincount(inv).astype(float)
    def f(v):
        s1 = np.bincount(inv, weights=v); s2 = np.bincount(inv, weights=v * v)
        k = len(n); N = n.sum(); cm = (s1 * s1 / n).sum()
        MSB = (cm - s1.sum() ** 2 / N) / (k - 1); MSW = (s2.sum() - cm) / (N - k)
        n0 = (N - (n * n).sum() / N) / (k - 1)
        return (MSB - MSW) / (MSB + (n0 - 1) * MSW)
    o = f(yy)
    nul = np.array([f(yy[RNG.permutation(len(yy))]) for _ in range(B)])
    return float(o), float(np.percentile(nul, 95)), float((nul >= o).mean()), int(len(n))

say("## c127c COUNTER-TEST: is the quarter blind only in the MEAN of R? (post-hoc)")
say("%-26s | %9s | %9s | %7s" % ("functional of R", "ICC_q", "null p95", "p"))
cases = {
    "mean R (c127 A1)":      R,
    "1[R>=1.0]  (win)":      (R >= 1.0).astype(float),
    "1[R>=2.0]  (big win)":  (R >= 2.0).astype(float),
    "1[R>=3.0]  (fat tail)": (R >= 3.0).astype(float),
    "1[R<=-0.9] (stop out)": (R <= -0.9).astype(float),
    "|R|  (scale)":          np.abs(R),
    "R^2  (variance)":       R * R,
    "rank(R) within all":    rankdata(R) / len(R),
}
for nm, y in cases.items():
    o, p95, p, k = icc(y, q)
    OUT[nm] = dict(icc=o, null_p95=p95, p=p, k=k)
    say("%-26s | %+9.5f | %+9.5f | %7.3f" % (nm, o, p95, p))
say()
say("tail rates: P(R>=1)=%.4f P(R>=2)=%.4f P(R>=3)=%.4f P(R<=-0.9)=%.4f"
    % ((R >= 1).mean(), (R >= 2).mean(), (R >= 3).mean(), (R <= -0.9).mean()))
say("R: mean=%.4f sd=%.4f skew=%.3f kurt=%.2f max=%.2f"
    % (R.mean(), R.std(ddof=1), ((R - R.mean()) ** 3).mean() / R.std() ** 3,
       ((R - R.mean()) ** 4).mean() / R.std() ** 4, R.max()))
OUT["_meta"] = dict(mean=float(R.mean()), sd=float(R.std(ddof=1)),
                    p_win=float((R >= 1).mean()), p_stop=float((R <= -0.9).mean()))

json.dump(OUT, open(os.path.join(ROOT, "data", "c127c_counter_tail_icc.json"), "w"), indent=1)
open(os.path.join(ROOT, "data", "c127c_counter_tail_icc_log.txt"), "w", encoding="utf-8").write("\n".join(L))
print("\n[written] data/c127c_counter_tail_icc.json + _log.txt")
