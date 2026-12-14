# -*- coding: utf-8 -*-
"""
rf109 probe - composition inventory ONLY.  No zeta, no close, no gap.

Target of this refutation cycle = cycle109 (findings/2026-12-15.md), whose two surviving
claims in the OOS window are:
  (i)  sum_k close(Q_k) = 1.07 +- 0.09  => "the denominator is additive / innocent"
  (ii) close(Q5) - close_dose(0.20) = +50pp => "read as a LOWER bound on how much the
       gap concentrates into Q5's sign structure, because the size-blind control does not
       reproduce Q5's share of sum|step| (62.6%)"

Before touching zeta I inventory the two things (ii) silently assumes:
  A. that the GLOBALLY-defined quintiles are still ~20% of the bars inside each window
     (the group cut is fitted on 2010-2026 = all data incl. OOS -> look-ahead in the
     group definition),
  B. what random dose p would actually MATCH Q5's sum|step| share (so the missing
     magnitude-matched control of c109 H109-B can be built).

Read-only.  Existing npz only.  No new M5 scan.  No orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
STEP, LW, GAP = 17, 274, 15
WW = LW + GAP - 1
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
n = len(c)
yr_bar = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
nz = mag > 0
idx_nz = np.flatnonzero(nz)

P("# rf109 probe - composition inventory (NO zeta printed)")
P("")
P(f"npz `data/macro/XAU_m5_ohlc.npz` | bars {n:,} | "
  f"{str(ts[0].astype('datetime64[s]'))} .. {str(ts[-1].astype('datetime64[s]'))}")
P(f"nonzero increments {int(nz.sum()):,} ({100*nz.mean():.2f}%) | flat {int((~nz).sum()):,}")
P("")

# ---- global rank quintiles, identical construction to c109a ------------------------
order = np.argsort(mag[nz], kind="stable")
qg = np.zeros(n, np.int8)
cut = np.linspace(0, len(order), 6).astype(int)
for k in range(5):
    qg[idx_nz[order[cut[k]:cut[k + 1]]]] = k + 1

P("## 0. global quintiles (reproduce c109a section 0)")
P("")
P("| group | count | count share | sum|step| share | |step| range |")
P("|---|---|---|---|---|")
GSHARE = {}
tot_mag = mag[nz].sum()
for k in range(1, 6):
    m = qg == k
    GSHARE[f"Q{k}"] = dict(cshare=float(m.sum() / nz.sum()), mshare=float(mag[m].sum() / tot_mag),
                           lo=float(mag[m].min()), hi=float(mag[m].max()))
    P(f"| Q{k} | {int(m.sum()):,} | {m.sum()/nz.sum():.4f} | {mag[m].sum()/tot_mag:.4f} | "
      f"{mag[m].min():.4f}..{mag[m].max():.4f} |")
P("")

# ---- A. is the global cut still 20% inside each window? ---------------------------
WINS = [("IS 2010-2017", 2010, 2017), ("OOS 2018-26H1", 2018, 2026),
        ("W1 2010-2013", 2010, 2013), ("W2 2014-2017", 2014, 2017),
        ("W3 2018-2021", 2018, 2021), ("W4 2022-26H1", 2022, 2026)]
P("## A. LOOK-AHEAD CHECK: global quintile membership measured INSIDE each window")
P("")
P("The cut is fitted on 2010-2026 (all data, incl. OOS).  If gold's |step| distribution drifts,")
P("the global Q5 is NOT 20% of the bars inside a window, and the count-matched control")
P("(random 20% per window) is not count-matched at all.")
P("")
P("| window | nonzero bars | Q1 cnt% | Q2 | Q3 | Q4 | **Q5 cnt%** | **Q5 sum|step|%** | median |step| |")
P("|---|---|---|---|---|---|---|---|---|")
WCOMP = {}
for wn, a, b_ in WINS:
    wm = nz & (yr_bar >= a) & (yr_bar <= b_)
    tm = mag[wm].sum()
    row = [float((qg[wm] == k).mean()) for k in range(1, 6)]
    q5m = float(mag[wm & (qg == 5)].sum() / tm)
    med = float(np.median(mag[wm]))
    WCOMP[wn] = dict(nz=int(wm.sum()), cshare=row, q5_mshare=q5m, med=med,
                     mshare=[float(mag[wm & (qg == k)].sum() / tm) for k in range(1, 6)])
    P(f"| {wn} | {int(wm.sum()):,} | {100*row[0]:.1f}% | {100*row[1]:.1f}% | {100*row[2]:.1f}% | "
      f"{100*row[3]:.1f}% | **{100*row[4]:.1f}%** | **{100*q5m:.1f}%** | {med:.4f} |")
P("")

# ---- B. what dose p matches Q5's magnitude share? ---------------------------------
P("## B. magnitude-matched control: what random dose p carries Q5's sum|step| share?")
P("")
P("A random subset of share p of the NONZERO bars carries, in expectation, exactly p of")
P("sum|step| (selection is independent of magnitude).  So the magnitude-matched control")
P("for a group with sum|step| share m is dose(p = m).  c109 ran dose at p in")
P("{0.05,0.10,0.20,0.40,0.60,0.80} and compared Q5 (m=0.626) against dose(0.20) only.")
P("")
P("| group | count share | sum|step| share | count-matched dose | **magnitude-matched dose** |")
P("|---|---|---|---|---|")
TOPS = {}
ms = mag[nz]
srt = np.sort(ms)[::-1]
cmag = np.cumsum(srt) / ms.sum()
for pct in (0.10, 0.20, 0.30, 0.40):
    k = int(round(pct * len(ms)))
    TOPS[f"top{int(100*pct)}"] = dict(cshare=float(pct), mshare=float(cmag[k - 1]),
                                      thr=float(srt[k - 1]))
    P(f"| top{int(100*pct)}% by \\|step\\| | {pct:.3f} | {cmag[k-1]:.4f} | dose({pct:.3f}) | "
      f"**dose({cmag[k-1]:.3f})** |")
P("")
P(f"=> Q5 == top20% (threshold |step| >= {TOPS['top20']['thr']:.4f}).  Its magnitude-matched")
P(f"   control is dose({TOPS['top20']['mshare']:.3f}), NOT dose(0.20).  c109 never ran it")
P("   (registered as its own untested item H109-B).")
P("")

# ---- anchors per window (sample sizes only) ---------------------------------------
pos = np.arange(WW + 2, n, STEP)
t = ts[pos]
yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
P("## C. anchor counts per window (pre-mask, STEP=17)")
P("")
P("| window | anchors (year filter only) |")
P("|---|---|")
for wn, a, b_ in WINS:
    P(f"| {wn} | {int(((yr >= a) & (yr <= b_)).sum()):,} |")
P("")
P(f"probe runtime {time.time()-T0:.1f}s - NO zeta, NO close, NO gap computed.")

json.dump(dict(bars=int(n), nonzero=int(nz.sum()), gshare=GSHARE, wcomp=WCOMP, tops=TOPS,
               runtime_s=round(time.time() - T0, 1)),
          open(os.path.join(D, "rf109_probe.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf109_probe.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf109_probe.md / .json")
