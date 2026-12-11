# -*- coding: utf-8 -*-
"""
c104d - the registered counter-argument to c104c, in code.

THE COUNTER-ARGUMENT (registered before this ran): "gold's negative sign structure is
MICROSTRUCTURE NOISE in a BID-ONLY quote series (quote reversion / stale quotes), not a
property of the tradeable price." Microstructure noise produces negative autocorrelation that
DIES FAST under temporal aggregation; genuine multi-scale mean reversion does not.

Discriminator = the variance-ratio scale profile  VR(q) = Var(r_q) / (q * Var(r_1)).
  VR < 1 -> mean reversion at that scale.  Computed PER YEAR (so no era composition), then
  averaged with the YEAR as the unit of inference (17 / 15 / 15 years).

Pre-registered predictions:
  R1: XAU VR(q) < 1 for every q in {2,3,6,12,36,72}, and the deficit (1-VR) at q=72 (6h) is at
      least HALF the deficit at q=2 (10min). => not pure microstructure. Confidence: medium.
  R2: US500/US100 VR(q) within [0.95, 1.05] for q >= 6. Confidence: medium.
  R3: XAU lag-1 autocorrelation of 5-min returns is negative with |rho1| <= 0.05. Confidence: medium.
  KILL: if XAU's deficit collapses to < 25% of the q=2 deficit by q=72, the c104c reading is
      demoted to "bid-quote microstructure" and the sub-diffusion claim is withdrawn.

Read-only. Existing npz caches only. NO new M5 scan, NO new path cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
out = []
def P(s=""):
    out.append(str(s)); print(s)

QS = (2, 3, 6, 12, 36, 72)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

def load(sym):
    f = "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"
    z = np.load(os.path.join(D, "macro", f))
    return z["ts"].astype(np.int64), z["close"].astype(float)

P("# c104d - variance-ratio scale profile: is gold's sign structure microstructure noise?")
P("")
P("VR(q) = Var(r_q) / (q * Var(r_1)), log returns, weekday-only spans (no bar of the span on Sat/Sun),")
P("computed PER YEAR then averaged with the YEAR as the unit (mean +/- 1.96*se across years).")
P("")
P("| market | years | flat-bar share (weekday) | rho1 (5m, mean over years) | " + " | ".join(f"**VR({q})**" for q in QS) + " |")
P("|---|---|---|---|" + "|".join(["---"] * len(QS)) + "|")
res = {}
for sym in ("XAU", "US500", "US100"):
    ts, c = load(sym)
    ok0 = c > 0
    Lc = np.full(len(c), np.nan); Lc[ok0] = np.log(c[ok0])
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    wk = ((dow == 0) | (dow == 6)).astype(float)   # 0=Sun .. 6=Sat (epoch day0=Thu)
    yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    r1 = np.r_[np.nan, np.diff(Lc)]
    flat = np.zeros(len(c), bool); flat[1:] = np.diff(c) == 0
    years = [y for y in range(int(yr.min()), int(yr.max()) + 1) if (yr == y).sum() > 20000]
    rows = {q: [] for q in QS}; rhos = []
    for y in years:
        inY = yr == y
        v1m = inY & (wk == 0) & np.r_[False, (wk[:-1] == 0)] & np.isfinite(r1)
        x1 = r1[v1m]
        if len(x1) < 1000: continue
        var1 = float(x1.var())
        if var1 <= 0: continue
        rhos.append(float(np.corrcoef(x1[:-1], x1[1:])[0, 1]))
        for q in QS:
            wkq = roll_sum(wk, q + 1)                      # weekend bars in span ending at t
            vq = np.full(len(c), False)
            vq[q:] = (wkq[q:] == 0)
            idx = np.flatnonzero(vq & inY & np.isfinite(Lc) & np.r_[np.isfinite(Lc[q:]), np.zeros(q, bool)][:len(c)])
            idx = idx[idx >= q]
            rq = Lc[idx] - Lc[idx - q]
            rq = rq[np.isfinite(rq)]
            if len(rq) < 500: continue
            rows[q].append(float(rq.var()) / (q * var1))
    def agg(v):
        v = np.array(v)
        if len(v) < 3: return float("nan"), float("nan")
        return float(v.mean()), float(1.96 * v.std(ddof=1) / np.sqrt(len(v)))
    cells = {}
    for q in QS:
        m, h = agg(rows[q]); cells[q] = dict(mean=m, hw=h, n=len(rows[q]))
    rm, rh = agg(rhos)
    res[sym] = dict(years=len(years), rho1=rm, rho1_hw=rh, vr=cells,
                    flat=float(flat[(dow >= 1) & (dow <= 5)].mean()))
    P(f"| {sym} | {len(years)} | {res[sym]['flat']:.3f} | {rm:+.4f} +/-{rh:.4f} | " +
      " | ".join(f"**{cells[q]['mean']:.4f}** +/-{cells[q]['hw']:.4f}" for q in QS) + " |")
P("")
P("## 欠損 (1 - VR) の尺度プロファイル ＝ 微細構造ノイズか真の多尺度平均回帰かの判別")
P("")
P("| market | " + " | ".join(f"1-VR({q})" for q in QS) + " | deficit(72)/deficit(2) |")
P("|---|" + "|".join(["---"] * (len(QS) + 1)) + "|")
for sym in res:
    d = res[sym]["vr"]
    d2 = 1 - d[2]["mean"]; d72 = 1 - d[72]["mean"]
    ratio = d72 / d2 if abs(d2) > 1e-9 else float("nan")
    res[sym]["deficit_ratio"] = float(ratio)
    P(f"| {sym} | " + " | ".join(f"{1-d[q]['mean']:+.4f}" for q in QS) + f" | **{ratio:+.2f}** |")
P("")
P("判定線（事前固定）: 比 < 0.25 => 微細構造（c104c の読みを撤回）／>= 0.5 => 多尺度の平均回帰（R1 成立）。")
P("")
P("## 年別 VR(12)（1 時間）— 持続性の確認")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(qs=list(QS), runtime_s=round(time.time() - T0, 1)), markets=res),
          open(os.path.join(D, "c104d_variance_ratio.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c104d_variance_ratio_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c104d_variance_ratio_result.md / .json")
