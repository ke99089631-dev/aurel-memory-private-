# -*- coding: utf-8 -*-
"""
c108c - repairs of three defects found in c108b, run BEFORE any interpretation is written down.

Defect 1 (c108b A2). I built the mirror as close[::-1].  Reversing a PRICE PATH is time-reversal
    COMPOSED WITH negation (r'_t = -r_{n-t}).  Gamma is odd under each separately, hence EVEN under
    the composition -- so c108b A2 could never show the negation it demanded.  The correct pure
    time-reversal of the return series is r'_t = r_{n-t} (reverse the increments, do NOT negate).
    => here: both operators are run, and each is checked against its own algebraic prediction.

Defect 2 (c108b A1). The mirrored dow/year masks were aligned to bar n-1-i, but r_mi[i] is the
    increment carried by bar n-i -- a one-bar misalignment, which moved ~20 of 1.2M pairs across the
    mask boundary and produced the 2e-5 residual that failed my 1e-6 threshold.  => fixed alignment.

Defect 3 (c108b B). rv_std[I] and rv_std[I-1] overlap, so the second assignment overwrote the first
    and produced nan.  => day sigma is built once, per bar, from all weekday bars.

New: A3' is re-run on the REAL time grid (same ts, same FE cells, same base mask).

WITHDRAWN AFTER RUNNING (see findings 2026-12-14 cycle108 sec.6, and c108d):  the three lines that
    A3' prints as an "algebraic invariance check on the window inputs", and the claim that "price is
    the only input that moves", are WRONG.  A GLOBAL reversal maps anchor `pos` onto a DIFFERENT
    real-time window, so range/V/PHI are invariant window-to-matched-window, NOT anchor-to-anchor --
    the comparison printed here is vacuous.  Worse, a global reversal puts 2019-2026 increments
    under the 2010-2017 anchor labels, so "IS under T" is not the time-reverse of IS.
    The A3' zeta numbers below are therefore NOT the test of P6(b).
    The decisive version is scripts/c108d_zeta_arrow.py (year-local reversal).
    A1' and A2' and Part B below are unaffected and stand.

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5, no orders, no R.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1080003)
STEP, LW, GAPB = 17, 274, 15
WW = LW + GAPB - 1
out = []
def P(s=""):
    out.append(str(s)); print(s)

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
    S = roll_sum(mag, LW); N = roll_sum((mag > 0).astype(float), LW)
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

def fit(d, m, RNG, price=None):
    pr = d["price"] if price is None else price
    ok = m & np.isfinite(RNG) & (RNG > 0) & np.isfinite(pr) & (pr > 0)
    Y = np.log(RNG[ok] / pr[ok])
    g = d["yr"][ok] * 100 + d["hr"][ok]
    b, V, G = ols_cluster(demean(Y, g),
                          np.column_stack([demean(np.log(d["V"][ok]), g),
                                           demean(np.log(d["PHI"][ok]), g),
                                           demean(np.log(pr[ok]), g)]), d["day"][ok])
    return float(1.0 + b[2] / b[1])

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
c_re = z["close"].astype(float); ts = z["ts"].astype(np.int64)
n = len(c_re)
dow = ((ts // 86400 + 4) % 7).astype(np.int64)
yrb = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
dayb = (ts // 86400).astype(np.int64)
r_re = np.r_[np.nan, np.diff(np.log(np.where(c_re > 0, c_re, np.nan)))] * 1e4

# two operators on the RETURN series, both laid back on the REAL time grid
#   T  (pure time reversal)        r_T[i] = r_re[n-i]
#   TN (reversal AND negation)     r_TN[i] = -r_re[n-i]   == what close[::-1] does
r_T = np.r_[np.nan, r_re[::-1][:n - 1]]
r_TN = -r_T
# masks aligned to the SAME increment (defect-2 fix): mask_T[i] must equal mask_re[n-i]
def mirror_mask(a):
    return np.r_[a[0:1], a[::-1][:n - 1]]
dow_T, yr_T, day_T = mirror_mask(dow), mirror_mask(yrb), mirror_mask(dayb)

P("# c108c - exact time-reversal: repairs of c108b A1/A2/B, and the decisive zeta decomposition")
P("")
P("Two operators on the return series, both laid back on the REAL ts grid:")
P("  T  (pure time reversal)      r_T[i]  = r[n-i]        -> Gamma must NEGATE, rev(h) must be IDENTICAL")
P("  TN (reversal AND negation)   r_TN[i] = -r[n-i]       -> Gamma must be INVARIANT  (= close[::-1])")
P("")

# ---------------- A1' rev(h), exact alignment ----------------
def revh(r, dowx, yrx, lo, hi, h):
    m = (dowx >= 1) & (dowx <= 5) & np.isfinite(r) & (np.abs(r) > 0) & (yrx >= lo) & (yrx <= hi)
    ok = np.zeros(len(r), bool); ok[:-h] = m[:-h] & m[h:]
    i = np.flatnonzero(ok)
    return float((np.sign(r[i]) != np.sign(r[i + h])).mean()), len(i)

P("## A1' - rev(h) real vs T, with the mask alignment repaired")
P("")
P("| window | h | rev real | rev under T | |diff| | n real | n T |")
P("|---|---|---|---|---|---|---|")
maxd = 0.0
for wn, lo, hi in (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099)):
    for h in (1, 2, 3, 4, 6, 12, 24, 48):
        a, na = revh(r_re, dow, yrb, lo, hi, h)
        b_, nb = revh(r_T, dow_T, yr_T, lo, hi, h)
        maxd = max(maxd, abs(a - b_))
        P(f"| {wn} | {h} | {a:.8f} | {b_:.8f} | {abs(a-b_):.1e} | {na:,} | {nb:,} |")
P("")
P(f"- **max |diff| = {maxd:.1e}** -> P6(a) **{'PASS' if maxd <= 1e-6 else 'still FAIL'}** "
  f"(pre-registered threshold 1e-6)")
P("")

# ---------------- A2' Gamma under T and TN ----------------
def gamma1(r, dowx, yrx, dayx, lo, hi):
    wd = (dowx >= 1) & (dowx <= 5) & np.isfinite(r)
    ok = np.zeros(n, bool)
    ok[1:] = wd[1:] & wd[:-1] & (dayx[1:] == dayx[:-1])
    i = np.flatnonzero(ok); i = i[(yrx[i] >= lo) & (yrx[i] <= hi)]
    g = []
    for y in sorted(set(yrx[i].tolist())):
        j = i[yrx[i] == y]
        if len(j) < 20000: continue
        s3 = float(np.std(r[j])) ** 3
        x1, x0 = r[j], r[j - 1]
        g.append(float(np.mean(x1 * x1 * x0 - x1 * x0 * x0) / s3))
    return float(np.mean(g))

P("## A2' - Gamma(1) under each operator (estimator self-check)")
P("")
P("| window | real | under T | real + T (must be ~0) | under TN | real - TN (must be ~0) |")
P("|---|---|---|---|---|---|")
for wn, lo, hi in (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099)):
    a = gamma1(r_re, dow, yrb, dayb, lo, hi)
    t_ = gamma1(r_T, dow_T, yr_T, day_T, lo, hi)
    tn = gamma1(r_TN, dow_T, yr_T, day_T, lo, hi)
    P(f"| {wn} | {a:+.6f} | {t_:+.6f} | {a+t_:+.1e} | {tn:+.6f} | {a-tn:+.1e} |")
P("")

# ---------------- A3' zeta on the real grid ----------------
P("## A3' - zeta on the REAL ts grid (same FE cells, same base mask): where can an arrow enter?")
P("")
lvl_re = np.cumsum(np.r_[0.0, np.diff(c_re)])
d_re = prep(c_re, ts)
c_T = c_re[0] + np.cumsum(np.nan_to_num(np.r_[0.0, (np.diff(c_re))[::-1]]))
d_T = prep(c_T, ts)

P(f"- algebraic invariance check on the window inputs (same pos, {len(d_re['pos']):,} anchors):")
RNG_re = rng_of(np.cumsum(d_re["dc"]), d_re["pos"])
RNG_T = rng_of(np.cumsum(d_T["dc"]), d_T["pos"])
ok = np.isfinite(RNG_re) & np.isfinite(RNG_T)
P(f"  - max |range_real - range_T| = {np.nanmax(np.abs(RNG_re[ok]-RNG_T[ok])):.2e}")
P(f"  - max |V_real - V_T|         = {np.nanmax(np.abs(d_re['V'][ok]-d_T['V'][ok])):.2e}")
P(f"  - max |PHI_real - PHI_T|     = {np.nanmax(np.abs(d_re['PHI'][ok]-d_T['PHI'][ok])):.2e}")
P(f"  - max |price_real - price_T| = {np.nanmax(np.abs(d_re['price'][ok]-d_T['price'][ok])):.2e}  <- the ONLY input that moves")
P("")

NDRAW = 5
rows = []
for wn, lo, hi in (("IS 2010-17", 1990, 2017), ("OOS 2018-26H1", 2018, 2099)):
    m = d_re["base"] & (d_re["yr"] >= lo) & (d_re["yr"] <= hi)
    mT = d_T["base"] & (d_T["yr"] >= lo) & (d_T["yr"] <= hi)
    def nullz(dd, mm, pr=None):
        v = []
        for _ in range(NDRAW):
            s = np.where(rng.random(n) < 0.5, -1.0, 1.0)
            dc2 = np.where(dd["mag"] > 0, dd["mag"] * s, 0.0)
            v.append(fit(dd, mm, rng_of(np.cumsum(dc2), dd["pos"]), price=pr))
        return float(np.mean(v)), float(np.std(v, ddof=1))
    zr = fit(d_re, m, RNG_re); nm, ns = nullz(d_re, m)
    rows.append((wn, "real", zr, nm, ns, nm - zr))
    zt = fit(d_T, mT, RNG_T); nmt, nst = nullz(d_T, mT)
    rows.append((wn, "T (full)", zt, nmt, nst, nmt - zt))
    zp = fit(d_T, m, RNG_T, price=d_re["price"]); nmp, nsp = nullz(d_T, m, pr=d_re["price"])
    rows.append((wn, "T, price pinned to real", zp, nmp, nsp, nmp - zp))

P("| window | arm | REAL zeta | iid-sign null | **gap** |")
P("|---|---|---|---|---|")
for wn, arm, zr, nm, ns, gp in rows:
    P(f"| {wn} | {arm} | {zr:+.4f} | {nm:+.4f} (sd {ns:.4f}) | **{gp:+.4f}** |")
P("")
R = {(a, b_): (c1, c2, c3, c4) for a, b_, c1, c2, c3, c4 in rows}
for wn in ("IS 2010-17", "OOS 2018-26H1"):
    g0 = R[(wn, "real")][3]; gf = R[(wn, "T (full)")][3]; gp = R[(wn, "T, price pinned to real")][3]
    P(f"- **{wn}**: gap real {g0:+.4f} | T full {gf:+.4f} (diff {abs(gf-g0):.4f}) | "
      f"T price-pinned {gp:+.4f} (diff {abs(gp-g0):.4f})")
P("")

# ---------------- B' day-sigma standardised, repaired ----------------
P("## B' - XAU OOS Gamma(1): is it a within-day regularity or between-day vol composition?")
P("")
wd = (dow >= 1) & (dow <= 5) & np.isfinite(r_re)
sq = np.zeros(dayb.max() - dayb.min() + 2); cn = np.zeros_like(sq)
key = dayb - dayb.min()
np.add.at(sq, key[wd], r_re[wd] ** 2); np.add.at(cn, key[wd], 1.0)
sd_day = np.sqrt(np.where(cn >= 50, sq / np.maximum(cn, 1), np.nan))
r_std = np.where(wd, r_re / sd_day[key], np.nan)

ok = np.zeros(n, bool)
ok[1:] = wd[1:] & wd[:-1] & (dayb[1:] == dayb[:-1]) & (ts[1:] - ts[:-1] == 300)
I = np.flatnonzero(ok); I = I[yrb[I] >= 2018]
yI, dI = yrb[I], dayb[I]

def panel(rr, drop=(), idx=None):
    ii = I if idx is None else idx
    yy = yrb[ii]
    g, ys = [], []
    for y in sorted(set(yy.tolist())):
        if y in drop: continue
        j = ii[yy == y]
        v = np.isfinite(rr[j]) & np.isfinite(rr[j - 1])
        j = j[v]
        if len(j) < 20000: continue
        s3 = float(np.std(rr[j])) ** 3
        x1, x0 = rr[j], rr[j - 1]
        g.append(float(np.mean(x1 * x1 * x0 - x1 * x0 * x0) / s3)); ys.append(y)
    g = np.array(g)
    return g.mean(), g.std(ddof=1) / np.sqrt(len(g)), g.mean() / (g.std(ddof=1) / np.sqrt(len(g))), int((g < 0).sum()), len(g), g

# drop the days that carry the signal
x1, x0 = r_re[I], r_re[I - 1]
u2, inv2 = np.unique(dI, return_inverse=True)
dgt = np.bincount(inv2, weights=x1 * x1 * x0 - x1 * x0 * x0, minlength=len(u2))
o = np.argsort(np.abs(dgt))[::-1]
k1 = max(1, int(0.01 * len(dgt)))
bad_days = set(u2[o[:k1]].tolist())
I_nb = I[~np.isin(dI, list(bad_days))]

P("| spec | mean Gamma(1) | se | t | neg yrs | yrs |")
P("|---|---|---|---|---|---|")
specs = [("raw returns (= c108a)", r_re, (), None),
         ("**standardised by own UTC-day sigma**", r_std, (), None),
         ("raw, drop top 1% days by |contribution|", r_re, (), I_nb),
         ("day-sigma std, drop top 1% days", r_std, (), I_nb),
         ("day-sigma std, drop 2020 & 2026H1", r_std, (2020, 2026), None)]
PAN = {}
for nm, rr, dr, ix in specs:
    m, se, t, neg, k, g = panel(rr, dr, ix)
    PAN[nm] = dict(mean=m, se=se, t=t, neg=neg, k=k, per_year=g.tolist())
    P(f"| {nm} | {m:+.4f} | {se:.4f} | {t:+.2f} | {neg}/{k} | {k} |")
P("")
m, se, t, neg, k, g = panel(r_std)
P(f"- per-year Gamma(1), day-sigma standardised: " + " ".join(f"{y}:{v:+.4f}" for y, v in
                                                              zip(sorted(set(yI.tolist())), g)))
P("")
P(f"runtime {time.time()-T0:.1f} s")

json.dump(dict(rev_maxdiff=float(maxd),
               zeta=[dict(window=a, arm=b_, zeta=c1, null=c2, null_sd=c3, gap=c4)
                     for a, b_, c1, c2, c3, c4 in rows],
               panel=PAN),
          open(os.path.join(D, "c108c_tr_exact.json"), "w"), indent=1)
open(os.path.join(D, "c108c_tr_exact_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
