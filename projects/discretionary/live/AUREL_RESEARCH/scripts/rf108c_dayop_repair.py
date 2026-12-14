# -*- coding: utf-8 -*-
"""
rf108c - after breaking c108 1-4, REPAIR the measurement instead of leaving a hole.

rf108a showed the year-local reversal is not an identified arrow-flip: an arrow-PRESERVING cyclic
shift destroys 109-161% of what the reversal destroys, and the sample leak (-9% to -14%) comes from
the conjunction of the base mask, not from any single condition.

Diagnosis to confirm here (D): the leak is weekend FLAT BLOCKS being teleported into weekday
windows.  A year-local rearrangement moves the Sat/Sun dead zone into the middle of the trading
week, where `wkf<=0` no longer screens it out, so `V>0 & PHI>0` start failing on weekday windows.

Repair (R): use a WITHIN-UTC-DAY operator instead of a within-year one.  It
  - keeps every weekend bar inside its own weekend day  -> no flat-block teleportation,
  - preserves each day's net change exactly              -> the daily closes are UNCHANGED,
  - is exactly the operator c108 1-2 already uses to build its own null (`N_TR`: reverse the day),
    so its arrow-flip is proven in closed form there (A_d <-> B_d, Gamma_d -> -Gamma_d).
and compare it against the matched placebo `within-day CYCLIC SHIFT`, which rearranges the day in
the same way but preserves every adjacent pair (arrow intact).

    day_rev    : arrow FLIPPED, day rearranged, closes preserved
    day_shift k: arrow INTACT,  day rearranged, closes preserved     <- placebo, k = 72/144/216
    arrow share of the zeta gap  =  (gap_shift_mean - gap_day_rev) / gap_real

Engine verbatim from c108d.  Read-only, existing npz only, no scan, no cache, no MT5, no R.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1080204)
STEP, LW, GAPB = 17, 274, 15
WW = LW + GAPB - 1
NDRAW = 15
NBOOT = 300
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
                price=price, base=base, wkf=wkf)

def rng_of(level, pos):
    r = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[s:e] = blk.max(1) - blk.min(1)
    return r

def design(d, m, RNG):
    ok = m & np.isfinite(RNG) & (RNG > 0) & np.isfinite(d["price"]) & (d["price"] > 0)
    return (np.log(RNG[ok] / d["price"][ok]),
            np.column_stack([np.log(d["V"][ok]), np.log(d["PHI"][ok]), np.log(d["price"][ok])]),
            d["yr"][ok] * 100 + d["hr"][ok], d["day"][ok])

def zeta_of(Y, X, g, day):
    Xd = np.column_stack([demean(X[:, j], g) for j in range(X.shape[1])])
    b, V, G = ols_cluster(demean(Y, g), Xd, day)
    return 1.0 + b[2] / b[1]

def fit(d, m, RNG):
    return zeta_of(*design(d, m, RNG))

def ragged(day):
    o = np.argsort(day, kind="stable"); ds = day[o]
    uni, st, cnt = np.unique(ds, return_index=True, return_counts=True)
    return o, uni, st, cnt

def gather(o, st, cnt, pick):
    c = cnt[pick]; tot = int(c.sum())
    if tot == 0: return np.empty(0, np.int64)
    off = np.r_[0, np.cumsum(c)[:-1]]
    return o[np.repeat(st[pick] - off, c) + np.arange(tot)]

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
c_re = z["close"].astype(float); ts = z["ts"].astype(np.int64)
n = len(c_re)
yrb = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
dayb = (ts // 86400).astype(np.int64)
dowb = ((ts // 86400 + 4) % 7).astype(np.int64)
dc_re = np.r_[0.0, np.diff(c_re)]

# day blocks (contiguous, since the grid is ~288 bars/day including weekends)
chg = np.flatnonzero(np.r_[True, dayb[1:] != dayb[:-1]])
blocks = list(zip(chg, np.r_[chg[1:], n]))

def build(kind, k=0):
    dcx = dc_re.copy()
    for s, e in blocks:
        b = dc_re[s:e]
        if len(b) < 4: continue
        dcx[s:e] = b[::-1] if kind == "rev" else np.roll(b, k % len(b))
    return c_re[0] + np.cumsum(dcx)

P("# rf108c - repairing c108 1-4 with a within-DAY operator (no flat-block teleportation)")
P("")
P(f"Engine verbatim from c108d (STEP {STEP}, LW {LW}, GAPB {GAPB}).  NDRAW {NDRAW}, boot {NBOOT}, seed 1080204.")
P("")

ARMS = [("real", None, 0), ("day_rev (arrow FLIPPED)", "rev", 0)]
for k in (72, 144, 216):
    ARMS.append((f"day_shift+{k} (arrow INTACT)", "shift", k))
paths = {nm: (c_re if kd is None else build(kd, k)) for nm, kd, k in ARMS}
dd = {nm: prep(paths[nm], ts) for nm, _, _ in ARMS}
RR = {nm: rng_of(np.cumsum(dd[nm]["dc"]), dd[nm]["pos"]) for nm, _, _ in ARMS}

# ---- D: confirm the within-day operator does NOT teleport flats, and that closes are preserved ----
P("## D. diagnosis - what the YEAR-local operator broke, and that the DAY-local one does not")
P("")
P("| arm | base n | daily closes vs real | weekday windows with PHI < 0.5 |")
P("|---|---|---|---|")
dlast = np.flatnonzero(np.r_[dayb[1:] != dayb[:-1], True])
wkmask = {}
for nm, _, _ in ARMS:
    d = dd[nm]
    ce = np.max(np.abs(paths[nm][dlast] - c_re[dlast]))
    w = d["wkf"] <= 0.0
    lo = int((w & np.isfinite(d["PHI"]) & (d["PHI"] < 0.5)).sum())
    wkmask[nm] = lo
    P(f"| {nm} | {int(d['base'].sum()):,} | max |diff| {ce:.2e} | {lo:,} |")
P("")

def g1(c, lo, hi):
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))] * 1e4
    wd = (dowb >= 1) & (dowb <= 5) & np.isfinite(r)
    ok = np.zeros(n, bool); ok[1:] = wd[1:] & wd[:-1] & (dayb[1:] == dayb[:-1])
    i = np.flatnonzero(ok); i = i[(yrb[i] >= lo) & (yrb[i] <= hi)]
    g = []
    for y in sorted(set(yrb[i].tolist())):
        j = i[yrb[i] == y]
        if len(j) < 20000: continue
        s3 = float(np.std(r[j])) ** 3
        g.append(float(np.mean(r[j] ** 2 * r[j - 1] - r[j] * r[j - 1] ** 2) / s3))
    return float(np.mean(g))

P("## 0. operator check - Gamma(1) must NEGATE for day_rev and SURVIVE for day_shift")
P("")
P("| arm | Gamma(1) IS | Gamma(1) OOS | arrow |")
P("|---|---|---|---|")
G1 = {}
for nm, _, _ in ARMS:
    a, b_ = g1(paths[nm], 1990, 2017), g1(paths[nm], 2018, 2099)
    G1[nm] = (a, b_)
    P(f"| {nm} | {a:+.4f} | {b_:+.4f} | {'FLIPPED' if b_ > 0 else 'intact'} |")
P("")

WIN = (("IS 2010-17", 1990, 2017), ("OOS 2018-26H1", 2018, 2099))
nulls = {}
for nm, _, _ in ARMS:
    d = dd[nm]
    nulls[nm] = [rng_of(np.cumsum(np.where(d["mag"] > 0, d["mag"] * np.where(rng.random(n) < 0.5, -1.0, 1.0), 0.0)),
                        d["pos"]) for _ in range(NDRAW)]

P("## 1. zeta per arm")
P("")
P("| window | arm | REAL zeta | iid-sign null (sd) | gap | n |")
P("|---|---|---|---|---|---|")
RES, DES = {}, {}
for wn, lo, hi in WIN:
    for nm, _, _ in ARMS:
        d = dd[nm]; m = d["base"] & (d["yr"] >= lo) & (d["yr"] <= hi)
        zr = fit(d, m, RR[nm])
        v = [fit(d, m, Rn) for Rn in nulls[nm]]
        nm_, ns = float(np.mean(v)), float(np.std(v, ddof=1))
        RES[(wn, nm)] = dict(zeta=float(zr), null=nm_, null_sd=ns, se_null=ns / np.sqrt(NDRAW),
                             gap=float(nm_ - zr), n=int(m.sum()))
        DES[(wn, nm)] = design(d, m, RR[nm])
        P(f"| {wn} | {nm} | {zr:+.4f} | {nm_:+.4f} ({ns:.4f}) | **{nm_-zr:+.4f}** | {int(m.sum()):,} |")
P("")

P("## 2. the repaired arrow share, with a paired day-block bootstrap error bar")
P("")
P("arrow share = (mean gap of the 3 arrow-INTACT shifts - gap of day_rev) / gap of real.")
P("The shifts and day_rev share the rearrangement; only the arrow differs.")
P("")
P("| window | gap real | gap day_rev | gap shifts (sd over 3) | **arrow-attributable** | se (boot) | **t** |")
P("|---|---|---|---|---|---|---|")
OUT = {}
for wn, lo, hi in WIN:
    gr = RES[(wn, "real")]["gap"]
    gd = RES[(wn, "day_rev (arrow FLIPPED)")]["gap"]
    gs = [RES[(wn, nm)]["gap"] for nm, kd, _ in ARMS if kd == "shift"]
    eff = float(np.mean(gs) - gd)
    Ya, Xa, ga, da = DES[(wn, "day_rev (arrow FLIPPED)")]
    oa, unia, sta, cnta = ragged(da)
    Yb, Xb, gb, db = DES[(wn, ARMS[3][0])]
    ob, unib, stb, cntb = ragged(db)
    uni = np.union1d(unia, unib)
    def mp(u, s, c, uu):
        i = np.searchsorted(u, uu); ok = (i < len(u)) & (u[np.clip(i, 0, len(u)-1)] == uu)
        ic = np.clip(i, 0, len(u)-1)
        return np.where(ok, s[ic], 0), np.where(ok, c[ic], 0)
    SA, CA = mp(unia, sta, cnta, uni); SB, CB = mp(unib, stb, cntb, uni)
    br = np.random.default_rng(991); dif = []
    for _ in range(NBOOT):
        pick = br.integers(0, len(uni), len(uni))
        ra, rb = gather(oa, SA, CA, pick), gather(ob, SB, CB, pick)
        if len(ra) < 5000 or len(rb) < 5000: continue
        dif.append(zeta_of(Yb[rb], Xb[rb], gb[rb], db[rb]) - zeta_of(Ya[ra], Xa[ra], ga[ra], da[ra]))
    sb = float(np.std(dif, ddof=1))
    se = float(np.sqrt(sb ** 2 + RES[(wn, "day_rev (arrow FLIPPED)")]["se_null"] ** 2
                       + np.mean([RES[(wn, nm)]["se_null"] ** 2 for nm, kd, _ in ARMS if kd == "shift"])))
    OUT[wn] = dict(gap_real=gr, gap_rev=gd, gap_shift=float(np.mean(gs)), shift_sd=float(np.std(gs, ddof=1)),
                   effect=eff, share=float(eff / gr * 100), se=se, t=float(eff / se),
                   c108_claim=(34.0 if wn.startswith("IS") else 26.0))
    P(f"| {wn} | {gr:+.4f} | {gd:+.4f} | {np.mean(gs):+.4f} ({np.std(gs, ddof=1):.4f}) | "
      f"**{eff:+.4f} = {eff/gr*100:+.0f}% of the gap** | {se:.4f} | **{eff/se:+.1f}** |")
P("")
P("(c108 1-4 claimed +34% IS / +26% OOS with z +3.8 / +3.6.)")
P("")
P(f"runtime {time.time()-T0:.1f} s")

json.dump(dict(meta=dict(ndraw=NDRAW, nboot=NBOOT, seed=1080204, runtime_s=round(time.time()-T0, 1)),
               gamma={k: list(v) for k, v in G1.items()}, lowphi=wkmask,
               arms={f"{k[0]}|{k[1]}": v for k, v in RES.items()}, repaired=OUT),
          open(os.path.join(D, "rf108c_dayop_repair.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf108c_dayop_repair_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf108c_dayop_repair_result.md / .json")
