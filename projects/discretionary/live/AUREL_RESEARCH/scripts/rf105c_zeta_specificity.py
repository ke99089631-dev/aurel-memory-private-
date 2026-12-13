# -*- coding: utf-8 -*-
"""
rf105c - ATTACK A3 (pre-registered in data/rf105_prereg.md section 4).

Does c105b's big/small decomposition DISCRIMINATE size-conditional reversal at all?

Keep the real |step| sequence (so V, phi, price, FE stay bit-identical, exactly as c105b) and
SYNTHESISE the signs from a known process:

  S-uniform : lag-1 Markov signs, reversal probability p INDEPENDENT of size. p is picked from a
              coarse grid so the synthetic REAL->N3-all zeta gap lands closest to the measured gap.
              => a series that has a zeta gap and ZERO size conditioning.
  S-sized   : reversal probability set per |step| quintile to the OBSERVED rev profile
              (.5008/.5070/.5128/.5187/.5292) => positive control, the gradient and nothing else.

Then run c105b's own N3-big / N3-small variants on each and read close_big / close_small.
If S-uniform also yields a high close_big and a low close_small, the published 94%/27% split is
not evidence of size conditioning.

prep / rng_of / fit / ols_cluster / zeta_delta are verbatim from scripts/c105b_targeted_sign_null.py.
Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1050205)
STEP, LW, GAP = 17, 274, 15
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
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"))
    c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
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

P("# rf105c - ATTACK A3: specificity of the big/small sign decomposition")
P("")
P("Real |step| kept bit-identical; signs synthesised from a KNOWN process. Same engine as c105b.")
P("")

SYM, WN, A, B_ = "XAU", "OOS 2018-26H1", 2018, 2026
OBS_REV = np.array([0.5008, 0.5070, 0.5128, 0.5187, 0.5292])   # c105a OOS profile, published
MEAS_GAP = 0.0893                                              # rf105b, same engine, fresh seed
PUB_GAP = 0.0808                                               # c105b published

d = prep(SYM)
m = d["base"] & (d["yr"] >= A) & (d["yr"] <= B_)
mg = d["mag"]; nz = mg > 0
qs = np.quantile(mg[nz], [.2, .4, .6, .8])
lab = np.searchsorted(qs, mg, side="right")
nzi = np.flatnonzero(nz); lab_nz = lab[nzi]
big = nz & (lab == 4); small = nz & (lab <= 3)

def make_signs(pvec, r):
    """lag-1 Markov signs over non-zero bars; flip prob at step k depends on the quintile of step k-1."""
    pr = np.empty(len(nzi)); pr[0] = 0.0; pr[1:] = pvec[lab_nz[:-1]]
    mult = np.where(r.random(len(nzi)) < pr, -1.0, 1.0)
    s = np.zeros(len(mg)); s[nzi] = np.cumprod(mult)
    return s

def realised_G(s):
    """G measured c105a-style (adjacent rows, both non-zero) as a design check on the generator."""
    ok = np.zeros(len(mg), bool); ok[:-1] = nz[:-1] & nz[1:]
    i = np.flatnonzero(ok)
    rv = s[i] != s[i + 1]
    return float(rv[lab[i] == 4].mean() - rv[lab[i] == 0].mean())

# --- N3-all depends only on |step|, so one set of draws serves every sign process ---------------
NALL = 10
zs = []
for _ in range(NALL):
    s = rng.choice(np.array([-1.0, 1.0]), len(mg)); s[~nz] = 0.0
    zs.append(fit(d, m, rng_of(np.cumsum(mg * s), d["pos"])))
mu_all = float(np.mean(zs)); sd_all = float(np.std(zs, ddof=1))
P(f"N3-all (iid signs, {NALL} draws) = **{mu_all:+.4f}** (sd {sd_all:.4f})  "
  f"[rf105b +0.5811 / c105b +0.5725 - same quantity, different seeds]")
P("")

# --- calibrate p for S-uniform ------------------------------------------------------------------
P("## A3-1 calibration of the size-blind sign process")
P("")
P("| p (size-blind reversal prob) | synthetic zeta (3 draws) | gap = N3-all - zeta | realised G |")
P("|---|---|---|---|")
cal = {}
for p in (0.515, 0.53, 0.55, 0.58, 0.62):
    zz, gg = [], []
    for _ in range(3):
        s = make_signs(np.full(5, p), rng)
        zz.append(fit(d, m, rng_of(np.cumsum(mg * s), d["pos"]))); gg.append(realised_G(s))
    cal[p] = dict(zeta=float(np.mean(zz)), gap=float(mu_all - np.mean(zz)), G=float(np.mean(gg)))
    P(f"| {p:.3f} | {cal[p]['zeta']:+.4f} | **{cal[p]['gap']:+.4f}** | {cal[p]['G']:+.4f} |")
pstar = min(cal, key=lambda p: abs(cal[p]["gap"] - MEAS_GAP))
P("")
P(f"target gap = {MEAS_GAP:+.4f} (rf105b, same engine) => **p\\* = {pstar:.3f}** (gap "
  f"{cal[pstar]['gap']:+.4f}); realised G = {cal[pstar]['G']:+.4f} = size conditioning is ZERO by construction.")
P("")
P(f"[calibration {time.time()-T0:.1f}s]")
P("")

# --- run c105b's decomposition on each known sign process ----------------------------------------
P("## A3-2 c105b's decomposition applied to sign processes whose truth we know")
P("")
P("5 synthetic sign draws x 2 permutation draws per variant.")
P("")
P("| sign process | size conditioning? | realised G | zeta | gap | N3-big | **close_big** | N3-small | **close_small** |")
P("|---|---|---|---|---|---|---|---|---|")
proc = (("S-uniform (p*)", np.full(5, 0.0), "NONE by construction"),
        ("S-sized (observed profile)", OBS_REV, "the observed gradient"))
spec = {}
for pname, pvec, note in proc:
    pv = np.full(5, pstar) if pname.startswith("S-uniform") else pvec
    zr, zb, zsm, gr = [], [], [], []
    for _ in range(5):
        s0 = make_signs(pv, rng)
        gr.append(realised_G(s0))
        zr.append(fit(d, m, rng_of(np.cumsum(mg * s0), d["pos"])))
        for mask, acc in ((big, zb), (small, zsm)):
            for _ in range(2):
                s = s0.copy(); s[mask] = rng.choice(np.array([-1.0, 1.0]), int(mask.sum()))
                acc.append(fit(d, m, rng_of(np.cumsum(mg * s), d["pos"])))
    z0 = float(np.mean(zr)); gp = mu_all - z0
    cb = (float(np.mean(zb)) - z0) / gp; csm = (float(np.mean(zsm)) - z0) / gp
    spec[pname] = dict(note=note, pvec=[float(x) for x in pv], G=float(np.mean(gr)), zeta=z0,
                       zeta_sd=float(np.std(zr, ddof=1)), gap=float(gp), mu_big=float(np.mean(zb)),
                       mu_small=float(np.mean(zsm)), close_big=float(cb), close_small=float(csm),
                       draws_real=[float(x) for x in zr], draws_big=[float(x) for x in zb],
                       draws_small=[float(x) for x in zsm])
    P(f"| {pname} | {note} | {np.mean(gr):+.4f} | {z0:+.4f} | {gp:+.4f} | {np.mean(zb):+.4f} | "
      f"**{100*cb:.0f}%** | {np.mean(zsm):+.4f} | **{100*csm:.0f}%** |")
P("| REAL gold (c105b published) | unknown - the question | +0.0284 | +0.4917 | +0.0808 | +0.5681 | **94%** | +0.5135 | **27%** |")
P("| REAL gold (rf105b, fresh seed) | unknown - the question | +0.0284 | +0.4917 | +0.0893 | +0.5594 | **76%** | +0.5016 | **11%** |")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, seed=1050205, target_gap=MEAS_GAP,
                         published_gap=PUB_GAP, runtime_s=round(time.time() - T0, 1),
                         prereg="data/rf105_prereg.md"),
               n3all=dict(mu=mu_all, sd=sd_all), calibration={str(k): v for k, v in cal.items()},
               pstar=float(pstar), specificity=spec),
          open(os.path.join(D, "rf105c_zeta_specificity.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf105c_zeta_specificity_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf105c_zeta_specificity_result.md / .json")
