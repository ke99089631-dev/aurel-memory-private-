# -*- coding: utf-8 -*-
"""
refute_c102_probe - cheap reconnaissance before the real attacks on cycle102.

Three things I need to know before writing the refutation scripts:
  (1) is `risk` CENSORED? the path cache's frozen params contain MIN_SL_W = 3.0.
      a floor on the dependent variable attenuates ALL coefficients, and it binds
      MORE in the low-price/low-vol era -> would explain b_A 0.17 (2010-17) vs 0.64 (2024-26)
      WITHOUT any "wall is an amplitude object" content.
  (2) how fast do logA(274) and logphi(274) DECORRELATE with lag? if logphi decays much
      faster than logA, any object measured over an EARLIER window than X gets its
      b_phi attenuated much harder than its b_A -> ratio collapses mechanically.
  (3) does the path cache carry anything that pins the wall's AGE (c102 says "needs field")?

Read-only. No orders. Writes only under AUREL_RESEARCH/data.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); hi = z["high"].astype(float); lo = z["low"].astype(float); c = z["close"].astype(float)
pc = np.empty_like(c); pc[0] = c[0]; pc[1:] = c[:-1]
tr = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
act = (tr > 0).astype(float)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
P("# refute_c102_probe")
P("")
P(f"path cache frozen params = {cache.get('frozen')}")
P(f"cache top-level keys = {sorted([k for k in cache.keys() if k != 'trades'])}")
P(f"trade keys = {sorted(TRD[0].keys())}")
P(f"n trades = {len(TRD):,}")
P("")

risk = np.array([float(t["risk"]) for t in TRD])
yr = np.array([int(t["year"]) for t in TRD])
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)
price = c[i0]

P("## (1) is `risk` censored at MIN_SL_W = 3.0 ?")
P("")
P("| era | n | min risk | share risk<=3.001 | share risk<=3.05 | share risk<=3.5 | p10 | p50 | p90 | median price |")
P("|---|---|---|---|---|---|---|---|---|---|")
for nm, (a, b) in {"2010-2017": (2010, 2017), "2018-2023": (2018, 2023), "2024-26H1": (2024, 2026),
                   "16y": (2010, 2026)}.items():
    m = (yr >= a) & (yr <= b)
    r = risk[m]
    P(f"| {nm} | {m.sum():,} | {r.min():.4f} | {float((r <= 3.001).mean()):.4f} | {float((r <= 3.05).mean()):.4f} | "
      f"{float((r <= 3.5).mean()):.4f} | {np.quantile(r, .10):.3f} | {np.median(r):.3f} | {np.quantile(r, .90):.3f} | "
      f"{np.median(price[m]):.1f} |")
P("")
# atoms
vals, cnt = np.unique(np.round(risk, 4), return_counts=True)
top = np.argsort(-cnt)[:8]
P(f"top repeated risk values (rounded 4dp): " +
  ", ".join(f"{vals[i]:.4f}x{cnt[i]}" for i in top))
P("")

P("## (2) decorrelation of logA(274) and logphi(274) with lag (uniform grid, 2010-26)")
P("")
W, GAP = 288, 15
L = W - GAP + 1
S, N = roll_sum(tr, L), roll_sum(act, L)
pos = np.arange(W + 2100, len(c) - 10, 17)
j = pos - GAP
V = S[j] / L; PHI = N[j] / L
okb = np.isfinite(V) & (V > 0) & (PHI > 0)
P("| lag (bars) | ~span | corr(logA_t, logA_t-lag) | corr(logphi_t, logphi_t-lag) | ratio phi/A |")
P("|---|---|---|---|---|")
span = {0: "0", 72: "6h", 144: "12h", 288: "1d", 576: "2d", 864: "3d", 1440: "5d", 2016: "7d"}
for lag in (0, 72, 144, 288, 576, 864, 1440, 2016):
    j2 = pos - GAP - lag
    V2 = S[j2] / L; PHI2 = N[j2] / L
    m = okb & np.isfinite(V2) & (V2 > 0) & (PHI2 > 0)
    la, la2 = np.log(V[m]) - np.log(PHI[m]), np.log(V2[m]) - np.log(PHI2[m])
    lp, lp2 = np.log(PHI[m]), np.log(PHI2[m])
    ca = float(np.corrcoef(la, la2)[0, 1]); cp = float(np.corrcoef(lp, lp2)[0, 1])
    P(f"| {lag} | {span[lag]} | {ca:+.4f} | {cp:+.4f} | {cp/ca if ca else float('nan'):+.3f} |")
P("")

P("## (3) anything in the cache that pins the wall's age?")
P("")
t0 = TRD[0]
P("| key | sample value | dtype |")
P("|---|---|---|")
for k in sorted(t0.keys()):
    P(f"| {k} | {t0[k]!r} | {type(t0[k]).__name__} |")
P("")
P(f"runtime {time.time()-T0:.1f}s")
open(os.path.join(D, "refute_c102_probe.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/refute_c102_probe.md")
