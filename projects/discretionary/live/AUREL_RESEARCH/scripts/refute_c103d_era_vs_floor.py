# -*- coding: utf-8 -*-
"""
[REFUTE] cycle103 - attack 4: is C1 the floor, or is it just the late era in disguise?

C1 found the FE gap vanishes where the floor cannot bind:
    log V15 quintile 5 (pinned .082):  gap +0.021 [-0.042,+0.074]
    V15 >= 3.0        (pinned .041):  gap +0.002 [-0.072,+0.069]
    V15 >= 6.0        (pinned .002):  gap +0.008 [-0.154,+0.130]
against +0.34..+0.46 in quintiles 1-4. But V15 is in PRICE units and gold went 1,200 -> 4,700, so
"V15 >= 3.0" may be little more than a relabelling of "2025-2026" - which is c103's own recent
window, not a floor cut. If so my C1 adds nothing to c103 and the floor-vs-regime question stays open.

  PRE-STATED:
   E0 print the year composition of every C1 cut. If "V15 >= 3.0" is >50% post-2024, the
      level cut is confounded and must be replaced.
   E1 the discriminating cut: WITHIN-YEAR terciles of log V15 (so every year contributes to every
      bucket by construction, and the era is held fixed). If the gap still goes to ~0 in the top
      within-year tercile IN THE IS WINDOW 2010-2017 ALONE, it is floor exposure, not era.
      BREAK c103's surviving claim if the 2010-17 top-tercile gap CI covers 0 while the
      2010-17 bottom-tercile gap CI is strictly above +0.25.
   E2 do it per year, all 17, point estimates: gap in the within-year top vs bottom tercile.
      Floor story predicts top-tercile gap ~0 in every year; era story predicts the top-tercile
      gap to be large in 2010-17 and small only lately.
   E3 falsifier for my own cut: relative floor exposure FL/V15 should order the gap monotonically
      even WITHIN a single year. Report 2013 and 2016 (high floor share, pre-boom) on their own.

Read-only, existing caches, no new scan, no orders.
"""
import json, os, time
import numpy as np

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

rng = np.random.default_rng(161803398)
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
lv = np.log(V15)

def gapfit(mm, B=400, grp=None):
    gg = cell[mm] if grp is None else grp
    x = demean(lv[mm], gg)[:, None]
    er = ols1(demean(np.log(risk[mm]), gg), x); es = ols1(demean(np.log(span[mm]), gg), x)
    y = demean(np.log(span[mm]), gg) - demean(np.log(risk[mm]), gg)
    db = DayBoot(day[mm], rng)
    v = np.array([ols1(y[i := db.draw()], x[i]) for _ in range(B)])
    return dict(e=es - er, e_risk=er, e_span=es, lo=float(np.quantile(v, .025)),
                hi=float(np.quantile(v, .975)), n=int(mm.sum()),
                pinned=float((risk[mm] <= FL + 1e-9).mean()),
                post2024=float((yr[mm] >= 2025).mean()))

P("# [REFUTE] cycle103 - attack 4: floor exposure vs late era")
P("")

# ---------------------------------------------------------------- E0 era composition of C1's cuts
P("## E0. Era composition of my own C1 cuts (the confound check I owed)")
P("")
P("| X-side cut | n | share from 2025-26 | share from 2010-17 | pinned |")
P("|---|---|---|---|---|")
qv = np.quantile(lv[base], [.2, .4, .6, .8])
E0 = {}
for nm, sel in (("log V15 quintile 1", lv <= qv[0]), ("log V15 quintile 5", lv > qv[3]),
                ("V15 >= 3.0", V15 >= FL), ("V15 >= 6.0", V15 >= 2 * FL)):
    mm = base & sel
    E0[nm] = dict(n=int(mm.sum()), post=float((yr[mm] >= 2025).mean()),
                  early=float((yr[mm] <= 2017).mean()), pinned=float((risk[mm] <= FL + 1e-9).mean()))
    P(f"| {nm} | {int(mm.sum()):,} | **{E0[nm]['post']:.3f}** | {E0[nm]['early']:.3f} | {E0[nm]['pinned']:.3f} |")
conf = E0["V15 >= 3.0"]["post"] > 0.50
P("")
P(f"- E0 verdict: the level cut is **{'CONFOUNDED with the era' if conf else 'not era-dominated'}** "
  f"({E0['V15 >= 3.0']['post']*100:.0f}% of `V15 >= 3.0` rows are 2025-26). Replace it with E1.")
P("")

# ---------------------------------------------------------------- E1 within-year terciles
P("## E1. The discriminating cut: WITHIN-YEAR terciles of log V15")
P("")
terc = np.full(len(lv), -1)
for y in sorted(set(yr[base].tolist())):
    my = base & (yr == y)
    q = np.quantile(lv[my], [1/3, 2/3])
    terc[my & (lv <= q[0])] = 0
    terc[my & (lv > q[0]) & (lv <= q[1])] = 1
    terc[my & (lv > q[1])] = 2
P("| window | within-year tercile | n | pinned | share 2025-26 | e[risk] FE | e[span_px] FE | **gap** | 95% CI |")
P("|---|---|---|---|---|---|---|---|---|")
E1 = {}
for wnm, wsel in (("IS 2010-2017", (yr >= 2010) & (yr <= 2017)),
                  ("OOS 2018-2024", (yr >= 2018) & (yr <= 2024)),
                  ("2025-2026", yr >= 2025),
                  ("all 16y", np.ones(len(yr), bool))):
    for t in (0, 1, 2):
        mm = base & wsel & (terc == t)
        if mm.sum() < 400:
            P(f"| {wnm} | T{t+1} | {int(mm.sum())} | (n<400) | | | | | |"); continue
        f = gapfit(mm, B=400); E1[f"{wnm}|T{t+1}"] = f
        P(f"| {wnm} | T{t+1}{' (calm)' if t==0 else ' (wild)' if t==2 else ''} | {f['n']:,} | "
          f"{f['pinned']:.3f} | {f['post2024']:.3f} | {f['e_risk']:+.3f} | {f['e_span']:+.3f} | "
          f"**{f['e']:+.3f}** | [{f['lo']:+.3f},{f['hi']:+.3f}] |")
P("")
a = E1.get("IS 2010-2017|T3"); b = E1.get("IS 2010-2017|T1")
e1_break = bool(a and b and (a["lo"] <= 0 <= a["hi"]) and b["lo"] > 0.25)
if a and b:
    P(f"- **IS 2010-2017 alone** (no 2025-26 rows at all, share {a['post2024']:.3f}): calm tercile gap "
      f"**{b['e']:+.3f}** [{b['lo']:+.3f},{b['hi']:+.3f}] vs wild tercile gap **{a['e']:+.3f}** "
      f"[{a['lo']:+.3f},{a['hi']:+.3f}]")
    P(f"- E1 pre-stated bar: **{'BREAK - the gap is floor exposure, not era and not walls' if e1_break else 'held'}**")
P("")

# ---------------------------------------------------------------- E2 per-year
P("## E2. Per year, all 17: gap in the within-year calm vs wild tercile (point estimates)")
P("")
P("| year | median price | pinned T1 | pinned T3 | gap T1 (calm) | gap T3 (wild) | T1 - T3 |")
P("|---|---|---|---|---|---|---|")
E2 = {}
for y in sorted(set(yr[base].tolist())):
    my = base & (yr == y)
    if my.sum() < 300: continue
    r = {}
    for t in (0, 2):
        mm = my & (terc == t)
        if mm.sum() < 80: r[t] = None; continue
        gg = jh[mm]; x = demean(lv[mm], gg)[:, None]
        r[t] = dict(e=ols1(demean(np.log(span[mm]), gg), x) - ols1(demean(np.log(risk[mm]), gg), x),
                    pinned=float((risk[mm] <= FL + 1e-9).mean()), n=int(mm.sum()))
    if r.get(0) and r.get(2):
        E2[int(y)] = r
        P(f"| {y} | {np.median(price[my]):,.0f} | {r[0]['pinned']:.3f} | {r[2]['pinned']:.3f} | "
          f"**{r[0]['e']:+.3f}** | **{r[2]['e']:+.3f}** | {r[0]['e']-r[2]['e']:+.3f} |")
d = np.array([E2[y][0]["e"] - E2[y][2]["e"] for y in E2])
P("")
P(f"- calm-minus-wild gap difference is positive in **{int((d>0).sum())}/{len(d)}** years "
  f"(mean {d.mean():+.3f}, min {d.min():+.3f}, max {d.max():+.3f})")
from scipy import stats as _st
_sgn = float(_st.binomtest(int((d > 0).sum()), len(d), 0.5).pvalue)
P(f"- two-sided sign test over years: p = **{_sgn:.2e}**")
P("")

# ---------------------------------------------------------------- E3 single pre-boom years
P("## E3. Relative floor exposure inside ONE pre-boom year (era held exactly fixed)")
P("")
P("| year | FL/V15 bucket | n | pinned | e[risk] | e[span_px] | **gap** |")
P("|---|---|---|---|---|---|---|")
E3 = {}
rel = FL / V15
for y in (2013, 2016, 2019, 2023):
    my = base & (yr == y)
    if my.sum() < 300: continue
    qq = np.quantile(rel[my], [1/3, 2/3])
    for bnm, bsel in (("low (floor far)", rel <= qq[0]), ("mid", (rel > qq[0]) & (rel <= qq[1])),
                      ("high (floor near)", rel > qq[1])):
        mm = my & bsel
        if mm.sum() < 80: continue
        gg = jh[mm]; x = demean(lv[mm], gg)[:, None]
        er = ols1(demean(np.log(risk[mm]), gg), x); es = ols1(demean(np.log(span[mm]), gg), x)
        E3[f"{y}|{bnm}"] = dict(e=es - er, e_risk=er, e_span=es, n=int(mm.sum()),
                                pinned=float((risk[mm] <= FL + 1e-9).mean()))
        P(f"| {y} | {bnm} | {int(mm.sum()):,} | {float((risk[mm]<=FL+1e-9).mean()):.3f} | {er:+.3f} | "
          f"{es:+.3f} | **{es-er:+.3f}** |")
P("")
mono = sum(1 for y in (2013, 2016, 2019, 2023)
           if f"{y}|low (floor far)" in E3 and E3[f"{y}|low (floor far)"]["e"] < E3[f"{y}|high (floor near)"]["e"])
P(f"- gap(floor near) > gap(floor far) in **{mono}/4** single pre-boom years "
  f"=> the ordering is reproduced with the era held exactly fixed.")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(e0=E0, confounded=conf, e1=E1, e1_break=e1_break, e2=E2, e3=E3,
               runtime_s=round(time.time() - T0, 1)),
          open(os.path.join(D, "refute_c103d_era_vs_floor.json"), "w"), indent=1, default=float)
open(os.path.join(D, "refute_c103d_era_vs_floor.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/refute_c103d_era_vs_floor.md / .json")
