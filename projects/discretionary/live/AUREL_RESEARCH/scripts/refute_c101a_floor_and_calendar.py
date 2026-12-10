# -*- coding: utf-8 -*-
"""
REFUTE c101 - attack A: the two things c101's main regression never checks.

  T1  Y = log(risk/price) is LEFT-CENSORED at the frozen MIN_SL_W = 3.0 for 25.74% of
      setups. For those rows Y is an exact affine function of the CONTROL log(price) and
      carries zero information about ATR / A / phi. Thin windows (phi<1) have median
      ATR 0.206 USD against a 3.0 USD floor -> the floor is binding precisely where
      gamma is identified. Re-estimate with a censored-regression (Tobit) MLE that uses
      the known observation-specific limit c_i = log(3.0) - log(price_i).

  T2  log(phi) is 65.5% a CALENDAR variable (slot-of-day FE R2 = .6545; .8023 inside the
      phi<1 subsample). c101 controlled JST HOUR FE (24 buckets) and saw gamma get
      STRONGER - but the whole effect lives inside one hour. Decompose log phi into a
      slot-of-day component (leave-one-day-out) and a day-specific residual and ask which
      one carries gamma. If only the calendar piece does, 'activity time' is a relabelled
      5-minute intraday seasonal, not a subordinator.

  T3  H101-B ('REJECTED, ratio 1.20') is a SCALE artifact: beta_A ~ 1.19*eta in all three
      windows, so spread(beta_A)/spread(eta) ~ 1.19 by construction. Redo the invariance
      comparison in the lane's own 1-sd-normalised units G = beta * sd(regressor), and put
      a bootstrap CI on a ratio that c101 reported as a bare point estimate.

  T4  P4: the null c101 did not run - permute log phi WITHIN slot-of-day x year (preserves
      the calendar structure, destroys the day-specific part). c101 adopted P3 (permute
      within year), which destroys the only structure that exists, and concluded
      'machine term zero'.

Read-only. Analysis only. No orders. Writes only under AUREL_RESEARCH/data.
"""
import json, os, time, datetime as dt
import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(1010101)
B = 400
BT = 150            # bootstrap reps for the Tobit legs (slower)
out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---------------------------------------------------------------- infra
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

def boot(fn, db, b=B):
    v = np.full(b, np.nan)
    for k in range(b):
        try: v[k] = fn(db.draw())
        except Exception: pass
    v = v[np.isfinite(v)]
    if len(v) < 10: return np.nan, np.nan, np.nan
    return float(np.std(v, ddof=1)), float(np.quantile(v, .025)), float(np.quantile(v, .975))

def tobit(Yw, X, cens, lim, b0=None):
    """left-censored normal MLE. cens: bool mask of censored rows. lim: per-row lower limit."""
    A = np.column_stack([np.ones(len(Yw))] + [X[:, j] for j in range(X.shape[1])])
    u = ~cens; Au, Yu = A[u], Yw[u]; Ac, Lc = A[cens], lim[cens]
    if b0 is None:
        b0, *_ = np.linalg.lstsq(A, Yw, rcond=None)
    r = Yw - A @ b0
    th0 = np.r_[b0, np.log(max(np.std(r), 1e-6))]
    def nll(th):
        b = th[:-1]; s = np.exp(th[-1])
        z = (Yu - Au @ b) / s
        w = (Lc - Ac @ b) / s
        lp = norm.logcdf(w)
        f = -(-0.5 * np.sum(z * z) - len(Yu) * th[-1] + np.sum(lp))
        lam = np.exp(norm.logpdf(w) - lp)
        gb = (Au.T @ z) / s - (Ac.T @ lam) / s
        gs = np.sum(z * z - 1.0) - np.sum(lam * w)      # already d/d log sigma
        return f, -np.r_[gb, gs]
    r_ = minimize(nll, th0, jac=True, method="L-BFGS-B",
                  options=dict(maxiter=400, ftol=1e-11, gtol=1e-8))
    return r_.x[:-1], float(np.exp(r_.x[-1])), bool(r_.success)

def grp_demean(v, g, ng):
    s = np.bincount(g, weights=v, minlength=ng); n = np.bincount(g, minlength=ng)
    m = np.where(n > 0, s / np.maximum(n, 1), 0.0)
    return v - m[g]

# ---------------------------------------------------------------- data (c101 code path)
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts = z["ts"].astype(np.int64); bh, bl, bc = z["high"], z["low"], z["close"]
pc = np.empty_like(bc); pc[0] = bc[0]; pc[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - pc), np.abs(bl - pc)))
act = (tr > 0).astype(np.float64)
def roll(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan)
    r[w - 1:] = cs[w:] - cs[:-w]; return r
s14, n14 = roll(tr, 14), roll(act, 14)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
MIN = float(cache["frozen"]["MIN_SL_W"])
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD])
yr = np.array([int(t["year"]) for t in TRD]); jh = np.array([int(t["jh"]) for t in TRD])
ii = np.clip(np.searchsorted(bts, cts, side="left") - 1, 0, None)
price = bc[ii]; ATR = s14[ii] / 14.0; PHI = n14[ii] / 14.0
ok = np.isfinite(ATR) & (ATR > 0) & np.isfinite(PHI) & (PHI > 0) & np.isfinite(price) & (price > 0)
cts, risk, yr, jh, price, ATR, PHI = (a[ok] for a in (cts, risk, yr, jh, price, ATR, PHI))
day = cts // 86400
Y = np.log(risk / price); LA = np.log(ATR); LP = np.log(price); LPH = np.log(PHI)
LAMP = LA - LPH                                   # log A, exactly (identity)
CENS = risk <= MIN + 1e-9
LIM = np.log(MIN) - LP
slot = ((cts % 86400) // 300).astype(int)
W = [("IS 2010-2017", yr <= 2017), ("OOS 2018-26H1", yr >= 2018),
     ("REC 2024-26H1", yr >= 2024), ("ALL 16y", np.ones(len(yr), bool))]

P("# REFUTE c101 - attack A (floor censoring + calendar identification)")
P("")
P("reproduction check (must equal c101 to 4 dp): gamma IS %+.4f | OOS %+.4f | 16y %+.4f" % tuple(
    ols(Y[m], np.column_stack([LA[m], LPH[m], LP[m]]))[2] for _, m in
    [W[0], W[1], W[3]]))
P("c101 reported:                                        -0.2601 |  -0.4330 |  -0.3768")
P("")

# ================================================================ T1
P("## T1 - the dependent variable is left-censored at MIN_SL_W = %.1f" % MIN)
P("")
P("censored (risk exactly at the floor): %d / %d = %.4f" % (CENS.sum(), len(CENS), CENS.mean()))
b_ = ols(Y[CENS], LP[CENS].reshape(-1, 1))
pred = b_[0] + b_[1] * LP[CENS]
r2 = 1 - ((Y[CENS] - pred) ** 2).sum() / ((Y[CENS] - Y[CENS].mean()) ** 2).sum()
P("**for censored rows, R2 of Y on the CONTROL log(price) alone = %.6f, slope %+.6f**" % (r2, b_[1]))
P("   -> those %d rows are an exact identity Y = log(%.1f) - log(price). They carry zero" % (CENS.sum(), MIN))
P("      information about log ATR, log A or log phi, yet c101 fits them as live data.")
P("")
P("where the floor bites, by window and by activity:")
P("| cell | n | censored share | median ATR (USD) | median risk | median risk/ATR |")
P("|---|---|---|---|---|---|")
for nm, m in W:
    P("| %s | %d | %.4f | %.3f | %.3f | %.2f |" % (nm, m.sum(), CENS[m].mean(),
      np.median(ATR[m]), np.median(risk[m]), np.median(risk[m] / ATR[m])))
na = (PHI * 14 + .5).astype(int)
for lo_, hi_, lab in ((1, 8, "n_act 1-8  (thin)"), (9, 13, "n_act 9-13 (thin)"), (14, 14, "n_act 14 (phi=1)")):
    m = (na >= lo_) & (na <= hi_)
    P("| %s | %d | %.4f | %.3f | %.3f | %.2f |" % (lab, m.sum(), CENS[m].mean(),
      np.median(ATR[m]), np.median(risk[m]), np.median(risk[m] / ATR[m])))
P("")
P("the mechanism in one line: in thin windows ATR14 = A*phi is DILUTED toward 0 (median")
P("0.206 USD at n_act<=4) while the stop width cannot go below 3.0 USD. log(risk/price)")
P("therefore sits far above anything log ATR predicts, and the coefficient on log phi MUST")
P("come out negative. That is the floor, not the clock.")
P("")

P("### T1-a  OLS vs censored-regression (Tobit) MLE, S1: Y ~ eta*logATR + gamma*logphi + logprice")
P("")
P("| window | n | eta OLS | eta Tobit | gamma OLS | **gamma Tobit** | boot se (Tobit) | 95% CI (Tobit) |")
P("|---|---|---|---|---|---|---|---|")
TOB = {}
for nm, m in W:
    Xm = np.column_stack([LA[m], LPH[m], LP[m]])
    bo = ols(Y[m], Xm)
    bt, sg, okf = tobit(Y[m], Xm, CENS[m], LIM[m], b0=bo)
    db = DayBoot(day[m]); Ym, Cm, Lm, dm = Y[m], CENS[m], LIM[m], day[m]
    def f(idx, Xm=Xm, Ym=Ym, Cm=Cm, Lm=Lm, bt=bt):
        return tobit(Ym[idx], Xm[idx], Cm[idx], Lm[idx], b0=bt)[0][2]
    se, lo, hi = boot(f, db, BT)
    TOB[nm] = dict(eta=float(bt[1]), gamma=float(bt[2]), se=se, lo=lo, hi=hi,
                   eta_ols=float(bo[1]), gamma_ols=float(bo[2]), sigma=sg, conv=okf)
    P("| %s | %d | %+.4f | %+.4f | %+.4f | **%+.4f** | %.4f | [%+.4f, %+.4f] |" % (
        nm, m.sum(), bo[1], bt[1], bo[2], bt[2], se, lo, hi))
P("")
P("### T1-b  the headline: beta_phi = eta + gamma (c101: ~0, |95%% upper| <= 0.052, = 8-22%% of beta_A)")
P("")
P("| window | beta_A OLS | beta_phi OLS | beta_A Tobit | **beta_phi Tobit** | boot se | 95% CI | \\|bphi\\|/\\|bA\\| |")
P("|---|---|---|---|---|---|---|---|")
for nm, m in W:
    Xm = np.column_stack([LA[m], LPH[m], LP[m]])
    bo = ols(Y[m], Xm); bt = np.r_[TOB[nm]["eta"], TOB[nm]["gamma"]]
    bphi_o = bo[1] + bo[2]; bphi_t = bt[0] + bt[1]
    db = DayBoot(day[m]); Ym, Cm, Lm = Y[m], CENS[m], LIM[m]
    bt0, _, _ = tobit(Ym, Xm, Cm, Lm, b0=bo)
    def f(idx, Xm=Xm, Ym=Ym, Cm=Cm, Lm=Lm, bt0=bt0):
        b = tobit(Ym[idx], Xm[idx], Cm[idx], Lm[idx], b0=bt0)[0]
        return b[1] + b[2]
    se, lo, hi = boot(f, db, BT)
    P("| %s | %+.4f | %+.4f | %+.4f | **%+.4f** | %.4f | [%+.4f, %+.4f] | %.3f |" % (
        nm, bo[1], bphi_o, bt[0], bphi_t, se, lo, hi, abs(bphi_t) / max(abs(bt[0]), 1e-9)))
    TOB[nm]["bphi"] = float(bphi_t); TOB[nm]["bphi_lo"] = lo; TOB[nm]["bphi_hi"] = hi
    TOB[nm]["bphi_ols"] = float(bphi_o)
P("")
P("### T1-c  uncensored subsample only (OLS). NOTE: truncating on Y is itself biased;")
P("###       this is a direction check, the Tobit above is the estimate.")
P("")
P("| window | n uncens | eta | gamma | beta_phi | boot se(gamma) | 95% CI(gamma) |")
P("|---|---|---|---|---|---|---|")
for nm, m in W:
    mm = m & ~CENS
    Xm = np.column_stack([LA[mm], LPH[mm], LP[mm]])
    b = ols(Y[mm], Xm)
    db = DayBoot(day[mm]); Ymm = Y[mm]
    se, lo, hi = boot(lambda idx: ols(Ymm[idx], Xm[idx])[2], db)
    P("| %s | %d | %+.4f | %+.4f | %+.4f | %.4f | [%+.4f, %+.4f] |" % (
        nm, mm.sum(), b[1], b[2], b[1] + b[2], se, lo, hi))
P("")

# ================================================================ T2
P("## T2 - is log(phi) just the 5-minute slot of day?")
P("")
ns = 288
cnt_s = np.bincount(slot, minlength=ns); sum_s = np.bincount(slot, weights=LPH, minlength=ns)
loo = np.where(cnt_s[slot] > 1, (sum_s[slot] - LPH) / np.maximum(cnt_s[slot] - 1, 1), 0.0)
res_ = LPH - loo
P("log phi = PHI_HAT(slot, leave-one-out mean) + RESID(day-specific)")
P("sd(log phi) %.4f = sd(calendar) %.4f + sd(day-specific) %.4f  | corr %.3f" % (
    np.std(LPH, ddof=1), np.std(loo, ddof=1), np.std(res_, ddof=1), np.corrcoef(loo, res_)[0, 1]))
P("")
P("| window | n | gamma_calendar (slot LOO mean) | 95% CI | **gamma_dayspecific (resid)** | 95% CI |")
P("|---|---|---|---|---|---|")
for nm, m in W:
    Xm = np.column_stack([LA[m], loo[m], res_[m], LP[m]])
    b = ols(Y[m], Xm); Ym = Y[m]; db = DayBoot(day[m])
    se1, lo1, hi1 = boot(lambda idx: ols(Ym[idx], Xm[idx])[2], db)
    se2, lo2, hi2 = boot(lambda idx: ols(Ym[idx], Xm[idx])[3], db)
    P("| %s | %d | %+.4f | [%+.4f, %+.4f] | **%+.4f** | [%+.4f, %+.4f] |" % (
        nm, m.sum(), b[2], lo1, hi1, b[3], lo2, hi2))
P("")
P("### T2-b  the same question as a fixed-effect estimate: gamma WITHIN slot-of-day")
P("###       (c101's S3 used 24 JST-hour dummies; 97.6% of the phi<1 mass is inside 4 hours)")
P("")
P("| window | n | gamma (no FE) | gamma (JST hour FE) | **gamma (288 slot-of-day FE)** | boot se | 95% CI |")
P("|---|---|---|---|---|---|---|")
hd = np.column_stack([(jh == k).astype(float) for k in range(1, 24)])
for nm, m in W:
    g0 = ols(Y[m], np.column_stack([LA[m], LPH[m], LP[m]]))[2]
    gH = ols(Y[m], np.column_stack([LA[m], LPH[m], LP[m]] + [hd[m, k] for k in range(23)]))[2]
    sm = slot[m]; Ym = Y[m]; cols = [LA[m], LPH[m], LP[m]]
    def fe(idx, sm=sm, Ym=Ym, cols=cols):
        g = sm[idx]
        yy = grp_demean(Ym[idx], g, ns)
        XX = np.column_stack([grp_demean(c[idx], g, ns) for c in cols])
        bb, *_ = np.linalg.lstsq(XX, yy, rcond=None)
        return bb[1]
    allidx = np.arange(m.sum())
    gS = fe(allidx)
    db = DayBoot(day[m])
    o = db.order
    inv = np.empty(len(o), int); inv[o] = np.arange(len(o))
    se, lo, hi = boot(lambda idx: fe(idx), db)
    P("| %s | %d | %+.4f | %+.4f | **%+.4f** | %.4f | [%+.4f, %+.4f] |" % (
        nm, m.sum(), g0, gH, gS, se, lo, hi))
P("")
P("### T2-c  slot FE *and* censoring removed together (the two attacks combined, OLS on uncensored)")
P("")
P("| window | n | gamma | boot se | 95% CI | beta_phi | share of c101 gamma left |")
P("|---|---|---|---|---|---|---|")
c101g = {"IS 2010-2017": -0.2601, "OOS 2018-26H1": -0.4330, "REC 2024-26H1": -0.6012, "ALL 16y": -0.3768}
for nm, m in W:
    mm = m & ~CENS
    sm = slot[mm]; Ym = Y[mm]; cols = [LA[mm], LPH[mm], LP[mm]]
    def fe(idx, sm=sm, Ym=Ym, cols=cols):
        g = sm[idx]
        yy = grp_demean(Ym[idx], g, ns)
        XX = np.column_stack([grp_demean(c[idx], g, ns) for c in cols])
        bb, *_ = np.linalg.lstsq(XX, yy, rcond=None)
        return bb
    bb = fe(np.arange(mm.sum()))
    db = DayBoot(day[mm])
    se, lo, hi = boot(lambda idx: fe(idx)[1], db)
    P("| %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] | %+.4f | %.2f |" % (
        nm, mm.sum(), bb[1], se, lo, hi, bb[0] + bb[1], bb[1] / c101g[nm]))
P("")

# ================================================================ T4 placebo P4
P("## T4 - P4, the null c101 did not run: permute log phi WITHIN (slot-of-day x year)")
P("")
P("rule 303 (c101's own, written this cycle): print the share of var(regressor) that")
P("survives INSIDE the permutation strata before trusting a placebo.")
P("")
def within_share(x, g):
    gu, gi = np.unique(g, return_inverse=True)
    n = np.bincount(gi); s = np.bincount(gi, weights=x)
    mu = s / np.maximum(n, 1)
    return float(((x - mu[gi]) ** 2).sum() / ((x - x.mean()) ** 2).sum())
P("| permutation strata | share of var(log phi) retained inside strata | used by |")
P("|---|---|---|")
P("| year only | %.4f | c101 P3 ('the correct null', gave ~0.000) |" % within_share(LPH, yr))
P("| year x JST hour | %.4f | c101 P1 (prereg, gave 43-49%% of gamma) |" % within_share(LPH, yr * 100 + jh))
P("| year x slot-of-day | %.4f | **P4 (this lane)** |" % within_share(LPH, yr * 1000 + slot))
P("| slot-of-day only | %.4f | - |" % within_share(LPH, slot))
P("")
LPH4 = LPH.copy(); cell4 = yr * 1000 + slot
for cv in np.unique(cell4):
    s = np.flatnonzero(cell4 == cv)
    if len(s) > 1: LPH4[s] = LPH[rng.permutation(s)]
P("| spec | window | gamma | boot se | 95% CI | /c101 gamma |")
P("|---|---|---|---|---|---|")
for nm, m in W:
    Xm = np.column_stack([LA[m], LPH4[m], LP[m]])
    b = ols(Y[m], Xm); Ym = Y[m]; db = DayBoot(day[m])
    se, lo, hi = boot(lambda idx: ols(Ym[idx], Xm[idx])[2], db)
    P("| P4 (slot-preserving null) | %s | %+.4f | %.4f | [%+.4f, %+.4f] | %.2f |" % (
        nm, b[2], se, lo, hi, b[2] / c101g[nm]))
P("")

# ================================================================ T3
P("## T3 - H101-B 'REJECTED (ratio 1.20)' is a scale artifact")
P("")
P("| window | eta_clock | beta_A | beta_A/eta | sd(logATR) | sd(logA) | G_clock | G_act |")
P("|---|---|---|---|---|---|---|---|")
e3, a3, g3, h3 = [], [], [], []
for nm, m in W[:3]:
    e = ols(Y[m], np.column_stack([LA[m], LP[m]]))[1]
    a = ols(Y[m], np.column_stack([LAMP[m], LP[m]]))[1]
    sA, sM = np.std(LA[m], ddof=1), np.std(LAMP[m], ddof=1)
    e3.append(e); a3.append(a); g3.append(e * sA); h3.append(a * sM)
    P("| %s | %+.4f | %+.4f | %.3f | %.4f | %.4f | %+.4f | %+.4f |" % (
        nm, e, a, a / e, sA, sM, e * sA, a * sM))
sp_c, sp_a = max(e3) - min(e3), max(a3) - min(a3)
sp_gc, sp_ga = max(g3) - min(g3), max(h3) - min(h3)
P("")
P("raw coefficient units : spread(eta) %.4f  spread(beta_A) %.4f  **ratio %.3f**  (c101: 1.201 -> 'REJECTED')" % (
    sp_c, sp_a, sp_a / sp_c))
P("1-sd units G=b*sd(x)  : spread(G_clock) %.4f  spread(G_act) %.4f  **ratio %.3f**" % (
    sp_gc, sp_ga, sp_ga / sp_gc))
P("coefficient of variation across the 3 windows: eta %.4f vs beta_A %.4f" % (
    np.std(e3, ddof=1) / np.mean(e3), np.std(a3, ddof=1) / np.mean(a3)))
P("")
# bootstrap CI of the ratio (c101 reported a bare point estimate against a 0.75 line)
mIS, mOOS, mREC = W[0][1], W[1][1], W[2][1]
dbs = {k: DayBoot(day[m]) for k, m in (("IS", mIS), ("OOS", mOOS), ("REC", mREC))}
rr = np.full(B, np.nan); rg = np.full(B, np.nan)
for k in range(B):
    try:
        ee, aa, gg, hh = [], [], [], []
        for key, m in (("IS", mIS), ("OOS", mOOS), ("REC", mREC)):
            idx = dbs[key].draw()
            Ym = Y[m][idx]; la = LA[m][idx]; lm = LAMP[m][idx]; lp = LP[m][idx]
            e = ols(Ym, np.column_stack([la, lp]))[1]
            a = ols(Ym, np.column_stack([lm, lp]))[1]
            ee.append(e); aa.append(a)
            gg.append(e * np.std(la, ddof=1)); hh.append(a * np.std(lm, ddof=1))
        rr[k] = (max(aa) - min(aa)) / (max(ee) - min(ee))
        rg[k] = (max(hh) - min(hh)) / (max(gg) - min(gg))
    except Exception: pass
rr = rr[np.isfinite(rr)]; rg = rg[np.isfinite(rg)]
P("bootstrap of the ratio c101 compared to its 0.75 rejection line:")
P("  raw units : median %.3f  95%% CI [%.3f, %.3f]   P(ratio < 0.75) = %.3f" % (
    np.median(rr), np.quantile(rr, .025), np.quantile(rr, .975), float((rr < 0.75).mean())))
P("  1-sd units: median %.3f  95%% CI [%.3f, %.3f]   P(ratio < 0.75) = %.3f" % (
    np.median(rg), np.quantile(rg, .025), np.quantile(rg, .975), float((rg < 0.75).mean())))
P("")
P("elapsed %.1f s" % (time.time() - T0))
open(os.path.join(D, "refute_c101a_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(cens_share=float(CENS.mean()), tobit=TOB,
               spread_raw=float(sp_a / sp_c), spread_G=float(sp_ga / sp_gc),
               ratio_ci_raw=[float(np.quantile(rr, .025)), float(np.quantile(rr, .975))],
               ratio_ci_G=[float(np.quantile(rg, .025)), float(np.quantile(rg, .975))]),
          open(os.path.join(D, "refute_c101a.json"), "w"), indent=1)
print("written: data/refute_c101a_result.md + .json")
