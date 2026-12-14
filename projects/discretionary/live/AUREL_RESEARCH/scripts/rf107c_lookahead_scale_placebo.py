# -*- coding: utf-8 -*-
"""
rf107c - K-R4 (look-ahead) + K-R5 (cost-doubling analog) + K-R6 (placebo on the other factor).

K-R4: cycle107 1-5 recut the state quintiles INSIDE each year to kill a calendar confound - but a
      year-internal cut still uses within-year future information. Recut CAUSALLY (cut points from
      bars strictly before the current year). Does the one surviving cross-sectional effect, the IS
      state gradient -0.0084 (8/8 years negative), survive?
K-R5: cycle107 measures no R, so doubling spread is moot. The analogous stress is the estimator's one
      free scale: recompute REAL and iid zeta at L in {137, 274, 548}. Is there a gap to explain at
      every scale, or only at L=274?
K-R6: cycle107 §8-1's own break condition says that if the mixture fails, the gap's origin is
      "符号の自己相関構造の外（＝大きい足の並び順）". Test it now: keep the REAL signs in place and
      permute the MAGNITUDES within blocks of 274 consecutive non-zero bars (V and PHI recomputed
      from the permuted series so the estimator stays self-consistent with c107 1-0).

Pre-registered in data/rf107_prereg.md before any number was seen.
Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5. No R, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(7010703)
STEP, GP = 17, 15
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

Z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
C0 = Z["close"].astype(float); TS = Z["ts"].astype(np.int64)
DC = np.r_[0.0, np.diff(C0)]; MAG = np.abs(DC)
NZ = MAG > 0; NZI = np.flatnonzero(NZ)
DOW = ((TS // 86400 + 4) % 7).astype(np.int64)
WKEND = (DOW == 0) | (DOW == 6)
YRB = TS.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
SIGN_REAL = np.sign(DC)

def build(LW, mag_arr):
    """regression design for window length LW using magnitudes mag_arr (V, PHI from mag_arr)."""
    WW = LW + GP - 1
    act = (mag_arr > 0).astype(float)
    S = roll_sum(mag_arr, LW); N = roll_sum(act, LW)
    WK = roll_sum(WKEND.astype(float), LW)
    pos = np.arange(WW + 2, len(C0), STEP)
    t = TS[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GP
    V = S[j] / LW; PHI = N[j] / LW; price = C0[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    return dict(LW=LW, WW=WW, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI, price=price,
                base=base, Vbar=S / LW)

def rng_of(level, g):
    pos, LW, WW = g["pos"], g["LW"], g["WW"]
    r = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[s:e] = blk.max(1) - blk.min(1)
    return r

def zeta(g, mk, RG):
    ok = mk & np.isfinite(RG) & (RG > 0)
    Y = np.log(RG[ok] / g["price"][ok]); gr = g["yr"][ok] * 100 + g["hr"][ok]
    b, V, G = ols_cluster(demean(Y, gr),
                          np.column_stack([demean(np.log(g["V"][ok]), gr),
                                           demean(np.log(g["PHI"][ok]), gr),
                                           demean(np.log(g["price"][ok]), gr)]), g["day"][ok])
    return float(1.0 + b[2] / b[1]), int(ok.sum())

def iid_signs(r):
    s = np.zeros(len(MAG)); s[NZI] = np.where(r.random(len(NZI)) < 0.5, -1.0, 1.0); return s

P("# rf107c - look-ahead, scale robustness, and the magnitude-order placebo")
P("")
P(f"seed 7010703. Pre-registration `data/rf107_prereg.md`.")
P("")

# =========================================================== K-R4
P("## K-R4 - the one surviving cross-sectional effect under CAUSAL (not year-internal) state cuts")
P("")
P("c107 1-5 recut the state quintiles inside each year. That still uses within-year future bars. "
  "Here the cut points for year Y come only from bars strictly before Y.")
P("")
g274 = build(274, MAG)
Vbar = g274["Vbar"]
R4 = {}
P("| window | cut rule | pooled grad | annual mean | annual se | t | years neg |")
P("|---|---|---|---|---|---|---|")
for wn, lo, hi in (("IS 2010-2017", 2010, 2017), ("OOS 2018-2026H1", 2018, 2026)):
    s2 = NZ & (YRB >= lo) & (YRB <= hi) & np.isfinite(Vbar) & (~WKEND)
    for rule in ("year-internal (c107 1-5)", "CAUSAL expanding (mine)"):
        lvy = np.full(len(MAG), -1)
        for Y in range(lo, hi + 1):
            mk = s2 & (YRB == Y)
            if mk.sum() < 1000:
                continue
            if rule.startswith("year"):
                src = Vbar[mk]
            else:
                prior = NZ & (YRB < Y) & np.isfinite(Vbar) & (~WKEND)
                if prior.sum() < 20000:
                    continue                      # first year has no history -> excluded
                src = Vbar[prior]
            q = np.quantile(src, [.2, .4, .6, .8])
            lvy[mk] = np.searchsorted(q, Vbar[mk], side="right")
        ok = np.zeros(len(MAG), bool); ok[:-1] = s2[:-1] & NZ[1:]
        i = np.flatnonzero(ok)
        keep = lvy[i] >= 0
        i = i[keep]
        rv = (SIGN_REAL[i] != SIGN_REAL[i + 1]).astype(float)
        lb, yy = lvy[i], YRB[i]
        pooled = float(rv[lb == 4].mean() - rv[lb == 0].mean())
        gs = []
        for Y in np.unique(yy):
            a = (yy == Y) & (lb == 0); b_ = (yy == Y) & (lb == 4)
            if a.sum() > 50 and b_.sum() > 50:
                gs.append(float(rv[b_].mean() - rv[a].mean()))
        gs = np.array(gs); mu = float(gs.mean()); se = float(gs.std(ddof=1) / np.sqrt(len(gs)))
        R4[f"{wn}|{rule}"] = dict(pooled=pooled, annual_mean=mu, annual_se=se, t=float(mu / se),
                                  nyears=len(gs), neg=int((gs < 0).sum()),
                                  series=[float(x) for x in gs])
        P(f"| {wn} | {rule} | {pooled:+.4f} | {mu:+.4f} | {se:.4f} | **{mu/se:+.2f}** | "
          f"{int((gs<0).sum())}/{len(gs)} |")
P("")
cz = R4["IS 2010-2017|CAUSAL expanding (mine)"]
fired4 = (cz["annual_mean"] > 0) or (cz["neg"] < 6)
P(f"**K-R4 verdict**: IS causal gradient {cz['annual_mean']:+.4f} with {cz['neg']}/{cz['nyears']} "
  f"years negative => {'**FIRES**' if fired4 else 'does not fire (the IS effect survives a causal cut)'}")
P(f"[{time.time()-T0:.1f}s]")
P("")

# =========================================================== K-R5
P("## K-R5 - cost-doubling analog: is there a gap to explain at scales other than L=274?")
P("")
P("| L | n windows | zeta REAL | iid null (10 draws, sd) | **gap** | gap / sd |")
P("|---|---|---|---|---|---|")
R5 = {}
real_lvl = np.cumsum(MAG * SIGN_REAL)
for LW in (137, 274, 548):
    g = build(LW, MAG)
    mk = g["base"] & (g["yr"] >= 2018) & (g["yr"] <= 2026)
    zr, n = zeta(g, mk, rng_of(real_lvl, g))
    zs = np.array([zeta(g, mk, rng_of(np.cumsum(MAG * iid_signs(rng)), g))[0] for _ in range(10)])
    gap = float(zs.mean() - zr); sd = float(zs.std(ddof=1))
    R5[str(LW)] = dict(n=n, zeta_real=zr, iid_mean=float(zs.mean()), iid_sd=sd, gap=gap)
    P(f"| {LW} | {n:,} | {zr:+.4f} | {zs.mean():+.4f}, {sd:.4f} | **{gap:+.4f}** | {gap/sd:+.1f} |")
P("")
fired5 = not all(R5[k]["gap"] >= 0.04 for k in R5)
P(f"**K-R5 verdict**: gaps = " + ", ".join(f"L={k}: {R5[k]['gap']:+.4f}" for k in R5) +
  f" => {'**FIRES - the gap is scale-specific**' if fired5 else 'does not fire (gap >= 0.04 and same-signed at all three scales)'}")
P(f"[{time.time()-T0:.1f}s]")
P("")

# =========================================================== K-R6
P("## K-R6 - placebo on the OTHER factor: real signs kept, magnitudes reordered within 274-bar blocks")
P("")
P("If the real sign sequence needs the real magnitude ORDER to deliver its zeta, then the object is "
  "a sign x magnitude interaction, not a sign process - and the whole rf105/c105/c107 search space "
  "is mis-scoped. V and PHI are recomputed from the permuted series (c107 1-0: V must be the same "
  "window's first moment of the path actually being measured).")
P("")
BLK = 274
blkid = np.arange(len(NZI)) // BLK
R6 = {"perm": [], "corrV": []}
P("| draw | corr(V real, V permuted) | zeta REAL-signs + permuted mags | iid-signs + permuted mags (2 draws) | gap at this permutation |")
P("|---|---|---|---|---|")
for dr in range(5):
    o = np.argsort(blkid.astype(np.float64) + rng.random(len(NZI)), kind="stable")
    mp = MAG.copy(); mp[NZI] = MAG[NZI][o]
    gp = build(BLK, mp)
    mk = gp["base"] & (gp["yr"] >= 2018) & (gp["yr"] <= 2026)
    both = np.isfinite(g274["V"]) & np.isfinite(gp["V"]) & (g274["V"] > 0) & (gp["V"] > 0)
    cv = float(np.corrcoef(g274["V"][both], gp["V"][both])[0, 1])
    zrs, _ = zeta(gp, mk, rng_of(np.cumsum(mp * SIGN_REAL), gp))
    zi = [zeta(gp, mk, rng_of(np.cumsum(mp * iid_signs(rng)), gp))[0] for _ in range(2)]
    gp_gap = float(np.mean(zi) - zrs)
    R6["perm"].append(dict(corrV=cv, zeta_realsigns=zrs, zeta_iid=[float(x) for x in zi], gap=gp_gap))
    R6["corrV"].append(cv)
    P(f"| {dr+1} | {cv:.4f} | {zrs:+.4f} | {np.mean(zi):+.4f} | **{gp_gap:+.4f}** |")
P("")
gp_mean = float(np.mean([x["gap"] for x in R6["perm"]]))
gp_sd = float(np.std([x["gap"] for x in R6["perm"]], ddof=1))
TRg = json.load(open(os.path.join(D, "c107b_state_transplant.json")))["windows"]["OOS 2018-2026H1"]["gap_real"]
ret = 100 * gp_mean / TRg
R6["summary"] = dict(gap_mean=gp_mean, gap_sd=gp_sd, gap_real=TRg, retained_pct=float(ret),
                     corrV_min=float(np.min(R6["corrV"])))
fired6 = (ret <= 30.0) and (np.min(R6["corrV"]) >= 0.95)
P(f"- mean gap with magnitudes reordered = **{gp_mean:+.4f}** (sd {gp_sd:.4f} over 5 permutations) "
  f"vs real-order gap **{TRg:+.4f}** => **{ret:.0f}% retained**")
P(f"- validity check corr(V real, V permuted) min = **{np.min(R6['corrV']):.4f}** "
  f"(pre-registered requirement >= 0.95)")
P(f"- **K-R6 verdict**: {'**FIRES - the gap needs the magnitude order, not just the signs**' if fired6 else 'does not fire'}")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(STEP=STEP, GAP=GP, seed=7010703, prereg="data/rf107_prereg.md",
                         runtime_s=round(time.time() - T0, 1)),
               kr4_causal_cuts=R4, kr5_scale=R5, kr6_magnitude_placebo=R6,
               fires=dict(kr4=bool(fired4), kr5=bool(fired5), kr6=bool(fired6))),
          open(os.path.join(D, "rf107c_lookahead_scale_placebo.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf107c_lookahead_scale_placebo_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf107c_lookahead_scale_placebo_result.md / .json")
