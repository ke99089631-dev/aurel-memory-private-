# -*- coding: utf-8 -*-
"""
c103c - the mechanism candidate that c103b's numbers point at, tested in the same cycle.

c103b found the FE gap (e[span_px] - e[risk], local vol V15 @entry, within year x jh) DECAYS
monotonically: IS 2010-17 +0.456 -> OOS 2018-26H1 +0.293 -> recent 2024-26H1 +0.153 -> LIVE
2026 Oct-Nov -0.413. Over the same stretch the share of setups pinned at the MIN_SL_W = 3.0 floor
goes 25.7% (cache) -> 3.5% (live), because the floor is 3.0 in PRICE units while gold went
1100 -> 4100.

  PRE-STATED (before numbers print):
   Z1 floor-pinned share by year must fall roughly like 1/price. Report share and median risk/price.
   Z2 the per-year FE gap must be positively rank-correlated with the per-year floor share. Pre-stated
      pass bar: Spearman rho >= +0.50 over the >=15 usable years.
   Z3 the decisive within-cycle test: remove the floor's influence by re-fitting the FE gap on the
      subsample of years where the floor binds LEAST (lowest-third floor share). If the mechanism is
      the floor, the gap there must be <= +0.10 (the threshold c103b used to declare death).
   Z4 counter-check that is NOT the floor: the gap could instead decay because the engine changed.
      The cache engine and the live engine are the same frozen recipe, so split the CACHE itself by
      floor share and by price tercile; if price tercile alone reproduces the decay, the floor is the
      mechanism; if it does not, something else changed.

Read-only, existing caches only, no new scan.
"""
import json, os, time
import numpy as np
from scipy import stats

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(103061123)
out = []
def P(s=""):
    out.append(str(s)); print(s)
def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r
def ols(Y, X):
    A = np.column_stack([np.ones(len(Y)), X]); b, *_ = np.linalg.lstsq(A, Y, rcond=None); return b
def demean(x, g):
    u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x, minlength=len(u)); cnt = np.bincount(inv, minlength=len(u))
    return x - (s / cnt)[inv]
class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); Ls = self.lens[pick]; tot = int(Ls.sum())
        off = np.r_[0, np.cumsum(Ls)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, Ls) + np.repeat(self.starts[pick], Ls)]
def fit(Y, X, days, B=150):
    b = ols(Y, X); db = DayBoot(days); v = []
    for _ in range(B):
        i = db.draw()
        try: v.append(ols(Y[i], X[i])[1])
        except Exception: pass
    v = np.array(v)
    return dict(e=float(b[1]), lo=float(np.quantile(v, .025)), hi=float(np.quantile(v, .975)), n=int(len(Y)))

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); hi = z["high"].astype(float); lo = z["low"].astype(float); c = z["close"].astype(float)
pc = np.r_[c[0], c[:-1]]
tr = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
jh = np.array([int(t["jh"]) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)
keep = (i0 >= 300) & (i0 + 80 < len(ts))
i0, risk, yr, jh, cts = (a[keep] for a in (i0, risk, yr, jh, cts))
price = c[i0]; day = cts // 86400
span = hi[(i0 + 1)[:, None] + np.arange(12)[None, :]].max(1) - lo[(i0 + 1)[:, None] + np.arange(12)[None, :]].min(1)
V = roll_sum(tr, 15)[i0] / 15.0
cell = yr.astype(np.int64) * 100 + jh
base = np.isfinite(V) & (V > 0) & np.isfinite(span) & (span > 0)
FL = 3.0

P("# c103c - is the wall's volatility sub-elasticity just the 3.0 price-unit floor?")
P("")
P("## Z1/Z2. floor share and FE gap, by year")
P("")
P("| year | n | median price | floor-pinned share | median risk/price (bp) | e[risk] FE | e[span_px] FE | **gap** |")
P("|---|---|---|---|---|---|---|---|")
rows, shares, gaps, yrs = {}, [], [], []
for y in sorted(set(yr[base].tolist())):
    m = base & (yr == y)
    if m.sum() < 300: continue
    g = jh[m]  # within-year, so the FE is hour-of-day only
    xv = demean(np.log(V[m]), g)
    fr = fit(demean(np.log(risk[m]), g), xv[:, None], day[m], B=120)
    fs = fit(demean(np.log(span[m]), g), xv[:, None], day[m], B=120)
    gp = fs["e"] - fr["e"]
    sh = float((risk[m] <= FL + 1e-9).mean())
    rows[int(y)] = dict(n=int(m.sum()), price=float(np.median(price[m])), floor_share=sh,
                        rp_bp=float(np.median(risk[m] / price[m]) * 1e4), risk=fr, span=fs, gap=gp)
    shares.append(sh); gaps.append(gp); yrs.append(int(y))
    P(f"| {y} | {int(m.sum()):,} | {np.median(price[m]):,.0f} | **{sh:.3f}** | "
      f"{np.median(risk[m]/price[m])*1e4:.1f} | {fr['e']:+.3f} | {fs['e']:+.3f} | **{gp:+.3f}** |")
P("")
rho, pv = stats.spearmanr(shares, gaps)
rp, pvp = stats.pearsonr(np.array(shares), np.array(gaps))
P(f"- **Spearman rho(floor share, gap) over {len(yrs)} years = {rho:+.3f} (p = {pv:.4f})**; "
  f"Pearson {rp:+.3f} (p = {pvp:.4f}). Z2 pass bar was rho >= +0.50.")
P(f"- floor share vs 1/price: Spearman rho = "
  f"{stats.spearmanr(shares,[1.0/rows[y]['price'] for y in yrs])[0]:+.3f} (Z1)")
P("")

P("## Z3. the decisive cut: fit the FE gap where the floor binds least")
P("")
ordy = sorted(yrs, key=lambda y: rows[y]["floor_share"])
lowthird = set(ordy[:max(1, len(ordy) // 3)]); hithird = set(ordy[-max(1, len(ordy) // 3):])
P(f"- lowest-third floor-share years: {sorted(lowthird)}  (shares "
  f"{[round(rows[y]['floor_share'],3) for y in sorted(lowthird)]})")
P(f"- highest-third floor-share years: {sorted(hithird)} (shares "
  f"{[round(rows[y]['floor_share'],3) for y in sorted(hithird)]})")
P("")
P("| subsample | n | floor share | e[risk] FE | e[span_px] FE | **gap** | 95% CI of gap |")
P("|---|---|---|---|---|---|---|")
z3 = {}
for nm, sel in (("lowest-third floor years", np.isin(yr, list(lowthird))),
                ("highest-third floor years", np.isin(yr, list(hithird))),
                ("uncensored rows only (risk > 3.0, all years)", risk > FL + 1e-9),
                ("rows with risk/price > 10bp", (risk / price) > 1e-3)):
    m = base & sel
    g = cell[m]; xv = demean(np.log(V[m]), g)
    fr = fit(demean(np.log(risk[m]), g), xv[:, None], day[m], B=150)
    fg = fit(demean(np.log(span[m]), g) - demean(np.log(risk[m]), g), xv[:, None], day[m], B=150)
    fs = fit(demean(np.log(span[m]), g), xv[:, None], day[m], B=150)
    z3[nm] = dict(risk=fr, span=fs, gap=fg, floor_share=float((risk[m] <= FL + 1e-9).mean()))
    P(f"| {nm} | {int(m.sum()):,} | {float((risk[m]<=FL+1e-9).mean()):.3f} | {fr['e']:+.3f} | "
      f"{fs['e']:+.3f} | **{fg['e']:+.3f}** | [{fg['lo']:+.3f},{fg['hi']:+.3f}] |")
P("")

P("## Z4. counter-check: price tercile (the floor's exposure) vs calendar")
P("")
P("| cut | n | median price | floor share | e[risk] FE | **gap** | 95% CI |")
P("|---|---|---|---|---|---|---|")
z4 = {}
pq = np.quantile(price[base], [1 / 3, 2 / 3])
for nm, sel in (("price tercile 1 (lowest)", price <= pq[0]),
                ("price tercile 2", (price > pq[0]) & (price <= pq[1])),
                ("price tercile 3 (highest)", price > pq[1])):
    m = base & sel
    g = cell[m]; xv = demean(np.log(V[m]), g)
    fr = fit(demean(np.log(risk[m]), g), xv[:, None], day[m], B=150)
    fg = fit(demean(np.log(span[m]), g) - demean(np.log(risk[m]), g), xv[:, None], day[m], B=150)
    z4[nm] = dict(risk=fr, gap=fg, price=float(np.median(price[m])),
                  floor_share=float((risk[m] <= FL + 1e-9).mean()), n=int(m.sum()))
    P(f"| {nm} | {int(m.sum()):,} | {np.median(price[m]):,.0f} | {float((risk[m]<=FL+1e-9).mean()):.3f} | "
      f"{fr['e']:+.3f} | **{fg['e']:+.3f}** | [{fg['lo']:+.3f},{fg['hi']:+.3f}] |")
P("")
P("## Grading of Z1-Z4")
P("")
gz = {"Z1 floor share tracks 1/price": bool(stats.spearmanr(shares, [1.0 / rows[y]["price"] for y in yrs])[0] >= 0.5),
      "Z2 Spearman(floor share, gap) >= +0.50": bool(rho >= 0.50),
      "Z3 gap <= +0.10 in lowest-floor years": bool(z3["lowest-third floor years"]["gap"]["e"] <= 0.10),
      "Z4 gap falls monotonically across price terciles": bool(
          z4["price tercile 1 (lowest)"]["gap"]["e"] > z4["price tercile 2"]["gap"]["e"] >
          z4["price tercile 3 (highest)"]["gap"]["e"])}
for k, v in gz.items():
    P(f"- {'HIT ' if v else 'MISS'}  {k}")
P("")
P(f"**c103c hit rate = {sum(gz.values())}/4**")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(byyear=rows, rho=float(rho), p=float(pv), z3=z3, z4=z4, grading=gz,
               runtime_s=round(time.time() - T0, 1)),
          open(os.path.join(D, "c103c_floor_mechanism.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c103c_floor_mechanism.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c103c_floor_mechanism.md / .json")
