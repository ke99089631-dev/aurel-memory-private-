# -*- coding: utf-8 -*-
"""
rf110b -- K1b (same-regime split), K2a (multiple testing), K3 (break c110's "super-additivity
is universal"), plus the per-year diagnostic rf110a's nested A-series forced onto the table.

rf110a found close(Q5) over EXPANDING windows starting 2018:
    2018 +84%  ->  2018-19 +77%  ->  2018-20 +29%  ->  2018-21 +29%
i.e. c110's "W3 2018-2021 is the low window" may be ONE YEAR (2020) rather than a regime.
Section 3 measures every OOS year on its own to settle that.

Sections 1-2: the same within-window quintile cut c110 calls construction-free, applied to
2-year halves.  H5+H6 = c110's W3, H7+H8 = c110's W4, so |close(Q5;H5)-close(Q5;H6)| and
|close(Q5;H7)-close(Q5;H8)| are differences INSIDE a single c110 "regime".
Sigma_k close(Q_k) per half tests c110 1-4's "all windows are super-additive, Sigma >= 1.15".

Pre-registration: data/rf110_prereg.md (K1b / K2a / K3 thresholds + the self-binding clause
that a within-regime gap whose Fieller interval covers 0 does NOT break C1).
Engine verbatim from c110a_within_window_cut.py.  RoM only.  Fieller intervals.
Seeds 1101001/2/3.  Read-only, existing npz only, no orders.
"""
import json, os, time, itertools
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
STEP, LW, GAP = 17, 274, 15
WW = LW + GAP - 1
NDRAW = 5
SEEDS = [1101001, 1101002, 1101003]
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

# ---- engine, verbatim from c110a ---------------------------------------------------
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

def zeta_delta(b, V):
    cv, cp = b[1], b[2]; z = 1.0 + cp / cv
    g = np.zeros(len(b)); g[1] = -cp / cv ** 2; g[2] = 1.0 / cv
    return float(z), float(np.sqrt(max(float(g @ V @ g), 0.0)))

def prep():
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
    c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    S = roll_sum(mag, LW); N = roll_sum((mag > 0).astype(float), LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GAP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    yr_bar = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    return dict(c=c, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI,
                price=price, base=base, yr_bar=yr_bar)

def rng_of_sub(level, pos, sel):
    r = np.full(len(pos), np.nan)
    ps = pos[sel]
    for s in range(0, len(ps), 20000):
        e = min(s + 20000, len(ps)); ix = (ps[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[np.flatnonzero(sel)[s:e]] = blk.max(1) - blk.min(1)
    return r

def fit(d, m, RNG):
    ok = m & np.isfinite(RNG) & (RNG > 0)
    Y = np.log(RNG[ok] / d["price"][ok])
    g = d["yr"][ok] * 100 + d["hr"][ok]
    b, V, G = ols_cluster(demean(Y, g),
                          np.column_stack([demean(np.log(d["V"][ok]), g),
                                           demean(np.log(d["PHI"][ok]), g),
                                           demean(np.log(d["price"][ok]), g)]), d["day"][ok])
    z, se = zeta_delta(b, V)
    return z, se
# ------------------------------------------------------------------------------------

def fieller(A, B, z=1.959963985):
    A = np.asarray(A, float); B = np.asarray(B, float); nj = len(A)
    a, b = A.mean(), B.mean()
    C = np.cov(A, B, ddof=1) / nj
    qa = b * b - z * z * C[1, 1]
    qb = -2.0 * (a * b - z * z * C[0, 1])
    qc = a * a - z * z * C[0, 0]
    disc = qb * qb - 4.0 * qa * qc
    if qa > 0 and disc > 0:
        r = np.sqrt(disc)
        return float((-qb - r) / (2 * qa)), float((-qb + r) / (2 * qa)), True
    return float("nan"), float("nan"), False

def delta_se(A, B):
    A = np.asarray(A, float); B = np.asarray(B, float); nj = len(A)
    a, b = A.mean(), B.mean(); C = np.cov(A, B, ddof=1) / nj
    th = a / b
    return float(np.sqrt(max((C[0, 0] - 2 * th * C[0, 1] + th * th * C[1, 1]) / (b * b), 0.0)))

d = prep()
n = len(d["dc"]); mag = d["mag"]; nz = mag > 0
sgn_real = np.sign(d["dc"])
ALLSEL = np.ones(len(d["pos"]), bool)

HALVES = [("H1 2010-2011", 2010, 2011), ("H2 2012-2013", 2012, 2013),
          ("H3 2014-2015", 2014, 2015), ("H4 2016-2017", 2016, 2017),
          ("H5 2018-2019", 2018, 2019), ("H6 2020-2021", 2020, 2021),
          ("H7 2022-2023", 2022, 2023), ("H8 2024-26H1", 2024, 2026)]
YEARS = [(f"Y{y}", y, y) for y in range(2018, 2026)] + [("Y2026H1", 2026, 2026)]
YEARS = [(f"Y{y}", y, y) for y in range(2018, 2027)]
ALLW = HALVES + YEARS

MASKS, SEL, QW, MSH = {}, {}, {}, {}
for wn, a, b_ in ALLW:
    MASKS[wn] = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
    SEL[wn] = (d["yr"] >= a) & (d["yr"] <= b_)
    wmb = nz & (d["yr_bar"] >= a) & (d["yr_bar"] <= b_)
    iw = np.flatnonzero(wmb); ow = np.argsort(mag[iw], kind="stable")
    cw = np.linspace(0, len(ow), 6).astype(int)
    tm = mag[wmb].sum()
    for k in range(5):
        M = np.zeros(n, bool); M[iw[ow[cw[k]:cw[k + 1]]]] = True
        QW[(wn, k + 1)] = M; MSH[(wn, k + 1)] = float(mag[M].sum() / tm)

P("# rf110b -- K1b / K2a / K3, and the per-year diagnostic rf110a forced onto the table")
P("")
P("Pre-registration `data/rf110_prereg.md`.  Engine verbatim from `c110a_within_window_cut.py`")
P(f"(L={LW}, GAP={GAP}, STEP={STEP}, year x hour FE, day-cluster SE, close-only, weekend-free).")
P(f"{len(SEEDS)} blocks x {NDRAW} draws = {len(SEEDS)*NDRAW}; seeds {SEEDS}.  RoM + Fieller.")
P("Within-window quintile cut in every window (count share exactly 20.00% everywhere).")
P("")

RNG_real = rng_of_sub(d["c"], d["pos"], ALLSEL)
REAL, REALSE, NOBS = {}, {}, {}
for wn, a, b_ in ALLW:
    z, se = fit(d, MASKS[wn], RNG_real)
    REAL[wn] = z; REALSE[wn] = se
    NOBS[wn] = int((MASKS[wn] & np.isfinite(RNG_real) & (RNG_real > 0)).sum())

Z = {}
def push(bi, wn, an, v):
    Z.setdefault((bi, wn, an), []).append(v)

def dump(nb):
    json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seeds=SEEDS, blocks_done=nb,
                             prereg="data/rf110_prereg.md", npz="data/macro/XAU_m5_ohlc.npz",
                             bars=int(n), runtime_s=round(time.time() - T0, 1)),
                   real=REAL, real_se=REALSE, nobs=NOBS,
                   mshare={f"{w}|Q{k}": MSH[(w, k)] for w, _, _ in ALLW for k in range(1, 6)},
                   raw={f"{b}|{w}|{a}": v for (b, w, a), v in Z.items()}),
              open(os.path.join(D, "rf110b_halfwindow.json"), "w"), indent=1, default=float)

for bi, sd in enumerate(SEEDS):
    rng = np.random.default_rng(sd)
    for j in range(NDRAW):
        u = rng.random(n) < 0.5
        flip = np.where(u, -1.0, 1.0)
        s_all = sgn_real.copy(); s_all[nz] = sgn_real[nz] * flip[nz]
        RR = rng_of_sub(np.cumsum(mag * s_all), d["pos"], ALLSEL)
        for wn, a, b_ in ALLW:
            push(bi, wn, "all", fit(d, MASKS[wn], RR)[0])
        for wn, a, b_ in HALVES:                       # full quintiles -> Sigma
            for k in range(1, 6):
                M = QW[(wn, k)]
                sq = sgn_real.copy(); sq[M] = sgn_real[M] * flip[M]
                push(bi, wn, f"Q{k}", fit(d, MASKS[wn],
                                          rng_of_sub(np.cumsum(mag * sq), d["pos"], SEL[wn]))[0])
        for wn, a, b_ in YEARS:                        # Q5 only -> per-year diagnostic
            M = QW[(wn, 5)]
            sq = sgn_real.copy(); sq[M] = sgn_real[M] * flip[M]
            push(bi, wn, "Q5", fit(d, MASKS[wn],
                                   rng_of_sub(np.cumsum(mag * sq), d["pos"], SEL[wn]))[0])
        P(f"  block {bi+1}/{len(SEEDS)} seed {sd}  draw {j+1}/{NDRAW}  [{time.time()-T0:.1f}s]")
    dump(bi + 1)
P("")

def AB(wn, an):
    A = np.concatenate([np.array(Z[(bi, wn, an)], float) - REAL[wn] for bi in range(len(SEEDS))])
    B = np.concatenate([np.array(Z[(bi, wn, "all")], float) - REAL[wn] for bi in range(len(SEEDS))])
    return A, B

CL = {}
for wn, a, b_ in ALLW:
    arms = [f"Q{k}" for k in range(1, 6)] if (wn, 1) in [(w, 1) for w, _, _ in HALVES] else ["Q5"]
    arms = [f"Q{k}" for k in range(1, 6)] if wn in [w for w, _, _ in HALVES] else ["Q5"]
    for an in arms:
        A, B = AB(wn, an)
        lo, hi, fin = fieller(A, B)
        pb = [float((np.array(Z[(bi, wn, an)], float) - REAL[wn]).mean() /
                    (np.array(Z[(bi, wn, "all")], float) - REAL[wn]).mean())
              for bi in range(len(SEEDS))]
        CL[(wn, an)] = dict(close=float(A.mean() / B.mean()), se=delta_se(A, B),
                            fieller=[lo, hi], finite=bool(fin), per_block=pb,
                            Bbar=float(B.mean()))

P("## 1. the within-window cut on 2-year halves: close(Q5), Sigma, and `Q5`'s physical size")
P("")
P("| half | n | Q5 sum|step| share | **close(Q5)** | Fieller 95% | Q1 | Q2 | Q3 | Q4 | **Sigma** | se |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
SUM = {}
for wn, a, b_ in HALVES:
    Ssum = np.concatenate([np.sum([np.array(Z[(bi, wn, f"Q{k}")], float) - REAL[wn]
                                   for k in range(1, 6)], axis=0) for bi in range(len(SEEDS))])
    Ball = np.concatenate([np.array(Z[(bi, wn, "all")], float) - REAL[wn] for bi in range(len(SEEDS))])
    SUM[wn] = dict(sigma=float(Ssum.mean() / Ball.mean()), se=delta_se(Ssum, Ball),
                   fieller=list(fieller(Ssum, Ball)[:2]))
    c5 = CL[(wn, "Q5")]
    P(f"| {wn} | {NOBS[wn]:,} | {100*MSH[(wn,5)]:.1f}% | **{100*c5['close']:+.0f}%** | "
      f"[{100*c5['fieller'][0]:+.0f}, {100*c5['fieller'][1]:+.0f}] | " +
      " | ".join(f"{100*CL[(wn, f'Q{k}')]['close']:+.0f}%" for k in range(1, 5)) +
      f" | **{SUM[wn]['sigma']:.2f}** | {SUM[wn]['se']:.2f} |")
P("")

below = [w for w, _, _ in HALVES if SUM[w]["sigma"] < 1.00]
below2 = [w for w, _, _ in HALVES if SUM[w]["sigma"] < 1.00 and
          (1.00 - SUM[w]["sigma"]) / max(SUM[w]["se"], 1e-9) >= 2.0]
K3_broken = len(below) >= 1
P(f"**K3: halves with Sigma < 1.00 = {len(below)}/8 {below}; of these, "
  f"{len(below2)} are below 1.0 by >= 2 se {below2}**")
P(f"**K3 verdict: {'BROKEN' if K3_broken else 'SURVIVED'}** "
  f"(prereg: BROKEN if >= 1 half has Sigma < 1.00) -- c110 1-4 claimed 'all windows Sigma >= 1.15,")
P("super-additivity is universal, only its size varies'.")
P("")

# K1b: same-regime halves
pairs_within = [("W3 2018-2021", "H5 2018-2019", "H6 2020-2021"),
                ("W4 2022-26H1", "H7 2022-2023", "H8 2024-26H1")]
P("## 2. K1b -- differences INSIDE one of c110's own 'regimes'")
P("")
P("| c110 window | half A | close(Q5) | half B | close(Q5) | **|gap|** | se | Fieller of A vs B disjoint? | gap CI covers 0? |")
P("|---|---|---|---|---|---|---|---|---|")
K1B = {}
for wname, ha, hb in pairs_within:
    ca, cb = CL[(ha, "Q5")], CL[(hb, "Q5")]
    g = cb["close"] - ca["close"]; se = float(np.hypot(ca["se"], cb["se"]))
    dis = ca["finite"] and cb["finite"] and (ca["fieller"][1] < cb["fieller"][0] or
                                             cb["fieller"][1] < ca["fieller"][0])
    cov0 = bool(abs(g) <= 1.959963985 * se)
    K1B[wname] = dict(gap=float(g), se=se, disjoint=bool(dis), covers0=cov0)
    P(f"| {wname} | {ha} | {100*ca['close']:+.0f}% | {hb} | {100*cb['close']:+.0f}% | "
      f"**{100*abs(g):.0f}pp** | {100*se:.0f}pp | {'YES' if dis else 'no'} | "
      f"{'yes' if cov0 else 'NO'} |")
P("")
gw = max(abs(K1B[w]["gap"]) for w in K1B)
gw_resolved = any((abs(K1B[w]["gap"]) >= 0.30) and (not K1B[w]["covers0"]) for w in K1B)
K1b_broken = bool(gw >= 0.30 and gw_resolved)
K1b_surv = bool(gw < 0.20)
P(f"**K1b: max same-regime gap g_within = {100*gw:.0f}pp** (c110's between-regime claim: 50pp)")
P(f"**K1b verdict: {'BROKEN' if K1b_broken else ('SURVIVED' if K1b_surv else 'INCONCLUSIVE')}** "
  f"-- prereg self-binding clause: a gap >= 30pp whose CI COVERS 0 does NOT break C1; "
  f"resolved-at-95% = {gw_resolved}")
P("")

# K2a: 28 pairs among the 8 halves
P("## 3. K2a -- how cheap is 'the two Fieller intervals do not overlap'?")
P("")
zB = 3.153  # Bonferroni 0.05/28, two-sided
FB = {}
for wn, a, b_ in HALVES:
    A, B = AB(wn, "Q5")
    FB[wn] = fieller(A, B, z=zB)
nom = bon = 0; nom_pairs = []
for x, y in itertools.combinations([w for w, _, _ in HALVES], 2):
    cx, cy = CL[(x, "Q5")], CL[(y, "Q5")]
    if cx["finite"] and cy["finite"] and (cx["fieller"][1] < cy["fieller"][0] or
                                          cy["fieller"][1] < cx["fieller"][0]):
        nom += 1; nom_pairs.append(f"{x[:2]}-{y[:2]}")
    bx, by = FB[x], FB[y]
    if bx[2] and by[2] and (bx[1] < by[0] or by[1] < bx[0]):
        bon += 1
K2a_broken = nom >= 8
P(f"pairs of the 8 halves with **disjoint nominal 95% Fieller** = **{nom}/28** ({100*nom/28:.0f}%): {nom_pairs}")
P(f"pairs still disjoint under **Bonferroni (alpha = 0.05/28, z = {zB})** = **{bon}/28**")
P(f"**K2a verdict: {'BROKEN' if K2a_broken else 'SURVIVED'}** "
  f"(prereg: BROKEN if >= 8/28 nominally disjoint; SURVIVED if <= 3/28)")
P("")

P("## 4. per-year close(Q5) -- is 'W3 2018-2021' a regime, or is it 2020?")
P("")
P("| year | n | **close(Q5)** | Fieller 95% | se |")
P("|---|---|---|---|---|")
for wn, a, b_ in YEARS:
    c5 = CL[(wn, "Q5")]
    P(f"| {wn} | {NOBS[wn]:,} | **{100*c5['close']:+.0f}%** | "
      f"[{100*c5['fieller'][0]:+.0f}, {100*c5['fieller'][1]:+.0f}] | {100*c5['se']:.0f}pp |")
P("")
yv = {wn: CL[(wn, "Q5")]["close"] for wn, _, _ in YEARS}
w3y = [f"Y{y}" for y in (2018, 2019, 2020, 2021)]
w4y = [f"Y{y}" for y in (2022, 2023, 2024, 2025, 2026)]
P(f"c110's W3 years {[f'{y}:{100*yv[y]:+.0f}%' for y in w3y]}")
P(f"c110's W4 years {[f'{y}:{100*yv[y]:+.0f}%' for y in w4y]}")
P(f"range inside W3 = {100*(max(yv[y] for y in w3y)-min(yv[y] for y in w3y)):.0f}pp ; "
  f"range inside W4 = {100*(max(yv[y] for y in w4y)-min(yv[y] for y in w4y)):.0f}pp ; "
  f"W4 mean - W3 mean = {100*(np.mean([yv[y] for y in w4y])-np.mean([yv[y] for y in w3y])):.0f}pp")
P("")
P(f"total runtime {time.time()-T0:.1f}s")

json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seeds=SEEDS,
                         blocks_done=len(SEEDS), prereg="data/rf110_prereg.md",
                         npz="data/macro/XAU_m5_ohlc.npz", bars=int(n),
                         runtime_s=round(time.time() - T0, 1)),
               real=REAL, real_se=REALSE, nobs=NOBS,
               mshare={f"{w}|Q{k}": MSH[(w, k)] for w, _, _ in ALLW for k in range(1, 6)},
               close={f"{w}|{a}": v for (w, a), v in CL.items()}, sums=SUM,
               K1b=K1B, K2a=dict(nominal=nom, bonferroni=bon, broken=K2a_broken),
               K3=dict(below=below, below_2se=below2, broken=K3_broken),
               year_close={w: yv[w] for w in yv},
               raw={f"{b}|{w}|{a}": v for (b, w, a), v in Z.items()}),
          open(os.path.join(D, "rf110b_halfwindow.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf110b_halfwindow_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf110b_halfwindow_result.md / .json")
