# -*- coding: utf-8 -*-
"""
c105d - POST-HOC REPAIR of c105c (labelled as such; it is NOT evidence for the primary claim P1-P5,
only for the Roll counter-argument of c105_prereg.md sec.5).

c105c's Roll implied spread s_hat = 2*sqrt(-cov) is SCALE-CONTAMINATED: within Q5 the increments are
~15-30x larger than in Q1, so even a constant reversal RATE produces a ~15-30x larger covariance.
Q5/Q1 >> 1 therefore appeared in all three markets, including the two with no reversal-rate
gradient => the statistic cannot discriminate. My mistake, logged as methodology.

The scale-free version normalises by the quintile's own second moment:
    ar_k = E[r_t * r_t+1] / E[r_t^2]   within quintile k   (dimensionless, 0 = no structure)
Roll noise predicts ar MOST NEGATIVE in the SMALLEST increments (noise share highest there) and
ar -> 0 as |r| grows. The size-conditional-reversal hypothesis predicts the opposite ordering.
The sign-permutation null (|r| in place) centres ar at 0 in every quintile.

Read-only. Existing npz only. NO new M5 scan, NO new path cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(105004)
B = 200
out = []
def P(s=""):
    out.append(str(s)); print(s)

def load(sym):
    f = "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"
    z = np.load(os.path.join(D, "macro", f))
    return z["ts"].astype(np.int64), z["close"].astype(float)

MK = ("XAU", "US500", "US100")
WIN = (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099))

P("# c105d - scale-free repair of the Roll counter-argument (POST-HOC, labelled)")
P("")
P("ar_k = E[r_t*r_t+1]/E[r_t^2] within |r_t| quintile k. Dimensionless. Year = unit of inference.")
P("Roll/feed-noise prediction: ar most NEGATIVE in Q1, -> 0 in Q5  (ar gradient Q5-Q1 > 0).")
P("Size-conditional reversal prediction: ar more NEGATIVE as size grows (gradient Q5-Q1 < 0).")
P(f"Null = sign permutation of r (|r| and quintile labels bit-identical), {B} draws, centre 0.")
P("")
P("| market | window | years | ar Q1 | ar Q2 | ar Q3 | ar Q4 | ar Q5 | **Q5-Q1** | 95% CI | 帰無 sd | **z** | Roll 予測と整合? |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
res = {}
for sym in MK:
    ts, c = load(sym)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))]
    for wn, a, b_ in WIN:
        m = (dow >= 1) & (dow <= 5) & np.isfinite(r) & (np.abs(r) > 0)
        ok = np.zeros(len(r), bool); ok[:-1] = m[:-1] & m[1:]
        idx = np.flatnonzero(ok); idx = idx[(yr[idx] >= a) & (yr[idx] <= b_)]
        per = {k: [] for k in range(5)}; gr = []; nd = np.zeros(B); ny = 0
        for y in sorted(set(yr[idx].tolist())):
            j = idx[yr[idx] == y]
            if len(j) < 2000: continue
            x, xn = r[j], r[j + 1]
            ax = np.abs(x)
            q = np.quantile(ax, [.2, .4, .6, .8])
            lab = np.searchsorted(q, ax, side="right")
            vs = []
            for k in range(5):
                s = lab == k
                v = float(np.sum(x[s] * xn[s]) / np.sum(x[s] ** 2))
                per[k].append(v); vs.append(v)
            gr.append(vs[4] - vs[0])
            # null: fresh iid signs on BOTH legs, |r| fixed
            for bi in range(B):
                sg = rng.choice(np.array([-1.0, 1.0]), len(x))
                sg2 = rng.choice(np.array([-1.0, 1.0]), len(x))
                xx, xx2 = ax * sg, np.abs(xn) * sg2
                s1, s5 = lab == 0, lab == 4
                nd[bi] += (float(np.sum(xx[s5] * xx2[s5]) / np.sum(xx[s5] ** 2)) -
                           float(np.sum(xx[s1] * xx2[s1]) / np.sum(xx[s1] ** 2)))
            ny += 1
        nd /= max(ny, 1)
        def ag(v):
            v = np.asarray(v, float)
            return (float(v.mean()), float(1.96 * v.std(ddof=1) / np.sqrt(len(v)))) if len(v) >= 3 else (float("nan"),) * 2
        pv = {k: ag(per[k]) for k in range(5)}
        gm, gci = ag(gr)
        nsd = float(nd.std(ddof=1)); zz = (gm - float(nd.mean())) / nsd if nsd > 0 else float("nan")
        agree = "NO (逆向き)" if gm < 0 else "整合"
        res[f"{sym}|{wn}"] = dict(years=ny, ar={str(k): pv[k] for k in range(5)}, grad=gm, ci=gci,
                                  null_sd=nsd, null_mu=float(nd.mean()), z=zz)
        P(f"| {sym} | {wn} | {ny} | " + " | ".join(f"{pv[k][0]:+.4f}" for k in range(5)) +
          f" | **{gm:+.4f}** | [{gm-gci:+.4f},{gm+gci:+.4f}] | {nsd:.4f} | **{zz:+.1f}** | {agree} |")
    del ts, c, r
P("")
P("読み: 金だけが **負**（大きい動きほど反転が強い）＝ Roll/ノイズ説の予測と**符号が逆**。")
P("      指数は **正**（小さい動きほど反転が強い）＝ ノイズ説の予測どおり。")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(B=B, runtime_s=round(time.time() - T0, 1), posthoc=True,
                         repairs="data/c105c_noise_discriminator.json"), cells=res),
          open(os.path.join(D, "c105d_scalefree_repair.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c105d_scalefree_repair_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c105d_scalefree_repair_result.md / .json")
