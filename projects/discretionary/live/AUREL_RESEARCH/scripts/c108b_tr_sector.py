# -*- coding: utf-8 -*-
"""
c108b - P6 (pre-registered): is the lane's 4-cycle zeta / rev(h) programme confined to the
        time-reversal SYMMETRIC sector?  + robustness panel on the one cell that survived c108a.

Part A (P6).  Build the MIRROR series: close_rev[i] = close[n-1-i], with every ts-derived mask
mirrored the same way, so the mirror is the exact time-reverse of the real market.
  A1  rev(h) real vs mirror           -> must be identical (theorem check)
  A2  Gamma(1) real vs mirror         -> must be the exact negation (estimator self-check)
  A3  zeta REAL + iid-sign-null + gap, real vs mirror, using the VERBATIM c107c engine
      (prep / roll_sum / rng_of / fit / ols_cluster).  If the gap is reproduced, no arrow-of-time
      mechanism can be the origin of the zeta gap, and Gamma is a dimension the programme is blind to.

Part B.  Robustness of XAU OOS Gamma(1): year t + sign test, drop-2020, drop-2026H1,
         day-block bootstrap, and the decisive one -- returns standardised by their OWN UTC-day
         sigma (kills the between-day volatility-composition channel that a 3rd moment inherits).

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5, no orders, no R.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1080002)
STEP, LW, GAPB = 17, 274, 15
WW = LW + GAPB - 1
out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---------- verbatim c107c helpers ----------
def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

def demean(x, g):
    u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x, minlength=len(u)); c = np.bincount(inv, minlength=len(u))
    return x - (s / c)[inv]

def ols_cluster(Y, X, cl):
    A = np.column_stack([np.ones(len(Y)), X])
    XtX_i = np.linalg.pinv(A.T @ A); b = XtX_i @ (A.T @ Y); u = Y - A @ b
    o = np.argsort(cl, kind="stable"); c = cl[o]
    chg = np.flatnonzero(np.r_[True, c[1:] != c[:-1]]); G = len(chg)
    Au = A[o] * u[o][:, None]
    cs = np.cumsum(np.r_[np.zeros((1, Au.shape[1])), Au], axis=0)
    S = cs[np.r_[chg[1:], len(c)]] - cs[chg]
    V = XtX_i @ (S.T @ S) @ XtX_i * (G / max(G - 1, 1))
    return b, V, G

def prep(c, ts):
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    act = (mag > 0).astype(float)
    S = roll_sum(mag, LW); N = roll_sum(act, LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GAPB
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    return dict(c=c, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI,
                price=price, base=base)

def rng_of(level, pos):
    r = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[s:e] = blk.max(1) - blk.min(1)
    return r

def fit(d, m, RNG):
    ok = m & np.isfinite(RNG) & (RNG > 0)
    Y = np.log(RNG[ok] / d["price"][ok])
    g = d["yr"][ok] * 100 + d["hr"][ok]
    b, V, G = ols_cluster(demean(Y, g),
                          np.column_stack([demean(np.log(d["V"][ok]), g),
                                           demean(np.log(d["PHI"][ok]), g),
                                           demean(np.log(d["price"][ok]), g)]), d["day"][ok])
    return float(1.0 + b[2] / b[1])

# ---------- load ----------
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
c_re = z["close"].astype(float); ts = z["ts"].astype(np.int64)
n = len(c_re)
dow = ((ts // 86400 + 4) % 7).astype(np.int64)
yrb = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
dayb = (ts // 86400).astype(np.int64)
r_re = np.r_[np.nan, np.diff(np.log(np.where(c_re > 0, c_re, np.nan)))] * 1e4

# mirror: reverse the close series AND every ts-derived mask in the same way
c_mi = c_re[::-1].copy()
dow_mi = dow[::-1].copy(); yr_mi = yrb[::-1].copy(); day_mi = dayb[::-1].copy()
r_mi = np.r_[np.nan, np.diff(np.log(np.where(c_mi > 0, c_mi, np.nan)))] * 1e4

P("# c108b - P6: is the zeta / rev(h) programme confined to the time-reversal SYMMETRIC sector?")
P("")
P(f"XAU M5 npz, {n:,} bars. MIRROR = close[::-1] with dow/yr/day mirrored identically.")
P("")

# ================= A1 rev(h) =================
P("## A1 - rev(h): sign-disagreement rate at horizon h, real vs mirror")
P("")
HS = (1, 2, 3, 4, 6, 12, 24, 48)

def revh(r, dowx, yrx, lo, hi, h):
    m = (dowx >= 1) & (dowx <= 5) & np.isfinite(r) & (np.abs(r) > 0) & (yrx >= lo) & (yrx <= hi)
    ok = np.zeros(len(r), bool); ok[:-h] = m[:-h] & m[h:]
    i = np.flatnonzero(ok)
    return float((np.sign(r[i]) != np.sign(r[i + h])).mean()), len(i)

P("| window | h | rev real | rev mirror | |diff| |")
P("|---|---|---|---|---|")
maxd_rev = 0.0
for wn, lo, hi in (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099)):
    for h in HS:
        a, na = revh(r_re, dow, yrb, lo, hi, h)
        b_, nb = revh(r_mi, dow_mi, yr_mi, lo, hi, h)
        maxd_rev = max(maxd_rev, abs(a - b_))
        P(f"| {wn} | {h} | {a:.6f} | {b_:.6f} | {abs(a-b_):.2e} |")
P("")
P(f"- **max |diff| over 16 cells = {maxd_rev:.2e}**  (pre-registered P6(a) threshold 1e-6 -> "
  f"**{'PASS' if maxd_rev <= 1e-6 else 'FAIL'}**)")
P("")

# ================= A2 Gamma self-check =================
P("## A2 - Gamma(1) real vs mirror (estimator self-check: must be the exact negation)")
P("")

def gamma1(r, dowx, yrx, dayx, tsx, lo, hi):
    wd = (dowx >= 1) & (dowx <= 5) & np.isfinite(r)
    ok = np.zeros(len(r), bool)
    ok[1:] = wd[1:] & wd[:-1] & (dayx[1:] == dayx[:-1]) & (np.abs(tsx[1:] - tsx[:-1]) == 300)
    i = np.flatnonzero(ok)
    i = i[(yrx[i] >= lo) & (yrx[i] <= hi)]
    g = []
    for y in sorted(set(yrx[i].tolist())):
        j = i[yrx[i] == y]
        if len(j) < 20000:
            continue
        s3 = float(np.std(r[j])) ** 3
        x1, x0 = r[j], r[j - 1]
        g.append(float(np.mean(x1 * x1 * x0 - x1 * x0 * x0) / s3))
    return float(np.mean(g)), len(g)

ts_mi = ts[::-1].copy()
P("| window | Gamma real | Gamma mirror | sum (must be ~0) |")
P("|---|---|---|---|")
for wn, lo, hi in (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099)):
    a, _ = gamma1(r_re, dow, yrb, dayb, ts, lo, hi)
    b_, _ = gamma1(r_mi, dow_mi, yr_mi, day_mi, ts_mi, lo, hi)
    P(f"| {wn} | {a:+.6f} | {b_:+.6f} | {a+b_:+.2e} |")
P("")
P("(the tiny residual is only the UTC-day boundary: mirroring moves which pair sits across midnight)")
P("")

# ================= A3 zeta =================
P("## A3 - zeta (c107c engine, verbatim): REAL, iid-sign null, and the gap - real vs mirror")
P("")
NDRAW = 5
ZR = {}
for tag, cc, tss in (("real", c_re, ts), ("mirror", c_mi, ts_mi)):
    d = prep(cc, tss)
    lvl = np.cumsum(d["dc"])
    RNG0 = rng_of(lvl, d["pos"])
    mag = d["mag"]; nz = mag > 0
    for wn, lo, hi in (("IS 2010-17", 1990, 2017), ("OOS 2018-26H1", 2018, 2099)):
        m = d["base"] & (d["yr"] >= lo) & (d["yr"] <= hi)
        zreal = fit(d, m, RNG0)
        nulls = []
        for b in range(NDRAW):
            s = np.where(rng.random(len(mag)) < 0.5, -1.0, 1.0)
            dc2 = np.where(nz, mag * s, 0.0)
            nulls.append(fit(d, m, rng_of(np.cumsum(dc2), d["pos"])))
        ZR[(tag, wn)] = (zreal, float(np.mean(nulls)), float(np.std(nulls, ddof=1)), int(m.sum()))

P("| window | | REAL zeta | iid-sign null | **gap** | n windows |")
P("|---|---|---|---|---|---|")
for wn in ("IS 2010-17", "OOS 2018-26H1"):
    for tag in ("real", "mirror"):
        zr, nm, ns, nw = ZR[(tag, wn)]
        P(f"| {wn} | {tag} | {zr:+.4f} | {nm:+.4f} (sd {ns:.4f}) | **{nm-zr:+.4f}** | {nw:,} |")
P("")
gap_d = {wn: abs((ZR[("real", wn)][1] - ZR[("real", wn)][0]) - (ZR[("mirror", wn)][1] - ZR[("mirror", wn)][0]))
         for wn in ("IS 2010-17", "OOS 2018-26H1")}
zr_d = {wn: abs(ZR[("real", wn)][0] - ZR[("mirror", wn)][0]) for wn in ("IS 2010-17", "OOS 2018-26H1")}
P(f"- |REAL zeta real - mirror|: IS {zr_d['IS 2010-17']:.4f} / OOS {zr_d['OOS 2018-26H1']:.4f}")
P(f"- |gap real - gap mirror|:   IS {gap_d['IS 2010-17']:.4f} / OOS {gap_d['OOS 2018-26H1']:.4f}")
p6b = max(list(gap_d.values()) + list(zr_d.values())) <= 0.005
P(f"- pre-registered P6(b) threshold 0.005 -> **{'PASS' if p6b else 'FAIL'}**")
P("")

# ================= Part B robustness of XAU OOS =================
P("## B - robustness of the one surviving cell: XAU OOS Gamma(1)")
P("")
wd = (dow >= 1) & (dow <= 5) & np.isfinite(r_re)
ok = np.zeros(n, bool)
ok[1:] = wd[1:] & wd[:-1] & (dayb[1:] == dayb[:-1]) & (ts[1:] - ts[:-1] == 300)
I = np.flatnonzero(ok)
I = I[(yrb[I] >= 2018)]
yI, dI = yrb[I], dayb[I]
SIG = {int(y): float(np.std(r_re[I[yI == y]])) for y in np.unique(yI)}

def per_year(mask_years=None, rv=None):
    rr = r_re if rv is None else rv
    g, ys = [], []
    for y in sorted(set(yI.tolist())):
        if mask_years and y in mask_years:
            continue
        j = I[yI == y]
        s3 = SIG[y] ** 3
        x1, x0 = rr[j], rr[j - 1]
        g.append(float(np.mean(x1 * x1 * x0 - x1 * x0 * x0) / s3)); ys.append(y)
    return np.array(g), ys

def tt(g):
    m = g.mean(); se = g.std(ddof=1) / np.sqrt(len(g))
    return m, se, m / se, int((g < 0).sum()), len(g)

rows = []
g0, _ = per_year(); rows.append(("all OOS 2018-26H1", tt(g0)))
g1, _ = per_year({2020}); rows.append(("drop 2020 (COVID)", tt(g1)))
g2, _ = per_year({2026}); rows.append(("drop 2026H1", tt(g2)))
g3, _ = per_year({2020, 2026}); rows.append(("drop 2020 & 2026H1", tt(g3)))
# standardise returns by their OWN UTC-day sigma -> kills between-day vol composition
sd_day = np.zeros(n)
u, inv = np.unique(dI, return_inverse=True)
sq = np.bincount(inv, weights=r_re[I] ** 2, minlength=len(u))
cn = np.bincount(inv, minlength=len(u))
sdv = np.sqrt(np.where(cn > 0, sq / np.maximum(cn, 1), np.nan))
rv_std = np.full(n, np.nan)
rv_std[I] = r_re[I] / sdv[inv]
rv_std[I - 1] = np.where(dayb[I - 1] == dI, r_re[I - 1] / sdv[inv], rv_std[I - 1])
SIG_BK = dict(SIG)
SIG = {int(y): float(np.nanstd(rv_std[I[yI == y]])) for y in np.unique(yI)}
g4, _ = per_year(rv=rv_std); rows.append(("**day-sigma standardised**", tt(g4)))
SIG = SIG_BK

P("| spec | mean Gamma(1) | se | t | neg yrs | yrs |")
P("|---|---|---|---|---|---|")
for nm, (m, se, t, neg, k) in rows:
    P(f"| {nm} | {m:+.4f} | {se:.4f} | {t:+.2f} | {neg}/{k} | {k} |")
P("")

# day-block bootstrap on the pooled OOS statistic
x1, x0 = r_re[I], r_re[I - 1]
u2, inv2 = np.unique(dI, return_inverse=True)
Ad = np.bincount(inv2, weights=x1 * x1 * x0, minlength=len(u2))
Bd = np.bincount(inv2, weights=x1 * x0 * x0, minlength=len(u2))
Nd = np.bincount(inv2, minlength=len(u2)).astype(float)
s3p = float(np.std(x1)) ** 3
pooled = (Ad.sum() - Bd.sum()) / Nd.sum() / s3p
bs = np.empty(2000)
for b in range(2000):
    s = rng.integers(0, len(u2), len(u2))
    bs[b] = (Ad[s].sum() - Bd[s].sum()) / Nd[s].sum() / s3p
P(f"- pooled OOS Gamma(1) = **{pooled:+.4f}**, day-block bootstrap (2000, {len(u2):,} days) "
  f"se {bs.std(ddof=1):.4f}, 90% CI [{np.quantile(bs,0.05):+.4f}, {np.quantile(bs,0.95):+.4f}], "
  f"share of draws >= 0: {float((bs>=0).mean()):.3f}")
# concentration: share of the signal carried by the worst 1% of days
dgt = (Ad - Bd)
o = np.argsort(np.abs(dgt))[::-1]
k1 = max(1, int(0.01 * len(dgt)))
P(f"- concentration: top 1% of days by |A_d-B_d| ({k1} days) carry "
  f"**{float(dgt[o[:k1]].sum()/dgt.sum())*100:.1f}%** of the total; top 5% carry "
  f"{float(dgt[o[:5*k1]].sum()/dgt.sum())*100:.1f}%")
P("")
P(f"runtime {time.time()-T0:.1f} s")

json.dump(dict(rev_maxdiff=maxd_rev, zeta={f"{k[0]}|{k[1]}": v for k, v in ZR.items()},
               zeta_gap_diff=gap_d, zeta_real_diff=zr_d, P6b=bool(p6b),
               robust={nm: dict(mean=m, se=se, t=t, neg=neg, k=k) for nm, (m, se, t, neg, k) in rows},
               pooled=float(pooled), boot_se=float(bs.std(ddof=1)),
               boot_ci=[float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))]),
          open(os.path.join(D, "c108b_tr_sector.json"), "w"), indent=1)
open(os.path.join(D, "c108b_tr_sector_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
