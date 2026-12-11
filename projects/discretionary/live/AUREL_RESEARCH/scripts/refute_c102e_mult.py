# -*- coding: utf-8 -*-
"""
refute_c102e - multiple-testing honesty check on MY OWN break of the "<= 0.155" band.

refute_c102a reported the uncensored (risk >= 3.6) ratios from 4 windows x 2 clearance specs.
Picking the cells whose 95% CI clears 0.155 out of 8 is exactly the data-snooping the charter
warns about (s.4). So: re-run the key cells with B = 4000 day-cluster bootstrap draws and report
the Bonferroni(8) interval (99.375%) alongside the 95% one. If the Bonferroni interval includes
0.155, my break of the band is NOT multiple-testing-safe and I must say so.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(1020915)
W, GAP, B = 288, 15, 4000
L = W - GAP + 1
FLOOR = 3.0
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
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)
j = i0 - GAP; good = j >= L
V = np.full(len(i0), np.nan); PHI = np.full(len(i0), np.nan)
V[good] = S[j[good]] / L; PHI[good] = N[j[good]] / L
price = c[i0]
ok = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0)
V, PHI, price, risk, yr, cts = (a[ok] for a in (V, PHI, price, risk, yr, cts))
day = cts // 86400
LPH = np.log(PHI); LA = np.log(V) - LPH; LP = np.log(price)
X = np.column_stack([LA, LPH, LP]); Yw = np.log(risk / price)

P("# refute_c102e - is my break of the '<= 0.155' band multiple-testing safe?")
P("")
P(f"B = {B:,} day-cluster bootstrap draws. 8 cells were examined (4 windows x {{risk>3.0, risk>=3.6}}),")
P("so the Bonferroni(8) two-sided interval is the 99.375% percentile interval.")
P("")
P("| cell | n | ratio | 95% CI | **Bonferroni(8) 99.375% CI** | boot se | clears 0.155 at 95% | at Bonf |")
P("|---|---|---|---|---|---|---|---|")
WINS = {"IS 2010-2017": (2010, 2017), "OOS 2018-26H1": (2018, 2026),
        "recent 2024-26H1": (2024, 2026), "16y pooled": (2010, 2026)}
res = {}
for tag, thr in (("risk>3.0", FLOOR + 1e-9), ("risk>=3.6", 3.6)):
    for nm, (a, b_) in WINS.items():
        m = (yr >= a) & (yr <= b_) & (risk >= thr) if tag == "risk>=3.6" else (yr >= a) & (yr <= b_) & (risk > thr)
        bb = ols(Yw[m], X[m]); rt = float(bb[1] / bb[0])
        db = DayBoot(day[m]); v = []
        Ym, Xm = Yw[m], X[m]
        for _ in range(B):
            ix = db.draw()
            try:
                t = ols(Ym[ix], Xm[ix]); v.append(t[1] / t[0])
            except Exception: pass
        v = np.array(v)
        lo95, hi95 = np.quantile(v, [.025, .975])
        lob, hib = np.quantile(v, [0.003125, 0.996875])
        key = f"{nm} | {tag}"
        res[key] = dict(n=int(m.sum()), ratio=rt, lo95=float(lo95), hi95=float(hi95),
                        lo_bonf=float(lob), hi_bonf=float(hib), se=float(v.std(ddof=1)))
        P(f"| {nm} / {tag} | {m.sum():,} | **{rt:+.3f}** | [{lo95:+.3f},{hi95:+.3f}] | "
          f"**[{lob:+.3f},{hib:+.3f}]** | {v.std(ddof=1):.4f} | {'YES' if lo95>0.155 or hi95>0.155 else 'no'} | "
          f"{'YES' if hib>0.155 else 'no'} |")
P("")
P("Note: 'clears 0.155' here means the interval's UPPER end exceeds 0.155, i.e. c102's claim")
P("'the 95% upper bound is <= 0.155 in all 4 windows' fails. That is a weaker statement than")
P("'the ratio is above 0.155'. Both are reported so the claim cannot be overstated.")
P("")
P("| cell | lower end > 0.155 (the strong claim) |")
P("|---|---|")
for k, r in res.items():
    P(f"| {k} | 95%: {'YES' if r['lo95']>0.155 else 'no'} / Bonf: {'YES' if r['lo_bonf']>0.155 else 'no'} |")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(B=B, cells=len(res), runtime_s=round(time.time() - T0, 1)), cells=res),
          open(os.path.join(D, "refute_c102e_mult.json"), "w"), indent=1, default=float)
open(os.path.join(D, "refute_c102e_mult.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/refute_c102e_mult.md / .json")
