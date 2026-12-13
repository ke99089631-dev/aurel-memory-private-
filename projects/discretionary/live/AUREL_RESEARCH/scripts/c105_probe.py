# -*- coding: utf-8 -*-
"""
c105 PROBE - mandated pre-run printout for H104-A (CHARTER 5, backlog cycle104 experiment 1).
Prints ONLY diagnostics that H104-A itself demands to be printed BEFORE the test:
  quintile boundaries, n per quintile, number of years, tail index of |r|, coverage.
No test statistic, no null, no comparison. Read-only, existing npz only, no scan.
"""
import os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

def load(sym):
    f = "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"
    z = np.load(os.path.join(D, "macro", f))
    return z["ts"].astype(np.int64), z["close"].astype(float)

def hill(a, frac=0.05):
    a = np.sort(a[a > 0])[::-1]
    k = max(int(len(a) * frac), 50)
    return float(1.0 / np.mean(np.log(a[:k] / a[k])))

print("# c105 PROBE - pre-run diagnostics for H104-A (printed BEFORE any test statistic)")
print("")
for sym in ("XAU", "US500", "US100"):
    ts, c = load(sym)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))]
    t0 = str(ts.min().astype("datetime64[s]"))[:10]
    t1 = str(ts.max().astype("datetime64[s]"))[:10]
    years = [y for y in range(int(yr.min()), int(yr.max()) + 1) if (yr == y).sum() > 20000]
    print(f"## {sym}  bars={len(c):,}  coverage {t0} .. {t1}")
    print(f"   years with >20k bars: {years[0]}-{years[-1]} (n={len(years)})  "
          f"<=2017: {sum(1 for y in years if y<=2017)}  >=2018: {sum(1 for y in years if y>=2018)}")
    print(f"   flat bars (|r|=0) weekday share: {float(np.mean(np.abs(r[(dow>=1)&(dow<=5)&np.isfinite(r)])==0)):.4f}")
    for lab, a, b in (("<=2017", 1990, 2017), (">=2018", 2018, 2099)):
        m = (yr >= a) & (yr <= b) & (dow >= 1) & (dow <= 5) & np.isfinite(r)
        m[:-1] &= np.isfinite(r[1:]) & (dow[1:] >= 1) & (dow[1:] <= 5)
        m &= np.abs(r) > 0
        i = np.flatnonzero(m[:-1])
        if len(i) < 2000:
            print(f"   [{lab}] insufficient (n={len(i)})"); continue
        x, xn = r[i], r[i + 1]
        keep = np.abs(xn) > 0
        x = x[keep]
        q = np.quantile(np.abs(x), [.2, .4, .6, .8])
        lb = np.searchsorted(q, np.abs(x), side="right")
        ns = [int((lb == k).sum()) for k in range(5)]
        ny = len(set(yr[i[keep]].tolist()))
        print(f"   [{lab}] pairs={len(x):,} years={ny}  quintile bounds(|r| bp)="
              f"{', '.join(f'{v*1e4:.2f}' for v in q)}")
        print(f"            n/quintile={ns}  Hill tail index(top5%)={hill(np.abs(x)):.2f}  "
              f"median|r| bp={np.median(np.abs(x))*1e4:.2f}")
    del ts, c, r
print("")
print(f"probe runtime {time.time()-T0:.1f}s")
