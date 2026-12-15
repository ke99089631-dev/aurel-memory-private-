# c114b - (A1) the prereg-mandated 8-group version, plus my own attacks on c114a.
# prereg: data/c114_prereg.md  (S2 fired in c114a -> 8 x 3h groups are the PRIMARY reading)
# READ-ONLY. Existing caches only. No new scan. No MT5. No orders.
import json, os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = []
def P(s=""):
    print(s); OUT.append(str(s))

NBIN, B_PLACEBO = 336, 200
RNG = np.random.default_rng(1142)

z = np.load(os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz"))
ts, hi, lo, cl = z["ts"].astype(np.int64), z["high"], z["low"], z["close"]
d = json.load(open(os.path.join(BASE, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]

def binof(t):
    t = np.asarray(t, dtype=np.int64)
    wd = ((t // 86400) + 3) % 7
    return (wd * 48 + ((t % 86400) // 1800)).astype(np.int64)

ent  = np.array([t["entry_time"] for t in tr], dtype=np.int64)
yr   = np.array([t["year"] for t in tr], dtype=np.int64)
Rfin = np.array([t["R"] for t in tr], dtype=float)
L    = np.array([len(t["mfe"]) for t in tr], dtype=np.int64)
jh_c = np.array([t["jh"] for t in tr], dtype=np.int64)
jh   = np.array([datetime.fromtimestamp(int(t), timezone.utc).hour for t in ent], dtype=np.int64)
N = len(tr)
mfe_flat = np.concatenate([np.asarray(t["mfe"], dtype=np.float32) for t in tr])
off = np.zeros(N + 1, dtype=np.int64); off[1:] = np.cumsum(L)
bar_ts = np.repeat(ent, L) + 300 * (np.arange(len(mfe_flat), dtype=np.int64) - np.repeat(off[:-1], L) + 1)
bar_bin = binof(bar_ts)

P("# c114b - prereg-mandated 8-group reading + attacks on my own c114a result")
P("")
P("## A0 - a cache defect found by the (S5) assert: `jh` in c1_reaccel_paths is NOT UTC")
off_h = (jh_c - jh) % 24
vals, cts = np.unique(off_h, return_counts=True)
P("cache `jh` minus recomputed UTC hour, distribution: " + ", ".join("+%dh:%d" % (v, c) for v, c in zip(vals, cts)))
P("-> mismatches 19404/19404 in c114a. The offset is a **constant +9h with no DST switching => `jh` is JST (Japan hour)**, not UTC.")
P("   c114a and this file use the recomputed UTC hour, which is the SAME clock as `XAU_m5_ohlc.npz['ts']`.")
P("   Sanity: the quietest entry hour in that clock is 21:00 (weight 0.250 = the 17:00-ET rollover handoff) and the")
P("   busiest is 14:00 (3.563 = NY open after the 13:30 data release) -> the recomputed clock IS UTC. **DATA_MAP defect.**")
P("")

Y2018 = int(datetime(2018, 1, 1, tzinfo=timezone.utc).timestamp())
is_bar = ts < Y2018
bbin = binof(ts)
r2 = np.zeros(len(ts)); r2[1:] = np.log(cl[1:] / cl[:-1]) ** 2

def make_w(v, binarr, mask, cntref=None):
    s = np.bincount(binarr[mask], weights=v[mask], minlength=NBIN)
    n = np.bincount(binarr[mask], minlength=NBIN).astype(float)
    w = np.where(n > 0, s / np.maximum(n, 1), 0.0)
    nn = n if cntref is None else cntref
    return w / ((w * nn).sum() / nn.sum()), n

W_cc, cnt = make_w(r2, bbin, is_bar)

def renorm(w):
    return w / max((w * cnt).sum() / cnt.sum(), 1e-12)

def started(W, c, startR):
    if W is None:
        k = np.minimum(c, L)
    else:
        vcum = np.cumsum(W[bar_bin])
        base = np.where(off[:-1] > 0, vcum[off[:-1] - 1], 0.0)
        k = np.minimum(np.clip(np.searchsorted(vcum, base + c, side="left") - off[:-1] + 1, 1, None), L)
    return mfe_flat[off[:-1] + k - 1] >= startR

def disp(st, mask, grp, ngrp):
    fs, ns = [], []
    for g in range(ngrp):
        m = mask & (grp == g)
        if m.sum() > 0:
            fs.append(st[m].mean()); ns.append(m.sum())
    fs = np.array(fs); ns = np.array(ns, float)
    raw = fs.std(ddof=1)
    return raw, float(np.sqrt(max(0.0, raw ** 2 - (fs * (1 - fs) / ns).mean()))), ns.min()

WIN = {"IS 2010-2017": yr <= 2017, "OOS 2018-2026H1": yr >= 2018}
G8 = jh // 3

# ------------------------------------------------------------------ A1
P("## A1 - PRIMARY per prereg (S2): 8 groups of 3 hours (24-group min n was 113 < 200)")
P("")
P("| window | n | min group n | D(bar) | D(budget) | **ratio** | excess-sd ratio | alpha\\* |")
P("|---|---|---|---|---|---|---|---|")
ALPH = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
A1 = {}
for wn, m in WIN.items():
    rb, eb, mn = disp(started(None, 12, 0.5), m, G8, 8)
    rv, ev, _ = disp(started(W_cc, 12, 0.5), m, G8, 8)
    ds = [disp(started(None if a == 0 else renorm(W_cc ** a), 12, 0.5), m, G8, 8)[0] for a in ALPH]
    A1[wn] = (rb, rv, rv / rb, ALPH[int(np.argmin(ds))])
    P("| %s | %d | %d | %.4f | %.4f | **%.3f** | %.3f | **%.2f** |" %
      (wn, int(m.sum()), int(mn), rb, rv, rv / rb, ev / eb if eb > 0 else float("nan"), A1[wn][3]))
P("")
P("prereg P1 (ratio <= 0.70 both windows, 8-group reading) -> %s" %
  ("**HIT**" if all(v[2] <= 0.70 for v in A1.values()) else "**MISS**"))
P("prereg P2 (alpha* in [0.6,1.6] both windows) -> %s" %
  ("**HIT**" if all(0.6 <= v[3] <= 1.6 for v in A1.values()) else "**MISS**"))
P("window dependence of the magnitude: ratio_IS %.3f vs ratio_OOS %.3f = %.2fx -> %s" %
  (A1["IS 2010-2017"][2], A1["OOS 2018-2026H1"][2],
   max(v[2] for v in A1.values()) / min(v[2] for v in A1.values()),
   "**do not quote a single ratio**" if max(v[2] for v in A1.values()) / min(v[2] for v in A1.values()) >= 1.5 else "single ratio OK"))
P("")

# ------------------------------------------------------------------ A2 hour-coherent placebos
P("## A2 - ATTACK: hour-COHERENT placebo clocks (the permutation placebo of c114a was too weak)")
P("")
P("The permutation placebo destroys hour-coherence, so it only shows 'the clock must be hour-aligned'.")
P("It does NOT show that gold's own variance is the right profile. Three harder controls:")
P("")
pl = {}
pl["XAU profile shifted +6h"] = renorm(np.roll(W_cc, 12))
pl["XAU profile shifted +12h"] = renorm(np.roll(W_cc, 24))
pl["XAU profile time-reversed"] = renorm(W_cc[::-1].copy())
try:
    zu = np.load(os.path.join(BASE, "data", "macro", "US500_m5_close.npz"))
    kts = "ts" if "ts" in zu else list(zu.keys())[0]
    kcl = "close" if "close" in zu else list(zu.keys())[-1]
    uts, ucl = zu[kts].astype(np.int64), zu[kcl].astype(float)
    ur2 = np.zeros(len(uts)); ur2[1:] = np.log(np.maximum(ucl[1:], 1e-9) / np.maximum(ucl[:-1], 1e-9)) ** 2
    ub = binof(uts); umask = (uts < Y2018) & np.isfinite(ur2)
    Wu, _ = make_w(ur2, ub, umask, cntref=cnt)
    pl["US500 variance profile"] = renorm(np.where(np.isfinite(Wu), Wu, 0.0))
    P("US500 cache loaded: %d bars (%s..%s), IS bars used %d" % (len(uts),
      datetime.fromtimestamp(int(uts[0]), timezone.utc).strftime("%Y-%m"),
      datetime.fromtimestamp(int(uts[-1]), timezone.utc).strftime("%Y-%m"), int(umask.sum())))
    P("corr(log W_XAU, log W_US500) over bins where both > 0 = %+.3f" % np.corrcoef(
        np.log(W_cc[(W_cc > 0) & (pl['US500 variance profile'] > 0)]),
        np.log(pl['US500 variance profile'][(W_cc > 0) & (pl['US500 variance profile'] > 0)]))[0, 1])
except Exception as e:
    P("US500 profile unavailable: %s" % e)
P("")
P("| clock | IS ratio | OOS ratio |")
P("|---|---|---|")
P("| **XAU own variance (c114a)** | **%.3f** | **%.3f** |" % (A1["IS 2010-2017"][2], A1["OOS 2018-2026H1"][2]))
for nm, W in pl.items():
    row = []
    for wn, m in WIN.items():
        rb = disp(started(None, 12, 0.5), m, G8, 8)[0]
        row.append(disp(started(W, 12, 0.5), m, G8, 8)[0] / rb)
    P("| %s | %.3f | %.3f |" % (nm, row[0], row[1]))
P("")

# ------------------------------------------------------------------ A3 grid
P("## A3 - ATTACK: is the collapse an artefact of c=12 and start=0.5R?")
P("")
P("| c | start R | IS D(bar) | IS ratio | OOS D(bar) | OOS ratio |")
P("|---|---|---|---|---|---|")
grid = []
for c in (6, 12, 24, 48):
    for sR in (0.3, 0.5, 1.0):
        row = [c, sR]
        for wn, m in WIN.items():
            rb = disp(started(None, c, sR), m, G8, 8)[0]
            rv = disp(started(W_cc, c, sR), m, G8, 8)[0]
            row += [rb, rv / rb]
        grid.append(row)
        P("| %d | %.1f | %.4f | **%.3f** | %.4f | **%.3f** |" % tuple(row))
rt = np.array([[r[3], r[5]] for r in grid])
P("")
P("ratio < 1 in %d / %d (c, startR, window) cells; median ratio %.3f; worst %.3f" %
  (int((rt < 1).sum()), rt.size, float(np.median(rt)), float(rt.max())))
P("")

# ------------------------------------------------------------------ A4 the real attack
P("## A4 - ★ THE ATTACK THAT MATTERS: homogeneity is not usefulness")
P("")
P("c114a showed the budget clock makes the non-starter diagnosis *more homogeneous across hours*.")
P("It did NOT show the diagnosis gets *better*. Here is the pooled discrimination of the same diagnosis.")
P("(R enters only as the frequency P(final R > 0 | cell). No mean R. Appendix D2.)")
P("")
win = Rfin > 0
P("| window | clock | n non-starters | P(R>0\\|non-starter) | P(R>0\\|started) | **discrimination (pp)** |")
P("|---|---|---|---|---|---|")
A4 = {}
for wn, m in WIN.items():
    for cn, W in (("bar", None), ("budget(cc)", W_cc)):
        st = started(W, 12, 0.5)
        a = win[m & ~st].mean(); b = win[m & st].mean()
        A4[(wn, cn)] = (b - a) * 100
        P("| %s | %s | %d | %.4f | %.4f | **%+.2f** |" % (wn, cn, int((m & ~st).sum()), a, b, (b - a) * 100))
P("")
for wn in WIN:
    dbar, dbud = A4[(wn, "bar")], A4[(wn, "budget(cc)")]
    P("  %s: bar clock discriminates %+.2f pp, budget clock %+.2f pp -> budget/bar = %.2f" %
      (wn, dbar, dbud, dbud / dbar if dbar else float("nan")))
P("")
P("A4 verdict: %s" % ("the budget clock discriminates WORSE pooled -> the collapse buys calibration, not power"
                     if all(A4[(w, "budget(cc)")] < A4[(w, "bar")] for w in WIN) else
                     "the budget clock discriminates at least as well pooled in every window"))
P("")

# ------------------------------------------------------------------ A5 worst-hour calibration error
P("## A5 - what the calibration actually buys: the worst entry-hour group's error")
P("")
P("| window | clock | pooled F | worst group F | |worst - pooled| | max-min spread |")
P("|---|---|---|---|---|---|")
for wn, m in WIN.items():
    for cn, W in (("bar", None), ("budget(cc)", W_cc)):
        st = started(W, 12, 0.5)
        fs = np.array([st[m & (G8 == g)].mean() for g in range(8)])
        po = st[m].mean()
        j = int(np.argmax(np.abs(fs - po)))
        P("| %s | %s | %.4f | %.4f (grp %02d-%02dh) | %.4f | %.4f |" %
          (wn, cn, po, fs[j], j * 3, j * 3 + 2, abs(fs[j] - po), fs.max() - fs.min()))
P("")
P("runtime %.1f s" % (time.time() - T0))

open(os.path.join(BASE, "data", "c114b_attacks_result.md"), "w", encoding="utf-8").write("\n".join(OUT))
json.dump({"A1": {k: {"D_bar": v[0], "D_budget": v[1], "ratio": v[2], "alpha_star": v[3]} for k, v in A1.items()},
           "A4_discrimination_pp": {"%s|%s" % k: v for k, v in A4.items()},
           "jh_offset": {int(v): int(c) for v, c in zip(vals, cts)},
           "runtime_s": round(time.time() - T0, 1)},
          open(os.path.join(BASE, "data", "c114b_attacks.json"), "w"), indent=1)
print("WROTE data/c114b_attacks_result.md + .json")
