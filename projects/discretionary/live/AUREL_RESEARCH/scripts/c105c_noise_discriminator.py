# -*- coding: utf-8 -*-
"""
c105c - settle the pre-registered counter-argument of c105_prereg.md section 5:
"G is not market structure, it is Roll-type feed-noise mean reversion."

The horizon-decay test I pre-registered turned out to be a WEAK discriminator (it cannot tell
"short-lived" from "spurious"; a genuine one-bar reversal of the big moves is exactly what cuts a
274-bar range). So the counter-argument is settled with the test Roll's model actually implies:

  Roll (1984): observed p = efficient m + iid noise u of size s/2. Then -Cov(dp_t, dp_t+1) = (s/2)^2,
  the SAME s in every subsample. Implied spread s_hat = 2*sqrt(max(-cov,0)).
  => Under pure feed noise, s_hat must be CONSTANT across |r_t| quintiles.
  => And because the noise share of an increment FALLS as |r| grows, Roll predicts reversal to be
     STRONGEST in the SMALLEST increments - the opposite sign to c105a's gradient.

Also prints the feed's actual granularity (min / modal nonzero |dp|) against the Q5 cut, so the
reader can see whether top-quintile moves are even in the same order of magnitude as quote flicker.

Read-only. Existing npz only. NO new M5 scan, NO new path cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
out = []
def P(s=""):
    out.append(str(s)); print(s)

def load(sym):
    f = "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"
    z = np.load(os.path.join(D, "macro", f))
    return z["ts"].astype(np.int64), z["close"].astype(float)

MK = ("XAU", "US500", "US100")
WIN = (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099))

P("# c105c - Roll discriminator: is the size-conditional reversal feed noise?")
P("")
P("Roll(1984) implied effective spread s_hat = 2*sqrt(max(-Cov(dp_t,dp_t+1),0)), in bp of price.")
P("Under PURE feed noise s_hat is the SAME constant in every |r_t| quintile.")
P("Pre-registered direction of refutation: noise predicts reversal strongest in the SMALL moves.")
P("")

# ---- granularity ----
P("## 1. 配信の粒度 vs 上位五分位の大きさ")
P("")
P("| market | 最小非ゼロ \\|dp\\| | 最頻 \\|dp\\| | 価格中位 | 粒度 bp | Q5 境界 bp (外窓) | Q5 / 粒度 |")
P("|---|---|---|---|---|---|---|")
gran = {}
CA = {}
for sym in MK:
    ts, c = load(sym)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    dp = np.r_[0.0, np.diff(c)]
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))]
    CA[sym] = (yr, dow, c, dp, r)
    nz = np.abs(dp[np.abs(dp) > 0])
    mn = float(nz.min())
    vals, cnts = np.unique(np.round(nz, 6), return_counts=True)
    mode = float(vals[np.argmax(cnts)])
    pmed = float(np.median(c[c > 0]))
    gbp = mn / pmed * 1e4
    m = (yr >= 2018) & (dow >= 1) & (dow <= 5) & np.isfinite(r) & (np.abs(r) > 0)
    q5 = float(np.quantile(np.abs(r[m]), 0.8)) * 1e4
    gran[sym] = dict(min_dp=mn, mode_dp=mode, price_median=pmed, gran_bp=gbp, q5_bp=q5,
                     ratio=q5 / gbp if gbp > 0 else float("nan"))
    P(f"| {sym} | {mn:.5g} | {mode:.5g} | {pmed:,.1f} | {gbp:.4f} | {q5:.2f} | **{q5/gbp:,.0f}x** |")
P("")

# ---- Roll per quintile ----
P("## 2. 五分位別の Roll 含意スプレッド（年平均 ± 1.96se）")
P("")
P("| market | window | years | s_hat Q1 | Q2 | Q3 | Q4 | Q5 | **Q5/Q1** | 全体 s_hat |")
P("|---|---|---|---|---|---|---|---|---|---|")
roll = {}
for sym in MK:
    yr, dow, c, dp, r = CA[sym]
    for wn, a, b_ in WIN:
        m = (dow >= 1) & (dow <= 5) & np.isfinite(r) & (np.abs(r) > 0)
        ok = np.zeros(len(r), bool); ok[:-1] = m[:-1] & m[1:]
        idx = np.flatnonzero(ok); idx = idx[(yr[idx] >= a) & (yr[idx] <= b_)]
        per = {k: [] for k in range(5)}; allv = []; ny = 0
        for y in sorted(set(yr[idx].tolist())):
            j = idx[yr[idx] == y]
            if len(j) < 2000: continue
            x, xn = r[j], r[j + 1]
            q = np.quantile(np.abs(x), [.2, .4, .6, .8])
            lab = np.searchsorted(q, np.abs(x), side="right")
            cov_all = float(np.mean(x * xn) - np.mean(x) * np.mean(xn))
            allv.append(2 * np.sqrt(max(-cov_all, 0.0)) * 1e4)
            for k in range(5):
                s = lab == k
                if s.sum() < 100: continue
                cv = float(np.mean(x[s] * xn[s]) - np.mean(x[s]) * np.mean(xn[s]))
                per[k].append(2 * np.sqrt(max(-cv, 0.0)) * 1e4)
            ny += 1
        def ag(v):
            v = np.asarray(v, float)
            return (float(v.mean()), float(1.96 * v.std(ddof=1) / np.sqrt(len(v)))) if len(v) >= 3 else (float("nan"),) * 2
        pv = {k: ag(per[k]) for k in range(5)}; av = ag(allv)
        rt = pv[4][0] / pv[0][0] if pv[0][0] > 0 else float("nan")
        roll[f"{sym}|{wn}"] = dict(years=ny, s_hat={str(k): pv[k] for k in range(5)},
                                   overall=av, ratio=rt)
        P(f"| {sym} | {wn} | {ny} | " + " | ".join(f"{pv[k][0]:.3f} ±{pv[k][1]:.3f}" for k in range(5)) +
          f" | **{rt:,.1f}x** | {av[0]:.3f} ±{av[1]:.3f} |")
P("")
P("読み: Roll が真なら Q5/Q1 = 1.0（同じノイズ）。**>>1 なら「ノイズ」ではなく大きい動きに固有の")
P("      符号構造**（スプレッドが大口の足だけ 10 倍になることは有り得ない）。")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(runtime_s=round(time.time() - T0, 1), prereg="data/c105_prereg.md sec.5"),
               granularity=gran, roll=roll),
          open(os.path.join(D, "c105c_noise_discriminator.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c105c_noise_discriminator_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c105c_noise_discriminator_result.md / .json")
