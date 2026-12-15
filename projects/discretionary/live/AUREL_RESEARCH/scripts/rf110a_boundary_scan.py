# -*- coding: utf-8 -*-
"""
rf110a -- K1 (main attack) + K5.

c110's headline (C1): under the within-window quintile cut the OOS period splits at 2022 --
close(Q5) = +24% for W3 2018-2021 vs +74% for W4 2022-26H1, Fieller intervals disjoint,
"the split SURVIVES the construction-free cut -> the rest is REGIME".

The split point 2021|2022 was never chosen by a pre-registered rule: rf109 1-5 found it by
cutting the OOS in half.  K1 asks the power-matched question: slide the boundary.
For every split year s in 2019..2024, A_s = [2018, s-1], B_s = [s, 2026H1], each with the
SAME within-window quintile cut, and measure |close(Q5;B_s) - close(Q5;A_s)|.
s = 2022 reproduces c110's W3 / W4 exactly -> K5 (seed reproduction) comes free.

Every split uses the whole OOS sample, so no split point is handicapped on power.

Pre-registration: data/rf110_prereg.md (written after the 2.1 s composition probe, which
printed NO zeta, and before this script ran; not edited since).
Engine (prep / rng_of_sub / fit / ols_cluster / zeta_delta) copied VERBATIM from
c110a_within_window_cut.py.  Only the window list changed.
Estimator: RoM only (candidate 338).  Intervals: Fieller (candidate 340).
Seeds 1101001 / 1101002 / 1101003 -- unused by c109 / c110 / rf109.

Read-only.  Existing npz only.  NO new M5 scan, NO new path cache.  No orders.
"""
import json, os, time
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

# ---- Fieller 95% for RoM = mean(A)/mean(B) with paired draws -----------------------
def fieller(A, B, z=1.959963985):
    A = np.asarray(A, float); B = np.asarray(B, float); nj = len(A)
    a, b = A.mean(), B.mean()
    C = np.cov(A, B, ddof=1) / nj          # covariance of the MEANS
    vaa, vab, vbb = C[0, 0], C[0, 1], C[1, 1]
    qa = b * b - z * z * vbb
    qb = -2.0 * (a * b - z * z * vab)
    qc = a * a - z * z * vaa
    disc = qb * qb - 4.0 * qa * qc
    if qa > 0 and disc > 0:
        r = np.sqrt(disc)
        return float((-qb - r) / (2 * qa)), float((-qb + r) / (2 * qa)), True
    return float("nan"), float("nan"), False

def delta_se(A, B):
    A = np.asarray(A, float); B = np.asarray(B, float); nj = len(A)
    a, b = A.mean(), B.mean()
    C = np.cov(A, B, ddof=1) / nj
    th = a / b
    v = (C[0, 0] - 2 * th * C[0, 1] + th * th * C[1, 1]) / (b * b)
    return float(np.sqrt(max(v, 0.0)))

d = prep()
n = len(d["dc"]); mag = d["mag"]; nz = mag > 0
sgn_real = np.sign(d["dc"])
ALLSEL = np.ones(len(d["pos"]), bool)

SPLITS = [2019, 2020, 2021, 2022, 2023, 2024]
WINS = []
for s in SPLITS:
    WINS.append((f"A{s} 2018-{s-1}", 2018, s - 1, s, "A"))
    WINS.append((f"B{s} {s}-26H1", s, 2026, s, "B"))
seen, UW = set(), []
for w in WINS:
    if w[0] not in seen:
        seen.add(w[0]); UW.append(w)

MASKS, SEL, QW, MSH, CSH = {}, {}, {}, {}, {}
for wn, a, b_, s, side in UW:
    MASKS[wn] = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
    SEL[wn] = (d["yr"] >= a) & (d["yr"] <= b_)
    wmb = nz & (d["yr_bar"] >= a) & (d["yr_bar"] <= b_)
    iw = np.flatnonzero(wmb); ow = np.argsort(mag[iw], kind="stable")
    cw = np.linspace(0, len(ow), 6).astype(int)
    M = np.zeros(n, bool); M[iw[ow[cw[4]:cw[5]]]] = True
    QW[wn] = M
    MSH[wn] = float(mag[M].sum() / mag[wmb].sum()); CSH[wn] = float(M.sum() / len(iw))

P("# rf110a -- K1: slide the split point c110 never varied (power-matched)")
P("")
P("Pre-registration `data/rf110_prereg.md`, written after the 2.1 s composition probe and")
P("before this script ran.  Engine verbatim from `c110a_within_window_cut.py`")
P(f"(L={LW}, GAP={GAP}, STEP={STEP}, year x hour FE, day-cluster SE, close-only, weekend-free).")
P(f"{len(SEEDS)} seed blocks x {NDRAW} paired draws = {len(SEEDS)*NDRAW}, seeds {SEEDS} (same draw")
P("count as c110a).  Estimator RoM only; intervals Fieller.  Within-window quintile cut in")
P("EVERY window, so the count share is exactly 20.00% on both sides of every split point.")
P("")

RNG_real = rng_of_sub(d["c"], d["pos"], ALLSEL)
REAL, REALSE, NOBS = {}, {}, {}
for wn, a, b_, s, side in UW:
    z, se = fit(d, MASKS[wn], RNG_real)
    REAL[wn] = z; REALSE[wn] = se
    NOBS[wn] = int((MASKS[wn] & np.isfinite(RNG_real) & (RNG_real > 0)).sum())

P("## 0. windows and K5 engine sanity (`zeta_real` incl. the clustered se `fit` always discarded)")
P("")
P("| window | n | Q5 count share | Q5 sum|step| share | zeta_real | **se(zeta_real)** | c110b ref | match |")
P("|---|---|---|---|---|---|---|---|")
REF = {"A2022 2018-2021": 0.5158, "B2022 2022-26H1": 0.4658}
K5a = True
for wn, a, b_, s, side in UW:
    ref = REF.get(wn)
    mk = "-"
    if ref is not None:
        ok = abs(REAL[wn] - ref) <= 0.0005; K5a &= ok; mk = "OK" if ok else "MISMATCH"
    P(f"| {wn} | {NOBS[wn]:,} | {100*CSH[wn]:.2f}% | {100*MSH[wn]:.1f}% | {REAL[wn]:+.4f} | "
      f"{REALSE[wn]:.4f} | " + (f"{ref:+.4f}" if ref is not None else "-") + f" | {mk} |")
P("")

Z = {}
def push(bi, wn, an, v):
    Z.setdefault((bi, wn, an), []).append(v)

def dump(nb):
    json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seeds=SEEDS, blocks_done=nb,
                             prereg="data/rf110_prereg.md", npz="data/macro/XAU_m5_ohlc.npz",
                             bars=int(n), runtime_s=round(time.time() - T0, 1)),
                   real=REAL, real_se=REALSE, nobs=NOBS, mshare=MSH, cshare=CSH,
                   raw={f"{b}|{w}|{a}": v for (b, w, a), v in Z.items()}),
              open(os.path.join(D, "rf110a_boundary_scan.json"), "w"), indent=1, default=float)

for bi, sd in enumerate(SEEDS):
    rng = np.random.default_rng(sd)
    for j in range(NDRAW):
        u = rng.random(n) < 0.5
        flip = np.where(u, -1.0, 1.0)
        s_all = sgn_real.copy(); s_all[nz] = sgn_real[nz] * flip[nz]
        RR = rng_of_sub(np.cumsum(mag * s_all), d["pos"], ALLSEL)
        for wn, a, b_, s, side in UW:
            push(bi, wn, "all", fit(d, MASKS[wn], RR)[0])
        for wn, a, b_, s, side in UW:
            M = QW[wn]
            sq = sgn_real.copy(); sq[M] = sgn_real[M] * flip[M]
            RRq = rng_of_sub(np.cumsum(mag * sq), d["pos"], SEL[wn])
            push(bi, wn, "Q5", fit(d, MASKS[wn], RRq)[0])
        P(f"  block {bi+1}/{len(SEEDS)} seed {sd}  draw {j+1}/{NDRAW}  [{time.time()-T0:.1f}s]")
    dump(bi + 1)
P("")

def AB(wn):
    A = np.concatenate([np.array(Z[(bi, wn, "Q5")], float) - REAL[wn] for bi in range(len(SEEDS))])
    B = np.concatenate([np.array(Z[(bi, wn, "all")], float) - REAL[wn] for bi in range(len(SEEDS))])
    return A, B

CL = {}
for wn, a, b_, s, side in UW:
    A, B = AB(wn)
    lo, hi, fin = fieller(A, B)
    pb = [float((np.array(Z[(bi, wn, "Q5")], float) - REAL[wn]).mean() /
                (np.array(Z[(bi, wn, "all")], float) - REAL[wn]).mean()) for bi in range(len(SEEDS))]
    CL[wn] = dict(close=float(A.mean() / B.mean()), se=delta_se(A, B), fieller=[lo, hi],
                  finite=bool(fin), per_block=pb, Bbar=float(B.mean()),
                  tB=float(B.mean() / (B.std(ddof=1) / np.sqrt(len(B)))))

P("## 1. close(Q5) on both sides of every split point  (RoM, Fieller 95%)")
P("")
P("| split s | A = 2018..s-1 | close(Q5;A) | Fieller A | B = s..26H1 | close(Q5;B) | Fieller B | **|gap|** | disjoint? |")
P("|---|---|---|---|---|---|---|---|---|")
GAPS = {}
for s in SPLITS:
    an, bn = f"A{s} 2018-{s-1}", f"B{s} {s}-26H1"
    ca, cb = CL[an], CL[bn]
    g = cb["close"] - ca["close"]
    seg = float(np.hypot(ca["se"], cb["se"]))
    dis = ca["finite"] and cb["finite"] and (ca["fieller"][1] < cb["fieller"][0] or
                                            cb["fieller"][1] < ca["fieller"][0])
    GAPS[s] = dict(gap=float(g), se=seg, disjoint=bool(dis),
                   a=ca["close"], b=cb["close"], fa=ca["fieller"], fb=cb["fieller"])
    mark = " **<- c110's split**" if s == 2022 else ""
    P(f"| **{s}**{mark} | {an} | {100*ca['close']:+.0f}% | [{100*ca['fieller'][0]:+.0f}, {100*ca['fieller'][1]:+.0f}] | "
      f"{bn} | {100*cb['close']:+.0f}% | [{100*cb['fieller'][0]:+.0f}, {100*cb['fieller'][1]:+.0f}] | "
      f"**{100*abs(g):.0f}pp** +-{100*seg:.0f} | {'YES' if dis else 'no'} |")
P("")

absg = {s: abs(GAPS[s]["gap"]) for s in SPLITS}
order = sorted(SPLITS, key=lambda s: -absg[s])
g2022 = absg[2022]
is_max = bool(order[0] == 2022)
margin = float(absg[order[0]] - absg[order[1]])
n_ge40 = sum(1 for s in SPLITS if s != 2022 and absg[s] >= 0.40)
K1_broken = bool((not is_max) or (n_ge40 >= 2))
K1_survived = bool(is_max and (margin >= 0.20))
P(f"ranking of |gap| : " + " > ".join(f"{s}:{100*absg[s]:.0f}pp" for s in order))
P("")
P(f"**K1: c110's split (2022) is {'the MAX' if is_max else 'NOT the max'}; "
  f"margin over 2nd = {100*margin:.0f}pp; other split points with |gap| >= 40pp = {n_ge40}**")
P(f"**K1 verdict: {'BROKEN' if K1_broken else ('SURVIVED' if K1_survived else 'INCONCLUSIVE')}** "
  f"(prereg: BROKEN if 2022 is not the max OR >=2 other splits reach 40pp; "
  f"SURVIVED if max and margin >= 20pp)")
P("")

K5b = bool(abs(g2022 - 0.50) <= 0.20)
P(f"**K5: my independent seeds reproduce c110's headline split as "
  f"{100*GAPS[2022]['a']:+.0f}% vs {100*GAPS[2022]['b']:+.0f}% = {100*g2022:.0f}pp "
  f"(c110: +24% / +74% = 50pp) -> {'stable' if K5b else 'SEED-FRAGILE'}**; "
  f"zeta_real reproduction {'OK' if K5a else 'MISMATCH'}")
P("")
P("## 2. the denominator and the scale of the piece nobody propagated")
P("")
P("| window | B = mean(zeta_all) - zeta_real | t_B (draw noise only) | **se(zeta_real) from the clustered VCOV** | B / se(zeta_real) |")
P("|---|---|---|---|---|")
for wn, a, b_, s, side in UW:
    P(f"| {wn} | {CL[wn]['Bbar']:+.4f} | {CL[wn]['tB']:+.1f} | {REALSE[wn]:.4f} | "
      f"{CL[wn]['Bbar']/REALSE[wn]:+.1f} |")
P("")
P("`fit()` has returned `(zeta, se)` from `zeta_delta` since c105b but every caller kept only")
P("`zeta`.  The draw-only t_B treats `zeta_real` as a constant; it is an estimate with the se")
P("printed above.  This does not invalidate the randomisation test *within* a window (that test")
P("is conditional on the sample), but a BETWEEN-window comparison is a statement about the DGP,")
P("and no error bar in c105..c110 contains any data-sampling component at all.")
P("")
P(f"total runtime {time.time()-T0:.1f}s")

json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seeds=SEEDS,
                         blocks_done=len(SEEDS), prereg="data/rf110_prereg.md",
                         npz="data/macro/XAU_m5_ohlc.npz", bars=int(n),
                         runtime_s=round(time.time() - T0, 1)),
               real=REAL, real_se=REALSE, nobs=NOBS, mshare=MSH, cshare=CSH,
               close={w: CL[w] for w in CL}, gaps={str(k): v for k, v in GAPS.items()},
               K1=dict(is_max=is_max, margin=margin, n_other_ge_40pp=n_ge40,
                       broken=K1_broken, survived=K1_survived),
               K5=dict(gap2022=g2022, stable=K5b, zeta_real_ok=K5a),
               raw={f"{b}|{w}|{a}": v for (b, w, a), v in Z.items()}),
          open(os.path.join(D, "rf110a_boundary_scan.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf110a_boundary_scan_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf110a_boundary_scan_result.md / .json")
