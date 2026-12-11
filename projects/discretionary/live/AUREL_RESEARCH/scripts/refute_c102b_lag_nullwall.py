# -*- coding: utf-8 -*-
"""
refute_c102b - ATTACK 2 on cycle102: the misalignment mechanism, quantified WITHOUT the
"wall age" field that cycle102 declared a blocker ("needs field").

TARGET (cycle102 s.1-8 + s.5 + conclusion (5)(6)):
  "horizon sweep 6h/1d/3d all keep wall ratio <= 0.182 << range ~0.45 => counter-argument v2
   is rejected; the dissociation is a property of the OBJECT, not of the horizon."
  s.5 registers the real counter (the wall is OLDER than the measurement window) but declares
  it undecidable here: "needs field = wall formation time / age".

WHY THEIR SWEEP CANNOT SETTLE IT: c102e varies W for Y and X TOGETHER. It only ever tests
ALIGNED windows of different LENGTH. The age confound is not about length, it is about
DISPLACEMENT. That spec is never run in cycle102.

AND IT IS TESTABLE NOW, with no new field, because we have an object whose law IS KNOWN on
this exact sample: the 274-bar range (ratio ~0.45). Displace the range's window back by D bars
while leaving (A, phi) at [entry-288, entry-15], and read the transfer function.

refute_c102_probe already gives the mechanism: corr at lag 288 is 0.537 for logA but only
0.171 for logphi (ratio 0.32); at 2-3 days logphi goes NEGATIVE; at exactly 2016 bars (1 week)
logphi returns IN PHASE at +0.98. So:

  PRE-STATED PREDICTIONS (committed before the numbers print):
   Q1 the known-law range's ratio falls steeply with displacement and reaches the wall's
      0.05-0.18 band at a displacement of ~1-3 days, with b_A staying far above b_phi's decay.
   Q2 the collapse is NOT monotone in displacement: at D = 2016 (one week, phi back in phase)
      the ratio RECOVERS. An "object property" story predicts nothing of the kind; a
      misalignment story predicts it exactly. This is the discriminating test.
   Q3 the analytic attenuation plim = Sxx^-1 Sxx(D) . (1, 0.5) reproduces the measured
      displaced ratios -> mechanism confirmed as pure measurement displacement.
   Q4 a NULL WALL built from nothing but price geometry + the production floor
      (risk = |entry - extreme of the window ending D bars before entry|, floored at 3.0)
      reproduces the real wall's b_A ~ 0.3 and ratio ~0.07-0.15 at plausible ages.

Read-only, existing caches only. No new scan, no new path cache, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(1020912)
W, GAP, B = 288, 15, 200
L = W - GAP + 1
FLOOR = 3.0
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

def fit2(Y, X, days, B=B):
    b = ols(Y, X); db = DayBoot(days); vA, vP, vR = [], [], []
    for _ in range(B):
        idx = db.draw()
        try:
            bb = ols(Y[idx], X[idx]); vA.append(bb[0]); vP.append(bb[1]); vR.append(bb[1] / bb[0])
        except Exception: pass
    vA, vP, vR = map(np.array, (vA, vP, vR))
    return dict(bA=float(b[0]), bphi=float(b[1]), ratio=float(b[1] / b[0]),
                r_lo=float(np.quantile(vR, .025)), r_hi=float(np.quantile(vR, .975)),
                phi_lo=float(np.quantile(vP, .025)), phi_hi=float(np.quantile(vP, .975)))

# ---------------------------------------------------------------- data
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); hi = z["high"].astype(float); lo = z["low"].astype(float); c = z["close"].astype(float)
pc = np.empty_like(c); pc[0] = c[0]; pc[1:] = c[:-1]
tr = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
act = (tr > 0).astype(float)
S, N = roll_sum(tr, L), roll_sum(act, L)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
side = np.array([str(t["side"]) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)

DISP = [0, 36, 72, 144, 288, 432, 576, 864, 1440, 2016, 4032]
MAXD = max(DISP)
ok = (i0 - GAP >= L + MAXD) & (i0 < len(c))
P("# refute_c102b - displacement transfer function on a KNOWN-LAW object, and a NULL WALL")
P("")
P(f"sample = the same path-cache setups, restricted to those with {MAXD} bars of extra history "
  f"so every displacement uses the identical rows: n = {int(ok.sum()):,} (of {len(i0):,}).")
P("")

i0, risk, yr, side, cts = i0[ok], risk[ok], yr[ok], side[ok], cts[ok]
day = cts // 86400
j = i0 - GAP
V = S[j] / L; PHI = N[j] / L; price = c[i0]
fin = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0)
i0, risk, yr, side, cts, day, V, PHI, price = (a[fin] for a in (i0, risk, yr, side, cts, day, V, PHI, price))
LPH = np.log(PHI); LA = np.log(V) - LPH; LP = np.log(price)
X = np.column_stack([LA, LPH, LP])
Yw = np.log(risk / price)
cens_share = float((risk <= FLOOR + 1e-9).mean())

def disp_range(Dlag):
    """max(high)-min(low) over bars [i0-W-Dlag, i0-GAP-Dlag]"""
    R = np.full(len(i0), np.nan)
    for s in range(0, len(i0), 4000):
        e = min(s + 4000, len(i0))
        ix = (i0[s:e] - W - Dlag)[:, None] + np.arange(L)[None, :]
        R[s:e] = hi[ix].max(1) - lo[ix].min(1)
    return R

def disp_extreme(Dlag):
    """the level a 'wall' would be: extreme of the window ending Dlag bars before entry.
       BUY -> support = min(low); SELL -> resistance = max(high).  risk = |entry - level|"""
    out_ = np.full(len(i0), np.nan)
    isbuy = side == "BUY"
    for s in range(0, len(i0), 4000):
        e = min(s + 4000, len(i0))
        ix = (i0[s:e] - W - Dlag)[:, None] + np.arange(L)[None, :]
        mn = lo[ix].min(1); mx = hi[ix].max(1)
        lev = np.where(isbuy[s:e], mn, mx)
        out_[s:e] = np.abs(c[i0[s:e]] - lev)
    return out_

# baseline wall on this row set
bw = fit2(Yw, X, day)
P(f"wall baseline on this row set: b_A {bw['bA']:+.4f}  b_phi {bw['bphi']:+.4f}  "
  f"**ratio {bw['ratio']:+.3f}** [{bw['r_lo']:+.3f},{bw['r_hi']:+.3f}]   (c102d 16y: 0.300 / 0.021 / 0.069)")
P(f"censored share on this row set = {cens_share:.4f}")
P("")

# ---------------------------------------------------------------- Q1/Q2 transfer function
P("## 1. ATTACK Q1/Q2 - displace the RANGE's window by D bars, keep (A,phi) at [entry-288, entry-15]")
P("")
P("The range's true law on aligned windows is b_A=1, b_phi=0.5 (ratio 0.5). Displacement adds NO")
P("new economics - only measurement misalignment, which is exactly what 'the wall is older than")
P("the window' means. Also shown: the same displaced range passed through the production 3.0 floor.")
P("")
P("| D (bars) | ~span | corr(logA,logA_D) | corr(logphi,logphi_D) | b_A | b_phi | **ratio** | 95% CI | **+3.0 floor: ratio** | 95% CI |")
P("|---|---|---|---|---|---|---|---|---|---|")
span = {0: "0", 36: "3h", 72: "6h", 144: "12h", 288: "1d", 432: "36h", 576: "2d", 864: "3d",
        1440: "5d", 2016: "7d", 4032: "14d"}
tf = {}
for Dl in DISP:
    R = disp_range(Dl)
    jD = i0 - GAP - Dl
    VD = S[jD] / L; PHID = N[jD] / L
    m = np.isfinite(R) & (R > 0) & np.isfinite(VD) & (VD > 0) & (PHID > 0)
    LAD = np.log(VD[m]) - np.log(PHID[m]); LPHD = np.log(PHID[m])
    cA = float(np.corrcoef(LA[m], LAD)[0, 1]); cP = float(np.corrcoef(LPH[m], LPHD)[0, 1])
    f = fit2(np.log(R[m] / price[m]), X[m], day[m])
    k = FLOOR / float(np.quantile(R[m], cens_share))
    ff = fit2(np.log(np.maximum(k * R[m], FLOOR) / price[m]), X[m], day[m], B=120)
    tf[Dl] = dict(n=int(m.sum()), corrA=cA, corrPhi=cP, **{kk: f[kk] for kk in ("bA", "bphi", "ratio", "r_lo", "r_hi")},
                  fl_ratio=ff["ratio"], fl_lo=ff["r_lo"], fl_hi=ff["r_hi"], fl_bA=ff["bA"])
    P(f"| {Dl} | {span[Dl]} | {cA:+.3f} | {cP:+.3f} | {f['bA']:+.3f} | {f['bphi']:+.4f} | "
      f"**{f['ratio']:+.3f}** | [{f['r_lo']:+.3f},{f['r_hi']:+.3f}] | **{ff['ratio']:+.3f}** | "
      f"[{ff['r_lo']:+.3f},{ff['r_hi']:+.3f}] |")
P("")

# ---------------------------------------------------------------- Q3 analytic attenuation
P("## 2. ATTACK Q3 - analytic attenuation: plim b_hat = Sxx^-1 Sxx(D) . (1, 0.5)")
P("")
P("If displacement alone explains the collapse, the measured displaced ratio must equal the")
P("coefficient you get by projecting the TRUE law (1, 0.5) at the displaced window onto the")
P("measured window. No free parameters.")
P("")
P("| D | predicted b_A | predicted b_phi | **predicted ratio** | measured ratio | abs diff |")
P("|---|---|---|---|---|---|")
an = {}
for Dl in DISP:
    jD = i0 - GAP - Dl
    VD = S[jD] / L; PHID = N[jD] / L
    m = np.isfinite(VD) & (VD > 0) & (PHID > 0)
    Z = np.column_stack([np.ones(m.sum()), LA[m], LPH[m], LP[m]])
    Zt = np.column_stack([np.log(VD[m]) - np.log(PHID[m]), np.log(PHID[m])])
    coef = np.linalg.lstsq(Z, Zt, rcond=None)[0]       # regress displaced X on measured X
    pA = coef[1, 0] * 1.0 + coef[1, 1] * 0.5
    pP = coef[2, 0] * 1.0 + coef[2, 1] * 0.5
    an[Dl] = dict(pA=float(pA), pPhi=float(pP), pratio=float(pP / pA), meas=tf[Dl]["ratio"])
    P(f"| {Dl} | {pA:+.3f} | {pP:+.4f} | **{pP/pA:+.3f}** | {tf[Dl]['ratio']:+.3f} | "
      f"{abs(pP/pA - tf[Dl]['ratio']):.3f} |")
P("")

# ---------------------------------------------------------------- Q4 null wall
P("## 3. ATTACK Q4 - a NULL WALL: pure price geometry + the production 3.0 floor, zero content")
P("")
P("risk_null = |entry close - extreme of the 274-bar window ending D bars before entry|, where the")
P("extreme is the LOW for BUY and the HIGH for SELL (exactly what a support/resistance level is),")
P("then floored at MIN_SL_W = 3.0 like the real cache. If this reproduces the real wall's")
P("(b_A ~ 0.30, ratio ~0.07), then 'the wall does not count steps' says nothing about walls.")
P("")
P("| D (age, bars) | ~span | median risk_null | cens share | b_A | b_phi | **ratio** | 95% CI | real wall |")
P("|---|---|---|---|---|---|---|---|---|")
nw = {}
for Dl in DISP:
    pr = disp_extreme(Dl)
    m = np.isfinite(pr) & (pr > 0)
    prc = np.maximum(pr[m], FLOOR)
    f = fit2(np.log(prc / price[m]), X[m], day[m], B=120)
    nw[Dl] = dict(n=int(m.sum()), med=float(np.median(prc)), cens=float((pr[m] <= FLOOR).mean()),
                  **{kk: f[kk] for kk in ("bA", "bphi", "ratio", "r_lo", "r_hi")})
    P(f"| {Dl} | {span[Dl]} | {np.median(prc):.2f} | {float((pr[m]<=FLOOR).mean()):.3f} | {f['bA']:+.3f} | "
      f"{f['bphi']:+.4f} | **{f['ratio']:+.3f}** | [{f['r_lo']:+.3f},{f['r_hi']:+.3f}] | "
      f"{bw['ratio']:+.3f} (b_A {bw['bA']:+.3f}) |")
P("")
P("### 3b. the same null wall WITHOUT the floor (isolates geometry from censoring)")
P("")
P("| D | b_A | b_phi | **ratio** | 95% CI |")
P("|---|---|---|---|---|")
nw2 = {}
for Dl in (0, 288, 864, 2016):
    pr = disp_extreme(Dl)
    m = np.isfinite(pr) & (pr > 0)
    f = fit2(np.log(pr[m] / price[m]), X[m], day[m], B=120)
    nw2[Dl] = {kk: f[kk] for kk in ("bA", "bphi", "ratio", "r_lo", "r_hi")}
    P(f"| {Dl} | {f['bA']:+.3f} | {f['bphi']:+.4f} | **{f['ratio']:+.3f}** | [{f['r_lo']:+.3f},{f['r_hi']:+.3f}] |")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(W=W, GAP=GAP, B=B, FLOOR=FLOOR, n=int(len(Yw)), cens_share=cens_share,
                         runtime_s=round(time.time() - T0, 1)),
               wall_baseline=bw, transfer=tf, analytic=an, nullwall=nw, nullwall_nofloor=nw2),
          open(os.path.join(D, "refute_c102b_lag_nullwall.json"), "w"), indent=1, default=float)
open(os.path.join(D, "refute_c102b_lag_nullwall.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/refute_c102b_lag_nullwall.md / .json")
