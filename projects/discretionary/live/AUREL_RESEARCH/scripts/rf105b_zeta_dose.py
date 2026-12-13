# -*- coding: utf-8 -*-
"""
rf105b - ATTACK A2 (pre-registered in data/rf105_prereg.md section 3).

c105b randomised the signs of the TOP QUINTILE of |step| and reported that this closes 94% of
the REAL -> N3-all zeta gap, then divided 94% by the top quintile's share of SIGMA |step| (0.625)
to claim a 1.51x "concentration" of sign structure in the big increments.

Window range is a max-minus-min of a partial-sum path. The scale that governs the range of a
random walk is the SECOND moment, not the first: range ~ sqrt(sum step^2). With a Hill tail index
near 2.5 the top quintile's share of sum step^2 is much larger than its share of sum |step|, so the
published denominator may be the wrong one. This script
  (a) prints both shares for every quintile,
  (b) runs the sign-permutation on EACH quintile alone (dose-response), and
  (c) runs a size-blind placebo: a uniformly random 20% of the non-zero bars (same count as 'big').

prep / rng_of / fit / ols_cluster / zeta_delta are taken verbatim from scripts/c105b_targeted_sign_null.py
(itself verbatim from c104c) so the numbers are directly comparable. Different RNG seed on purpose.

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1050105)
STEP, LW, GAP, NDRAW = 17, 274, 15, 10
WW = LW + GAP - 1
out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---- verbatim from c105b ----------------------------------------------------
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

def prep(sym):
    if sym == "XAU":
        z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz")); c = z["close"].astype(float)
    else:
        z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz")); c = z["close"].astype(float)
    ts = z["ts"].astype(np.int64)
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    act = (mag > 0).astype(float)
    S = roll_sum(mag, LW); N = roll_sum(act, LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GAP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    return dict(c=c, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI, price=price, base=base)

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
    z, _ = zeta_delta(b, V)
    return z
# -----------------------------------------------------------------------------

P("# rf105b - ATTACK A2: the 94% and its denominator")
P("")
P("Design parity with c105b/c104c (L=274, GAP=15, STEP=17, year x hour FE, day-cluster SE,")
P(f"close-only, weekend-free, {NDRAW} draws). |step| never moves. Seed differs from c105b on purpose.")
P("")

CELLS = [("XAU", "OOS 2018-26H1", 2018, 2026), ("XAU", "IS 2010-2017", 2010, 2017)]
res = {}
for sym, wname, a, b_ in CELLS:
    d = prep(sym)
    m = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
    sgn_real = np.sign(d["dc"])
    nz = d["mag"] > 0
    mg = d["mag"]
    qs = np.quantile(mg[nz], [.2, .4, .6, .8])
    lab = np.searchsorted(qs, mg, side="right")          # 0..4 on non-zero bars
    tot1 = mg[nz].sum(); tot2 = (mg[nz] ** 2).sum()
    groups = {}
    for k in range(5):
        groups[f"Q{k+1}"] = nz & (lab == k)
    # size-blind placebo: same number of bars as Q5, drawn uniformly from the non-zero bars
    nzi = np.flatnonzero(nz)
    pick = rng.choice(nzi, int(groups["Q5"].sum()), replace=False)
    rand20 = np.zeros(len(mg), bool); rand20[pick] = True
    groups["rand20"] = rand20
    groups["N3-all"] = nz

    real = fit(d, m, rng_of(d["c"], d["pos"]))
    P(f"## {sym} {wname}   REAL zeta = {real:+.4f}")
    P("")
    rows = {}
    for gname, mask in groups.items():
        zs = []
        for _ in range(NDRAW):
            s = sgn_real.copy()
            s[mask] = rng.choice(np.array([-1.0, 1.0]), int(mask.sum()))
            zs.append(fit(d, m, rng_of(np.cumsum(mg * s), d["pos"])))
        rows[gname] = dict(mu=float(np.mean(zs)), sd=float(np.std(zs, ddof=1)),
                           n_share=float(mask[nz].sum() / nz.sum()) if gname != "rand20"
                                   else float(mask.sum() / nz.sum()),
                           s1=float(mg[mask].sum() / tot1), s2=float((mg[mask] ** 2).sum() / tot2),
                           draws=[float(x) for x in zs])
    gap = rows["N3-all"]["mu"] - real
    P(f"gap (N3-all - REAL) = **{gap:+.4f}**  (c105b published +0.0808 for the OOS cell)")
    P("")
    P("| group | bars% | Σ\\|step\\| 份 | **Σstep² 份** | mean zeta (sd) | **closed%** | excess vs Σ\\|step\\| | **excess vs Σstep²** |")
    P("|---|---|---|---|---|---|---|---|")
    for gname in ("Q1", "Q2", "Q3", "Q4", "Q5", "rand20", "N3-all"):
        v = rows[gname]
        cl = (v["mu"] - real) / gap if gap else float("nan")
        v["closed"] = float(cl)
        e1 = cl / v["s1"] if v["s1"] > 0 else float("nan")
        e2 = cl / v["s2"] if v["s2"] > 0 else float("nan")
        v["excess_s1"], v["excess_s2"] = float(e1), float(e2)
        P(f"| {'**Q5 (=c105b big)**' if gname=='Q5' else gname} | {100*v['n_share']:.1f}% | {v['s1']:.3f} | "
          f"**{v['s2']:.3f}** | {v['mu']:+.4f} ({v['sd']:.4f}) | **{100*cl:.0f}%** | {e1:.2f}x | **{e2:.2f}x** |")
    # bottom-80% = c105b's "small", rebuilt for parity
    small = nz & (lab <= 3)
    zs = []
    for _ in range(NDRAW):
        s = sgn_real.copy(); s[small] = rng.choice(np.array([-1.0, 1.0]), int(small.sum()))
        zs.append(fit(d, m, rng_of(np.cumsum(mg * s), d["pos"])))
    mu_s = float(np.mean(zs)); cl_s = (mu_s - real) / gap if gap else float("nan")
    s1s = float(mg[small].sum() / tot1); s2s = float((mg[small] ** 2).sum() / tot2)
    rows["small(bottom80)"] = dict(mu=mu_s, sd=float(np.std(zs, ddof=1)), n_share=0.8, s1=s1s, s2=s2s,
                                   closed=float(cl_s), excess_s1=float(cl_s / s1s), excess_s2=float(cl_s / s2s),
                                   draws=[float(x) for x in zs])
    P(f"| small (bottom 80%) | 80.0% | {s1s:.3f} | **{s2s:.3f}** | {mu_s:+.4f} "
      f"({np.std(zs, ddof=1):.4f}) | **{100*cl_s:.0f}%** | {cl_s/s1s:.2f}x | **{cl_s/s2s:.2f}x** |")
    P("")
    res[f"{sym}|{wname}"] = dict(real=real, gap=float(gap), rows=rows,
                                 quantile_thresholds=[float(x) for x in qs])
    P(f"[{sym} {wname} done {time.time()-T0:.1f}s]")
    P("")
    del d

P("「closed%」= (variant - REAL)/(N3-all - REAL)。「excess」= closed% ÷ その群の份。")
P("レンジは部分和パスの max-min なので、無情報ベンチマークは 1 次モーメント份ではなく **2 次モーメント份**。")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seed=1050105,
                         runtime_s=round(time.time() - T0, 1), prereg="data/rf105_prereg.md"), cells=res),
          open(os.path.join(D, "rf105b_zeta_dose.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf105b_zeta_dose_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf105b_zeta_dose_result.md / .json")
