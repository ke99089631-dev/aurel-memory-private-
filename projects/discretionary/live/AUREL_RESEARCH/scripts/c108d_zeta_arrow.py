# -*- coding: utf-8 -*-
"""
c108d - the decisive version of P6(b), after a confound found in c108c A3'.

Confound in c108c A3': a GLOBAL time reversal maps the anchors of the IS window onto increments
that in real time belong to 2019-2026, while the year x hour fixed effects still carry the 2010-2017
labels.  So "IS under T" was not the time-reverse of "IS"; it was late data wearing early labels.
=> here the reversal is applied WITHIN EACH CALENDAR YEAR, which preserves the year composition,
   the FE cells and the base mask, and reverses only the order of increments inside the year.

Also corrects a mis-specified diagnostic printed by c108c A3': the anchor-by-anchor comparison of
range/V/PHI is vacuous, because T maps anchor `pos` onto a DIFFERENT real-time window.  Window range
and V are invariant window-to-matched-window, not anchor-to-anchor.  The statement that "price is the
only input that moves" was therefore wrong and is withdrawn; the price-pinned arm settles it instead.

10 null draws per arm (c108c used 5).  Read-only. Existing npz only. NO new M5 scan, NO new cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1080004)
STEP, LW, GAPB = 17, 274, 15
WW = LW + GAPB - 1
NDRAW = 10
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
    return dict(dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI,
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
yrb = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970

P("# c108d - P6(b) decisive: does the zeta gap carry an arrow of time?  (year-local reversal)")
P("")
P("Reversal applied WITHIN EACH CALENDAR YEAR: year composition, FE cells and base mask are")
P("unchanged; only the ORDER of the increments inside the year is reversed.  Gamma(1) negates")
P("under this operator, rev(h) is invariant under it -- so it is a genuine arrow-flip.")
P(f"{NDRAW} iid-sign null draws per arm, seed 1080004.")
P("")

dc_re = np.r_[0.0, np.diff(c_re)]
dc_yr = dc_re.copy()
for y in np.unique(yrb):
    m = yrb == y
    dc_yr[m] = dc_re[m][::-1]
c_yr = c_re[0] + np.cumsum(dc_yr)

d_re, d_yr = prep(c_re, ts), prep(c_yr, ts)
RNG_re, RNG_yr = rng_of(np.cumsum(d_re["dc"]), d_re["pos"]), rng_of(np.cumsum(d_yr["dc"]), d_yr["pos"])

# sanity: Gamma must negate, rev(1) must be preserved, under the year-local operator
def g1(r, lo, hi):
    dow = ((ts // 86400 + 4) % 7).astype(np.int64); day = (ts // 86400).astype(np.int64)
    wd = (dow >= 1) & (dow <= 5) & np.isfinite(r)
    ok = np.zeros(n, bool); ok[1:] = wd[1:] & wd[:-1] & (day[1:] == day[:-1])
    i = np.flatnonzero(ok); i = i[(yrb[i] >= lo) & (yrb[i] <= hi)]
    g = []
    for y in sorted(set(yrb[i].tolist())):
        j = i[yrb[i] == y]
        if len(j) < 20000: continue
        s3 = float(np.std(r[j])) ** 3
        g.append(float(np.mean(r[j] ** 2 * r[j - 1] - r[j] * r[j - 1] ** 2) / s3))
    return float(np.mean(g))

r_re = np.r_[np.nan, np.diff(np.log(np.where(c_re > 0, c_re, np.nan)))] * 1e4
r_yr = np.r_[np.nan, np.diff(np.log(np.where(c_yr > 0, c_yr, np.nan)))] * 1e4
P("## 0. operator sanity check")
P("")
P("| window | Gamma(1) real | Gamma(1) year-reversed | sum |")
P("|---|---|---|---|")
for wn, lo, hi in (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099)):
    a, b_ = g1(r_re, lo, hi), g1(r_yr, lo, hi)
    P(f"| {wn} | {a:+.4f} | {b_:+.4f} | {a+b_:+.4f} |")
P("")
P("(the year-reversed series is a PRICE path built from reversed increments, so its returns are")
P(" r[n-i] on a different price level -- the negation is approximate, not exact, at 4 decimals.)")
P("")

P("## 1. zeta, real vs year-reversed")
P("")
P("| window | arm | REAL zeta | iid-sign null (sd) | **gap** | n |")
P("|---|---|---|---|---|---|")
RES = {}
for wn, lo, hi in (("IS 2010-17", 1990, 2017), ("OOS 2018-26H1", 2018, 2099)):
    m = d_re["base"] & (d_re["yr"] >= lo) & (d_re["yr"] <= hi)
    mY = d_yr["base"] & (d_yr["yr"] >= lo) & (d_yr["yr"] <= hi)
    for tag, dd, RR, mm, pr in (("real", d_re, RNG_re, m, None),
                                ("year-reversed", d_yr, RNG_yr, mY, None),
                                ("year-reversed, price pinned", d_yr, RNG_yr, m, d_re["price"])):
        zr = fit(dd, mm, RR, price=pr)
        v = []
        for _ in range(NDRAW):
            s = np.where(rng.random(n) < 0.5, -1.0, 1.0)
            dc2 = np.where(dd["mag"] > 0, dd["mag"] * s, 0.0)
            v.append(fit(dd, mm, rng_of(np.cumsum(dc2), dd["pos"]), price=pr))
        nm, ns = float(np.mean(v)), float(np.std(v, ddof=1))
        RES[(wn, tag)] = dict(zeta=zr, null=nm, null_sd=ns, gap=nm - zr, se_gap=ns / np.sqrt(NDRAW),
                              n=int(mm.sum()))
        P(f"| {wn} | {tag} | {zr:+.4f} | {nm:+.4f} ({ns:.4f}) | **{nm-zr:+.4f}** | {int(mm.sum()):,} |")
P("")
for wn in ("IS 2010-17", "OOS 2018-26H1"):
    a = RES[(wn, "real")]; b_ = RES[(wn, "year-reversed")]; c_ = RES[(wn, "year-reversed, price pinned")]
    dz = a["gap"] - b_["gap"]
    se = np.sqrt(a["se_gap"] ** 2 + b_["se_gap"] ** 2)
    P(f"- **{wn}**: gap real **{a['gap']:+.4f}** vs year-reversed **{b_['gap']:+.4f}** "
      f"-> difference {dz:+.4f} (se {se:.4f}, z {dz/se:+.1f}); share of the gap that is "
      f"time-IRREVERSIBLE = **{dz/a['gap']*100:+.0f}%**;  price-pinned arm {c_['gap']:+.4f}")
P("")
P(f"runtime {time.time()-T0:.1f} s")

json.dump({f"{k[0]}|{k[1]}": v for k, v in RES.items()},
          open(os.path.join(D, "c108d_zeta_arrow.json"), "w"), indent=1)
open(os.path.join(D, "c108d_zeta_arrow_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
