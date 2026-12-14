# -*- coding: utf-8 -*-
"""
rf108a - attack on cycle108 1-4 ("26-34% of the zeta gap is a time-ARROW component", z +3.8 / +3.6).

Pre-registered in data/rf108_prereg.md BEFORE any number was produced.

Two independent attacks, both pre-fixed:

K-1 (the missing standard error).  c108d's z uses  se = sqrt(se_gap_a^2 + se_gap_b^2)  with
    se_gap = null_sd/sqrt(10).  That is the error of the NULL MEANS only.  But
        dz = (null_a - null_b) - (zeta_a - zeta_b)
    and in the IS window  dz = -0.0190 + 0.0519,  i.e. 158% of the claimed effect is carried by the
    movement of REAL zeta -- the one term with NO error bar.  ols_cluster() already computes the
    day-clustered covariance V and fit() throws it away.  Here: (a) delta-method se of
    zeta = 1 + b_PHI/b_V from that same V, (b) a PAIRED day-block bootstrap of the arm-to-arm
    difference (handles the correlation between arms, which the delta method cannot).

K-2 (the arrow-preserving placebo).  The year-local reversal does three things at once:
    flips the arrow, rebuilds the price path (so V / PHI / base / the sample all move: c108d's own
    n goes 28,385 -> 25,775 = -9.2%), and scrambles the match between intraday seasonality and the
    hour label (the FE is year x hour, a 03:00 bar lands at 21:00).  c108 never separated them.
    A within-year CYCLIC SHIFT preserves every adjacent pair except one seam => the arrow is intact,
    while the path / sample are rebuilt exactly as under reversal.  Two shifts:
      shift_day  = 288 bars * 61 (288 M5 bars = exactly 1 day on this grid) -> hour labels PRESERVED
      shift_half = 288 * 61 + 144                                          -> hours off by 12h
    Break condition: if the placebos' mean gap-loss >= 50% of the reversal's gap-loss, the 26-34%
    is not identified as an arrow.  <= 25% => c108 survives this axis.

Engine (prep / rng_of / fit / ols_cluster / STEP 17 / LW 274 / GAPB 15 / iid-sign null) is copied
VERBATIM from scripts/c108d_zeta_arrow.py so the comparison cannot be polluted by a spec difference.
Only two things change: which price path is fed in, and that the discarded V is returned.

Read-only.  Existing npz only.  NO new M5 scan, NO new path cache, NO MT5, no orders, no R.
Writes only under AUREL_RESEARCH/data/.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1080104)
STEP, LW, GAPB = 17, 274, 15
WW = LW + GAPB - 1
NDRAW = 20          # c108d used 10; doubled so the null-mean error is not the binding one
NBOOT = 400
BARS_PER_DAY = 288
out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---------------- engine, verbatim from c108d ----------------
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
                price=price, base=base, wkf=wkf)

def rng_of(level, pos):
    r = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[s:e] = blk.max(1) - blk.min(1)
    return r

# ---------------- engine + the error bar c108d discarded ----------------
def design(d, m, RNG, price=None):
    pr = d["price"] if price is None else price
    ok = m & np.isfinite(RNG) & (RNG > 0) & np.isfinite(pr) & (pr > 0)
    Y = np.log(RNG[ok] / pr[ok])
    X = np.column_stack([np.log(d["V"][ok]), np.log(d["PHI"][ok]), np.log(pr[ok])])
    return Y, X, (d["yr"][ok] * 100 + d["hr"][ok]), d["day"][ok]

def zeta_of(Y, X, g, day, want_se=False):
    Xd = np.column_stack([demean(X[:, j], g) for j in range(X.shape[1])])
    b, V, G = ols_cluster(demean(Y, g), Xd, day)
    z = 1.0 + b[2] / b[1]
    if not want_se:
        return z, np.nan
    # delta method on the RATIO  b2/b1  (indices 1,2 of A = [const, logV, logPHI, logprice])
    var = (V[2, 2] / b[1] ** 2 + (b[2] ** 2 / b[1] ** 4) * V[1, 1]
           - 2.0 * (b[2] / b[1] ** 3) * V[1, 2])
    return z, float(np.sqrt(max(var, 0.0)))

def fit(d, m, RNG, price=None, want_se=False):
    Y, X, g, day = design(d, m, RNG, price)
    return zeta_of(Y, X, g, day, want_se)

def ragged(day):
    o = np.argsort(day, kind="stable"); ds = day[o]
    uni, st, cnt = np.unique(ds, return_index=True, return_counts=True)
    return o, uni, st, cnt

def gather(o, st, cnt, pick):
    c = cnt[pick]
    tot = int(c.sum())
    if tot == 0:
        return np.empty(0, np.int64)
    off = np.r_[0, np.cumsum(c)[:-1]]
    return o[np.repeat(st[pick] - off, c) + np.arange(tot)]

# ---------------- data + the four arms ----------------
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
c_re = z["close"].astype(float); ts = z["ts"].astype(np.int64)
n = len(c_re)
yrb = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
hrb = ((ts // 3600) % 24).astype(np.int64)
dc_re = np.r_[0.0, np.diff(c_re)]

def build(kind, k=0):
    dcx = dc_re.copy(); hr_keep = []
    for y in np.unique(yrb):
        m = yrb == y; blk = dc_re[m]; L = len(blk)
        if kind == "rev":
            dcx[m] = blk[::-1]
        else:
            kk = k % L
            dcx[m] = np.roll(blk, kk)
            hb = hrb[m]
            src = (np.arange(L) - kk) % L
            hr_keep.append(float(np.mean(hb[src] == hb)))
    return c_re[0] + np.cumsum(dcx), (float(np.mean(hr_keep)) if hr_keep else float("nan"))

P("# rf108a - breaking cycle108 1-4: is the 26-34% an ARROW, or the operator's side effects?")
P("")
P("Pre-registered in `data/rf108_prereg.md` before any number existed.  Engine copied verbatim from")
P(f"`c108d_zeta_arrow.py` (STEP {STEP}, LW {LW}, GAPB {GAPB}); NDRAW {NDRAW} (c108d used 10), "
  f"paired day-block bootstrap {NBOOT} reps, seed 1080104.")
P("")

ARMS = [("real", None, 0), ("year-reversed", "rev", 0),
        ("shift_day (+61d, hours KEPT)", "shift", BARS_PER_DAY * 61),
        ("shift_half (+61d12h, hours OFF)", "shift", BARS_PER_DAY * 61 + 144)]

paths, hrk = {}, {}
for nm, kind, k in ARMS:
    if kind is None:
        paths[nm], hrk[nm] = c_re, 1.0
    else:
        paths[nm], hrk[nm] = build(kind, k)

dd = {nm: prep(paths[nm], ts) for nm, _, _ in ARMS}
RR = {nm: rng_of(np.cumsum(dd[nm]["dc"]), dd[nm]["pos"]) for nm, _, _ in ARMS}

# ---- 0. the placebo must keep the arrow alive, or K-2 is withdrawn ----
def g1(c, lo, hi):
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))] * 1e4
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

P("## 0. operator check - does the placebo keep the arrow?  (K-2 is void if it does not)")
P("")
P("| arm | Gamma(1) IS | Gamma(1) OOS | hour-of-day label preserved | arrow |")
P("|---|---|---|---|---|")
G1 = {}
for nm, _, _ in ARMS:
    a, b_ = g1(paths[nm], 1990, 2017), g1(paths[nm], 2018, 2099)
    G1[nm] = (a, b_)
    v = "intact" if (b_ < 0) == (G1["real"][1] < 0) else "FLIPPED"
    P(f"| {nm} | {a:+.4f} | {b_:+.4f} | {hrk[nm]*100:.1f}% | {v} |")
P("")

# ---- K-4: where does the reversed arm lose 9% of its sample? ----
P("## K-4 - the sample leak (diagnostic, not a break condition)")
P("")
P("| arm | base n | finite V & V>0 | PHI>0 | price>0 | wkf<=0 |")
P("|---|---|---|---|---|---|")
for nm, _, _ in ARMS:
    d = dd[nm]
    P(f"| {nm} | {int(d['base'].sum()):,} | {int((np.isfinite(d['V']) & (d['V']>0)).sum()):,} | "
      f"{int((d['PHI']>0).sum()):,} | {int((d['price']>0).sum()):,} | {int((d['wkf']<=0.0).sum()):,} |")
P("")

# ---- 1. zeta per arm, with the error bar c108d dropped ----
WIN = (("IS 2010-17", 1990, 2017), ("OOS 2018-26H1", 2018, 2099))
P(f"## 1. zeta per arm  ({NDRAW} iid-sign null draws; **se(zeta)** = day-clustered delta method)")
P("")
P("| window | arm | REAL zeta | **se(zeta)** | iid-sign null (sd) | gap | n |")
P("|---|---|---|---|---|---|---|")
RES, DES = {}, {}
nulls = {}
for nm, _, _ in ARMS:
    d = dd[nm]
    draws = []
    for _ in range(NDRAW):
        s = np.where(rng.random(n) < 0.5, -1.0, 1.0)
        dc2 = np.where(d["mag"] > 0, d["mag"] * s, 0.0)
        draws.append(rng_of(np.cumsum(dc2), d["pos"]))
    nulls[nm] = draws

for wn, lo, hi in WIN:
    for nm, _, _ in ARMS:
        d = dd[nm]
        m = d["base"] & (d["yr"] >= lo) & (d["yr"] <= hi)
        zr, se = fit(d, m, RR[nm], want_se=True)
        v = [fit(d, m, Rn)[0] for Rn in nulls[nm]]
        nm_, ns = float(np.mean(v)), float(np.std(v, ddof=1))
        RES[(wn, nm)] = dict(zeta=zr, se_zeta=se, null=nm_, null_sd=ns,
                             se_null=ns / np.sqrt(NDRAW), gap=nm_ - zr, n=int(m.sum()))
        DES[(wn, nm)] = design(d, m, RR[nm])
        P(f"| {wn} | {nm} | {zr:+.4f} | **{se:.4f}** | {nm_:+.4f} ({ns:.4f}) | **{nm_-zr:+.4f}** | {int(m.sum()):,} |")
# c108d's price-pinned arm, replicated for continuity
for wn, lo, hi in WIN:
    d = dd["year-reversed"]; dr = dd["real"]
    m = dr["base"] & (dr["yr"] >= lo) & (dr["yr"] <= hi)
    zr, se = fit(d, m, RR["year-reversed"], price=dr["price"], want_se=True)
    v = [fit(d, m, Rn, price=dr["price"])[0] for Rn in nulls["year-reversed"]]
    nm_, ns = float(np.mean(v)), float(np.std(v, ddof=1))
    RES[(wn, "year-reversed, price pinned")] = dict(zeta=zr, se_zeta=se, null=nm_, null_sd=ns,
                                                    se_null=ns / np.sqrt(NDRAW), gap=nm_ - zr, n=int(m.sum()))
    P(f"| {wn} | year-reversed, price pinned | {zr:+.4f} | **{se:.4f}** | {nm_:+.4f} ({ns:.4f}) | "
      f"**{nm_-zr:+.4f}** | {int(m.sum()):,} |")
P("")

# ---- 2. paired day-block bootstrap of the arm-to-arm zeta difference ----
P(f"## 2. K-1 - the z that c108d would have reported with the error of REAL zeta included")
P("")
P("`dz = (null_a - null_b) - (zeta_a - zeta_b)`.  c108d's se covers only the first bracket.")
P(f"Paired day-block bootstrap ({NBOOT} reps, days resampled jointly so the arms stay correlated)")
P("gives the se of the second bracket, which carries most of dz.")
P("")
P("| window | arm | dz | c108d se (null only) | se(zeta_a-zeta_b) boot | **full se** | c108d z | **honest z** |")
P("|---|---|---|---|---|---|---|---|")
BOOT = {}
for wn, lo, hi in WIN:
    Ya, Xa, ga, da = DES[(wn, "real")]
    oa, unia, sta, cnta = ragged(da)
    for nm, _, _ in ARMS[1:]:
        Yb, Xb, gb, db = DES[(wn, nm)]
        ob, unib, stb, cntb = ragged(db)
        uni = np.union1d(unia, unib)
        ia = np.searchsorted(unia, uni); ia_ok = (ia < len(unia)) & (unia[np.clip(ia, 0, len(unia)-1)] == uni)
        ib = np.searchsorted(unib, uni); ib_ok = (ib < len(unib)) & (unib[np.clip(ib, 0, len(unib)-1)] == uni)
        SA = np.where(ia_ok, sta[np.clip(ia, 0, len(unia)-1)], 0); CA = np.where(ia_ok, cnta[np.clip(ia, 0, len(unia)-1)], 0)
        SB = np.where(ib_ok, stb[np.clip(ib, 0, len(unib)-1)], 0); CB = np.where(ib_ok, cntb[np.clip(ib, 0, len(unib)-1)], 0)
        br = np.random.default_rng(777)
        dif = []
        for _ in range(NBOOT):
            pick = br.integers(0, len(uni), len(uni))
            ra, rb = gather(oa, SA, CA, pick), gather(ob, SB, CB, pick)
            if len(ra) < 5000 or len(rb) < 5000: continue
            za = zeta_of(Ya[ra], Xa[ra], ga[ra], da[ra])[0]
            zb = zeta_of(Yb[rb], Xb[rb], gb[rb], db[rb])[0]
            dif.append(za - zb)
        sb = float(np.std(dif, ddof=1))
        A, B = RES[(wn, "real")], RES[(wn, nm)]
        dz = A["gap"] - B["gap"]
        se_old = np.sqrt(A["se_null"] ** 2 + B["se_null"] ** 2)
        se_new = np.sqrt(se_old ** 2 + sb ** 2)
        BOOT[(wn, nm)] = dict(dz=float(dz), se_old=float(se_old), se_boot=sb, se_full=float(se_new),
                              z_old=float(dz / se_old), z_new=float(dz / se_new),
                              share=float(dz / A["gap"] * 100.0))
        P(f"| {wn} | {nm} | {dz:+.4f} | {se_old:.4f} | {sb:.4f} | **{se_new:.4f}** | "
          f"{dz/se_old:+.1f} | **{dz/se_new:+.1f}** |")
P("")

# ---- 3. K-2 verdict ----
P("## 3. K-2 - arrow-preserving placebo vs the reversal")
P("")
P("| window | reversal gap-loss | shift_day | shift_half | placebo mean / reversal | pre-fixed verdict |")
P("|---|---|---|---|---|---|")
VERD = {}
for wn, lo, hi in WIN:
    L_rev = BOOT[(wn, "year-reversed")]["dz"]
    L_d = BOOT[(wn, ARMS[2][0])]["dz"]; L_h = BOOT[(wn, ARMS[3][0])]["dz"]
    ratio = ((L_d + L_h) / 2.0) / L_rev if L_rev != 0 else float("nan")
    v = "BROKEN (>=50%)" if ratio >= 0.50 else ("SURVIVED (<=25%)" if ratio <= 0.25 else "INCONCLUSIVE")
    VERD[wn] = dict(rev=L_rev, shift_day=L_d, shift_half=L_h, ratio=float(ratio), verdict=v)
    P(f"| {wn} | {L_rev:+.4f} ({BOOT[(wn,'year-reversed')]['share']:+.0f}%) | {L_d:+.4f} | {L_h:+.4f} | "
      f"**{ratio*100:+.0f}%** | **{v}** |")
P("")
P(f"runtime {time.time()-T0:.1f} s")

json.dump(dict(meta=dict(ndraw=NDRAW, nboot=NBOOT, seed=1080104, runtime_s=round(time.time()-T0, 1)),
               gamma={k: list(v) for k, v in G1.items()}, hour_kept=hrk,
               arms={f"{k[0]}|{k[1]}": v for k, v in RES.items()},
               boot={f"{k[0]}|{k[1]}": v for k, v in BOOT.items()}, k2=VERD),
          open(os.path.join(D, "rf108a_zeta_arrow_break.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf108a_zeta_arrow_break_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf108a_zeta_arrow_break_result.md / .json")
