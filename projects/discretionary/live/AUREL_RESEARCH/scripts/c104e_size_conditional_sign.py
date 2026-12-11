# -*- coding: utf-8 -*-
"""
c104e - resolve the tension c104d opened (not pre-planned; registered as POST-HOC and therefore
NOT used as evidence for any claim - it only generates the next cycle's target).

THE TENSION: c104c found gold's range is 0.05-0.08 of zeta BELOW its own sign-permutation null
(|z| > 4.8, IS and OOS), while the equity index shows ~0. But c104d found the variance-ratio
profile of XAU and US500 is nearly IDENTICAL (both ~3% sub-diffusive at q=6..36). So a plain
level autocorrelation cannot be the mechanism.

CANDIDATE (post-hoc): the reversal is SIZE-CONDITIONAL. If, in gold, LARGE 5-min increments are
followed by opposite-signed increments more often than small ones, the window RANGE is cut
(ranges are set by the big moves) while total variance barely moves (the effect is a sign, not a
magnitude). Measured: reversal share and E[r_t*r_{t+1}]/E[r_t^2] within quintiles of |r_t|.
Per year, year = unit of inference. Read-only, existing npz only, no scan, no path cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
out = []
def P(s=""):
    out.append(str(s)); print(s)

def load(sym):
    f = "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"
    z = np.load(os.path.join(D, "macro", f))
    return z["ts"].astype(np.int64), z["close"].astype(float)

P("# c104e - size-conditional sign structure (POST-HOC: target generator only, not evidence)")
P("")
P("Quintiles of |r_t| (nonzero 5-min log returns, weekday, both t and t+1 valid).")
P("rev = share with sign(r_t+1) = -sign(r_t)  (0.5 = no structure).")
P("ar  = E[r_t * r_t+1] / E[r_t^2] within the quintile (the range-relevant signed statistic).")
P("Mean over years +/- 1.96 se(across years).")
P("")
P("| market | years | stat | Q1 (smallest |r|) | Q2 | Q3 | Q4 | Q5 (largest) | Q5 - Q1 |")
P("|---|---|---|---|---|---|---|---|---|")
res = {}
for sym in ("XAU", "US500", "US100"):
    ts, c = load(sym)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))]
    rev = {k: [] for k in range(5)}; ar = {k: [] for k in range(5)}
    years = [y for y in range(int(yr.min()), int(yr.max()) + 1) if (yr == y).sum() > 20000]
    used = 0
    for y in years:
        m = (yr == y) & (dow >= 1) & (dow <= 5) & np.isfinite(r)   # 0=Sun .. 6=Sat
        m[:-1] &= np.isfinite(r[1:]) & (dow[1:] >= 1) & (dow[1:] <= 5)
        m &= np.abs(r) > 0
        i = np.flatnonzero(m[:-1])
        if len(i) < 2000: continue
        x, xn = r[i], r[i + 1]
        keep = np.abs(xn) > 0
        x, xn = x[keep], xn[keep]
        if len(x) < 2000: continue
        used += 1
        qs = np.quantile(np.abs(x), [.2, .4, .6, .8])
        lab = np.searchsorted(qs, np.abs(x), side="right")
        for k in range(5):
            s = lab == k
            if s.sum() < 100: continue
            rev[k].append(float(np.mean(np.sign(x[s]) != np.sign(xn[s]))))
            ar[k].append(float(np.sum(x[s] * xn[s]) / np.sum(x[s] ** 2)))
    def agg(v):
        v = np.array(v)
        return (float(v.mean()), float(1.96 * v.std(ddof=1) / np.sqrt(len(v)))) if len(v) >= 3 else (float("nan"),) * 2
    rr = {k: agg(rev[k]) for k in range(5)}; aa = {k: agg(ar[k]) for k in range(5)}
    res[sym] = dict(years=used, rev={str(k): rr[k] for k in rr}, ar={str(k): aa[k] for k in aa})
    P(f"| {sym} | {used} | rev | " + " | ".join(f"{rr[k][0]:.4f} +/-{rr[k][1]:.4f}" for k in range(5)) +
      f" | **{rr[4][0]-rr[0][0]:+.4f}** |")
    P(f"| {sym} | {used} | ar | " + " | ".join(f"{aa[k][0]:+.4f} +/-{aa[k][1]:.4f}" for k in range(5)) +
      f" | **{aa[4][0]-aa[0][0]:+.4f}** |")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(runtime_s=round(time.time() - T0, 1), posthoc=True), markets=res),
          open(os.path.join(D, "c104e_size_conditional_sign.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c104e_size_conditional_sign_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c104e_size_conditional_sign_result.md / .json")
