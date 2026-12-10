# -*- coding: utf-8 -*-
"""
c100: 壁幅ボラ弾性 eta の帯 [0.2,0.6] を狭める。
REFUTE c99 §6 申し送り ★1 の消化。事前固定 = data/c100_prereg.md
読取のみ。新規 scan ゼロ（既存 cache + macro csv の後処理）。
"""
import json, csv, math, os, sys, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(100100)

# ---------- load cache ----------
cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TR = cache["trades"]
FROZEN = cache["frozen"]
FLOOR = float(FROZEN["MIN_SL_W"])

# ---------- load daily (no-lookahead via `known`) ----------
rows = []
with open(os.path.join(D, "macro", "XAU_daily_er.csv")) as f:
    for r in csv.DictReader(f):
        try:
            kn = int(r["known"]); lc = float(r["lc"]); v = r["vol20"]
        except Exception:
            continue
        if v == "" or v is None:
            continue
        rows.append((kn, lc, float(v)))
rows.sort()
kn_arr = np.array([r[0] for r in rows], dtype=np.int64)
lc_arr = np.array([r[1] for r in rows])
v20_arr = np.array([r[2] for r in rows])

# ---------- GVZ: strictly previous calendar day's close ----------
gz_d, gz_v = [], []
with open(os.path.join(D, "macro", "GVZCLS.csv")) as f:
    for r in csv.DictReader(f):
        try:
            val = float(r["GVZCLS"])
        except Exception:
            continue
        y, m, dd = [int(x) for x in r["observation_date"].split("-")]
        # days since epoch (UTC)
        import datetime as _dt
        gz_d.append((_dt.date(y, m, dd) - _dt.date(1970, 1, 1)).days)
        gz_v.append(val)
gz_d = np.array(gz_d, dtype=np.int64); gz_v = np.array(gz_v)
o = np.argsort(gz_d); gz_d, gz_v = gz_d[o], gz_v[o]

# ---------- assemble trade table ----------
ts = np.array([t["entry_time"] for t in TR], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TR])
yr = np.array([int(t["year"]) for t in TR])
jh = np.array([int(t["jh"]) for t in TR])

idx = np.searchsorted(kn_arr, ts, side="right") - 1       # known <= entry_time
ok = idx >= 0
# GVZ: strictly earlier calendar day
eday = ts // 86400
gidx = np.searchsorted(gz_d, eday, side="left") - 1        # gz_d < eday
has_g = gidx >= 0

price = np.where(ok, np.exp(lc_arr[np.clip(idx, 0, None)]), np.nan)
vol20 = np.where(ok, v20_arr[np.clip(idx, 0, None)], np.nan)
gvz = np.where(has_g, gz_v[np.clip(gidx, 0, None)], np.nan)

m = ok & np.isfinite(price) & np.isfinite(vol20) & (vol20 > 0) & (risk > 0)
ts, risk, yr, jh, price, vol20, gvz = (a[m] for a in (ts, risk, yr, jh, price, vol20, gvz))
N = len(risk)

vol_usd = price * vol20
y = np.log(risk)
x = np.log(vol_usd)
lp = np.log(price)
lv = np.log(vol20)
relw_bp = risk / price * 1e4
month = (yr.astype(np.int64) * 12 + ((ts % 31556952) // 2629746))   # coarse month id
month = np.array([(y_ * 100 + ((t % 31556952) // 2629746)) for y_, t in zip(yr, ts)])
# robust month id from timestamp
import datetime as dt
month = np.array([(lambda d: d.year * 12 + d.month)(dt.datetime.utcfromtimestamp(int(t))) for t in ts])
onfloor = risk <= FLOOR + 1e-9

IS = (yr >= 2010) & (yr <= 2017)
OOS = (yr >= 2018)
REC = (ts >= int(dt.datetime(2024, 1, 1).timestamp()))

out = []
def P(s=""):
    out.append(str(s)); print(s)

P("# c100 — wall-width volatility elasticity: is the 0.2->0.6 drift a fixed-USD-floor artifact?")
P("")
P("frozen = %s  (FLOOR = %.1f USD)" % (json.dumps(FROZEN), FLOOR))
P("trades in cache = %d ; usable (known<=entry, vol20>0) = %d ; with GVZ = %d" %
  (len(TR), N, int(np.isfinite(gvz).sum())))
P("windows: IS 2010-2017 n=%d | OOS 2018-2026 n=%d | RECENT 2024+ n=%d" % (IS.sum(), OOS.sum(), REC.sum()))
P("")

# ---------- STAGE 0: pre-run prints (design quantities) ----------
P("## STAGE 0 — pre-run prints (design, not outcomes)")
P("")
P("| year | n | floor-stick share | median risk USD | median vol_usd | median relw bp | median price |")
P("|---|---|---|---|---|---|---|")
for Y in range(2010, 2027):
    s = yr == Y
    if s.sum() == 0: continue
    P("| %d | %d | %.3f | %.2f | %.2f | %.2f | %.0f |" % (
        Y, s.sum(), onfloor[s].mean(), np.median(risk[s]), np.median(vol_usd[s]),
        np.median(relw_bp[s]), np.median(price[s])))
P("")
P("sd(log vol_usd) = %.4f  sd(log risk) = %.4f  corr(log vol_usd, log risk) = %+.4f" %
  (x.std(ddof=1), y.std(ddof=1), np.corrcoef(x, y)[0, 1]))
P("corr(log price, log vol20) = %+.4f   corr(log price, log vol_usd) = %+.4f" %
  (np.corrcoef(lp, lv)[0, 1], np.corrcoef(lp, x)[0, 1]))
P("floor-stick share: IS %.4f | OOS %.4f | RECENT %.4f  (all %.4f)" %
  (onfloor[IS].mean(), onfloor[OOS].mean(), onfloor[REC].mean(), onfloor.mean()))
_bc = np.bincount(month - month.min())
P("n months = %d ; median trades/month = %.0f" % (len(np.unique(month)), np.median(_bc[_bc > 0])))
P("")
P("### STAGE 0b — does the floor bind SELECTIVELY in low volatility? (decile of log vol_usd)")
P("")
P("| decile of vol_usd | n | median vol_usd | stick ALL | stick IS | stick OOS | stick RECENT |")
P("|---|---|---|---|---|---|---|")
qe = np.quantile(x, np.linspace(0, 1, 11))
for k in range(10):
    s = (x >= qe[k]) & (x <= qe[k + 1] if k == 9 else x < qe[k + 1])
    if s.sum() == 0: continue
    def _st(w):
        ss = s & w
        return ("%.3f" % onfloor[ss].mean()) if ss.sum() >= 30 else "n/a"
    P("| %d | %d | %.2f | %.3f | %s | %s | %s |" % (
        k + 1, s.sum(), np.median(vol_usd[s]), onfloor[s].mean(), _st(IS), _st(OOS), _st(REC)))
P("")

# ---------- estimators ----------
def ols(Y, X):
    """X: (n,k) without const. returns beta (const first)."""
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return b

def slope(Y, Xv):
    if len(Y) < 30: return np.nan
    b = ols(Y, Xv.reshape(-1, 1))
    return b[1]

def tobit(Y, Xv, lo):
    """left-censored normal MLE, 1 regressor. returns slope."""
    cen = Y <= lo + 1e-12
    unc = ~cen
    if unc.sum() < 30: return np.nan
    # init from uncensored OLS
    b0 = ols(Y[unc], Xv[unc].reshape(-1, 1))
    th = np.array([b0[0], b0[1], max(np.std(Y[unc] - (b0[0] + b0[1] * Xv[unc])), 1e-3)])
    SQ2 = math.sqrt(2.0)
    def nll(th):
        a, b, s = th[0], th[1], abs(th[2]) + 1e-9
        mu = a + b * Xv
        z = (Y[unc] - mu[unc]) / s
        ll = -0.5 * np.sum(z * z) - unc.sum() * math.log(s * math.sqrt(2 * math.pi))
        if cen.any():
            zc = (lo - mu[cen]) / s
            from math import erf
            Phi = 0.5 * (1.0 + np.vectorize(erf)(zc / SQ2))
            ll += np.sum(np.log(np.clip(Phi, 1e-300, 1.0)))
        return -ll
    # Nelder-Mead (hand-rolled is overkill: use scipy if present)
    try:
        from scipy.optimize import minimize
        r = minimize(nll, th, method="Nelder-Mead",
                     options=dict(maxiter=4000, xatol=1e-6, fatol=1e-8))
        return r.x[1]
    except Exception:
        # coarse coordinate descent fallback
        best = th.copy(); bv = nll(best)
        for it in range(60):
            step = 0.3 * (0.9 ** it)
            improved = False
            for j in range(3):
                for sg in (+1, -1):
                    cand = best.copy(); cand[j] += sg * step * (1 + abs(best[j]))
                    v = nll(cand)
                    if v < bv: best, bv, improved = cand, v, True
            if not improved and step < 1e-5: break
        return best[1]

# ---------- tau choice for floor-safe common support ----------
def tau_for(target):
    """smallest tau s.t. floor-stick share among x>=tau is < target in EVERY window."""
    qs = np.quantile(x, np.linspace(0.0, 0.95, 192))
    for t in qs:
        s = x >= t
        if s.sum() < 500: break
        okk = True
        for w in (IS, OOS, REC):
            ss = s & w
            if ss.sum() < 150 or onfloor[ss].mean() >= target:
                okk = False; break
        if okk:
            return t
    return np.nan

TAUS = {}
for tgt in (0.02, 0.05, 0.10, 0.15, 0.20, 0.25):
    TAUS[tgt] = tau_for(tgt)
P("tau (smallest log vol_usd s.t. floor-stick < target in ALL windows):")
for tgt in sorted(TAUS):
    t = TAUS[tgt]
    if np.isfinite(t):
        s = x >= t
        P("  target %.2f -> tau %.4f (vol_usd %.2f USD) | kept %d/%d (%.1f%%) | stick IS %.4f OOS %.4f REC %.4f" %
          (tgt, t, math.exp(t), s.sum(), N, 100.0 * s.sum() / N,
           onfloor[s & IS].mean(), onfloor[s & OOS].mean(), onfloor[s & REC].mean()))
    else:
        P("  target %.2f -> NONE EXISTS" % tgt)

ACH = [t for t in sorted(TAUS) if np.isfinite(TAUS[t])]
NO_FREE_SUPPORT = (len(ACH) == 0) or (min(ACH) > 0.05)
if ACH:
    TAU = TAUS[min(ACH)]
    TAU_LABEL = "target %.2f" % min(ACH)
else:
    # fallback: tau minimising the worst-window stick share
    best, bt = None, None
    for t in np.quantile(x, np.linspace(0.0, 0.90, 181)):
        s = x >= t
        if min((s & IS).sum(), (s & OOS).sum(), (s & REC).sum()) < 400: continue
        worst = max(onfloor[s & IS].mean(), onfloor[s & OOS].mean(), onfloor[s & REC].mean())
        if best is None or worst < best:
            best, bt = worst, t
    TAU, TAU_LABEL = bt, "min-worst-stick fallback (worst %.3f)" % best
SAFE = x >= TAU
P("")
P("**NO FLOOR-FREE COMMON SUPPORT EXISTS** (the prereg spec C as written is unavailable)"
  if NO_FREE_SUPPORT else "floor-free common support available")
P("PRIMARY spec C support: tau = %.4f (%s) (vol_usd >= %.2f USD) n=%d | stick IS %.3f OOS %.3f REC %.3f" %
  (TAU, TAU_LABEL, math.exp(TAU), SAFE.sum(),
   onfloor[SAFE & IS].mean(), onfloor[SAFE & OOS].mean(), onfloor[SAFE & REC].mean()))
P("")

# ---------- month-block bootstrap ----------
umon = np.unique(month)
mon_idx = {mm: np.where(month == mm)[0] for mm in umon}
B = 1000

def boot(fn, B=B):
    vals = []
    for b in range(B):
        pick = rng.choice(umon, size=len(umon), replace=True)
        ii = np.concatenate([mon_idx[mm] for mm in pick])
        try:
            v = fn(ii)
        except Exception:
            v = np.nan
        vals.append(v)
    v = np.array(vals, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) < 2:
        v = np.array([np.nan, np.nan])
    return v

def specA(ii, w=None):
    s = ii if w is None else ii[w[ii]]
    return slope(y[s], x[s])

def mk(selector):
    return lambda ii: specA(ii, selector)

P("## 1 — spec A (naive, all trades): c37 reproduction")
P("")
P("| window | n | eta(A) | boot SE | 95% CI | stick share |")
P("|---|---|---|---|---|---|")
res = {}
for nm, w in (("IS 2010-17", IS), ("OOS 2018-26", OOS), ("RECENT 2024+", REC), ("ALL 16y", np.ones(N, bool))):
    e = slope(y[w], x[w])
    bv = boot(mk(w))
    res[("A", nm)] = (e, bv.std(ddof=1), np.quantile(bv, [0.025, 0.975]))
    P("| %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] | %.3f |" %
      (nm, w.sum(), e, bv.std(ddof=1), res[("A", nm)][2][0], res[("A", nm)][2][1], onfloor[w].mean()))
P("")

def diff_fn(w1, w2, sel=None):
    def f(ii):
        s = ii if sel is None else ii[sel[ii]]
        a = slope(y[s[w2[s]]], x[s[w2[s]]])
        b = slope(y[s[w1[s]]], x[s[w1[s]]])
        return a - b
    return f

S_naive = res[("A", "OOS 2018-26")][0] - res[("A", "IS 2010-17")][0]
bv = boot(diff_fn(IS, OOS))
SE_naive = bv.std(ddof=1)
P("S_naive = eta(OOS) - eta(IS) = %+.4f  (boot SE %.4f, 95%% [%+.4f, %+.4f])" %
  (S_naive, SE_naive, np.quantile(bv, 0.025), np.quantile(bv, 0.975)))
P("")

P("## 2 — spec C (PRIMARY, floor-safe common x-support, tau=%.4f)" % TAU)
P("")
P("| window | n | eta(C) | boot SE | 95% CI | stick share |")
P("|---|---|---|---|---|---|")
for nm, w in (("IS 2010-17", IS & SAFE), ("OOS 2018-26", OOS & SAFE), ("RECENT 2024+", REC & SAFE), ("ALL 16y", SAFE)):
    e = slope(y[w], x[w])
    bv2 = boot(mk(w))
    res[("C", nm)] = (e, bv2.std(ddof=1), np.quantile(bv2, [0.025, 0.975]))
    P("| %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] | %.3f |" %
      (nm, w.sum(), e, bv2.std(ddof=1), res[("C", nm)][2][0], res[("C", nm)][2][1], onfloor[w].mean()))
S_safe = res[("C", "OOS 2018-26")][0] - res[("C", "IS 2010-17")][0]
bvS = boot(diff_fn(IS, OOS, SAFE))
SE_safe = bvS.std(ddof=1)
MDE_safe = 2.80 * SE_safe
P("")
P("S_safe = %+.4f  (boot SE %.4f, 95%% [%+.4f, %+.4f], MDE(2.80SE) %.4f)" %
  (S_safe, SE_safe, np.quantile(bvS, 0.025), np.quantile(bvS, 0.975), MDE_safe))
P("")
P("### prereg §4 verdict")
half = 0.5 * abs(S_naive)
cond_support = (abs(S_safe) < half) and (abs(S_safe) < 2 * SE_safe)
cond_destroy = (abs(S_safe) >= half) and (MDE_safe <= half)
verdict = "SUPPORTED" if cond_support else ("DESTROYED" if cond_destroy else "UNDECIDED")
P("|S_naive| = %.4f ; 0.5*|S_naive| = %.4f ; |S_safe| = %.4f ; 2*SE(S_safe) = %.4f ; MDE = %.4f" %
  (abs(S_naive), half, abs(S_safe), 2 * SE_safe, MDE_safe))
P("H100-A verdict = **%s**" % verdict)
pooled = res[("C", "ALL 16y")]
P("pooled eta(C, 16y) = %+.4f  95%% [%+.4f, %+.4f]  width %.4f  (prereg P6 needs < 0.30)" %
  (pooled[0], pooled[2][0], pooled[2][1], pooled[2][1] - pooled[2][0]))
P("gate-equivalent t: eta_gate 0.30 / SE = %.2f" % (0.30 / pooled[1]))
P("")

P("## 3 — tau sensitivity (the registered self-attack: C is also a high-vol subset)")
P("")
P("| x-quantile cut | tau | n | eta(IS) | eta(OOS) | S | pooled eta | worst stick |")
P("|---|---|---|---|---|---|---|---|")
tau_rows = []
for tgt in (0.0, 0.2, 0.4, 0.6, 0.8):
    t = float(np.quantile(x, tgt))
    s = x >= t
    if min((s & IS).sum(), (s & OOS).sum()) < 150: continue
    eI = slope(y[s & IS], x[s & IS]); eO = slope(y[s & OOS], x[s & OOS]); eP = slope(y[s], x[s])
    ws = max(onfloor[s & IS].mean(), onfloor[s & OOS].mean())
    tau_rows.append((tgt, t, int(s.sum()), eI, eO, eO - eI, eP, ws))
    P("| q%.1f | %.4f | %d | %+.4f | %+.4f | %+.4f | %+.4f | %.3f |" % (tgt, t, s.sum(), eI, eO, eO - eI, eP, ws))
P("")
P("### 3b — tau sensitivity with the ORIGINAL prereg targets (where they exist)")
P("")
P("| tau target | tau | n | eta(IS) | eta(OOS) | S | pooled eta |")
P("|---|---|---|---|---|---|---|")
for tgt in sorted(TAUS):
    t = TAUS[tgt]
    if not np.isfinite(t): continue
    s = x >= t
    eI = slope(y[s & IS], x[s & IS]); eO = slope(y[s & OOS], x[s & OOS]); eP = slope(y[s], x[s])
    tau_rows.append((tgt, t, int(s.sum()), eI, eO, eO - eI, eP, float("nan")))
    P("| %.2f | %.4f | %d | %+.4f | %+.4f | %+.4f | %+.4f |" % (tgt, t, s.sum(), eI, eO, eO - eI, eP))
P("")

P("## 4 — spec D (Tobit, left-censored at log %.1f) and spec E (y-selected, deliberately biased)" % FLOOR)
P("")
P("| window | n | eta(A) all | eta(D) tobit | eta(E) risk>floor | n(E) |")
P("|---|---|---|---|---|---|")
tob = {}
for nm, w in (("IS 2010-17", IS), ("OOS 2018-26", OOS), ("RECENT 2024+", REC), ("ALL 16y", np.ones(N, bool))):
    eA = slope(y[w], x[w])
    eD = tobit(y[w], x[w], math.log(FLOOR))
    wE = w & (~onfloor)
    eE = slope(y[wE], x[wE])
    tob[nm] = (eA, eD, eE)
    P("| %s | %d | %+.4f | %+.4f | %+.4f | %d |" % (nm, w.sum(), eA, eD, eE, wE.sum()))
P("")
P("P4 check: eta(D,IS) - eta(A,IS) = %+.4f (prereg needs >= +0.05)" % (tob["IS 2010-17"][1] - tob["IS 2010-17"][0]))
P("P7 check: eta(E) vs eta(C) pooled: E %+.4f vs C %+.4f (prereg: E < C)" % (tob["ALL 16y"][2], pooled[0]))
P("")

P("## 5 — spec B (H100-B: separate price and vol elasticity)")
P("")
P("| window | n | b1 log vol20 | b2 log price | eta(A) univar |")
P("|---|---|---|---|---|")
for nm, w in (("IS 2010-17", IS), ("OOS 2018-26", OOS), ("RECENT 2024+", REC), ("ALL 16y", np.ones(N, bool)),
              ("ALL safe", SAFE)):
    b = ols(y[w], np.column_stack([lv[w], lp[w]]))
    P("| %s | %d | %+.4f | %+.4f | %+.4f |" % (nm, w.sum(), b[1], b[2], slope(y[w], x[w])))
bB = ols(y, np.column_stack([lv, lp]))
bvb = boot(lambda ii: ols(y[ii], np.column_stack([lv[ii], lp[ii]]))[1])
bvp = boot(lambda ii: ols(y[ii], np.column_stack([lv[ii], lp[ii]]))[2])
P("")
P("16y: b1 = %+.4f (boot SE %.4f) ; b2 = %+.4f (boot SE %.4f)" %
  (bB[1], bvb.std(ddof=1), bB[2], bvp.std(ddof=1)))
bBs = ols(y[SAFE], np.column_stack([lv[SAFE], lp[SAFE]]))
P("floor-safe: b1 = %+.4f ; b2 = %+.4f" % (bBs[1], bBs[2]))
P("")

P("## 6 — PL1 (artificial floor raise) : mechanism test")
P("")
P("| artificial floor | eta(IS) | eta(OOS) | S | stick IS | stick OOS |")
P("|---|---|---|---|---|---|")
for c in (FLOOR, 4.5, 6.0, 9.0):
    r2 = np.maximum(risk, c); y2 = np.log(r2)
    eI = slope(y2[IS], x[IS]); eO = slope(y2[OOS], x[OOS])
    P("| %.1f | %+.4f | %+.4f | %+.4f | %.3f | %.3f |" %
      (c, eI, eO, eO - eI, (r2[IS] <= c + 1e-9).mean(), (r2[OOS] <= c + 1e-9).mean()))
P("")
P("## 7 — PL2 (within-year shuffle of log vol_usd) : construction check")
vals = []
for b in range(300):
    xs = x.copy()
    for Y in np.unique(yr):
        s = np.where(yr == Y)[0]
        xs[s] = x[rng.permutation(s)]
    vals.append(slope(y, xs))
vals = np.array(vals)
P("placebo eta: mean %+.4f  sd %.4f  95%% [%+.4f, %+.4f]  (real %+.4f)" %
  (vals.mean(), vals.std(ddof=1), np.quantile(vals, 0.025), np.quantile(vals, 0.975), slope(y, x)))
P("")

P("## 8 — spec F (independent instrument: GVZ implied vol, strictly prior day)")
P("")
gm = np.isfinite(gvz)
lg = np.where(gm, np.log(np.where(gm, gvz, 1.0)), np.nan)
P("| window | n | eta_GVZ (all) | eta_GVZ (floor-safe) |")
P("|---|---|---|---|")
for nm, w in (("IS 2010-17", IS & gm), ("OOS 2018-26", OOS & gm), ("RECENT 2024+", REC & gm), ("ALL", gm)):
    ws = w & SAFE
    P("| %s | %d | %+.4f | %+.4f |" % (nm, w.sum(), slope(y[w], lg[w]), slope(y[ws], lg[ws])))
P("")
P("note: GVZ is annualised IV in %%, so eta_GVZ is not on the same scale as eta(vol_usd);")
P("      what matters here is whether the IS->OOS DRIFT replicates with an independent instrument.")
P("")

P("## 9 — per-year eta (spec A vs spec C) : is the drift monotone?")
P("")
P("| year | n(A) | eta(A) | n(C) | eta(C) | stick |")
P("|---|---|---|---|---|---|")
eaA, eaC, ys = [], [], []
for Y in range(2010, 2027):
    w = yr == Y
    if w.sum() < 60: continue
    wc = w & SAFE
    a = slope(y[w], x[w]); c = slope(y[wc], x[wc]) if wc.sum() >= 60 else np.nan
    eaA.append(a); eaC.append(c); ys.append(Y)
    P("| %d | %d | %+.4f | %d | %s | %.3f |" % (Y, w.sum(), a, wc.sum(),
      ("%+.4f" % c) if np.isfinite(c) else "n/a", onfloor[w].mean()))
eaA = np.array(eaA); eaC = np.array(eaC); ys = np.array(ys)
def spear(a, b):
    ma = np.isfinite(a) & np.isfinite(b)
    if ma.sum() < 5: return np.nan
    ra = np.argsort(np.argsort(a[ma])).astype(float); rb = np.argsort(np.argsort(b[ma])).astype(float)
    return np.corrcoef(ra, rb)[0, 1]
P("")
P("Spearman(year, eta(A)) = %+.4f  (n=%d)" % (spear(ys.astype(float), eaA), np.isfinite(eaA).sum()))
P("Spearman(year, eta(C)) = %+.4f  (n=%d)" % (spear(ys.astype(float), eaC), np.isfinite(eaC).sum()))
P("sd across years: eta(A) %.4f | eta(C) %.4f" % (np.nanstd(eaA, ddof=1), np.nanstd(eaC, ddof=1)))
P("")

P("## 10 — prereg prediction scorecard")
P("")
p1 = (onfloor[(yr >= 2010) & (yr <= 2013)].mean() >= 0.25) and (onfloor[yr >= 2025].mean() <= 0.10)
p2 = (res[("A", "IS 2010-17")][0] <= 0.45) and (res[("A", "OOS 2018-26")][0] >= 0.50) and (S_naive >= 0.15)
p3 = abs(S_safe) < half
p4 = (tob["IS 2010-17"][1] - tob["IS 2010-17"][0]) >= 0.05
p5 = (bB[2] > bB[1]) and (0.2 <= bB[1] <= 0.7) and (0.4 <= bB[2] <= 1.0)
p6 = (pooled[2][1] - pooled[2][0]) < 0.30
p7 = tob["ALL 16y"][2] < pooled[0]
for nm, v, extra in (("P1 floor share 2010-13>=.25 & 2025+<=.10", p1,
                      "%.3f / %.3f" % (onfloor[(yr >= 2010) & (yr <= 2013)].mean(), onfloor[yr >= 2025].mean())),
                     ("P2 c37 reproduced (etaIS<=.45, etaOOS>=.50, S>=.15)", p2,
                      "%.4f / %.4f / %+.4f" % (res[("A", "IS 2010-17")][0], res[("A", "OOS 2018-26")][0], S_naive)),
                     ("P3 |S_safe| < 0.5|S_naive|", p3, "%.4f vs %.4f" % (abs(S_safe), half)),
                     ("P4 tobit raises IS slope by >=0.05", p4, "%+.4f" % (tob["IS 2010-17"][1] - tob["IS 2010-17"][0])),
                     ("P5 b2>b1, b1 in [.2,.7], b2 in [.4,1.0]", p5, "b1 %+.4f b2 %+.4f" % (bB[1], bB[2])),
                     ("P6 pooled eta(C) CI width < 0.30", p6, "%.4f" % (pooled[2][1] - pooled[2][0])),
                     ("P7 eta(E) < eta(C)", p7, "%+.4f vs %+.4f" % (tob["ALL 16y"][2], pooled[0]))):
    P("- %-55s : %s   (%s)" % (nm, "HIT " if v else "MISS", extra))
P("")
P("elapsed %.1f s" % (time.time() - T0))

open(os.path.join(D, "c100_floor_elasticity_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump({
    "frozen": FROZEN, "N": int(N), "TAU": float(TAU),
    "no_floor_free_support": bool(NO_FREE_SUPPORT), "tau_label": TAU_LABEL,
    "taus": {str(k): (float(v) if np.isfinite(v) else None) for k, v in TAUS.items()},
    "specA": {k[1]: [float(v[0]), float(v[1]), [float(v[2][0]), float(v[2][1])]] for k, v in res.items() if k[0] == "A"},
    "specC": {k[1]: [float(v[0]), float(v[1]), [float(v[2][0]), float(v[2][1])]] for k, v in res.items() if k[0] == "C"},
    "S_naive": float(S_naive), "SE_naive": float(SE_naive),
    "S_safe": float(S_safe), "SE_safe": float(SE_safe), "MDE_safe": float(MDE_safe),
    "verdict": verdict,
    "pooled_C": [float(pooled[0]), float(pooled[1]), [float(pooled[2][0]), float(pooled[2][1])]],
    "tau_rows": [[(None if not np.isfinite(float(a)) else float(a)) for a in r] for r in tau_rows],
    "tobit": {k: [float(a) if np.isfinite(a) else None for a in v] for k, v in tob.items()},
    "specB_16y": [float(bB[1]), float(bvb.std(ddof=1)), float(bB[2]), float(bvp.std(ddof=1))],
    "specB_safe": [float(bBs[1]), float(bBs[2])],
    "year_eta": {"years": [int(a) for a in ys], "A": [float(a) for a in eaA],
                 "C": [None if not np.isfinite(a) else float(a) for a in eaC]},
    "floor_stick_by_year": {int(Y): float(onfloor[yr == Y].mean()) for Y in np.unique(yr)},
    "preds": {"P1": bool(p1), "P2": bool(p2), "P3": bool(p3), "P4": bool(p4),
              "P5": bool(p5), "P6": bool(p6), "P7": bool(p7)},
}, open(os.path.join(D, "c100_floor_elasticity.json"), "w"), indent=1)
print("written: data/c100_floor_elasticity_result.md + .json")
