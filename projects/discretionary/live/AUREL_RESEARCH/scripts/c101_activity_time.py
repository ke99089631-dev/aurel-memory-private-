# -*- coding: utf-8 -*-
"""
c101 - Time deformation: is the volatility instrument the WRONG CLOCK?
Decompose ATR14 = A * phi exactly (A = amplitude per active bar, phi = active share)
and ask whether the engine's wall width responds to the two components differently.

Pre-registered in data/c101_prereg.md. Read-only. NO new scan, NO new path cache.
Uses only: data/c1_reaccel_paths_2010_2026.json, data/macro/XAU_m5_ohlc.npz,
           data/macro/US500_m5_close.npz, data/macro/US100_m5_close.npz
"""
import json, os, time, datetime as dt
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(101001)
B = 400
out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---------------------------------------------------------------- helpers
def ols(Y, X):
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return b

class DayBoot:
    """vectorised cluster bootstrap over days (rows must be sorted by day)"""
    def __init__(self, days):
        o = np.argsort(days, kind="stable")
        self.order = o
        d = days[o]
        chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg
        self.lens = np.diff(np.r_[chg, len(d)])
        self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd)
        L = self.lens[pick]; tot = int(L.sum())
        off = np.r_[0, np.cumsum(L)[:-1]]
        idx = np.arange(tot) - np.repeat(off, L) + np.repeat(self.starts[pick], L)
        return self.order[idx]

def boot_ci(fn, db, b=B):
    v = np.empty(b); v[:] = np.nan
    for k in range(b):
        try: v[k] = fn(db.draw())
        except Exception: pass
    v = v[np.isfinite(v)]
    if len(v) < 10: return np.nan, np.nan, np.nan
    return float(np.std(v, ddof=1)), float(np.quantile(v, .025)), float(np.quantile(v, .975))

# ---------------------------------------------------------------- bars
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts = z["ts"].astype(np.int64); bh, bl, bc = z["high"], z["low"], z["close"]
pc = np.empty_like(bc); pc[0] = bc[0]; pc[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - pc), np.abs(bl - pc)))
act = (tr > 0).astype(np.float64)

def roll(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan)
    r[w - 1:] = cs[w:] - cs[:-w]
    return r

sum14, n14 = roll(tr, 14), roll(act, 14)
sum288, n288 = roll(tr, 288), roll(act, 288)

# ---------------------------------------------------------------- setups
cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD])
yr = np.array([int(t["year"]) for t in TRD])
jh = np.array([int(t["jh"]) for t in TRD])
wk = np.array([str(t["wall_kind"]) for t in TRD])
ii = np.clip(np.searchsorted(bts, cts, side="left") - 1, 0, None)   # last CLOSED bar
price = bc[ii]
ATR = sum14[ii] / 14.0
PHI = n14[ii] / 14.0
AMP = np.where(n14[ii] > 0, sum14[ii] / np.maximum(n14[ii], 1), np.nan)
PHI288 = n288[ii] / 288.0
AMP288 = np.where(n288[ii] > 0, sum288[ii] / np.maximum(n288[ii], 1), np.nan)

ok = np.isfinite(ATR) & (ATR > 0) & np.isfinite(PHI) & (PHI > 0) & np.isfinite(price) & (price > 0)
ndrop = int((~ok).sum())
cts, risk, yr, jh, wk, price, ATR, PHI, AMP, PHI288, AMP288 = (
    a[ok] for a in (cts, risk, yr, jh, wk, price, ATR, PHI, AMP, PHI288, AMP288))
day = cts // 86400
Y = np.log(risk / price)
LA, LP, LPH = np.log(ATR), np.log(price), np.log(PHI)
LAMP = np.log(AMP)
LPH288, LAMP288 = np.log(PHI288), np.log(AMP288)

W = {"IS 2010-2017": yr <= 2017, "OOS 2018-26H1": yr >= 2018,
     "REC 2024-26H1": yr >= 2024, "ALL 16y": np.ones(len(yr), bool)}

P("# c101 - time deformation: ATR14 = A x phi, and which component the walls track")
P("")
P("pre-registration: data/c101_prereg.md (written before this run)")
P("bars %d (%s .. %s) | setups %d (dropped %d for n_act=0 / non-finite)" % (
    len(bts), dt.datetime.utcfromtimestamp(int(bts[0])).strftime("%Y-%m-%d"),
    dt.datetime.utcfromtimestamp(int(bts[-1])).strftime("%Y-%m-%d"), len(Y), ndrop))
P("")

# ================================================================ 0. POWER CONFESSION (before any judgement)
P("## 0 - power confession, printed BEFORE any coefficient (prereg sec.5)")
P("")
cnt = np.bincount((PHI * 14 + 0.5).astype(int), minlength=15)
P("distribution of n_act (active bars out of the 14 that define ATR14), at entry:")
P("| n_act | " + " | ".join(str(k) for k in range(1, 15)) + " |")
P("|---|" + "---|" * 14)
P("| setups | " + " | ".join(str(int(cnt[k])) for k in range(1, 15)) + " |")
P("")
P("**phi == 1.0 (fully active window) in %d / %d = %.2f%% of setups.**" %
  (int(cnt[14]), len(PHI), 100.0 * cnt[14] / len(PHI)))
P("")
P("| window | n | n(phi<1) | median phi | sd(log phi) | sd(log ATR) | rho(log phi, log ATR) |")
P("|---|---|---|---|---|---|---|")
for nm, m in W.items():
    P("| %s | %d | %d | %.4f | %.4f | %.4f | %+.4f |" % (
        nm, m.sum(), int((PHI[m] < 1).sum()), np.median(PHI[m]),
        np.std(LPH[m], ddof=1), np.std(LA[m], ddof=1), np.corrcoef(LPH[m], LA[m])[0, 1]))
P("")
P("| window | n | median phi288 | sd(log phi288) | rho(log phi288, log ATR) |")
P("|---|---|---|---|---|")
for nm, m in W.items():
    P("| %s | %d | %.4f | %.4f | %+.4f |" % (nm, m.sum(), np.median(PHI288[m]),
      np.std(LPH288[m], ddof=1), np.corrcoef(LPH288[m], LA[m])[0, 1]))
P("")

# ================================================================ 1. S0 / S1 / S2
P("## 1 - S0 (clock, the cycle100 reproduction), S1 (main), S2 (reparametrisation)")
P("")
res = {}
def run_row(tag, nm, m, cols, which, extra=None):
    """cols: list of x arrays; which: index of coefficient of interest (1-based in X)"""
    Yw = Y[m]; Xw = np.column_stack([c[m] for c in cols]); dw = day[m]
    db = DayBoot(dw)
    bhat = ols(Yw, Xw)
    f = lambda idx: ols(Yw[idx], Xw[idx])[which]
    se, lo, hi = boot_ci(f, db)
    res[(tag, nm)] = dict(coef=float(bhat[which]), se=se, lo=lo, hi=hi, n=int(m.sum()),
                          beta=[float(v) for v in bhat])
    return bhat, se, lo, hi

P("S0: Y = log(risk/price) ~ eta*log ATR14 + b2*log price   [reproduces cycle100 DATA_MAP sec.E]")
P("")
P("| window | n | eta (clock) | boot se | 95% CI | MDE 2.80se |")
P("|---|---|---|---|---|---|")
for nm, m in W.items():
    b, se, lo, hi = run_row("S0", nm, m, [LA, LP], 1)
    P("| %s | %d | **%+.4f** | %.4f | [%+.4f, %+.4f] | %.4f |" % (nm, m.sum(), b[1], se, lo, hi, 2.80 * se))
P("")
P("(cycle100 reference, same data/instrument: IS +0.1982 | OOS +0.4239(2018-26) | REC +0.5355 | 16y +0.2936)")
P("")
P("S1 (MAIN): Y ~ eta*log ATR14 + **gamma*log phi** + b2*log price")
P("")
P("| window | n | eta | **gamma** | boot se | 95% CI | MDE | |gamma| 95% upper |")
P("|---|---|---|---|---|---|---|---|")
for nm, m in W.items():
    b, se, lo, hi = run_row("S1", nm, m, [LA, LPH, LP], 2)
    P("| %s | %d | %+.4f | **%+.4f** | %.4f | [%+.4f, %+.4f] | %.4f | %.4f |" % (
        nm, m.sum(), b[1], b[2], se, lo, hi, 2.80 * se, max(abs(lo), abs(hi))))
P("")
P("S2 (identical regression, other parametrisation): Y ~ beta_A*log A + beta_phi*log phi + b2*log price")
P("  identity: beta_A = eta(S1), beta_phi = eta(S1) + gamma")
P("")
P("| window | beta_A | beta_phi | beta_phi - beta_A = gamma |")
P("|---|---|---|---|")
for nm, m in W.items():
    b = ols(Y[m], np.column_stack([LAMP[m], LPH[m], LP[m]]))
    P("| %s | %+.4f | %+.4f | %+.4f |" % (nm, b[1], b[2], b[2] - b[1]))
P("")

# ================================================================ 2. S3 hour FE
P("## 2 - S3: the confound. is gamma just the clock (hour of day)?")
P("")
hd = np.zeros((len(Y), 23))
for k in range(1, 24):
    hd[:, k - 1] = (jh == k).astype(float)
P("| window | n | gamma (no FE) | gamma (JST hour FE, 23 dummies) | boot se | 95% CI | ratio |")
P("|---|---|---|---|---|---|---|")
for nm in ("IS 2010-2017", "OOS 2018-26H1", "REC 2024-26H1", "ALL 16y"):
    m = W[nm]
    cols = [LA, LPH, LP] + [hd[:, k] for k in range(23)]
    b, se, lo, hi = run_row("S3", nm, m, cols, 2)
    g0 = res[("S1", nm)]["coef"]
    P("| %s | %d | %+.4f | **%+.4f** | %.4f | [%+.4f, %+.4f] | %.2f |" % (
        nm, m.sum(), g0, b[2], se, lo, hi, (b[2] / g0) if abs(g0) > 1e-9 else np.nan))
P("")

# ================================================================ 3. S4 activity-time invariance
P("## 3 - S4: is the ACTIVITY-TIME elasticity more window-invariant than the clock one?")
P("")
P("| window | eta_clock (S0) | beta_A alone (Y ~ log A + log price) | boot se |")
P("|---|---|---|---|")
bA = {}
for nm in ("IS 2010-2017", "OOS 2018-26H1", "REC 2024-26H1"):
    m = W[nm]
    b, se, lo, hi = run_row("S4", nm, m, [LAMP, LP], 1)
    bA[nm] = b[1]
    P("| %s | %+.4f | **%+.4f** | %.4f |" % (nm, res[("S0", nm)]["coef"], b[1], se))
e3 = [res[("S0", k)]["coef"] for k in ("IS 2010-2017", "OOS 2018-26H1", "REC 2024-26H1")]
a3 = [bA[k] for k in ("IS 2010-2017", "OOS 2018-26H1", "REC 2024-26H1")]
sp_clock = max(e3) - min(e3); sp_act = max(a3) - min(a3)
P("")
P("spread(eta_clock) = %.4f ; spread(beta_A) = %.4f ; ratio = %.3f" % (sp_clock, sp_act, sp_act / sp_clock))
P("prereg H101-B: SUPPORTED if ratio <= 0.50 ; REJECTED if ratio >= 0.75")
P("verdict H101-B: **%s**" % ("SUPPORTED" if sp_act / sp_clock <= 0.5 else
                              ("REJECTED" if sp_act / sp_clock >= 0.75 else "UNDECIDED (between 0.50 and 0.75)")))
P("")

# ================================================================ 4. placebos + positive control
P("## 4 - placebos (prereg P1/P2) and a positive control")
P("")
# P1: permute phi within (year x jh) cells
cell = yr * 100 + jh
LPH_p = LPH.copy()
for cv in np.unique(cell):
    s = np.flatnonzero(cell == cv)
    if len(s) > 1: LPH_p[s] = LPH[rng.permutation(s)]
P("| spec | window | n | gamma | boot se | 95% CI |")
P("|---|---|---|---|---|---|")
for nm in ("ALL 16y", "IS 2010-2017", "OOS 2018-26H1"):
    m = W[nm]
    b, se, lo, hi = run_row("P1", nm, m, [LA, LPH_p, LP], 2)
    P("| P1 phi permuted in (year x JST hour) | %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] |" % (nm, m.sum(), b[2], se, lo, hi))

# P2: random activity mask preserving the (year x UTC hour) activity rate, TR resampled in-cell
def years_of(ts_):
    return ts_.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
uyr = years_of(bts)
uh = ((bts // 3600) % 24).astype(np.int64)
bcell = uyr * 100 + uh
tr_r = np.zeros_like(tr)
u = rng.random(len(tr))
for cv in np.unique(bcell):
    s = np.flatnonzero(bcell == cv)
    pos = tr[s][tr[s] > 0]
    if len(pos) == 0: continue
    p = len(pos) / len(s)
    on = s[u[s] < p]
    tr_r[on] = pos[rng.integers(0, len(pos), len(on))]
act_r = (tr_r > 0).astype(np.float64)
s14r, n14r = roll(tr_r, 14), roll(act_r, 14)
ATR_r = s14r[ii][ok] / 14.0; PHI_r = n14r[ii][ok] / 14.0
good_r = np.isfinite(ATR_r) & (ATR_r > 0) & (PHI_r > 0)
LA_r = np.where(good_r, np.log(np.maximum(ATR_r, 1e-12)), np.nan)
LPH_r = np.where(good_r, np.log(np.maximum(PHI_r, 1e-12)), np.nan)
for nm in ("ALL 16y",):
    m = W[nm] & good_r
    b, se, lo, hi = run_row("P2", nm, m, [LA_r, LPH_r, LP], 2)
    P("| P2 random activity mask (rate preserved) | %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] |" % (nm, m.sum(), b[2], se, lo, hi))
# positive control: inject gamma* = -0.30
Yinj = Y - 0.30 * LPH
for nm in ("ALL 16y", "IS 2010-2017"):
    m = W[nm]
    db = DayBoot(day[m]); Xw = np.column_stack([LA[m], LPH[m], LP[m]])
    bh_ = ols(Yinj[m], Xw)
    f = lambda idx: ols(Yinj[m][idx], Xw[idx])[2]
    se, lo, hi = boot_ci(f, db)
    P("| PC injected gamma* = -0.30 | %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] |" % (nm, m.sum(), bh_[2], se, lo, hi))
P("")
P("(the positive control must recover approx -0.30 + the true gamma; it shows the estimator")
P(" and the day-cluster bootstrap can see an effect of that size at this sd(log phi).)")
P("")

# ================================================================ 5. POST-HOC (labelled): daily activity regime
P("## 5 - POST-HOC (origin: after seeing sec.0; labelled as such, prereg sec.8 limit 3)")
P("")
P("phi over 14 bars is degenerate at the operating point. The economically distinct question")
P("that survives is the DAY-SCALE activity regime: phi288 (active share of the last 24 h).")
P("This hypothesis is POST-HOC. Its break condition is fixed here before reading the table:")
P("  H101-D supported only if gamma288 has the SAME sign in IS and OOS, |gamma288| >= 0.10 in both,")
P("  |z| >= 2.0 in IS and >= 1.5 in OOS, and the P1-style permuted placebo gives |gamma| < 0.5*|gamma288|.")
P("")
P("| window | n | eta | **gamma288** | boot se | 95% CI | MDE |")
P("|---|---|---|---|---|---|---|")
for nm in ("IS 2010-2017", "OOS 2018-26H1", "REC 2024-26H1", "ALL 16y"):
    m = W[nm] & np.isfinite(LPH288)
    b, se, lo, hi = run_row("S5", nm, m, [LA, LPH288, LP], 2)
    P("| %s | %d | %+.4f | **%+.4f** | %.4f | [%+.4f, %+.4f] | %.4f |" % (
        nm, m.sum(), b[1], b[2], se, lo, hi, 2.80 * se))
LPH288_p = LPH288.copy()
for cv in np.unique(cell):
    s = np.flatnonzero(cell == cv)
    if len(s) > 1: LPH288_p[s] = LPH288[rng.permutation(s)]
for nm in ("ALL 16y", "IS 2010-2017"):
    m = W[nm] & np.isfinite(LPH288_p)
    b, se, lo, hi = run_row("P1b", nm, m, [LA, LPH288_p, LP], 2)
    P("| P1b phi288 permuted in (year x JST hour) | %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] |" % (nm, m.sum(), b[2], se, lo, hi))
P("")
P("wall_kind stability of gamma288 (ALL 16y):")
for k in ("mid", "outer"):
    m = W["ALL 16y"] & (wk == k) & np.isfinite(LPH288)
    if m.sum() < 200: continue
    b, se, lo, hi = run_row("S5wk", k, m, [LA, LPH288, LP], 2)
    P("  %-6s n %5d  gamma288 %+.4f  se %.4f  CI [%+.4f, %+.4f]" % (k, m.sum(), b[2], se, lo, hi))
P("")

# ================================================================ 6. cross-market activity map (H101-C, DATA_MAP)
P("## 6 - H101-C: the activity map of our three M5 assets (new DATA_MAP instrument fact)")
P("")
P("activity = |delta close| > 0 on the M5 grid (close-only proxy, comparable across the 3 npz).")
P("")
mk = {}
for nmk, fn in (("XAU", "XAU_m5_close.npz"), ("US500", "US500_m5_close.npz"), ("US100", "US100_m5_close.npz")):
    zz = np.load(os.path.join(D, "macro", fn))
    t2 = zz["ts"].astype(np.int64); c2 = zz["close"]
    a2 = np.r_[False, np.diff(c2) != 0]
    y2 = years_of(t2)
    h2 = ((t2 // 3600) % 24).astype(np.int64)
    mk[nmk] = dict(y=y2, h=h2, a=a2.astype(float), n=len(t2),
                   t0=dt.datetime.utcfromtimestamp(int(t2[0])).strftime("%Y-%m-%d"),
                   t1=dt.datetime.utcfromtimestamp(int(t2[-1])).strftime("%Y-%m-%d"))
P("| market | bars | span | overall active share |")
P("|---|---|---|---|")
for k, v in mk.items():
    P("| %s | %d | %s..%s | %.4f |" % (k, v["n"], v["t0"], v["t1"], v["a"].mean()))
P("")
P("### active share by UTC hour")
P("| UTC h | " + " | ".join("%02d" % h for h in range(24)) + " |")
P("|---|" + "---|" * 24)
prof = {}
for k, v in mk.items():
    row = [v["a"][v["h"] == h].mean() if (v["h"] == h).sum() else np.nan for h in range(24)]
    prof[k] = np.array(row)
    P("| %s | " % k + " | ".join("%.2f" % x for x in row) + " |")
P("")
P("hour-profile Spearman: XAU~US500 %.3f | XAU~US100 %.3f | US500~US100 %.3f" % tuple(
    np.corrcoef(np.argsort(np.argsort(prof[a])), np.argsort(np.argsort(prof[b])))[0, 1]
    for a, b in (("XAU", "US500"), ("XAU", "US100"), ("US500", "US100"))))
P("")
P("### active share by year")
ys = sorted(set(np.concatenate([v["y"] for v in mk.values()]).tolist()))
P("| market | " + " | ".join(str(y) for y in ys) + " |")
P("|---|" + "---|" * len(ys))
for k, v in mk.items():
    cells = []
    for y in ys:
        m = v["y"] == y
        cells.append("%.2f" % v["a"][m].mean() if m.sum() > 1000 else "-")
    P("| %s | " % k + " | ".join(cells) + " |")
P("")
P("### active share on weekdays, excluding the UTC 18-21 maintenance/thin block")
P("| market | active share (Mon-Fri, UTC h not in 18..21) |")
P("|---|---|")
core = {}
for nmk, fn in (("XAU", "XAU_m5_close.npz"), ("US500", "US500_m5_close.npz"), ("US100", "US100_m5_close.npz")):
    zz = np.load(os.path.join(D, "macro", fn))
    t2 = zz["ts"].astype(np.int64); c2 = zz["close"]
    a2 = np.r_[False, np.diff(c2) != 0].astype(float)
    wd = ((t2 // 86400 + 4) % 7)          # 0=Mon
    h2 = ((t2 // 3600) % 24)
    m = (wd <= 4) & (~((h2 >= 18) & (h2 <= 21)))
    core[nmk] = float(a2[m].mean())
    P("| %s | %.4f |" % (nmk, core[nmk]))
P("")

# ================================================================ 7. verdict
P("## 7 - verdict against the pre-registered rules")
P("")
gIS, gOOS = res[("S1", "IS 2010-2017")], res[("S1", "OOS 2018-26H1")]
upIS = max(abs(gIS["lo"]), abs(gIS["hi"])); upOOS = max(abs(gOOS["lo"]), abs(gOOS["hi"]))
cov0 = (gIS["lo"] <= 0 <= gIS["hi"]) and (gOOS["lo"] <= 0 <= gOOS["hi"])
P("gamma IS %+.4f CI [%+.4f,%+.4f] (|.| upper %.4f) ; OOS %+.4f CI [%+.4f,%+.4f] (|.| upper %.4f)" %
  (gIS["coef"], gIS["lo"], gIS["hi"], upIS, gOOS["coef"], gOOS["lo"], gOOS["hi"], upOOS))
if cov0 and upIS < 0.10 and upOOS < 0.10:
    v = "REJECTED - clock ATR14 is a sufficient statistic for the wall-width gate (channel CLOSED)"
elif (np.sign(gIS["coef"]) == np.sign(gOOS["coef"]) < 0) and abs(gIS["coef"]) >= .10 and abs(gOOS["coef"]) >= .10 \
     and abs(gIS["coef"]) / max(gIS["se"], 1e-9) >= 2.0 and abs(gOOS["coef"]) / max(gOOS["se"], 1e-9) >= 1.5:
    v = "SUPPORTED (pending S3/P1/P2 legs above)"
else:
    v = "UNDECIDABLE - CI covers 0 but the 95%% upper bound exceeds the 0.10 pre-registered band"
P("")
P("**verdict H101-A: %s**" % v)
P("")
P("elapsed %.1f s" % (time.time() - T0))

open(os.path.join(D, "c101_activity_time_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(
    n=int(len(Y)), ndrop=ndrop,
    phi_eq1_share=float(cnt[14] / len(PHI)), nact_hist=[int(x) for x in cnt],
    rows={"%s|%s" % k: v for k, v in res.items()},
    spread_clock=float(sp_clock), spread_activity=float(sp_act), spread_ratio=float(sp_act / sp_clock),
    hour_profile={k: [float(x) for x in prof[k]] for k in prof},
    active_share_core=core,
    verdict_A=v,
), open(os.path.join(D, "c101_activity_time.json"), "w"), indent=1)
print("written: data/c101_activity_time_result.md + .json")
