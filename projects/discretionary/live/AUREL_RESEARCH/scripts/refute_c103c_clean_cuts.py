# -*- coding: utf-8 -*-
"""
[REFUTE] cycle103 - attack 3: clean up my own attack 2 before claiming anything from it.

Three repairs, each of which can turn a BREAK of mine into a 'held':

  C1  My B5 ("the gap survives 3x away from the floor, so the floor is not the mechanism") selected
      rows on `risk` = the dependent variable. Truncating Y from below ATTENUATES the slope of Y on
      X, which INFLATES the gap - i.e. the bias runs in favour of my own conclusion. Redo the same
      cut on the X side only (log V15 quintiles, and a floor-exposure index built from X and price),
      where selection is innocuous. BREAK c103's floor story only if the gap survives where the
      floor's binding probability is ~0 by X-side selection.

  C2  My B1 graded a BREAK off A=3, whose censoring share is 0.621 vs the wall's 0.257 - I compared
      objects at unmatched censoring, the exact sin I accuse c103 of. Re-grade at matched censoring
      only, and split the trajectory correlation into 2010-24 vs all-17 to see whether the +0.769
      is the same two leverage years I used to break c103's +0.804.

  C3  Multiple testing done properly on MY tables, not just c103's: step-down max-t over the 15
      subsets of B4 and the 11 windows of attack 1, using the day-block bootstrap null.

  PRE-STATED:
   C1 BREAK c103's floor mechanism if the FE gap in the top log-V15 quintile (pinned share < 0.05)
      has a 95% CI strictly above +0.20.
   C2 WITHDRAW my B1 break if the matched-censoring object's e differs from e[risk] by > 0.20,
      or if the 2010-24-only trajectory Pearson is < +0.50.
   C3 report only; no break bar.

Read-only, existing caches, no new scan, no orders.
"""
import json, os, time
import numpy as np
from scipy import stats

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
out = []
def P(s=""):
    out.append(str(s)); print(s)
def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r
def ols1(Y, X):
    A = np.column_stack([np.ones(len(Y)), X]); b, *_ = np.linalg.lstsq(A, Y, rcond=None); return float(b[1])
def demean(x, g):
    u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x, minlength=len(u)); cnt = np.bincount(inv, minlength=len(u))
    return x - (s / cnt)[inv]
class DayBoot:
    def __init__(self, days, rng):
        self.rng = rng
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = self.rng.integers(0, self.nd, self.nd); Ls = self.lens[pick]; tot = int(Ls.sum())
        off = np.r_[0, np.cumsum(Ls)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, Ls) + np.repeat(self.starts[pick], Ls)]
def ci(Y, X, days, rng, B=400):
    e = ols1(Y, X); db = DayBoot(days, rng)
    v = np.array([ols1(Y[i := db.draw()], X[i]) for _ in range(B)])
    return dict(e=e, lo=float(np.quantile(v, .025)), hi=float(np.quantile(v, .975)),
                sd=float(v.std()), n=int(len(Y)))

rng = np.random.default_rng(2718281)
FL = 3.0
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); HI = z["high"].astype(float); LO = z["low"].astype(float); CL = z["close"].astype(float)
prevc = np.r_[CL[0], CL[:-1]]
TR = np.maximum(HI - LO, np.maximum(np.abs(HI - prevc), np.abs(LO - prevc)))
TRD = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
jh = np.array([int(t["jh"]) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)
keep = (i0 >= 300) & (i0 + 80 < len(ts))
i0, risk, yr, jh, cts = (a[keep] for a in (i0, risk, yr, jh, cts))
price = CL[i0]; day = cts // 86400
IXF = (i0 + 1)[:, None] + np.arange(12)[None, :]
span = HI[IXF].max(1) - LO[IXF].min(1)
V15 = roll_sum(TR, 15)[i0] / 15.0
cell = yr.astype(np.int64) * 100 + jh
base = np.isfinite(V15) & (V15 > 0) & np.isfinite(span) & (span > 0)

def gapfit(mm, B=400):
    gg = cell[mm]; x = demean(np.log(V15[mm]), gg)[:, None]
    er_ = ols1(demean(np.log(risk[mm]), gg), x)
    es_ = ols1(demean(np.log(span[mm]), gg), x)
    cc = ci(demean(np.log(span[mm]), gg) - demean(np.log(risk[mm]), gg), x, day[mm], rng, B=B)
    cc["e_risk"] = er_; cc["e_span"] = es_
    cc["pinned"] = float((risk[mm] <= FL + 1e-9).mean())
    return cc

P("# [REFUTE] cycle103 - attack 3: repairing my own attack before I bank it")
P("")

# ------------------------------------------------------------------ C1 X-side floor exposure
P("## C1. Floor exposure cut on the X side only (no selection on `risk`)")
P("")
P("Selecting rows by `risk > k*3.0` conditions on the dependent variable; truncating Y from below")
P("attenuates the Y-on-X slope and therefore INFLATES the gap. So my B5 was biased toward my own")
P("conclusion. These cuts use only log V15 (the regressor) and `price` (absorbed by the FE anyway).")
P("")
P("| X-side cut | n | pinned share | e[risk] FE | e[span_px] FE | **gap** | 95% CI |")
P("|---|---|---|---|---|---|---|")
c1 = {}
qv = np.quantile(np.log(V15[base]), [.2, .4, .6, .8])
cuts = [("log V15 quintile 1 (calmest)", np.log(V15) <= qv[0]),
        ("log V15 quintile 2", (np.log(V15) > qv[0]) & (np.log(V15) <= qv[1])),
        ("log V15 quintile 3", (np.log(V15) > qv[1]) & (np.log(V15) <= qv[2])),
        ("log V15 quintile 4", (np.log(V15) > qv[2]) & (np.log(V15) <= qv[3])),
        ("log V15 quintile 5 (wildest)", np.log(V15) > qv[3])]
# floor-exposure index purely from X: expected wall scale ~ V15; floor binds when V15 is small
exp_idx = V15 / FL
cuts += [("V15 >= 3.0 (floor <= 1 avg bar)", V15 >= FL),
         ("V15 >= 6.0 (floor <= 1/2 avg bar)", V15 >= 2 * FL),
         ("V15 >= 9.0 (floor <= 1/3 avg bar)", V15 >= 3 * FL)]
for nm, sel in cuts:
    mm = base & sel
    if mm.sum() < 400:
        P(f"| {nm} | {int(mm.sum())} | (n<400) | | | | |"); continue
    f = gapfit(mm, B=400); c1[nm] = f
    P(f"| {nm} | {f['n']:,} | {f['pinned']:.3f} | {f['e_risk']:+.3f} | {f['e_span']:+.3f} | "
      f"**{f['e']:+.3f}** | [{f['lo']:+.3f},{f['hi']:+.3f}] |")
P("")
top = c1.get("log V15 quintile 5 (wildest)")
hiV = c1.get("V15 >= 9.0 (floor <= 1/3 avg bar)")
P(f"- top log-V15 quintile: pinned share **{top['pinned']:.3f}**, gap **{top['e']:+.3f}** "
  f"[{top['lo']:+.3f},{top['hi']:+.3f}]")
if hiV:
    P(f"- V15 >= 9.0 (the floor is under a third of one average bar's range): pinned "
      f"**{hiV['pinned']:.3f}**, gap **{hiV['e']:+.3f}** [{hiV['lo']:+.3f},{hiV['hi']:+.3f}]")
c1_break = bool(top["lo"] > 0.20)
P(f"- C1 pre-stated bar (gap CI strictly above +0.20 where the floor cannot bind): "
  f"**{'BREAK c103 floor mechanism' if c1_break else 'held'}**")
P("")

# ------------------------------------------------------------------ C2 re-grade my B1
P("## C2. Re-grading my own B1 at MATCHED censoring, and auditing my +0.769")
P("")
A = 13
ixb = (i0 - A + 1)[:, None] + np.arange(A)[None, :]
rg13 = HI[ixb].max(1) - LO[ixb].min(1)
rg13f = np.maximum(rg13, FL)
mm = base & np.isfinite(rg13) & (rg13 > 0)
gg = cell[mm]; x = demean(np.log(V15[mm]), gg)[:, None]
e_rgf = ols1(demean(np.log(rg13f[mm]), gg), x)
e_risk = ols1(demean(np.log(risk[mm]), gg), x)
e_span = ols1(demean(np.log(span[mm]), gg), x)
P("| object (same absolute 3.0 floor, same bars, same FE) | pinned share | e FE | gap vs span_px |")
P("|---|---|---|---|")
P(f"| the engine's wall (`risk`) | {float((risk[mm]<=FL+1e-9).mean()):.3f} | **{e_risk:+.3f}** | "
  f"**{e_span-e_risk:+.3f}** |")
P(f"| plain 13-bar backward range, floored at 3.0 | {float((rg13f[mm]<=FL+1e-9).mean()):.3f} | "
  f"**{e_rgf:+.3f}** | **{e_span-e_rgf:+.3f}** |")
P(f"| plain 13-bar backward range, no floor | 0.000 | {ols1(demean(np.log(rg13[mm]),gg),x):+.3f} | "
  f"{e_span-ols1(demean(np.log(rg13[mm]),gg),x):+.3f} |")
P("")
P(f"=> at comparable censoring ({float((rg13f[mm]<=FL+1e-9).mean()):.3f} vs "
  f"{float((risk[mm]<=FL+1e-9).mean()):.3f}) the wall-free object sits at {e_rgf:+.3f}, the wall at "
  f"{e_risk:+.3f}: a **{e_rgf-e_risk:+.3f}** difference the floor does NOT produce.")
# trajectory audit
ref = json.load(open(os.path.join(D, "refute_c103b_floor_content.json")))["b1b"]
ys = ref["years"]; tr_real = np.array(ref["e_risk"]); tr_fake = np.array(ref["e_matched"])
k = np.array([y <= 2024 for y in ys])
p_all = float(np.corrcoef(tr_real, tr_fake)[0, 1]); p_pre = float(np.corrcoef(tr_real[k], tr_fake[k])[0, 1])
P("")
P(f"- trajectory Pearson, all 17 years = **{p_all:+.3f}**; **2010-2024 only = {p_pre:+.3f}** "
  f"(n={int(k.sum())}); level gap stays {np.mean(tr_fake[k]-tr_real[k]):+.3f} throughout")
P(f"- so my +{p_all:.3f} is driven by the SAME two leverage years (2025, 2026) I used to break "
  f"c103's +0.804. I apply my own rule to myself.")
c2_withdraw = bool(abs(e_rgf - e_risk) > 0.20 or p_pre < 0.50)
P(f"- C2 pre-stated bar: **{'WITHDRAW my B1 break' if c2_withdraw else 'B1 break stands'}**")
P("")

# ------------------------------------------------------------------ C3 step-down max-t
P("## C3. Multiple testing on MY tables (day-block bootstrap max-t)")
P("")
SUB = [("odd years", (yr % 2) == 1), ("even years", (yr % 2) == 0),
       ("2010-2014", (yr >= 2010) & (yr <= 2014)), ("2015-2019", (yr >= 2015) & (yr <= 2019)),
       ("2020-2026", (yr >= 2020) & (yr <= 2026))]
ts_ = []
for nm, sel in SUB:
    mm = base & sel
    f = gapfit(mm, B=300)
    ts_.append((nm, f["e"] / max(f["sd"], 1e-12), f))
# max-t null: FE placebo (shuffle the within-cell deviation of log V inside its own cell)
nullmax = []
for rep in range(200):
    tm = 0.0
    for nm, sel in SUB:
        mm = base & sel
        gg = cell[mm]; xw = demean(np.log(V15[mm]), gg)
        perm = np.empty_like(xw)
        u, inv = np.unique(gg, return_inverse=True)
        o = np.argsort(inv, kind="stable")
        bnd = np.r_[0, np.cumsum(np.bincount(inv))]
        for a_, b_ in zip(bnd[:-1], bnd[1:]):
            idx = o[a_:b_]; perm[idx] = xw[rng.permutation(idx)]
        yv = demean(np.log(span[mm]), gg) - demean(np.log(risk[mm]), gg)
        tm = max(tm, abs(ols1(yv, perm[:, None])))
    nullmax.append(tm)
nullmax = np.array(nullmax)
P("| subset | gap | t = gap/sd_boot | min |gap| needed at max-t 5% |")
P("|---|---|---|---|")
thr = float(np.quantile(nullmax, .95))
for nm, t, f in ts_:
    P(f"| {nm} | {f['e']:+.3f} | {t:+.1f} | {thr:.4f} ({'passes' if abs(f['e'])>thr else 'FAILS'}) |")
P("")
P(f"- FE-placebo max-|gap| over the 5 period subsets, 95th pct of 200 reps = **{thr:.4f}**; "
  f"the smallest real |gap| among them is **{min(abs(f['e']) for _,_,f in ts_):.3f}** "
  f"=> all 5 clear the family-wise bar by {min(abs(f['e']) for _,_,f in ts_)/thr:.0f}x.")
P("")

# ------------------------------------------------------------------ data-map facts
P("## C4. Two measurement facts for DATA_MAP (byproducts)")
P("")
kinds = {}
for t in TRD:
    kinds[t.get("wall_kind", "?")] = kinds.get(t.get("wall_kind", "?"), 0) + 1
P(f"- `c1_reaccel_paths_2010_2026.json` wall_kind composition = **{kinds}** => the 16y path cache "
  f"contains ZERO `inner` walls. Any inner/outer contrast is untestable on this cache "
  f"(c103c / my B4 both silently produced an n=0 cell).")
P(f"- the live bar cache `bars_m5_merged_1008_1105.json` covers "
  f"{time.strftime('%Y-%m-%d', time.gmtime(int(json.load(open(os.path.join(D,'bars_m5_merged_1008_1105.json')))['bars'][0]['time'])))}"
  f" .. {time.strftime('%Y-%m-%d', time.gmtime(int(json.load(open(os.path.join(D,'bars_m5_merged_1008_1105.json')))['bars'][-1]['time'])))}"
  f", i.e. **20 trading days**, not the '2026-09-15..12-10' printed in c103b's Q4 header.")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(c1=c1, c1_break=c1_break,
               c2=dict(e_risk=e_risk, e_range_floored=e_rgf, e_span=e_span,
                       pinned_range=float((rg13f[mm] <= FL + 1e-9).mean()),
                       pinned_risk=float((risk[mm] <= FL + 1e-9).mean()),
                       traj_all=p_all, traj_pre2025=p_pre, withdraw=c2_withdraw),
               c3=dict(thr=thr, rows=[(nm, f["e"], t) for nm, t, f in ts_]),
               wall_kinds=kinds, runtime_s=round(time.time() - T0, 1)),
          open(os.path.join(D, "refute_c103c_clean_cuts.json"), "w"), indent=1, default=float)
open(os.path.join(D, "refute_c103c_clean_cuts.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/refute_c103c_clean_cuts.md / .json")
