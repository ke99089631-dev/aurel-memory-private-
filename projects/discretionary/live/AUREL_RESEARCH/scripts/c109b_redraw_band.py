# -*- coding: utf-8 -*-
"""
c109b - supplementary to c109a (NOT pre-registered as a prediction; registered in c109_prereg.md
section 5 only as "sensitivity display").  Declared post-hoc.

c109a reproduced c105b's engine exactly (zeta_real +0.4797 / +0.4917, n 28,384 / 30,302 vs
28,385 / 30,303 - one anchor differs, see note) but got close(Q5) OOS = 77% where c105b
reported 94%.  Same estimand, same engine, different seed.  rf108 docked itself a point for
exactly this failure mode ("real arm gap swung 0.0977 / 0.1046 / 0.1121 across three scripts;
I should have measured the reproduction band before raising NDRAW").

So: measure the band.  3 independent seeds x NDRAW=10 draws, arms {all, Q5} only.
Reports the between-seed sd of close(Q5) against the within-seed delta-method se.

Read-only.  Existing npz only.  NO new M5 scan, NO new path cache.  No orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
STEP, LW, GAP, NDRAW = 17, 274, 15, 10
WW = LW + GAP - 1
SEEDS = [1090011, 1090012, 1090013]
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "c109a_denominator_audit.py")).read().split(
     "# ---- engine, verbatim from c105b")[1].split(
     "# ---------------------------------------------------------------------------------")[0].split("\n", 1)[1])

d = prep()
n = len(d["dc"]); nz = d["mag"] > 0; idx_nz = np.flatnonzero(nz)
sgn_real = np.sign(d["dc"])
order = np.argsort(d["mag"][nz], kind="stable")
qg = np.zeros(n, np.int8)
cut = np.linspace(0, len(order), 6).astype(int)
for k in range(5):
    qg[idx_nz[order[cut[k]:cut[k + 1]]]] = k + 1
Q5 = qg == 5

WINS = [("IS 2010-2017", 2010, 2017), ("OOS 2018-26H1", 2018, 2026)]
MASKS = {wn: d["base"] & (d["yr"] >= a) & (d["yr"] <= b_) for wn, a, b_ in WINS}
RNG_real = rng_of(d["c"], d["pos"])
REAL = {wn: fit(d, MASKS[wn], RNG_real) for wn, _, _ in WINS}

P("# c109b - reproduction band of `close(Q5)` across independent seeds (POST-HOC, declared)")
P("")
P(f"Engine identical to c109a / c105b.  Arms {{all, Q5}} only, {NDRAW} paired draws per seed, "
  f"seeds {SEEDS}.")
P(f"zeta_real: IS {REAL['IS 2010-2017']:+.4f} / OOS {REAL['OOS 2018-26H1']:+.4f}")
P("")
P("| seed | window | zeta_all | zeta_Q5 | gap | **close(Q5)** | se(close) within seed |")
P("|---|---|---|---|---|---|---|")
BAND = {wn: [] for wn, _, _ in WINS}
SEW = {wn: [] for wn, _, _ in WINS}
CELLS = {}
for sd_ in SEEDS:
    rr = np.random.default_rng(sd_)
    Z = {(wn, a): [] for wn, _, _ in WINS for a in ("all", "Q5")}
    for _ in range(NDRAW):
        flip = np.where(rr.random(n) < 0.5, -1.0, 1.0)
        for an, M in (("all", nz), ("Q5", Q5)):
            s = sgn_real.copy(); s[M] = sgn_real[M] * flip[M]
            RR = rng_of(np.cumsum(d["mag"] * s), d["pos"])
            for wn, _, _ in WINS:
                Z[(wn, an)].append(fit(d, MASKS[wn], RR))
    for wn, _, _ in WINS:
        va = np.array(Z[(wn, "all")]); vq = np.array(Z[(wn, "Q5")])
        A = vq.mean() - REAL[wn]; B = va.mean() - REAL[wn]
        seA = vq.std(ddof=1) / np.sqrt(NDRAW); seB = va.std(ddof=1) / np.sqrt(NDRAW)
        cl = A / B; se = abs(cl) * np.sqrt((seA / A) ** 2 + (seB / B) ** 2)
        BAND[wn].append(float(cl)); SEW[wn].append(float(se))
        CELLS[f"{sd_}|{wn}"] = dict(zeta_all=float(va.mean()), zeta_q5=float(vq.mean()),
                                    gap=float(B), close=float(cl), se_close=float(se))
        P(f"| {sd_} | {wn} | {va.mean():+.4f} | {vq.mean():+.4f} | {B:+.4f} | "
          f"**{100*cl:+.0f}%** | {100*se:.0f}pp |")
P("")
P("## between-seed band vs within-seed se (the quantity rf108 said should be measured first)")
P("")
P("| window | seeds (close) | **between-seed sd** | mean within-seed se | c109a (seed 1090001) | c105b (seed 105002) |")
P("|---|---|---|---|---|---|")
C109A = {"IS 2010-2017": 0.64, "OOS 2018-26H1": 0.77}
C105B = {"IS 2010-2017": 0.78, "OOS 2018-26H1": 0.94}
SUMM = {}
for wn, _, _ in WINS:
    v = np.array(BAND[wn])
    allv = np.r_[v, C109A[wn], C105B[wn]]
    SUMM[wn] = dict(seeds=[float(x) for x in v], between_sd=float(v.std(ddof=1)),
                    within_se=float(np.mean(SEW[wn])),
                    all5_min=float(allv.min()), all5_max=float(allv.max()),
                    all5_sd=float(allv.std(ddof=1)))
    P(f"| {wn} | {', '.join(f'{100*x:.0f}%' for x in v)} | **{100*v.std(ddof=1):.0f}pp** | "
      f"{100*np.mean(SEW[wn]):.0f}pp | {100*C109A[wn]:.0f}% | {100*C105B[wn]:.0f}% |")
P("")
for wn, _, _ in WINS:
    s = SUMM[wn]
    P(f"- **{wn}**: five independent estimates of the SAME estimand span "
      f"**{100*s['all5_min']:.0f}% .. {100*s['all5_max']:.0f}%** "
      f"(sd {100*s['all5_sd']:.0f}pp over 5 seeds).")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(seeds=SEEDS, ndraw=NDRAW, post_hoc=True, runtime_s=round(time.time()-T0, 1)),
               real=REAL, cells=CELLS, summary=SUMM),
          open(os.path.join(D, "c109b_redraw_band.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c109b_redraw_band_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/c109b_redraw_band_result.md / .json")
