# -*- coding: utf-8 -*-
"""
c107d - POST-HOC discriminator (methodology candidate 316: write the test at the coordinate where the
alternative predicts a specific SHAPE, not where the effect merely persists).

c107c part D found that block-balanced signs with B=32 reproduce ~86% of the zeta gap while landing
near the real lag-1 reversal rate. c107c part B found that a size-blind state gradient also reaches
the gap, but only at ~80x the observed dose.

Both are therefore candidates for "what the zeta gap is". They make DIFFERENT predictions for the
multi-horizon reversal profile rev(h) = P[sign(dp_t) != sign(dp_{t+h})]:
  - block balancing at scale B  => rev(h) stays above 0.5 out to h ~ B, then falls below 0.5
  - lag-1 Markov (any conditioning) => rev(h) is EXACTLY 0.5 for h >= 2
  - REAL gold (rf105 1-7) => rev decays over about 3 bars and is ~0.5 by h=6

This script measures rev(h) for REAL and for each synthetic class on identical bars. No fits, no
regression - pure counting, so it is fast and cannot be confounded by the FE design.

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5. No R, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1070304)
LW = 274
HS = (1, 2, 3, 4, 6, 12, 24, 48, 96)
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc); nz = mag > 0
nzi = np.flatnonzero(nz)
Vbar = roll_sum(mag, LW) / LW
yrb = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
dow = ((ts // 86400 + 4) % 7).astype(np.int64); wkend = (dow == 0) | (dow == 6)
sel = nz & (yrb >= 2018) & (yrb <= 2026) & np.isfinite(Vbar) & (~wkend)
FP = json.load(open(os.path.join(D, "c107a_state_footprint.json")))["windows"]["OOS 2018-2026H1"]
lv = np.searchsorted(np.array(FP["state_cuts"]), np.nan_to_num(Vbar, nan=-1.0), side="right")
lv_nz = lv[nzi]
CC = json.load(open(os.path.join(D, "c107c_response_sweep.json")))

def rev_profile(s):
    """rev(h) over bars where bar t is in `sel` and bar t+h is non-flat. Signs from s (0 = flat)."""
    r = {}
    for h in HS:
        ok = np.zeros(len(mag), bool); ok[:-h] = sel[:-h] & nz[h:]
        i = np.flatnonzero(ok)
        r[h] = (float((s[i] != s[i + h]).mean()), int(len(i)))
    return r

def block_signs(B, rr):
    n = len(nzi); blk = (np.arange(n) // B)
    o = np.argsort(blk.astype(np.float64) + rr.random(n), kind="stable")
    cnt = np.bincount(blk); start = np.r_[0, np.cumsum(cnt)[:-1]]
    v = np.where((np.arange(n) - start[blk]) < (cnt[blk] // 2), 1.0, -1.0)
    s = np.zeros(len(mag)); s[nzi[o]] = v
    return s

def markov_state(A, rr):
    pv = np.clip(0.5 + A * (2 - np.arange(5)) / 2.0, 0.01, 0.99)
    pr = np.empty(len(nzi)); pr[0] = 0.0; pr[1:] = pv[lv_nz[:-1]]
    mult = np.where(rr.random(len(nzi)) < pr, -1.0, 1.0)
    s = np.zeros(len(mag)); s[nzi] = np.cumprod(mult)
    return s

P("# c107d - multi-horizon reversal fingerprint: which candidate class matches REAL gold?")
P("")
P("rev(h) = P[sign(dp_t) != sign(dp_{t+h})] on OOS 2018-2026H1 bars. No regression, pure counting.")
P("")
arms = [("REAL gold", np.sign(dc), None, None)]
for B in (8, 32, 137):
    arms.append((f"block-balanced B={B}", None, "block", B))
for A in (0.10, 0.25):
    arms.append((f"state-gradient A={A:.2f} (lag-1)", None, "markov", A))

hdr = " | ".join(f"h={h}" for h in HS)
P(f"| sign process | zeta displacement (c107c) | {hdr} |")
P("|---|---|" + "---|" * len(HS))
RES = {}
for nm, s_fixed, kind, par in arms:
    if s_fixed is not None:
        prof = rev_profile(s_fixed); disp = CC["meta"]["gap_required"]
    else:
        ps = []
        for _ in range(3):
            s = block_signs(par, rng) if kind == "block" else markov_state(par, rng)
            ps.append(rev_profile(s))
        prof = {h: (float(np.mean([p[h][0] for p in ps])), ps[0][h][1]) for h in HS}
        key = str(par) if kind == "block" else f"{par:.2f}"
        src = CC["blockbalanced"] if kind == "block" else CC["state_sweep"]
        disp = src[key]["disp"] if key in src else float("nan")
    RES[nm] = dict(profile={str(h): prof[h][0] for h in HS}, n={str(h): prof[h][1] for h in HS},
                   zeta_disp=float(disp))
    P(f"| {nm} | {disp:+.4f} | " + " | ".join(f"{prof[h][0]:.4f}" for h in HS) + " |")
P("")
P(f"(n per cell: " + ", ".join(f"h={h}: {RES['REAL gold']['n'][str(h)]:,}" for h in HS) + ")")
P("")

real = RES["REAL gold"]["profile"]
P("## Discrimination - absolute deviation from REAL, summed over h>=2 (the coordinate lag-1 cannot touch)")
P("")
P("| sign process | sum_h>=2 |rev(h) - REAL| | rev(1) vs REAL 0.5138 | verdict |")
P("|---|---|---|---|")
for nm in RES:
    if nm == "REAL gold":
        continue
    dsum = sum(abs(RES[nm]["profile"][str(h)] - real[str(h)]) for h in HS if h >= 2)
    RES[nm]["dev_h2plus"] = float(dsum)
    v = ("matches the h>=2 shape" if dsum < 0.02 else
         ("too much long memory" if RES[nm]["profile"]["12"] > real["12"] + 0.004 else "too little"))
    P(f"| {nm} | **{dsum:.4f}** | {RES[nm]['profile']['1']:.4f} | {v} |")
P("")
P("**Reference**: a pure lag-1 Markov process predicts rev(h)=0.5000 exactly for every h>=2, so its "
  f"deviation from REAL over h>=2 is fixed at {sum(abs(0.5 - real[str(h)]) for h in HS if h >= 2):.4f} "
  "no matter how it is conditioned.")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(window="OOS 2018-2026H1", horizons=list(HS), seed=1070304,
                         runtime_s=round(time.time() - T0, 1), note="POST-HOC, not pre-registered"),
               arms=RES), open(os.path.join(D, "c107d_horizon_fingerprint.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c107d_horizon_fingerprint_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c107d_horizon_fingerprint_result.md / .json")
