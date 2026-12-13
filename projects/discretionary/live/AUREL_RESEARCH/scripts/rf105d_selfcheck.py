# -*- coding: utf-8 -*-
"""
rf105d - SELF-CHECK of rf105c before any verdict is written.

rf105c found that NO size-blind lag-1 reversal probability in [0.515, 0.62] reproduces the
observed zeta gap (+0.089), and that implanting the OBSERVED size-conditional gradient
(realised G = +0.0283, matching c105a's +0.0284) produces a gap of only +0.0106.

That is a strong claim, so it has to survive three checks that rf105c did not run:
  S1  generator LEVEL check. realised_G only verified the Q5-Q1 GRADIENT, never the overall
      reversal LEVEL. If make_signs() silently produced rev ~ 0.50 regardless of p, the whole
      calibration failure would be my own bug.
  S2  zero check. p = 0.50 must reproduce the N3-all (iid) zeta within draw noise.
  S3  sensitivity sweep. Extend p to 0.90. If even near-alternating signs cannot pull zeta down to
      the observed +0.4917, then zeta (as defined = 1 + b_phi/b_V) is simply not a lag-1 sign
      statistic, and the conclusion is about the estimator, not about gold.
  S4  what the real series has that the Markov model does not: overall reversal rate at h=1..12,
      real vs the Markov(p) prediction 0.5*(1-(1-2p)^h).

prep / rng_of / fit verbatim from c105b. Read-only. Existing npz only. No new scan/cache. No MT5.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1050305)
STEP, LW, GAP = 17, 274, 15
WW = LW + GAP - 1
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

def zeta_delta(b, V):
    cv, cp = b[1], b[2]; z = 1.0 + cp / cv
    g = np.zeros(len(b)); g[1] = -cp / cv ** 2; g[2] = 1.0 / cv
    return float(z), float(np.sqrt(max(float(g @ V @ g), 0.0)))

def prep(sym):
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"))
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
    return zeta_delta(b, V)[0]

SYM, A, B_ = "XAU", 2018, 2026
OBS_REV = np.array([0.5008, 0.5070, 0.5128, 0.5187, 0.5292])
d = prep(SYM)
m = d["base"] & (d["yr"] >= A) & (d["yr"] <= B_)
mg = d["mag"]; nz = mg > 0
qs = np.quantile(mg[nz], [.2, .4, .6, .8])
lab = np.searchsorted(qs, mg, side="right")
nzi = np.flatnonzero(nz); lab_nz = lab[nzi]
sgn_real = np.sign(d["dc"])

def make_signs(pvec, r):
    pr = np.empty(len(nzi)); pr[0] = 0.0; pr[1:] = pvec[lab_nz[:-1]]
    mult = np.where(r.random(len(nzi)) < pr, -1.0, 1.0)
    s = np.zeros(len(mg)); s[nzi] = np.cumprod(mult)
    return s

def rev_profile(s, h=1):
    """overall reversal rate and per-quintile rates, adjacent-row pairs both non-zero (c105a style)"""
    ok = np.zeros(len(mg), bool); ok[:-h] = nz[:-h] & nz[h:]
    i = np.flatnonzero(ok)
    rv = (s[i] != s[i + h]).astype(float)
    per = [float(rv[lab[i] == k].mean()) for k in range(5)]
    return float(rv.mean()), per

P("# rf105d - self-check of rf105c's generator and of zeta's sensitivity to lag-1 signs")
P("")

# ---- S1 / S2 / S3 ---------------------------------------------------------------------------
P("## S1+S3  generator LEVEL check and zeta sensitivity sweep")
P("")
P("| p | realised overall rev | rev Q1 | rev Q5 | realised G | zeta (3 draws) | sd |")
P("|---|---|---|---|---|---|---|")
sweep = {}
for p in (0.50, 0.55, 0.60, 0.70, 0.80, 0.90):
    zz, lv, g5, g1 = [], [], [], []
    for _ in range(3):
        s = make_signs(np.full(5, p), rng)
        o, per = rev_profile(s)
        lv.append(o); g1.append(per[0]); g5.append(per[4])
        zz.append(fit(d, m, rng_of(np.cumsum(mg * s), d["pos"])))
    sweep[p] = dict(rev=float(np.mean(lv)), rev1=float(np.mean(g1)), rev5=float(np.mean(g5)),
                    G=float(np.mean(g5) - np.mean(g1)), zeta=float(np.mean(zz)),
                    zeta_sd=float(np.std(zz, ddof=1)))
    v = sweep[p]
    P(f"| {p:.2f} | **{v['rev']:.4f}** | {v['rev1']:.4f} | {v['rev5']:.4f} | {v['G']:+.4f} | "
      f"**{v['zeta']:+.4f}** | {v['zeta_sd']:.4f} |")
P("")
P("S1: 'realised overall rev' must track p. S2: p=0.50 must reproduce N3-all (iid).")
P("S3: if no p reaches the observed REAL zeta = +0.4917, zeta is not a lag-1 sign statistic.")
P("")
P(f"[S1/S3 {time.time()-T0:.1f}s]")
P("")

# ---- S-sized level check ----------------------------------------------------------------------
s_sized = make_signs(OBS_REV, rng)
o, per = rev_profile(s_sized)
z_sized = fit(d, m, rng_of(np.cumsum(mg * s_sized), d["pos"]))
P("## S1b  the positive control's realised profile vs the target it was given")
P("")
P("| quintile | target rev (c105a OOS) | realised rev |")
P("|---|---|---|")
for k in range(5):
    P(f"| Q{k+1} | {OBS_REV[k]:.4f} | {per[k]:.4f} |")
P(f"")
P(f"overall rev {o:.4f}; realised G {per[4]-per[0]:+.4f} (target +0.0284); zeta {z_sized:+.4f}")
P("")

# ---- S4 what the real series has that Markov does not --------------------------------------------
P("## S4  multi-horizon sign structure: real gold vs the Markov(p) prediction")
P("")
P("Markov(p) implies rev(h) = 0.5*(1-(1-2p)^h) -> 0.5 geometrically. Real = XAU OOS 2018-26H1.")
P("")
P("| h (bars) | real rev (all) | real rev Q5 | Markov(p=0.5137) rev(h) |")
P("|---|---|---|---|")
s4 = {}
pbar = 0.5137
for h in (1, 2, 3, 4, 6, 8, 12, 24, 48):
    o_r, per_r = rev_profile(sgn_real, h)
    pred = 0.5 * (1 - (1 - 2 * pbar) ** h)
    s4[h] = dict(real=o_r, real_q5=per_r[4], markov=float(pred))
    P(f"| {h} | **{o_r:.4f}** | {per_r[4]:.4f} | {pred:.4f} |")
P("")
P("(these are pooled over the window, not year-aggregated, so they are diagnostics not tests)")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(seed=1050305, runtime_s=round(time.time() - T0, 1)), sweep={str(k): v for k, v in sweep.items()},
               sized=dict(overall=o, per=per, zeta=float(z_sized), target=[float(x) for x in OBS_REV]),
               multi_h={str(k): v for k, v in s4.items()}),
          open(os.path.join(D, "rf105d_selfcheck.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf105d_selfcheck_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf105d_selfcheck_result.md / .json")
