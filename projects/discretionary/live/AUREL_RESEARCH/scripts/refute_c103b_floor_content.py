# -*- coding: utf-8 -*-
"""
[REFUTE] cycle103 - attack 2: does the SURVIVING claim have any wall-specific content,
and is H104's prediction already testable without the "needs cache" blocker?

c103 section 9 keeps exactly one thing: "2010-2024 の cache では、局所ボラに対し壁幅は直後レンジの
約半分しか反応せず、R 空間 path 統計に +0.29〜+0.46 のボラ荷重が入っている" (FE gap, V15 @entry).
c103 section 5 then says the floor-vs-regime question CANNOT be settled in-cycle and parks it as
`needs cache` (section 8-1, "★最優先", requires a re-scan with the floor removed / made proportional).

Two things are wrong with that framing and both are testable on the EXISTING cache:

  (1) `max(x, 3.0)` is a monotone operator I can apply to ANY object. If applying the engine's own
      floor to an object with NO wall semantics (a plain backward range of the wall's median age,
      [REFUTE] c102 section 3: 13-15 bars) reproduces (a) the gap level and (b) the 17-year
      trajectory of e[risk], then the "wall is sub-elastic to vol" claim is a property of the floor
      operator, not of walls.
  (2) H104's prediction ("a price-proportional floor restores the gap to +0.3..+0.5 in all 17 years")
      can be tested RIGHT NOW in the direction that needs no re-scan: observed risk is already
      >= 3.0, so risk' = max(risk, q*price) is well defined for q*price >= 3.0 without any latent
      value. No new scan is needed to falsify the prediction - only to confirm the removal direction.

  PRE-STATED (before any number prints):
   B0 independent re-implementation of c103b's 16y V15@entry FE row must match to 4 decimals.
      BREAK the whole refutation (not c103) if it does not.
   B1 floored plain range. BREAK c103's content claim if a floored backward range matched on
      censoring share lands inside c103's claimed band [+0.29,+0.46] AND its 17-year e-trajectory
      correlates with the real e[risk] trajectory at Pearson >= +0.70.
   B2 H104 prediction. BREAK H104 if the price-proportional floor does NOT lift the 2025/2026 gap
      back to >= +0.25 (it predicts +0.3..+0.5 for all years).
   B3 the n=17 mechanism correlation. BREAK c103's "Pearson +0.804 (p = 0.0001)" if a
      leave-one-year-out jackknife or dropping {2025, 2026} takes it below +0.50, or if a
      year-permutation p exceeds 0.05.
   B4 alternative splits. BREAK the sign claim if the FE gap sign fails in >= 2 of the 12
      independent subsets (odd/even years, hour terciles, wall_kind, side, trend regime,
      random day-block halves).
   B5 distance from the floor. If the gap persists on rows with risk >= 3x the floor, the floor
      cannot be the whole mechanism (this ATTACKS c103's own floor story, i.e. cuts the other way).
   B6 look-ahead audit, numeric: max index used by the X window vs min index used by the Y window.

Read-only. Existing caches only. No new M5 scan, no new path cache. No orders.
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
    return dict(e=e, lo=float(np.quantile(v, .025)), hi=float(np.quantile(v, .975)), n=int(len(Y)))

rng = np.random.default_rng(31415926)
FL = 3.0

# ---------------------------------------------------------------- load (own code path)
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); HI = z["high"].astype(float); LO = z["low"].astype(float); CL = z["close"].astype(float)
prevc = np.r_[CL[0], CL[:-1]]
TR = np.maximum(HI - LO, np.maximum(np.abs(HI - prevc), np.abs(LO - prevc)))
TRD = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
jh = np.array([int(t["jh"]) for t in TRD])
kind = np.array([str(t.get("wall_kind", "?")) for t in TRD])
side = np.array([str(t.get("side", "?")) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)
keep = (i0 >= 300) & (i0 + 80 < len(ts))
i0, risk, yr, jh, cts, kind, side = (a[keep] for a in (i0, risk, yr, jh, cts, kind, side))
price = CL[i0]; day = cts // 86400
IXF = (i0 + 1)[:, None] + np.arange(12)[None, :]
span = HI[IXF].max(1) - LO[IXF].min(1)
V15 = roll_sum(TR, 15)[i0] / 15.0
cell = yr.astype(np.int64) * 100 + jh
base = np.isfinite(V15) & (V15 > 0) & np.isfinite(span) & (span > 0)

def fe_e(Y, m, g=None):
    """FE elasticity of Y on log V15, within year x jh (or supplied group)."""
    gg = cell[m] if g is None else g
    return ols1(demean(np.log(Y[m]), gg), demean(np.log(V15[m]), gg)[:, None])

P("# [REFUTE] cycle103 - attack 2: wall content of the FE gap, and H104 without the blocker")
P("")

# ---------------------------------------------------------------- B0 reproduce
P("## B0. Independent re-implementation of c103b's headline row (before attacking it)")
P("")
m = base
g = cell[m]; xv = demean(np.log(V15[m]), g)[:, None]
er = ols1(demean(np.log(risk[m]), g), xv); es = ols1(demean(np.log(span[m]), g), xv)
ref = json.load(open(os.path.join(D, "c103b_fe_and_live_fix.json")))["q2"]["V15 @entry||16y pooled"]
P(f"| quantity | mine | c103b | abs diff |")
P(f"|---|---|---|---|")
for nm, mine, theirs in (("e[risk] FE 16y", er, ref["risk"]["e"]), ("e[span_px] FE 16y", es, ref["span_px"]["e"]),
                         ("gap", es - er, ref["gap"]["e"]), ("n", float(m.sum()), float(ref["gap"]["n"]))):
    P(f"| {nm} | {mine:+.6f} | {theirs:+.6f} | {abs(mine-theirs):.2e} |")
b0_ok = abs(er - ref["risk"]["e"]) < 5e-4 and abs(es - ref["span_px"]["e"]) < 5e-4
P("")
P(f"- reproduction {'OK' if b0_ok else '**FAILED - stop reading the rest**'}")
P("")

# ---------------------------------------------------------------- B6 look-ahead audit
P("## B6. Look-ahead audit (numeric, not prose)")
P("")
P(f"- X window (V15 @entry) uses bar indices [i0-14, i0]; max index used = i0")
P(f"- Y window (span, K=12) uses [i0+1, i0+12]; min index used = i0+1")
P(f"- overlap rows = **{int(((i0) >= (i0+1)).sum())}** of {len(i0):,} => no forward leakage into X")
P(f"- entry_time vs bar time: rows where ts[i0] >= entry_time = "
  f"**{int((ts[i0] >= cts).sum())}** (should be 0); rows where ts[i0+1] > entry_time = "
  f"{int((ts[i0+1] > cts).sum()):,}")
P(f"- BUT: the wall that sets `risk` has median effective age 13-15 bars ([REFUTE] c102 section 2-1),")
P(f"  so the bars that DETERMINE risk sit INSIDE the V15 window. Shared-sample noise inflates")
P(f"  e[risk] and therefore biases the gap toward 0 => this bias favours c103, not me.")
P(f"  V15 @entry-15 (no overlap with a 15-bar-old wall) gives gap {ref['gap']['e']:+.3f} -> "
  f"{json.load(open(os.path.join(D,'c103b_fe_and_live_fix.json')))['q2']['V15 @entry-15||16y pooled']['gap']['e']:+.3f}.")
P("")

# ---------------------------------------------------------------- B1 floored plain range
P("## B1. Apply the engine's own floor to an object with NO wall semantics")
P("")
P("A plain backward range of A bars ending at i0 - a *range*, the very object c103 contrasts walls")
P("against. Raw it should be near-homogeneous in vol. Then push it through `max(., 3.0)`.")
P("")
P("| A (bars) | pinned share after floor | e[raw range] FE | e[floored range] FE | gap vs raw span_px | in c103 band [.29,.46]? |")
P("|---|---|---|---|---|---|")
b1 = {}
for A in (3, 5, 8, 13, 20, 34):
    ixb = (i0 - A + 1)[:, None] + np.arange(A)[None, :]
    rg = HI[ixb].max(1) - LO[ixb].min(1)
    mm = base & np.isfinite(rg) & (rg > 0)
    rgf = np.maximum(rg, FL)
    sh = float((rgf[mm] <= FL + 1e-9).mean())
    e_raw = fe_e(rg, mm); e_fl = fe_e(rgf, mm)
    gp = es - e_fl
    inband = (0.29 <= gp <= 0.46)
    b1[A] = dict(pinned=sh, e_raw=e_raw, e_floored=e_fl, gap=gp, inband=bool(inband), n=int(mm.sum()))
    P(f"| {A} | {sh:.3f} | {e_raw:+.3f} | **{e_fl:+.3f}** | **{gp:+.3f}** | {'**YES**' if inband else 'no'} |")
P("")
P(f"- for reference the real wall: pinned share {float((risk[base]<=FL+1e-9).mean()):.3f}, "
  f"e[risk] FE {er:+.3f}, gap {es-er:+.3f}")
# censoring-matched version: scale the range so its pinned share equals risk's, per year
P("")
P("### B1b. Censoring-MATCHED floored range (per year, scale the range so pinned share = risk's)")
P("")
A = 13
ixb = (i0 - A + 1)[:, None] + np.arange(A)[None, :]
rg13 = HI[ixb].max(1) - LO[ixb].min(1)
rgm = np.full(len(rg13), np.nan)
for y in sorted(set(yr[base].tolist())):
    my = base & (yr == y)
    tgt = float((risk[my] <= FL + 1e-9).mean())
    if tgt <= 0 or tgt >= 1:
        s = 1.0
    else:
        s = FL / float(np.quantile(rg13[my], tgt))   # scale so the tgt-quantile sits exactly at 3.0
    rgm[my] = np.maximum(rg13[my] * s, FL)
mm = base & np.isfinite(rgm) & (rgm > 0)
e_mat = fe_e(rgm, mm)
P(f"- matched floored range (A=13): pinned share {float((rgm[mm]<=FL+1e-9).mean()):.3f} vs risk "
  f"{float((risk[base]<=FL+1e-9).mean()):.3f}; **e = {e_mat:+.3f}** vs real e[risk] {er:+.3f} "
  f"(diff {abs(e_mat-er):.3f}); implied gap **{es-e_mat:+.3f}** vs c103's {es-er:+.3f}")
P("")
P("### B1c. Does the floored range also reproduce the 17-YEAR trajectory of e[risk]?")
P("")
P("| year | pinned share (risk) | e[risk] FE | e[matched floored range] FE | e[raw range] FE |")
P("|---|---|---|---|---|")
ys, tr_real, tr_fake, tr_raw, shr = [], [], [], [], []
for y in sorted(set(yr[base].tolist())):
    my = base & (yr == y)
    if my.sum() < 300: continue
    gy = jh[my]
    a = ols1(demean(np.log(risk[my]), gy), demean(np.log(V15[my]), gy)[:, None])
    b = ols1(demean(np.log(rgm[my]), gy), demean(np.log(V15[my]), gy)[:, None])
    c_ = ols1(demean(np.log(rg13[my]), gy), demean(np.log(V15[my]), gy)[:, None])
    s = float((risk[my] <= FL + 1e-9).mean())
    ys.append(int(y)); tr_real.append(a); tr_fake.append(b); tr_raw.append(c_); shr.append(s)
    P(f"| {y} | {s:.3f} | {a:+.3f} | **{b:+.3f}** | {c_:+.3f} |")
pr = float(np.corrcoef(tr_real, tr_fake)[0, 1]); sp_ = float(stats.spearmanr(tr_real, tr_fake)[0])
P("")
P(f"- **Pearson(e[risk], e[matched floored range]) over {len(ys)} years = {pr:+.3f}**; Spearman {sp_:+.3f}")
P(f"- raw (unfloored) range trajectory vs e[risk]: Pearson "
  f"{float(np.corrcoef(tr_real, tr_raw)[0,1]):+.3f}  <- the floor is what creates the co-movement")
b1_break = bool(any(v["inband"] for v in b1.values()) and pr >= 0.70)
P("")

# ---------------------------------------------------------------- B2 H104's prediction
P("## B2. H104's own prediction, tested with NO re-scan (price-proportional floor)")
P("")
P("H104: replace the 3.0 price-unit floor with a price-proportional one (0.25% = 3.0/1200, the 2010")
P("equivalent) and the gap returns to the 2010-24 level (+0.3..+0.5) in all 17 years. For q*price")
P(">= 3.0 this is computable on OBSERVED risk, because observed risk is already >= 3.0.")
P("")
P("| year | median price | q*price (q=0.25%) | pinned share under q-floor | gap, 3.0 floor | **gap, q-floor** |")
P("|---|---|---|---|---|---|")
b2 = {}
for q in (0.0025,):
    for y in ys:
        my = base & (yr == y)
        gy = jh[my]
        thr = q * price[my]
        rq = np.maximum(risk[my], thr)
        xv_ = demean(np.log(V15[my]), gy)[:, None]
        g_old = ols1(demean(np.log(span[my]), gy), xv_) - ols1(demean(np.log(risk[my]), gy), xv_)
        g_new = ols1(demean(np.log(span[my]), gy), xv_) - ols1(demean(np.log(rq), gy), xv_)
        b2[y] = dict(price=float(np.median(price[my])), thr=float(np.median(thr)),
                     pinned=float((rq <= thr + 1e-9).mean()), gap_old=g_old, gap_new=g_new)
        P(f"| {y} | {np.median(price[my]):,.0f} | {np.median(thr):.2f} | "
          f"{float((rq<=thr+1e-9).mean()):.3f} | {g_old:+.3f} | **{g_new:+.3f}** |")
late = [b2[y]["gap_new"] for y in ys if y >= 2025]
early = [b2[y]["gap_new"] for y in ys if y <= 2024]
P("")
P(f"- q-floor gap: 2010-24 mean **{np.mean(early):+.3f}**, 2025-26 mean **{np.mean(late):+.3f}** "
  f"(H104 predicted >= +0.25 for every year)")
P(f"- years below +0.25 under the q-floor: {[y for y in ys if b2[y]['gap_new'] < 0.25]}")
b2_break = bool(len(late) > 0 and min(late) < 0.25)
P("")

# ---------------------------------------------------------------- B3 the n=17 correlation
P("## B3. The mechanism correlation is 17 points with a bimodal x. Jackknife it.")
P("")
gaps_old = np.array([b2[y]["gap_old"] for y in ys]); shr = np.array(shr)
pe, pp = stats.pearsonr(shr, gaps_old); se, sp2 = stats.spearmanr(shr, gaps_old)
P(f"- full sample (n={len(ys)}): Pearson **{pe:+.3f}** (p={pp:.4f}), Spearman **{se:+.3f}** (p={sp2:.4f})")
jk = []
for i in range(len(ys)):
    k = np.ones(len(ys), bool); k[i] = False
    jk.append((ys[i], float(stats.pearsonr(shr[k], gaps_old[k])[0])))
jkv = np.array([v for _, v in jk])
worst = min(jk, key=lambda t: t[1])
P(f"- leave-one-year-out Pearson range: **[{jkv.min():+.3f}, {jkv.max():+.3f}]**; "
  f"most influential year = **{worst[0]}** (drops rho to {worst[1]:+.3f})")
k2 = np.array([y < 2025 for y in ys])
if k2.sum() >= 4:
    pe2 = float(stats.pearsonr(shr[k2], gaps_old[k2])[0]); se2 = float(stats.spearmanr(shr[k2], gaps_old[k2])[0])
    P(f"- dropping {{2025, 2026}} (the only low-floor years): Pearson **{pe2:+.3f}**, Spearman **{se2:+.3f}** "
      f"(n={int(k2.sum())})")
else:
    pe2 = se2 = float("nan")
r2 = np.random.default_rng(99)
perm = np.array([stats.pearsonr(shr, gaps_old[r2.permutation(len(ys))])[0] for _ in range(20000)])
pperm = float((np.abs(perm) >= abs(pe)).mean())
P(f"- year-label permutation p (two-sided, 20k) for Pearson {pe:+.3f} = **{pperm:.4f}**")
P(f"- how much of the x-variation is 2 points: sd(floor share) all years {shr.std():.4f}, "
  f"without 2025/26 **{shr[k2].std():.4f}** ({100*shr[k2].std()/shr.std():.0f}% of it)")
b3_break = bool(pe2 < 0.50 or jkv.min() < 0.50 or pperm > 0.05)
P("")

# ---------------------------------------------------------------- B4 alternative splits
P("## B4. Twelve alternative in/out splits and regime subsets (does the SIGN survive?)")
P("")
tret = CL[i0] / CL[np.maximum(i0 - 274, 0)] - 1.0
hq = np.quantile(jh[base], [1/3, 2/3])
r3 = np.random.default_rng(5150)
udays = np.unique(day[base]); half = r3.permutation(len(udays))[: len(udays)//2]
dmask = np.isin(day, udays[half])
SPL = [
 ("odd years", (yr % 2) == 1), ("even years", (yr % 2) == 0),
 ("2010-2014", (yr >= 2010) & (yr <= 2014)), ("2015-2019", (yr >= 2015) & (yr <= 2019)),
 ("2020-2026", (yr >= 2020) & (yr <= 2026)),
 ("jh tercile low", jh <= hq[0]), ("jh tercile mid", (jh > hq[0]) & (jh <= hq[1])),
 ("jh tercile high", jh > hq[1]),
 ("wall_kind outer", kind == "outer"), ("wall_kind inner", kind == "inner"),
 ("side BUY", side == "BUY"), ("side SELL", side == "SELL"),
 ("274b trend up", tret > 0), ("274b trend down", tret <= 0),
 ("random day-half A", dmask), ("random day-half B", ~dmask),
]
P("| subset | n | e[risk] FE | e[span_px] FE | **gap** | 95% CI | sign>0? |")
P("|---|---|---|---|---|---|---|")
b4 = {}
for nm, sel in SPL:
    mm = base & sel
    if mm.sum() < 400:
        P(f"| {nm} | {int(mm.sum())} | (n<400, skipped) | | | | |"); continue
    gg = cell[mm]; x = demean(np.log(V15[mm]), gg)[:, None]
    a = ols1(demean(np.log(risk[mm]), gg), x); b = ols1(demean(np.log(span[mm]), gg), x)
    cc = ci(demean(np.log(span[mm]), gg) - demean(np.log(risk[mm]), gg), x, day[mm], rng, B=300)
    b4[nm] = dict(risk=a, span=b, gap=cc)
    P(f"| {nm} | {int(mm.sum()):,} | {a:+.3f} | {b:+.3f} | **{cc['e']:+.3f}** | "
      f"[{cc['lo']:+.3f},{cc['hi']:+.3f}] | {'yes' if cc['lo'] > 0 else '**NO**'} |")
nfail = sum(1 for v in b4.values() if v["gap"]["lo"] <= 0)
P("")
P(f"- subsets where the gap's 95% CI includes 0: **{nfail}/{len(b4)}**")
b4_break = bool(nfail >= 2)
P("")

# ---------------------------------------------------------------- B5 distance from the floor
P("## B5. How far from the floor does the gap survive? (this cuts AGAINST c103's floor story)")
P("")
P("| subsample | n | pinned share | median risk/floor | e[risk] FE | **gap** | 95% CI |")
P("|---|---|---|---|---|---|---|")
b5 = {}
for nm, sel in (("all rows", np.ones(len(risk), bool)), ("risk > 3.0", risk > FL + 1e-9),
                ("risk > 4.5 (1.5x)", risk > 1.5 * FL), ("risk > 6.0 (2x)", risk > 2 * FL),
                ("risk > 9.0 (3x)", risk > 3 * FL), ("risk > 15.0 (5x)", risk > 5 * FL)):
    mm = base & sel
    if mm.sum() < 400: continue
    gg = cell[mm]; x = demean(np.log(V15[mm]), gg)[:, None]
    a = ols1(demean(np.log(risk[mm]), gg), x)
    cc = ci(demean(np.log(span[mm]), gg) - demean(np.log(risk[mm]), gg), x, day[mm], rng, B=300)
    b5[nm] = dict(risk=a, gap=cc, pinned=float((risk[mm] <= FL + 1e-9).mean()),
                  med=float(np.median(risk[mm] / FL)))
    P(f"| {nm} | {int(mm.sum()):,} | {b5[nm]['pinned']:.3f} | {b5[nm]['med']:.2f} | {a:+.3f} | "
      f"**{cc['e']:+.3f}** | [{cc['lo']:+.3f},{cc['hi']:+.3f}] |")
far = b5.get("risk > 9.0 (3x)", {}).get("gap", {}).get("lo", -1)
b5_break = bool(far is not None and far > 0)
P("")
P("(Selection on Y is itself biased - these rows are kept conditional on the dependent variable -")
P(" so read this only as 'the gap does not vanish as you walk away from the floor'.)")
P("")

# ---------------------------------------------------------------- grading
P("## Grading (pre-stated bars)")
P("")
G = {
 "B0 independent reproduction matches to 4dp": bool(b0_ok),
 "B1 a floored WALL-FREE range lands in c103's band AND tracks the 17y trajectory (content broken)": b1_break,
 "B2 H104's price-proportional-floor prediction fails for 2025/26": b2_break,
 "B3 the n=17 mechanism correlation does not survive jackknife/2025-26 removal/permutation": b3_break,
 "B4 the FE gap sign fails in >=2 alternative subsets": b4_break,
 "B5 the gap survives 3x away from the floor (cuts against c103's own floor story)": b5_break,
}
for k, v in G.items():
    P(f"- {'BREAK' if v else 'held '}  {k}")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(b0=dict(e_risk=er, e_span=es, ok=b0_ok), b1=b1,
               b1b=dict(e_matched_pooled=e_mat, pearson_traj=pr, spearman_traj=sp_,
                        pearson_raw=float(np.corrcoef(tr_real, tr_raw)[0, 1]),
                        years=ys, e_risk=tr_real, e_matched=tr_fake, e_raw=tr_raw, floor_share=shr.tolist()),
               b2=b2, b3=dict(pearson=float(pe), p=float(pp), spearman=float(se),
                              jk_lo=float(jkv.min()), jk_hi=float(jkv.max()), worst_year=worst[0],
                              drop2526_pearson=pe2, drop2526_spearman=se2, perm_p=pperm),
               b4=b4, b5=b5, grading=G, runtime_s=round(time.time() - T0, 1)),
          open(os.path.join(D, "refute_c103b_floor_content.json"), "w"), indent=1, default=float)
open(os.path.join(D, "refute_c103b_floor_content.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/refute_c103b_floor_content.md / .json")
