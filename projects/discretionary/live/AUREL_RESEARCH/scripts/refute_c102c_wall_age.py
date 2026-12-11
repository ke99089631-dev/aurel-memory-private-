# -*- coding: utf-8 -*-
"""
refute_c102c - ATTACK 3: cycle102's blocker is not a blocker. The wall's AGE is recoverable
from data already in hand, so its own registered "most serious counter-argument" can be
decided this cycle instead of being deferred to a cache rebuild.

cycle102 s.5 / s.7 / s.8-1 all say the same thing:
  "needs field = the wall's formation time / age; the path cache keys are
   entry_time, year, jh, wall_kind, side, risk, R, exit_reason, hold, mfe, mae, cl -> no age field."

BUT the wall LEVEL is an identity: wall = entry - risk (BUY) / entry + risk (SELL).
With the M5 OHLC npz we can then read the level's age directly = how many bars back the most
recent bar that brackets that level sits. No new scan, no cache rebuild, no new field.

  PRE-STATED PREDICTIONS (committed before the numbers print):
   S1 the recovered ages are mostly OLD relative to the 274-bar measurement window
      (median age >> 274 bars) - which is the precondition of the misalignment artifact.
   S2 the ratio b_phi/b_A RISES for FRESH walls (age inside the window) toward the RW 0.5 and
      falls for old walls. If the freshest stratum reaches >= 0.3, the "amplitude only"
      reading is a measurement statement, not an object property.
   S3 CONTROL: the identical age stratification applied to the 274-bar RANGE (true law 0.5)
      must NOT collapse. If the range also collapses across the same strata, the stratification
      itself is the artifact and S2 proves nothing - I will report that against myself.

Read-only, existing caches only. No new scan, no new path cache, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(1020913)
W, GAP, B = 288, 15, 200
L = W - GAP + 1
FLOOR = 3.0
BACK = 8640          # 30 days of M5 bars - how far back we look for the level's last touch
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
side = np.array([str(t["side"]) for t in TRD]); wk = np.array([str(t.get("wall_kind", "?")) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)

keep = (i0 - GAP >= L) & (i0 > BACK + 5)
i0, risk, yr, side, wk, cts = i0[keep], risk[keep], yr[keep], side[keep], wk[keep], cts[keep]
j = i0 - GAP
V = S[j] / L; PHI = N[j] / L; price = c[i0]
fin = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0)
i0, risk, yr, side, wk, cts, V, PHI, price = (a[fin] for a in (i0, risk, yr, side, wk, cts, V, PHI, price))
day = cts // 86400
LPH = np.log(PHI); LA = np.log(V) - LPH; LP = np.log(price)
X = np.column_stack([LA, LPH, LP])
Yw = np.log(risk / price)
isbuy = side == "BUY"
wall = np.where(isbuy, price - risk, price + risk)

# -------- recover the age: most recent bar k < i0-1 whose [low, high] brackets the wall level
age = np.full(len(i0), np.nan)
touches = np.zeros(len(i0))
CH = 1500
for s in range(0, len(i0), CH):
    e = min(s + CH, len(i0))
    offs = np.arange(1, BACK + 1)                 # 1 = the bar just before entry
    ix = i0[s:e, None] - offs[None, :]
    br = (lo[ix] <= wall[s:e, None]) & (hi[ix] >= wall[s:e, None])
    any_ = br.any(1)
    first = np.argmax(br, axis=1)                 # smallest offset with a touch
    a = np.where(any_, offs[first], np.nan)
    age[s:e] = a
    touches[s:e] = br.sum(1)

P("# refute_c102c - the wall's AGE, recovered without the 'needs field' cache rebuild")
P("")
P(f"wall level identity: wall = entry -/+ risk (BUY/SELL); age = bars back to the most recent bar "
  f"bracketing that level (searched {BACK:,} bars = 30 days).")
P(f"n = {len(Yw):,};  age found for {int(np.isfinite(age).sum()):,} ({float(np.isfinite(age).mean()):.3f}); "
  f"never touched in 30d: {int((~np.isfinite(age)).sum()):,}")
P("")
fa = age[np.isfinite(age)]
P("## 1. ATTACK S1 - how old are the walls relative to the 274-bar measurement window?")
P("")
P("| stat | bars | ~span |")
P("|---|---|---|")
for lbl, q in (("p10", .10), ("p25", .25), ("median", .50), ("p75", .75), ("p90", .90)):
    v = float(np.quantile(fa, q)); P(f"| {lbl} | {v:,.0f} | {v*5/60/24:.2f} d |")
P(f"| share age <= 274 (inside the window) | {float((fa<=L).mean()):.4f} | |")
P(f"| share age <= 288 | {float((fa<=W).mean()):.4f} | |")
P(f"| share age > 864 (3d) | {float((fa>864).mean()):.4f} | |")
P("")

# -------- age-stratified regressions, wall AND the known-law range (control)
RNG = np.full(len(i0), np.nan)
for s in range(0, len(i0), 4000):
    e = min(s + 4000, len(i0))
    ix = (i0[s:e] - W)[:, None] + np.arange(L)[None, :]
    RNG[s:e] = hi[ix].max(1) - lo[ix].min(1)
Yr = np.log(RNG / price)

STR = {"fresh: age <= 144 (<=12h)": lambda a: a <= 144,
       "age 145-288 (<=1d)": lambda a: (a > 144) & (a <= 288),
       "age 289-864 (1-3d)": lambda a: (a > 288) & (a <= 864),
       "age 865-2880 (3-10d)": lambda a: (a > 864) & (a <= 2880),
       "old: age > 2880 (>10d)": lambda a: a > 2880}
P("## 2. ATTACK S2/S3 - the same regression inside age strata; the RANGE is the control")
P("")
P("| age stratum | n | **wall b_A** | **wall b_phi** | **wall ratio** | 95% CI | range ratio (control, true 0.5) | 95% CI | cens share |")
P("|---|---|---|---|---|---|---|---|---|")
strata = {}
for nm, fn in STR.items():
    m = np.isfinite(age) & fn(age)
    if m.sum() < 400: continue
    fw = fit2(Yw[m], X[m], day[m]); fr = fit2(Yr[m], X[m], day[m], B=120)
    strata[nm] = dict(n=int(m.sum()), wall=fw, rng=fr, cens=float((risk[m] <= FLOOR + 1e-9).mean()),
                      med_risk=float(np.median(risk[m])))
    P(f"| {nm} | {m.sum():,} | {fw['bA']:+.4f} | {fw['bphi']:+.4f} | **{fw['ratio']:+.3f}** | "
      f"[{fw['r_lo']:+.3f},{fw['r_hi']:+.3f}] | {fr['ratio']:+.3f} | [{fr['r_lo']:+.3f},{fr['r_hi']:+.3f}] | "
      f"{float((risk[m]<=FLOOR+1e-9).mean()):.3f} |")
m = ~np.isfinite(age)
if m.sum() >= 400:
    fw = fit2(Yw[m], X[m], day[m]); fr = fit2(Yr[m], X[m], day[m], B=120)
    strata["never touched in 30d"] = dict(n=int(m.sum()), wall=fw, rng=fr,
                                          cens=float((risk[m] <= FLOOR + 1e-9).mean()))
    P(f"| never touched in 30d | {m.sum():,} | {fw['bA']:+.4f} | {fw['bphi']:+.4f} | **{fw['ratio']:+.3f}** | "
      f"[{fw['r_lo']:+.3f},{fw['r_hi']:+.3f}] | {fr['ratio']:+.3f} | [{fr['r_lo']:+.3f},{fr['r_hi']:+.3f}] | "
      f"{float((risk[m]<=FLOOR+1e-9).mean()):.3f} |")
P("")

# -------- fresh AND clear of the floor: the cleanest cell
P("## 3. the cleanest cell: fresh wall (age <= 288) AND clear of the 3.0 floor (risk >= 3.6)")
P("")
P("| cell | n | b_A | b_phi | **ratio** | 95% CI | nearest of {0, 0.5, 1.0} |")
P("|---|---|---|---|---|---|---|")
clean = {}
for nm, m in (("fresh<=288 & risk>=3.6", np.isfinite(age) & (age <= W) & (risk >= 3.6)),
              ("fresh<=288 & risk>3.0", np.isfinite(age) & (age <= W) & (risk > FLOOR + 1e-9)),
              ("fresh<=144 & risk>=3.6", np.isfinite(age) & (age <= 144) & (risk >= 3.6)),
              ("old>2880 & risk>=3.6", np.isfinite(age) & (age > 2880) & (risk >= 3.6))):
    if m.sum() < 300:
        P(f"| {nm} | {int(m.sum()):,} | (n<300, skipped) | | | | |"); continue
    f = fit2(Yw[m], X[m], day[m])
    near = min((("0 A-only", abs(f['ratio'])), ("0.5 RW", abs(f['ratio'] - .5)), ("1.0 clock", abs(f['ratio'] - 1))),
               key=lambda t: t[1])[0]
    clean[nm] = dict(n=int(m.sum()), **f, nearest=near)
    P(f"| {nm} | {m.sum():,} | {f['bA']:+.4f} | {f['bphi']:+.4f} | **{f['ratio']:+.3f}** | "
      f"[{f['r_lo']:+.3f},{f['r_hi']:+.3f}] | {near} |")
P("")

# -------- log(age) as a control / interaction
P("## 4. log(age) entered directly (and interacted with logphi)")
P("")
mm = np.isfinite(age)
LAG = np.log(age[mm])
X4 = np.column_stack([LA[mm], LPH[mm], LP[mm], LAG])
f4 = fit2(Yw[mm], X4, day[mm])
X5 = np.column_stack([LA[mm], LPH[mm], LP[mm], LAG, LPH[mm] * (LAG - LAG.mean())])
b5 = ols(Yw[mm], X5)
P(f"- with log(age) added: b_A {f4['bA']:+.4f}  b_phi {f4['bphi']:+.4f}  ratio **{f4['ratio']:+.3f}** "
  f"[{f4['r_lo']:+.3f},{f4['r_hi']:+.3f}]  (vs 0.069 without)")
P(f"- interaction logphi x (log age - mean): coef {b5[4]:+.4f}  (negative = phi matters LESS for older walls)")
P(f"- corr(log risk, log age) = {float(np.corrcoef(np.log(risk[mm]), LAG)[0,1]):+.4f}  "
  f"<- the mechanical link that contaminates age stratification (reported against myself)")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(W=W, GAP=GAP, B=B, BACK=BACK, n=int(len(Yw)),
                         age_found=float(np.isfinite(age).mean()), runtime_s=round(time.time() - T0, 1)),
               age_quantiles={k: float(np.quantile(fa, q)) for k, q in
                              (("p10", .1), ("p25", .25), ("p50", .5), ("p75", .75), ("p90", .9))},
               share_in_window=float((fa <= L).mean()), strata=strata, clean=clean,
               with_logage=f4, interaction=float(b5[4]),
               corr_logrisk_logage=float(np.corrcoef(np.log(risk[mm]), LAG)[0, 1])),
          open(os.path.join(D, "refute_c102c_wall_age.json"), "w"), indent=1, default=float)
open(os.path.join(D, "refute_c102c_wall_age.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/refute_c102c_wall_age.md / .json")
