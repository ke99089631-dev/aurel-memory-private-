# -*- coding: utf-8 -*-
"""
c107a - P1: does the sign dependence have a STATE footprint on top of the SIZE footprint?

Pre-registered in data/c107_prereg.md section 4 (P1 / K-P1).

rev(t) = 1[sign(dp_t) != sign(dp_{t+1})] over adjacent non-flat bars.
Binned on a 5x5 grid: size quintile of |dp_t| x state quintile of Vbar[t] (trailing 274-bar mean |dp|,
the SAME formula as the regression's V, see data/c107_probe.md section 3).

Inference unit = YEAR (rf105 1-2: the published binomial z was 2.0-2.2x inflated; annual t is the
honest one). Reported: within-size state gradient rev(V5)-rev(V1) per size quintile, with annual t.

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5. No R, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LW = 274
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc); nz = mag > 0
Vbar = roll_sum(mag, LW) / LW
yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
dow = ((ts // 86400 + 4) % 7).astype(np.int64)
wkend = (dow == 0) | (dow == 6)

P("# c107a - P1: the STATE footprint of the sign dependence (gold M5)")
P("")
P("rev = next bar has the opposite sign. 5x5 = |dp_t| quintile x Vbar[t] quintile (window-global cuts).")
P("Inference unit = year (rf105 1-2). Weekend bars excluded to match the regression's base filter.")
P("")

RES = {}
for wn, lo, hi in (("IS 2010-2017", 2010, 2017), ("OOS 2018-2026H1", 2018, 2026)):
    sel = nz & (yr >= lo) & (yr <= hi) & np.isfinite(Vbar) & (~wkend)
    qs = np.quantile(mag[sel], [.2, .4, .6, .8])
    qv = np.quantile(Vbar[sel], [.2, .4, .6, .8])
    lab = np.searchsorted(qs, mag, side="right")
    lv = np.searchsorted(qv, Vbar, side="right")
    ok = np.zeros(len(mag), bool); ok[:-1] = sel[:-1] & nz[1:]
    i = np.flatnonzero(ok)
    rv = (np.sign(dc[i]) != np.sign(dc[i + 1])).astype(float)
    la, lb, yy = lab[i], lv[i], yr[i]
    years = np.unique(yy)

    tab = np.full((5, 5), np.nan); ntab = np.zeros((5, 5), int)
    for a in range(5):
        for b_ in range(5):
            m = (la == a) & (lb == b_)
            ntab[a, b_] = int(m.sum()); tab[a, b_] = float(rv[m].mean())

    P(f"## {wn}  (pairs n={len(i):,}, years {len(years)})")
    P("")
    P("| rev: size q \\ state q | V1 | V2 | V3 | V4 | V5 | **row (size marg)** | **V5-V1** |")
    P("|---|---|---|---|---|---|---|---|")
    rowm = np.array([float(rv[la == a].mean()) for a in range(5)])
    for a in range(5):
        P(f"| Q{a+1} | " + " | ".join(f"{tab[a,b_]:.4f}" for b_ in range(5)) +
          f" | **{rowm[a]:.4f}** | **{tab[a,4]-tab[a,0]:+.4f}** |")
    colm = np.array([float(rv[lb == b_].mean()) for b_ in range(5)])
    P("| **col (state marg)** | " + " | ".join(f"**{colm[b_]:.4f}**" for b_ in range(5)) +
      f" | {float(rv.mean()):.4f} | **{colm[4]-colm[0]:+.4f}** |")
    P("")

    # ---- annual-t inference on the within-size state gradient (P1 / K-P1) -------------------
    def annual(mask_fn):
        v = []
        for Y in years:
            m = (yy == Y) & mask_fn(Y)
            v.append(float(rv[m].mean()) if m.sum() > 50 else np.nan)
        v = np.array(v); v = v[np.isfinite(v)]
        return v
    P("**P1: within-size state gradient (size quintile held fixed)** - annual inference")
    P("")
    P("| size q | rev(V1) | rev(V5) | **grad = V5-V1** | annual mean | annual se | **t** | years with sign>0 |")
    P("|---|---|---|---|---|---|---|---|")
    grads = {}
    for a in range(5):
        g = []
        for Y in years:
            m1 = (yy == Y) & (la == a) & (lb == 0); m5 = (yy == Y) & (la == a) & (lb == 4)
            if m1.sum() > 50 and m5.sum() > 50:
                g.append(float(rv[m5].mean() - rv[m1].mean()))
        g = np.array(g)
        mu = float(g.mean()); se = float(g.std(ddof=1) / np.sqrt(len(g))); t = mu / se if se > 0 else np.nan
        grads[f"Q{a+1}"] = dict(pooled=float(tab[a, 4] - tab[a, 0]), annual_mean=mu, annual_se=se,
                                t=float(t), nyears=len(g), pos=int((g > 0).sum()),
                                series=[float(x) for x in g])
        P(f"| Q{a+1} | {tab[a,0]:.4f} | {tab[a,4]:.4f} | **{tab[a,4]-tab[a,0]:+.4f}** | {mu:+.4f} | {se:.4f} | **{t:+.2f}** | {int((g>0).sum())}/{len(g)} |")
    # state marginal gradient, annual
    gm = []
    for Y in years:
        m1 = (yy == Y) & (lb == 0); m5 = (yy == Y) & (lb == 4)
        if m1.sum() > 50 and m5.sum() > 50:
            gm.append(float(rv[m5].mean() - rv[m1].mean()))
    gm = np.array(gm); mum = float(gm.mean()); sem = float(gm.std(ddof=1) / np.sqrt(len(gm)))
    P(f"| **marginal (all sizes)** | {colm[0]:.4f} | {colm[4]:.4f} | **{colm[4]-colm[0]:+.4f}** | {mum:+.4f} | {sem:.4f} | **{mum/sem:+.2f}** | {int((gm>0).sum())}/{len(gm)} |")
    P("")
    # size gradient for reference (c105a quantity, global cuts here)
    gs = []
    for Y in years:
        m1 = (yy == Y) & (la == 0); m5 = (yy == Y) & (la == 4)
        if m1.sum() > 50 and m5.sum() > 50:
            gs.append(float(rv[m5].mean() - rv[m1].mean()))
    gs = np.array(gs); mus = float(gs.mean()); ses = float(gs.std(ddof=1) / np.sqrt(len(gs)))
    P(f"**reference - size gradient G (window-global cuts, not c105a's year-internal cuts)**: "
      f"pooled {rowm[4]-rowm[0]:+.4f}, annual {mus:+.4f} se {ses:.4f} **t {mus/ses:+.2f}**, "
      f"{int((gs>0).sum())}/{len(gs)} years positive")
    P("")
    mx = max(abs(grads[f"Q{a+1}"]["pooled"]) for a in range(5))
    signs = [np.sign(grads[f"Q{a+1}"]["pooled"]) for a in range(5)]
    kp1 = (mx < 0.005) and (len(set(signs)) > 1)
    P(f"**K-P1 check**: max |within-size state gradient| = {mx:.4f} (<0.005 ?) and signs "
      f"{'mixed' if len(set(signs))>1 else 'uniform ' + ('positive' if signs[0]>0 else 'negative')} "
      f"=> K-P1 **{'FIRES (no state structure to transplant)' if kp1 else 'does NOT fire'}**")
    P("")
    RES[wn] = dict(n_pairs=int(len(i)), years=[int(x) for x in years],
                   size_cuts=[float(x) for x in qs], state_cuts=[float(x) for x in qv],
                   rev_5x5=[[float(x) for x in r] for r in tab], n_5x5=[[int(x) for x in r] for r in ntab],
                   row_marg=[float(x) for x in rowm], col_marg=[float(x) for x in colm],
                   overall=float(rv.mean()), grads=grads,
                   state_marg_grad=dict(pooled=float(colm[4] - colm[0]), annual_mean=mum, annual_se=sem,
                                        t=float(mum / sem), nyears=len(gm), pos=int((gm > 0).sum())),
                   size_marg_grad=dict(pooled=float(rowm[4] - rowm[0]), annual_mean=mus, annual_se=ses,
                                       t=float(mus / ses), nyears=len(gs), pos=int((gs > 0).sum())),
                   kp1_fires=bool(kp1))

P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(LW=LW, prereg="data/c107_prereg.md", runtime_s=round(time.time() - T0, 1)), windows=RES),
          open(os.path.join(D, "c107a_state_footprint.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c107a_state_footprint_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c107a_state_footprint_result.md / .json")
