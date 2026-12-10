# -*- coding: utf-8 -*-
"""
c102c - attack the strongest counter-argument to c101/c102 IN CODE (charter s.C).

THE COUNTER-ARGUMENT (registered before this ran, origin = post-hoc within cycle102,
flagged as such):
  "b_phi ~ 0 is not an economic fact about activity time. It is arithmetic. Y is a container
   measured over ~1 day; phi is measured over 14 bars (70 min). When those 14 bars straddle an
   exchange closure, V14 collapses for a purely mechanical reason while the 1-day container is
   untouched - so ANY estimator must put ~0 weight on phi, in ANY market, with zero
   subordination content."

THE TEST: match the horizons. Compute BOTH the geometry Y and the decomposition A*phi over the
SAME window [t-288, t-15]. Then the three hypotheses have sharp, DIFFERENT predictions, because
for a random walk taken in ACTIVITY time with n_act active steps of size A:
      range ~ A * sqrt(n_act)  =>  log range = log A + 0.5*log phi + const
  H-clock   (clock vol sufficient)      : b_phi = b_A           (~1.0)
  H-subord  (RW in activity time)       : b_phi = 0.5 * b_A
  H-Aonly   (c101/c102 reading)         : b_phi = 0
Pre-stated prediction (mine, before running): b_phi lands near the RW value 0.5*b_A, i.e. the
"A only" reading is at least partly a horizon-mismatch artifact.

3 markets: US500, US100 (close npz) + XAU (ohlc npz, range = max(high)-min(low), act = TR>0).
Read-only, existing caches only. No new scan, no new path cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(102003)
STEP, W, GAP, B = 17, 288, 15, 200
L = W - GAP + 1
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y)), X]); b, *_ = np.linalg.lstsq(A, Y, rcond=None); return b[1:]

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); Ls = self.lens[pick]; tot = int(Ls.sum())
        off = np.r_[0, np.cumsum(Ls)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, Ls) + np.repeat(self.starts[pick], Ls)]

def fit(Y, X, days, which, B=B):
    b = ols(Y, X); db = DayBoot(days); v = []
    for _ in range(B):
        idx = db.draw()
        try: v.append(ols(Y[idx], X[idx])[which])
        except Exception: pass
    v = np.array(v)
    return float(b[which]), float(v.std(ddof=1)), float(np.quantile(v, .025)), float(np.quantile(v, .975))

def build(sym):
    if sym == "XAU":
        z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
        ts = z["ts"].astype(np.int64); hi = z["high"].astype(float); lo = z["low"].astype(float)
        c = z["close"].astype(float)
        pc = np.empty_like(c); pc[0] = c[0]; pc[1:] = c[:-1]
        step = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
    else:
        z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz"))
        ts = z["ts"].astype(np.int64); c = z["close"].astype(float)
        hi = lo = c
        step = np.abs(np.r_[0.0, np.diff(c)])
    act = (step > 0).astype(float)
    S = roll_sum(step, L); N = roll_sum(act, L)
    pos = np.arange(W + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    RNG = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - W)[:, None] + np.arange(L)[None, :]
        RNG[s:e] = hi[ix].max(1) - lo[ix].min(1)
    # the decomposition window is EXACTLY [t-W, t-GAP] = the same bars as the range
    j = pos - GAP                      # roll_sum(.,L)[j] covers bars j-L+1 .. j = pos-W .. pos-GAP
    V = S[j] / L; PHI = N[j] / L; price = c[pos]
    ok = np.isfinite(V) & (V > 0) & (PHI > 0) & np.isfinite(RNG) & (RNG > 0) & (price > 0)
    d = dict(yr=yr[ok], hr=hr[ok], day=day[ok], V=V[ok], PHI=PHI[ok], price=price[ok], RNG=RNG[ok])
    d["Y"] = np.log(d["RNG"] / d["price"]); d["LV"] = np.log(d["V"]); d["LPH"] = np.log(d["PHI"])
    d["LA"] = d["LV"] - d["LPH"]; d["LP"] = np.log(d["price"])
    return d

P("# c102c - matched-horizon decomposition: the counter-argument, in code")
P("")
P("Y = log( range[t-288, t-15] / price ); A and phi measured over the SAME 274 bars.")
P("Benchmarks: b_phi = b_A (clock vol sufficient) | b_phi = 0.5*b_A (random walk in activity time,")
P("Clark/Mandelbrot subordination) | b_phi = 0 (geometry rides A only = the c101/c102 reading).")
P("")
P("| market | window | n | median phi | sd(log phi) | **b_A** | **b_phi** | boot se | 95% CI | b_phi / b_A | nearest benchmark |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
WIN = {"IS 2018-2021": (2018, 2021), "OOS 2022-26H1": (2022, 2026)}
WIN_X = {"IS 2010-2017": (2010, 2017), "OOS 2018-26H1": (2018, 2026)}
res = {}
for sym in ("US500", "US100", "XAU"):
    d = build(sym)
    wins = WIN_X if sym == "XAU" else WIN
    for w, (a, b_) in wins.items():
        m = (d["yr"] >= a) & (d["yr"] <= b_)
        X = np.column_stack([d["LA"][m], d["LPH"][m], d["LP"][m]])
        bA = ols(d["Y"][m], X)[0]
        bp, se, lo, hi = fit(d["Y"][m], X, d["day"][m], 1)
        ratio = bp / bA
        near = min((("b_phi=b_A", abs(ratio - 1.0)), ("RW 0.5*b_A", abs(ratio - 0.5)), ("0 (A only)", abs(ratio))),
                   key=lambda z: z[1])[0]
        res[f"{sym}|{w}"] = dict(n=int(m.sum()), bA=float(bA), bphi=bp, se=se, lo=lo, hi=hi,
                                 ratio=float(ratio), nearest=near,
                                 med_phi=float(np.median(d["PHI"][m])), sd=float(d["LPH"][m].std()))
        P(f"| {sym} | {w} | {m.sum():,} | {np.median(d['PHI'][m]):.3f} | {d['LPH'][m].std():.4f} | "
          f"**{bA:+.4f}** | **{bp:+.4f}** | {se:.4f} | [{lo:+.4f}, {hi:+.4f}] | **{ratio:+.3f}** | {near} |")
P("")
P(f"t={time.time()-T0:.1f}s")
P("")
P("## Reading")
P("")
P("At the 70-minute horizon (c101 gold / c102 indices) b_phi/b_A was 0.08-0.27.")
P("At the MATCHED (1-day) horizon the same ratio is printed above. If it jumps to ~0.5 or ~1.0,")
P("the '70-min dilution cannot move a 1-day container' artifact explains the earlier result and")
P("the 'geometry rides A only' reading must be downgraded to 'horizon-mismatch'.")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(step=STEP, W=W, GAP=GAP, L=L, B=B, runtime_s=round(time.time() - T0, 1)), rows=res),
          open(os.path.join(D, "c102c_matched_horizon.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c102c_matched_horizon_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c102c_matched_horizon_result.md / .json")
