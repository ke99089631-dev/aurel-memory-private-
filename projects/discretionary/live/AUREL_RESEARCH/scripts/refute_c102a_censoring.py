# -*- coding: utf-8 -*-
"""
refute_c102a - ATTACK 1 on cycle102's central claim.

TARGET (cycle102 s.1-7/1-8 + conclusion (6) + s.9 "continue / strengthened"):
  "the day RANGE obeys the activity-time random walk (b_phi/b_A ~ 0.45-0.63) but the WALL WIDTH
   rides per-active-bar amplitude only (ratio <= 0.155, 0.5 overwhelmingly excluded) => the
   dissociation is a property of the OBJECT."

MY ATTACK (pre-stated before running, mechanism found in refute_c102_probe):
  `risk` is NOT a free geometric quantity. The path cache's own frozen params carry
  MIN_SL_W = 3.0, and the probe shows `risk` is LEFT-CENSORED AT EXACTLY 3.0 for
  25.8% of all setups - 29.4% in 2010-2017, 13.9% in 2024-26H1. cycle102 printed those
  frozen params in its own c102e output and regressed log(risk/price) by plain OLS anyway.
  A floor on the dependent variable attenuates OLS coefficients, and the binding share is
  perfectly rank-ordered with the b_A they report:
        censored 29.4% -> b_A 0.170 | ~24% -> 0.373 | 13.9% -> 0.636 | 25.8% -> 0.300
  (structural scale-equivariance requires b_A = 1.0, which is what the uncensored range gives.)

  PREDICTION I am committing to before the numbers print:
   P1 removing the censored observations raises b_A materially (toward 1.0) in every window;
   P2 the RATIO b_phi/b_A rises too (the ratio is lowest exactly where censoring is worst);
   P3 the decisive one - take the RANGE, an object whose law is KNOWN here (ratio ~0.45),
      scale it into price units and apply THE SAME 3.0 floor at the SAME binding share.
      If the ratio collapses from ~0.45 toward the wall's 0.05-0.15, then the "dissociation"
      is the measurement floor, not the object, and claim (6) is broken.
   P4 a positive control (inject the true law into the wall sample) recovers 0.5 when
      uncensored and loses it when the floor is applied.

Read-only, existing caches only. No new scan, no new path cache, no orders.
Writes only AUREL_RESEARCH/data.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(1020911)
W, GAP, B = 288, 15, 300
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
    """day-cluster bootstrap, identical construction to c102c/d/e"""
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
                bA_lo=float(np.quantile(vA, .025)), bA_hi=float(np.quantile(vA, .975)),
                se_phi=float(vP.std(ddof=1)),
                phi_lo=float(np.quantile(vP, .025)), phi_hi=float(np.quantile(vP, .975)),
                r_lo=float(np.quantile(vR, .025)), r_hi=float(np.quantile(vR, .975)))

def row(nm, n, f, extra=""):
    P(f"| {nm} | {n:,} | **{f['bA']:+.4f}** [{f['bA_lo']:+.3f},{f['bA_hi']:+.3f}] | **{f['bphi']:+.4f}** "
      f"[{f['phi_lo']:+.4f},{f['phi_hi']:+.4f}] | **{f['ratio']:+.3f}** | [{f['r_lo']:+.3f},{f['r_hi']:+.3f}] |{extra}")

# ---------------------------------------------------------------- data (exact c102d sample)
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
jh = np.array([int(t["jh"]) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)
j = i0 - GAP
good = j >= L
V = np.full(len(i0), np.nan); PHI = np.full(len(i0), np.nan)
V[good] = S[j[good]] / L; PHI[good] = N[j[good]] / L
price = c[i0]
# range over the SAME 274 bars (the known-law object, exactly as c102c/e build it)
RNG = np.full(len(i0), np.nan)
gi = np.flatnonzero(good)
for s in range(0, len(gi), 4000):
    e = min(s + 4000, len(gi)); sel = gi[s:e]
    ix = (i0[sel] - W)[:, None] + np.arange(L)[None, :]
    RNG[sel] = hi[ix].max(1) - lo[ix].min(1)
ok = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & np.isfinite(RNG) & (RNG > 0)
V, PHI, price, risk, yr, jh, cts, RNG = (a[ok] for a in (V, PHI, price, risk, yr, jh, cts, RNG))
day = cts // 86400
LPH = np.log(PHI); LA = np.log(V) - LPH; LP = np.log(price)
X = np.column_stack([LA, LPH, LP])
Yw = np.log(risk / price)
cens = risk <= FLOOR + 1e-9

WINS = {"IS 2010-2017": (2010, 2017), "OOS 2018-26H1": (2018, 2026),
        "recent 2024-26H1": (2024, 2026), "16y pooled": (2010, 2026)}

P("# refute_c102a - the wall/range dissociation vs the MIN_SL_W = 3.0 floor")
P("")
P(f"sample rebuilt to c102d spec: n = {len(Yw):,}, W={W}, GAP={GAP} (274 bars, no lookahead), "
  f"Y = log(risk/price), controls = logA, logphi, logP. Day-cluster bootstrap B={B}.")
P(f"frozen params of the path cache = {cache.get('frozen')}  <- MIN_SL_W = 3.0")
P(f"censored share (risk <= 3.0) = {float(cens.mean()):.4f}  ({int(cens.sum()):,} of {len(risk):,})")
P("")

# ---------------------------------------------------------------- 0. replication
P("## 0. replication of c102d (must match: b_A 0.1696/0.3733/0.6355/0.3002, ratio 0.053/0.115/0.127/0.069)")
P("")
P("| window | n | b_A [95%] | b_phi [95%] | ratio | 95% CI(ratio) |")
P("|---|---|---|---|---|---|")
base = {}
for nm, (a, b_) in WINS.items():
    m = (yr >= a) & (yr <= b_)
    base[nm] = fit2(Yw[m], X[m], day[m]); row(nm, int(m.sum()), base[nm])
P("")

# ---------------------------------------------------------------- 1. drop the floor
P("## 1. ATTACK P1/P2 - same regression on the UNCENSORED subsample only (risk > 3.0)")
P("")
P("| window | n | b_A [95%] | b_phi [95%] | ratio | 95% CI(ratio) | censored share dropped |")
P("|---|---|---|---|---|---|---|")
unc = {}
for nm, (a, b_) in WINS.items():
    m = (yr >= a) & (yr <= b_) & (~cens)
    m0 = (yr >= a) & (yr <= b_)
    unc[nm] = fit2(Yw[m], X[m], day[m])
    row(nm, int(m.sum()), unc[nm], f" {float(cens[m0].mean()):.3f} |")
P("")
P("## 1b. harder clearance of the floor (risk >= 3.6 = floor + ~1 median-abs step)")
P("")
P("| window | n | b_A [95%] | b_phi [95%] | ratio | 95% CI(ratio) |")
P("|---|---|---|---|---|---|")
unc2 = {}
for nm, (a, b_) in WINS.items():
    m = (yr >= a) & (yr <= b_) & (risk >= 3.6)
    if m.sum() < 500: continue
    unc2[nm] = fit2(Yw[m], X[m], day[m]); row(nm, int(m.sum()), unc2[nm])
P("")

# ---------------------------------------------------------------- 2. Tobit
P("## 2. censored (Tobit) MLE - left censoring at c_i = log(3.0 / price_i), varies by obs")
P("")
tob = {}
try:
    from scipy.optimize import minimize
    from scipy.stats import norm
    for nm, (a, b_) in WINS.items():
        m = (yr >= a) & (yr <= b_)
        Ym, Xm = Yw[m], X[m]
        ci = np.log(FLOOR / price[m]); cm = cens[m]
        Xd = np.column_stack([np.ones(m.sum()), Xm])
        b0 = np.linalg.lstsq(Xd, Ym, rcond=None)[0]
        s0 = float(np.std(Ym - Xd @ b0))
        def nll(p):
            bb = p[:-1]; s = np.exp(p[-1]); xb = Xd @ bb
            llu = norm.logpdf((Ym[~cm] - xb[~cm]) / s) - np.log(s)
            llc = norm.logcdf((ci[cm] - xb[cm]) / s)
            return -(llu.sum() + llc.sum())
        r = minimize(nll, np.r_[b0, np.log(s0)], method="L-BFGS-B")
        bA, bP = float(r.x[1]), float(r.x[2])
        tob[nm] = dict(bA=bA, bphi=bP, ratio=bP / bA, sigma=float(np.exp(r.x[-1])), ok=bool(r.success))
    P("| window | n | Tobit b_A | Tobit b_phi | **Tobit ratio** | OLS ratio | sigma | converged |")
    P("|---|---|---|---|---|---|---|---|")
    for nm, (a, b_) in WINS.items():
        m = (yr >= a) & (yr <= b_); t = tob[nm]
        P(f"| {nm} | {m.sum():,} | {t['bA']:+.4f} | {t['bphi']:+.4f} | **{t['ratio']:+.3f}** | "
          f"{base[nm]['ratio']:+.3f} | {t['sigma']:.4f} | {t['ok']} |")
except Exception as ex:
    P(f"(Tobit skipped: {ex})")
P("")

# ---------------------------------------------------------------- 3. the decisive simulation
P("## 3. ATTACK P3 (decisive) - apply the SAME 3.0 floor to the RANGE, whose law is KNOWN here")
P("")
P("The range over the same 274 bars gives ratio ~0.45 (c102c/e). Scale it into price units by a")
P("constant k per window so that the share hitting the 3.0 floor EQUALS the wall's censored share,")
P("then re-run the identical regression. If the ratio collapses toward the wall's value, the")
P("dissociation is the floor, not the object.")
P("")
P("| window | n | target cens | k | realised cens | ratio UNCENSORED | ratio WITH 3.0 floor | b_A unc | b_A floored | wall ratio |")
P("|---|---|---|---|---|---|---|---|---|---|")
sim = {}
for nm, (a, b_) in WINS.items():
    m = (yr >= a) & (yr <= b_)
    tgt = float(cens[m].mean())
    q = np.quantile(RNG[m] / price[m], tgt)          # scale so that share below floor matches
    k = FLOOR / (q * np.median(price[m]))            # first guess
    # solve k exactly: share( k*RNG <= 3.0 ) = tgt  ->  k = 3.0 / quantile(RNG, tgt)
    k = FLOOR / float(np.quantile(RNG[m], tgt))
    pr = k * RNG[m]
    prc = np.maximum(pr, FLOOR)
    fu = fit2(np.log(pr / price[m]), X[m], day[m], B=150)
    fc = fit2(np.log(prc / price[m]), X[m], day[m], B=150)
    sim[nm] = dict(k=k, tgt=tgt, realised=float((pr <= FLOOR + 1e-12).mean()),
                   unc=fu, floored=fc, wall=base[nm]['ratio'])
    P(f"| {nm} | {m.sum():,} | {tgt:.3f} | {k:.4f} | {float((pr<=FLOOR+1e-12).mean()):.3f} | "
      f"**{fu['ratio']:+.3f}** [{fu['r_lo']:+.3f},{fu['r_hi']:+.3f}] | "
      f"**{fc['ratio']:+.3f}** [{fc['r_lo']:+.3f},{fc['r_hi']:+.3f}] | "
      f"{fu['bA']:+.3f} | {fc['bA']:+.3f} | {base[nm]['ratio']:+.3f} |")
P("")
P("### 3b. floor severity sweep on the same known-law object (16y sample)")
P("")
P("| imposed censoring share | k | ratio | 95% CI | b_A |")
P("|---|---|---|---|---|")
sweep = []
for tgt in (0.0, 0.05, 0.10, 0.20, 0.26, 0.35, 0.50, 0.65):
    if tgt <= 0:
        pr = RNG.copy(); kk = 1.0
    else:
        kk = FLOOR / float(np.quantile(RNG, tgt)); pr = np.maximum(kk * RNG, FLOOR)
    f = fit2(np.log(pr / price), X, day, B=120)
    sweep.append(dict(tgt=tgt, k=kk, **{kk2: f[kk2] for kk2 in ("bA", "bphi", "ratio", "r_lo", "r_hi")}))
    P(f"| {tgt:.2f} | {kk:.4f} | **{f['ratio']:+.3f}** | [{f['r_lo']:+.3f},{f['r_hi']:+.3f}] | {f['bA']:+.3f} |")
P("")

# ---------------------------------------------------------------- 4. placebo + positive control
P("## 4. placebo and positive control (ATTACK P4)")
P("")
P("| test | b_A | b_phi | ratio | 95% CI(ratio) | expected |")
P("|---|---|---|---|---|---|")
pl = {}
# placebo: permute risk within year
for lbl, keys in (("placebo: permute risk within year", (yr,)),
                  ("placebo: permute risk within year x jh", (yr, jh))):
    Yp = Yw.copy()
    cellid = np.zeros(len(Yw), dtype=np.int64)
    for kk in keys: cellid = cellid * 1000 + kk
    for cid in np.unique(cellid):
        s = np.flatnonzero(cellid == cid); Yp[s] = Yw[s][rng.permutation(len(s))]
    f = fit2(Yp, X, day, B=120); pl[lbl] = f
    P(f"| {lbl} | {f['bA']:+.4f} | {f['bphi']:+.4f} | {f['ratio']:+.3f} | [{f['r_lo']:+.3f},{f['r_hi']:+.3f}] | ~0 / undefined |")
# positive control: inject the true RW law, with and without the floor
resid_sd = float(np.std(Yw - np.column_stack([np.ones(len(Yw)), X]) @
                        np.linalg.lstsq(np.column_stack([np.ones(len(Yw)), X]), Yw, rcond=None)[0]))
for lbl, sd in (("pos.control Y*=1.0logA+0.5logphi, noise=wall resid sd", resid_sd),
                ("pos.control, noiseless", 0.0)):
    Ys = 1.0 * LA + 0.5 * LPH + 0.0 * LP + (rng.normal(0, sd, len(LA)) if sd > 0 else 0.0)
    f = fit2(Ys, X, day, B=120); pl[lbl] = f
    P(f"| {lbl} | {f['bA']:+.4f} | {f['bphi']:+.4f} | **{f['ratio']:+.3f}** | [{f['r_lo']:+.3f},{f['r_hi']:+.3f}] | 0.500 |")
# positive control WITH the floor
for tgt in (0.258, 0.294):
    Ys = 1.0 * LA + 0.5 * LPH + rng.normal(0, resid_sd, len(LA))
    lev = np.exp(Ys) * price                      # back to a price-unit level
    kk = FLOOR / float(np.quantile(lev, tgt))
    Yf = np.log(np.maximum(kk * lev, FLOOR) / price)
    f = fit2(Yf, X, day, B=120); pl[f"pos.control + 3.0 floor at {tgt:.3f}"] = f
    P(f"| pos.control + 3.0 floor at cens={tgt:.3f} | {f['bA']:+.4f} | {f['bphi']:+.4f} | **{f['ratio']:+.3f}** | "
      f"[{f['r_lo']:+.3f},{f['r_hi']:+.3f}] | 0.500 if floor harmless |")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(W=W, GAP=GAP, B=B, FLOOR=FLOOR, n=int(len(Yw)),
                         cens_share=float(cens.mean()), runtime_s=round(time.time() - T0, 1)),
               base=base, uncensored=unc, uncensored36=unc2, tobit=tob, sim=sim, sweep=sweep, placebo=pl),
          open(os.path.join(D, "refute_c102a_censoring.json"), "w"), indent=1, default=float)
open(os.path.join(D, "refute_c102a_censoring.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/refute_c102a_censoring.md / .json")
