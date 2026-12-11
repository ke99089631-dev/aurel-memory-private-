# -*- coding: utf-8 -*-
"""
refute_c102d - ATTACK 4, built on the fact that ATTACK 3 went AGAINST me.

refute_c102c measured the walls' recovered age: median 15 bars, p90 = 95 bars, 95.5% YOUNGER
than the 274-bar measurement window. So cycle102's registered counter ("the wall is older than
the window") is empirically dead and my ATTACK 2 (displacement) cannot explain the real wall.

But the SAME measurement kills the opposite way. A wall that is ~15 bars old is an object whose
whole information content comes from ~15 bars, while logphi is averaged over 274. cycle102's
counter-argument v1 (horizon mismatch) was tested at the WRONG scale: c102c/c102e only ever
compare an object and a decomposition of the SAME length, and c102e sweeps W for Y and X
TOGETHER. The spec that matters - SHORT object, LONG phi - is never run.

  PRE-STATED PREDICTIONS (committed before the numbers print):
   U1 hold X fixed at the 274-bar (A, phi) and shrink only the Y window (range over the last
      6/15/30/72/144/274 bars, all ending at entry-15 = no lookahead). The ratio must RISE
      monotonically with the Y window length, and at Y-length ~ the walls' actual age (6-30
      bars) it must land in the wall's 0.05-0.15 band. If so, an object of the SAME KIND
      (a range) reproduces the wall's number purely from being young -> cycle102's (5)
      "the dissociation is a property of the object, not the horizon" is broken.
   U2 give every setup a Y window of exactly ITS OWN recovered wall age; the ratio should
      match the wall's.
   U3 self-check against myself: the age I recovered is contaminated for the 25.8% of rows
      where risk is pinned at the 3.0 floor (there wall = entry +/- 3.0 is not the real wall).
      Re-measure the age distribution on uncensored rows only and report it.
   U4 identification audit (cycle102's own candidate 304): where does sd(log phi) = 0.68 in
      this sample actually come from? If it is all closure/weekend windows, then for low-phi
      rows the 274 bars span a dead stretch the 15-bar-old wall never saw - a phi-CORRELATED
      horizon mismatch. Re-run on phi >= 0.99 (no closure) and report sd(log phi) first.

Read-only, existing caches only. No new scan, no new path cache, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(1020914)
W, GAP, B = 288, 15, 200
L = W - GAP + 1
FLOOR = 3.0
BACK = 8640
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y)), X]); b, *_ = np.linalg.lstsq(A, Y, rcond=None); return b[1:]

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); Ls = self.lens[pick]; tot = int(Ls.sum())
        off = np.r_[0, np.cumsum(Ls)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, Ls) + np.repeat(self.starts[pick], Ls)]

def fit2(Y, X, days, B=B):
    b = ols(Y, X); db = DayBoot(days); vA, vP, vR = [], [], []
    for _ in range(B):
        idx = db.draw()
        try:
            bb = ols(Y[idx], X[idx]); vA.append(bb[0]); vP.append(bb[1]); vR.append(bb[1] / bb[0])
        except Exception: pass
    vA, vP, vR = map(np.array, (vA, vP, vR))
    return dict(bA=float(b[0]), bphi=float(b[1]), ratio=float(b[1] / b[0]),
                r_lo=float(np.quantile(vR, .025)), r_hi=float(np.quantile(vR, .975)),
                phi_lo=float(np.quantile(vP, .025)), phi_hi=float(np.quantile(vP, .975)))

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); hi = z["high"].astype(float); lo = z["low"].astype(float); c = z["close"].astype(float)
pc = np.empty_like(c); pc[0] = c[0]; pc[1:] = c[:-1]
tr = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
act = (tr > 0).astype(float)
S, N = roll_sum(tr, L), roll_sum(act, L)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
side = np.array([str(t["side"]) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)
keep = (i0 - GAP >= L) & (i0 > BACK + 5)
i0, risk, yr, side, cts = i0[keep], risk[keep], yr[keep], side[keep], cts[keep]
j = i0 - GAP
V = S[j] / L; PHI = N[j] / L; price = c[i0]
fin = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0)
i0, risk, yr, side, cts, V, PHI, price = (a[fin] for a in (i0, risk, yr, side, cts, V, PHI, price))
day = cts // 86400
LPH = np.log(PHI); LA = np.log(V) - LPH; LP = np.log(price)
X = np.column_stack([LA, LPH, LP])
Yw = np.log(risk / price)
cens = risk <= FLOOR + 1e-9
isbuy = side == "BUY"
wall = np.where(isbuy, price - risk, price + risk)

P("# refute_c102d - short object vs long phi: the horizon mismatch at the scale that matters")
P("")
P(f"n = {len(Yw):,}. X = (logA, logphi) over the 274 bars ending at entry-{GAP}, HELD FIXED in every")
P("row below - exactly the X of c102d. Only the Y window changes. All windows end at entry-15.")
P("")

# ---------------------------------------------------------------- U3 self-check on the age
age = np.full(len(i0), np.nan)
CH = 1500
for s in range(0, len(i0), CH):
    e = min(s + CH, len(i0))
    offs = np.arange(1, BACK + 1)
    ix = i0[s:e, None] - offs[None, :]
    br = (lo[ix] <= wall[s:e, None]) & (hi[ix] >= wall[s:e, None])
    any_ = br.any(1); first = np.argmax(br, axis=1)
    age[s:e] = np.where(any_, offs[first], np.nan)

P("## 1. ATTACK U3 (self-check) - the recovered age, split by whether `risk` is pinned at the floor")
P("")
P("For the 25.8% of rows with risk == 3.0 exactly, `wall = entry +/- 3.0` is NOT the real wall")
P("level, so their age is not trustworthy. Uncensored rows are the honest measurement.")
P("")
P("| subsample | n | p25 | median | p75 | p90 | share age <= 274 |")
P("|---|---|---|---|---|---|---|")
agesplit = {}
for nm, m in (("all rows", np.isfinite(age)),
              ("uncensored risk > 3.0", np.isfinite(age) & (~cens)),
              ("risk >= 3.6", np.isfinite(age) & (risk >= 3.6)),
              ("censored risk == 3.0", np.isfinite(age) & cens)):
    a = age[m]
    agesplit[nm] = dict(n=int(m.sum()), p25=float(np.quantile(a, .25)), p50=float(np.median(a)),
                        p75=float(np.quantile(a, .75)), p90=float(np.quantile(a, .90)),
                        in_win=float((a <= L).mean()))
    P(f"| {nm} | {m.sum():,} | {np.quantile(a,.25):,.0f} | **{np.median(a):,.0f}** | {np.quantile(a,.75):,.0f} | "
      f"{np.quantile(a,.90):,.0f} | {float((a<=L).mean()):.3f} |")
P("")

# ---------------------------------------------------------------- U1 Y-window sweep, X fixed
def rng_last(n):
    """max(high)-min(low) over the n bars ending at i0-GAP"""
    R = np.full(len(i0), np.nan)
    for s in range(0, len(i0), 4000):
        e = min(s + 4000, len(i0))
        ix = (i0[s:e] - GAP - n + 1)[:, None] + np.arange(n)[None, :]
        R[s:e] = hi[ix].max(1) - lo[ix].min(1)
    return R

P("## 2. ATTACK U1 (decisive) - shrink ONLY the Y window; X stays the 274-bar (A, phi)")
P("")
P("| Y window (bars) | ~span | median range | n | b_A | b_phi | **ratio** | 95% CI | nearest of {0,0.5,1.0} |")
P("|---|---|---|---|---|---|---|---|---|")
spanY = {3: "15m", 6: "30m", 15: "75m", 30: "2.5h", 72: "6h", 144: "12h", 274: "22.8h"}
sweep = {}
for n in (3, 6, 15, 30, 72, 144, 274):
    R = rng_last(n)
    m = np.isfinite(R) & (R > 0)
    f = fit2(np.log(R[m] / price[m]), X[m], day[m])
    near = min((("0 A-only", abs(f['ratio'])), ("0.5 RW", abs(f['ratio'] - .5)), ("1.0 clock", abs(f['ratio'] - 1))),
               key=lambda t: t[1])[0]
    sweep[n] = dict(n=int(m.sum()), med=float(np.median(R[m])), **f, nearest=near)
    P(f"| {n} | {spanY[n]} | {np.median(R[m]):.2f} | {m.sum():,} | {f['bA']:+.4f} | {f['bphi']:+.4f} | "
      f"**{f['ratio']:+.3f}** | [{f['r_lo']:+.3f},{f['r_hi']:+.3f}] | {near} |")
P("")
P(f"real wall on this row set: ratio {fit2(Yw, X, day)['ratio']:+.3f}   (c102d 16y pooled: +0.069)")
P("")
P("### 2b. same sweep, but the Y range is also passed through the 3.0 floor (full production analogue)")
P("")
P("| Y window | k | cens share | b_A | **ratio** | 95% CI |")
P("|---|---|---|---|---|---|")
sweep_fl = {}
tgt = float(cens.mean())
for n in (6, 15, 30, 72, 274):
    R = rng_last(n)
    m = np.isfinite(R) & (R > 0)
    k = FLOOR / float(np.quantile(R[m], tgt))
    f = fit2(np.log(np.maximum(k * R[m], FLOOR) / price[m]), X[m], day[m], B=120)
    sweep_fl[n] = dict(k=k, **f)
    P(f"| {n} | {k:.4f} | {tgt:.3f} | {f['bA']:+.4f} | **{f['ratio']:+.3f}** | [{f['r_lo']:+.3f},{f['r_hi']:+.3f}] |")
P("")

# ---------------------------------------------------------------- U2 age-matched Y window
P("## 3. ATTACK U2 - give every row a Y window of exactly ITS OWN recovered wall age")
P("")
MX = 288
off = np.arange(MX)
agec = np.clip(np.nan_to_num(age, nan=MX), 1, MX).astype(np.int64)
Rm = np.full(len(i0), np.nan)
for s in range(0, len(i0), 3000):
    e = min(s + 3000, len(i0))
    ix = (i0[s:e] - GAP)[:, None] - off[None, :]
    msk = off[None, :] < agec[s:e, None]
    H = np.where(msk, hi[ix], -np.inf); Lw = np.where(msk, lo[ix], np.inf)
    Rm[s:e] = H.max(1) - Lw.min(1)
am = np.isfinite(Rm) & (Rm > 0)
fm = fit2(np.log(Rm[am] / price[am]), X[am], day[am])
P(f"- age-matched range: n {int(am.sum()):,}  b_A {fm['bA']:+.4f}  b_phi {fm['bphi']:+.4f}  "
  f"**ratio {fm['ratio']:+.3f}** [{fm['r_lo']:+.3f},{fm['r_hi']:+.3f}]")
amu = am & (~cens)
fmu = fit2(np.log(Rm[amu] / price[amu]), X[amu], day[amu])
P(f"- age-matched range, uncensored rows only: n {int(amu.sum()):,}  **ratio {fmu['ratio']:+.3f}** "
  f"[{fmu['r_lo']:+.3f},{fmu['r_hi']:+.3f}]   (real wall, same rows: "
  f"{fit2(Yw[amu], X[amu], day[amu])['ratio']:+.3f})")
P("")

# ---------------------------------------------------------------- U4 where does sd(log phi) live
P("## 4. ATTACK U4 - identification audit: where does sd(log phi) = 0.68 come from?")
P("")
P("| subsample | n | share | sd(log phi) | median phi | wall ratio | 95% CI | range274 ratio |")
P("|---|---|---|---|---|---|---|---|")
ident = {}
for nm, m in (("all", np.ones(len(PHI), bool)),
              ("phi >= 0.99 (no closure)", PHI >= 0.99),
              ("phi in [0.9, 0.99)", (PHI >= 0.90) & (PHI < 0.99)),
              ("phi < 0.90 (closure in window)", PHI < 0.90)):
    if m.sum() < 300:
        P(f"| {nm} | {int(m.sum()):,} | | (n<300) | | | | |"); continue
    R274 = rng_last(274)
    fw = fit2(Yw[m], X[m], day[m], B=150)
    mr = m & np.isfinite(R274) & (R274 > 0)
    fr = fit2(np.log(R274[mr] / price[mr]), X[mr], day[mr], B=120)
    ident[nm] = dict(n=int(m.sum()), share=float(m.mean()), sd=float(LPH[m].std()),
                     med=float(np.median(PHI[m])), wall=fw, rng=fr)
    P(f"| {nm} | {m.sum():,} | {float(m.mean()):.3f} | **{LPH[m].std():.4f}** | {np.median(PHI[m]):.4f} | "
      f"**{fw['ratio']:+.3f}** | [{fw['r_lo']:+.3f},{fw['r_hi']:+.3f}] | {fr['ratio']:+.3f} |")
P("")
sh = float((PHI < 0.90).mean()); var_all = float(LPH.var())
contrib = float(((LPH - LPH.mean())[PHI < 0.90] ** 2).sum() / ((LPH - LPH.mean()) ** 2).sum())
P(f"- rows with phi < 0.90 are {sh:.3f} of the sample but carry **{contrib:.3f} of the total (log phi)^2** "
  f"=> the 274-bar phi is identified almost entirely off closure windows.")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(W=W, GAP=GAP, B=B, FLOOR=FLOOR, n=int(len(Yw)), runtime_s=round(time.time() - T0, 1)),
               agesplit=agesplit, ysweep=sweep, ysweep_floored=sweep_fl,
               agematched=dict(all=fm, uncensored=fmu), ident=ident,
               phi_lt90_share=sh, phi_lt90_var_contrib=contrib),
          open(os.path.join(D, "refute_c102d_effective_age.json"), "w"), indent=1, default=float)
open(os.path.join(D, "refute_c102d_effective_age.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/refute_c102d_effective_age.md / .json")
