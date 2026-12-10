# -*- coding: utf-8 -*-
"""
REFUTE c101 - attack C: turn c101's sec.1-6 caveat ('activity time cannot be separated
from post-break') into a measured number, and then try to BEAT it.

U3 (attack B) showed the dead hour alternates h21 (Apr-Oct, 0.141 active) <-> h22
(Nov-Mar, 0.230) with US DST. Consequences:
  (a) c101's sec.1-3 support leg - 'gamma gets STRONGER under JST-hour FE, therefore it is
      not an alias of the clock' - is void. A 23-dummy hour FE cannot absorb a confounder
      whose hour label moves twice a year; the FE mixes break and non-break days inside the
      same dummy. Same for my own 288-slot FE in attack A (which also strengthened gamma).
      Neither result is evidence either way.
  (b) the correct control is DST-free: bars since the END of the settlement break.

So: detect the dead runs directly, and ask
  V1  of the 777 phi<1 setups, how many are NOT touching a long dead run (= genuine
      low-activity windows rather than the exchange break)?
  V2  inside the break-touching ones, what is the R2 of log phi on 'bars since break end'?
      If it is ~1.0, gamma IS the shape of the first 70 minutes after settlement and the
      two are provably collinear, not merely 'hard to separate'.
  V3  can gamma be estimated at all on the non-break thin setups? (this is the only route
      that would RESCUE H101-A's generalisation inside the existing data)
  V4  a different in/out split that c101 never used and that is orthogonal to its windows:
      DST half-years (Apr-Oct vs Nov-Mar), with the censoring fixed.

Read-only. Analysis only. Writes only under AUREL_RESEARCH/data.
"""
import json, os, time
import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(1010103)
BT = 150
out = []
def P(s=""):
    out.append(str(s)); print(s)

def ols(Yw, X):
    A = np.column_stack([np.ones(len(Yw))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Yw, rcond=None); return b

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); L = self.lens[pick]; tot = int(L.sum())
        off = np.r_[0, np.cumsum(L)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, L) + np.repeat(self.starts[pick], L)]

def tobit(Yw, X, cens, lim, b0=None):
    A = np.column_stack([np.ones(len(Yw))] + [X[:, j] for j in range(X.shape[1])])
    u = ~cens; Au, Yu = A[u], Yw[u]; Ac, Lc = A[cens], lim[cens]
    if b0 is None: b0, *_ = np.linalg.lstsq(A, Yw, rcond=None)
    th0 = np.r_[b0, np.log(max(np.std(Yw - A @ b0), 1e-6))]
    def nll(th):
        b = th[:-1]; s = np.exp(th[-1])
        zz = (Yu - Au @ b) / s
        f = -0.5 * np.sum(zz * zz) - len(Yu) * th[-1]
        gb = (Au.T @ zz) / s; gs = np.sum(zz * zz - 1.0)
        if len(Lc):
            w = (Lc - Ac @ b) / s; lp = norm.logcdf(w)
            f = f + np.sum(lp)
            lam = np.exp(norm.logpdf(w) - lp)
            gb = gb - (Ac.T @ lam) / s; gs = gs - np.sum(lam * w)
        return -f, -np.r_[gb, gs]
    rr = minimize(nll, th0, jac=True, method="L-BFGS-B", options=dict(maxiter=400, ftol=1e-11))
    return rr.x[:-1]

def tb_ci(Ym, Xm, Cm, Lm, which, dayv, b0):
    db = DayBoot(dayv); v = np.full(BT, np.nan)
    for k in range(BT):
        idx = db.draw()
        try: v[k] = tobit(Ym[idx], Xm[idx], Cm[idx], Lm[idx], b0=b0)[which]
        except Exception: pass
    v = v[np.isfinite(v)]
    if len(v) < 10: return np.nan, np.nan, np.nan
    return float(np.std(v, ddof=1)), float(np.quantile(v, .025)), float(np.quantile(v, .975))

# ---------------------------------------------------------------- bars + dead runs
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts = z["ts"].astype(np.int64); bh, bl, bc = z["high"], z["low"], z["close"]
pc = np.empty_like(bc); pc[0] = bc[0]; pc[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - pc), np.abs(bl - pc)))
dead = tr <= 0
def roll(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r
s14, n14 = roll(tr, 14), roll((~dead).astype(float), 14)

# label every dead bar with the length of its run, and the index of its run end
runlen = np.zeros(len(dead), np.int32); runend = np.full(len(dead), -1, np.int64)
d = dead.astype(np.int8)
edges = np.flatnonzero(np.r_[d[0] == 1, (d[1:] == 1) & (d[:-1] == 0)])
ends = np.flatnonzero(np.r_[(d[:-1] == 1) & (d[1:] == 0), d[-1] == 1])
for a, b in zip(edges, ends):
    runlen[a:b + 1] = b - a + 1; runend[a:b + 1] = b
P("# REFUTE c101 - attack C (is log phi provably the post-settlement ramp?)")
P("")
P("dead bars (TR==0): %d / %d = %.4f | dead runs: %d" % (dead.sum(), len(dead), dead.mean(), len(edges)))
rl = np.array([e - a + 1 for a, b_ in [(x, y) for x, y in zip(edges, ends)] for e in [b_]])
P("dead-run length distribution: median %d | p90 %d | max %d" % (
    int(np.median(rl)), int(np.quantile(rl, .9)), int(rl.max())))
P("  runs >= 6 bars (>=30 min, i.e. a session/settlement break): %d (%.1f%% of runs, %.1f%% of dead bars)" % (
    int((rl >= 6).sum()), 100.0 * (rl >= 6).mean(), 100.0 * rl[rl >= 6].sum() / rl.sum()))
P("  runs <= 2 bars (isolated quiet prints): %d (%.1f%% of runs, %.1f%% of dead bars)" % (
    int((rl <= 2).sum()), 100.0 * (rl <= 2).mean(), 100.0 * rl[rl <= 2].sum() / rl.sum()))
P("")

# ---------------------------------------------------------------- setups
cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]; MIN = float(cache["frozen"]["MIN_SL_W"])
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
jh = np.array([int(t["jh"]) for t in TRD])
ii = np.clip(np.searchsorted(bts, cts, side="left") - 1, 0, None)
price = bc[ii]; ATR = s14[ii] / 14.0; PHI = n14[ii] / 14.0
okm = np.isfinite(ATR) & (ATR > 0) & (PHI > 0) & (price > 0)
# per-setup window diagnostics (loop only over the 14-bar windows: cheap)
maxrun = np.zeros(len(ii), np.int32); since_end = np.full(len(ii), 999, np.int64)
for k in range(len(ii)):
    a = max(ii[k] - 13, 0); b = ii[k] + 1
    w = runlen[a:b]
    if w.size: maxrun[k] = w.max()
    if maxrun[k] >= 6:
        re_ = runend[a:b][runlen[a:b] >= 6]
        if re_.size: since_end[k] = ii[k] - re_.max()
cts, risk, yr, jh, price, ATR, PHI, maxrun, since_end = (
    a[okm] for a in (cts, risk, yr, jh, price, ATR, PHI, maxrun, since_end))
day = cts // 86400
Y = np.log(risk / price); LA = np.log(ATR); LP = np.log(price); LPH = np.log(PHI)
CENS = risk <= MIN + 1e-9; LIM = np.log(MIN) - LP
thin = PHI < 1
mon = cts.astype("datetime64[s]").astype("datetime64[M]").astype(int) % 12 + 1
dst = (mon >= 4) & (mon <= 10)

# ================================================================ V1
P("## V1 - what kind of dead bars make the phi<1 setups?")
P("")
P("| longest dead run inside the 14-bar window | n setups | share of phi<1 | share of total (log phi)^2 |")
P("|---|---|---|---|")
tot_sq = (LPH ** 2).sum()
for lo_, hi_, lab in ((1, 2, "1-2 bars (isolated quiet prints)"), (3, 5, "3-5 bars"),
                      (6, 11, "6-11 bars"), (12, 99, ">=12 bars (full settlement break)")):
    m = thin & (maxrun >= lo_) & (maxrun <= hi_)
    P("| %s | %d | %.3f | %.4f |" % (lab, m.sum(), m.sum() / thin.sum(), (LPH[m] ** 2).sum() / tot_sq))
m_iso = thin & (maxrun <= 2); m_brk = thin & (maxrun >= 6)
P("")
P("**phi<1 setups NOT touching a session break (longest dead run <= 2 bars): %d of %d = %.1f%%,"
  " carrying %.2f%% of the total (log phi)^2.**" % (
    m_iso.sum(), thin.sum(), 100.0 * m_iso.sum() / thin.sum(), 100.0 * (LPH[m_iso] ** 2).sum() / tot_sq))
P("")

# ================================================================ V2
P("## V2 - inside the break-touching setups, is log phi the post-break ramp?")
P("")
m = m_brk & (since_end < 14)
P("break-touching phi<1 setups with the break end inside the window: n = %d" % m.sum())
if m.sum() > 20:
    se_ = since_end[m].astype(float); lp_ = LPH[m]
    # R2 of log phi on 'bars since break end' as fixed effects (14 levels)
    gm = lp_.mean(); sst = ((lp_ - gm) ** 2).sum(); fit_ = np.zeros(len(lp_))
    for v in np.unique(se_): fit_[se_ == v] = lp_[se_ == v].mean()
    P("**R2 of log phi on 'bars since break end' (FE, %d levels) = %.4f**" % (
        len(np.unique(se_)), ((fit_ - gm) ** 2).sum() / sst))
    b = ols(lp_, se_.reshape(-1, 1))
    P("  linear fit: log phi = %+.4f %+.4f * (bars since break end), R2 = %.4f, rho = %+.4f" % (
        b[0], b[1], 1 - ((lp_ - b[0] - b[1] * se_) ** 2).sum() / sst, np.corrcoef(se_, lp_)[0, 1]))
    P("")
    P("| bars since break end | n | mean log phi | implied n_act | mean Y resid vs clock |")
    P("|---|---|---|---|---|")
    bres = Y - ols(Y, np.column_stack([LA, LP]))[0] - ols(Y, np.column_stack([LA, LP]))[1] * LA \
             - ols(Y, np.column_stack([LA, LP]))[2] * LP
    for v in sorted(np.unique(se_))[:14]:
        mm = se_ == v
        P("| %d | %d | %+.4f | %.1f | %+.4f |" % (
            int(v), int(mm.sum()), lp_[mm].mean(), 14 * np.exp(lp_[mm].mean()), bres[m][mm].mean()))
P("")

# ================================================================ V3
P("## V3 - can gamma be identified on the NON-break thin setups? (the only in-data rescue)")
P("")
keep = ~(thin & (maxrun >= 6))          # drop only the break-contaminated thin setups
P("sample: all setups except break-touching thin ones -> n %d, n(phi<1) %d, sd(log phi) %.5f" % (
    keep.sum(), int(thin[keep].sum()), float(np.std(LPH[keep], ddof=1))))
if thin[keep].sum() >= 30 and np.std(LPH[keep], ddof=1) > 1e-4:
    Xm = np.column_stack([LA[keep], LPH[keep], LP[keep]])
    bo = ols(Y[keep], Xm); bt = tobit(Y[keep], Xm, CENS[keep], LIM[keep], b0=bo)
    se, lo, hi = tb_ci(Y[keep], Xm, CENS[keep], LIM[keep], 2, day[keep], bt)
    P("gamma OLS %+.4f | **gamma Tobit %+.4f** | boot se %.4f | 95%% CI [%+.4f, %+.4f] | MDE %.4f" % (
        bo[2], bt[2], se, lo, hi, 2.80 * se))
    P("c101's own band for a CLOSURE was |95%% upper| < 0.10 ; here |95%% upper| = %.4f" % max(abs(lo), abs(hi)))
else:
    P("**NOT IDENTIFIED** - after removing break-touching thin setups there is not enough")
    P("variation left in log phi (n(phi<1) %d, sd %.5f)." % (int(thin[keep].sum()), float(np.std(LPH[keep], ddof=1))))
P("")
P("and the mirror: the break-touching thin setups ALONE (plus all phi=1 setups)")
keep2 = ~(thin & (maxrun <= 5))
if thin[keep2].sum() >= 30:
    Xm = np.column_stack([LA[keep2], LPH[keep2], LP[keep2]])
    bo = ols(Y[keep2], Xm); bt = tobit(Y[keep2], Xm, CENS[keep2], LIM[keep2], b0=bo)
    se, lo, hi = tb_ci(Y[keep2], Xm, CENS[keep2], LIM[keep2], 2, day[keep2], bt)
    P("  n %d, n(phi<1) %d : gamma OLS %+.4f | gamma Tobit %+.4f | 95%% CI [%+.4f, %+.4f]" % (
        keep2.sum(), int(thin[keep2].sum()), bo[2], bt[2], lo, hi))
P("")

# ================================================================ V4
P("## V4 - a split c101 never used: DST half-years (orthogonal to its IS/OOS windows)")
P("")
P("| split | n | n(phi<1) | gamma OLS | gamma Tobit | boot se | 95% CI | beta_phi Tobit |")
P("|---|---|---|---|---|---|---|---|")
for lab, m in (("Apr-Oct (US DST)", dst), ("Nov-Mar (US standard)", ~dst),
               ("Apr-Oct, IS only", dst & (yr <= 2017)), ("Apr-Oct, OOS only", dst & (yr >= 2018)),
               ("Nov-Mar, IS only", (~dst) & (yr <= 2017)), ("Nov-Mar, OOS only", (~dst) & (yr >= 2018))):
    Xm = np.column_stack([LA[m], LPH[m], LP[m]])
    bo = ols(Y[m], Xm); bt = tobit(Y[m], Xm, CENS[m], LIM[m], b0=bo)
    se, lo, hi = tb_ci(Y[m], Xm, CENS[m], LIM[m], 2, day[m], bt)
    P("| %s | %d | %d | %+.4f | **%+.4f** | %.4f | [%+.4f, %+.4f] | %+.4f |" % (
        lab, m.sum(), int(thin[m].sum()), bo[2], bt[2], se, lo, hi, bt[1] + bt[2]))
P("")
P("elapsed %.1f s" % (time.time() - T0))
open(os.path.join(D, "refute_c101c_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("written: data/refute_c101c_result.md")
