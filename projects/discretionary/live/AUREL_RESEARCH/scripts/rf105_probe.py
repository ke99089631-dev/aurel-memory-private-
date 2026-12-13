# -*- coding: utf-8 -*-
"""
rf105_probe - REFUTATION lane, cycle105 (H105 = size-conditional reversal in gold).

DIAGNOSTICS ONLY. Prints the npz grid/staleness conventions that are needed to DESIGN the
attacks. Deliberately does NOT print any statistic of the hypothesis itself
(no rev, no G, no quintile-conditional anything, no sum-of-squares shares)
so that the kill lines in data/rf105_prereg.md are written without knowing the answers.

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5.
"""
import os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
out = []
def P(s=""):
    out.append(str(s)); print(s)

def load(sym):
    f = "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"
    z = np.load(os.path.join(D, "macro", f))
    d = {k: z[k] for k in z.keys()}
    return d

P("# rf105 probe - grid / staleness conventions of the npz used by c105a/c105b")
P("")
P("Why: c105a builds r = diff(log(close)) over CONSECUTIVE ROWS and keeps a pair (t,t+1)")
P("whenever |r_t|>0 and |r_t+1|>0 and both are weekdays. It never checks whether row t-1")
P("carried a live quote. If the npz is a padded regular grid, then the first live bar after a")
P("session break / holiday / data hole has an increment that spans the WHOLE hole and is")
P("mechanically large. This probe establishes whether such rows exist and how many.")
P("")

for sym in ("XAU", "US500", "US100"):
    z = load(sym)
    ts = z["ts"].astype(np.int64); c = z["close"].astype(float)
    dt = np.diff(ts)
    u, cn = np.unique(dt, return_counts=True)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    wd = (dow >= 1) & (dow <= 5)
    mag = np.abs(np.r_[0.0, np.diff(c)])
    flat = mag == 0
    P(f"## {sym}")
    P(f"- rows = {len(ts):,}  span = {str(np.datetime64(int(ts[0]),'s'))} .. {str(np.datetime64(int(ts[-1]),'s'))}")
    P(f"- dt between consecutive rows: " + ", ".join(f"{int(a)}s x{int(b):,}" for a, b in zip(u[:5], cn[:5])) +
      (f" (+{len(u)-5} more)" if len(u) > 5 else ""))
    P(f"- weekday rows = {int(wd.sum()):,} ({100*wd.mean():.1f}%)  weekend rows = {int((~wd).sum()):,}")
    P(f"- flat rows (|dclose|==0): all {100*flat.mean():.2f}%  weekday {100*flat[wd].mean():.2f}%")
    if sym == "XAU":
        dead = z["high"].astype(float) == z["low"].astype(float)
        P(f"- XAU OHLC 'dead bar' (high==low) : all {100*dead.mean():.2f}%  weekday {100*dead[wd].mean():.2f}%")
        P(f"  (dead&flat {100*(dead&flat).mean():.2f}% / dead&moved {100*(dead&~flat).mean():.2f}%"
          f" / live&flat {100*(~dead&flat).mean():.2f}%)")
    # runs of dead(flat) bars = holes. count hole events and their length, weekday only
    f2 = flat.copy()
    strt = np.flatnonzero(f2 & ~np.r_[False, f2[:-1]])
    endd = np.flatnonzero(f2 & ~np.r_[f2[1:], False])
    ln = endd - strt + 1
    sel = wd[np.minimum(endd + 1, len(ts) - 1)]          # hole that REOPENS on a weekday
    P(f"- flat-runs ('holes') = {len(ln):,}; reopening on a weekday = {int(sel.sum()):,}")
    for thr in (1, 2, 3, 6, 12, 60):
        k = int(((ln >= thr) & sel).sum())
        P(f"    holes with length >= {thr:>2} bars reopening on weekday: {k:,}")
    # which hour do the long holes reopen in (session break identification)
    lg = sel & (ln >= 6)
    if lg.sum() > 0:
        hr = ((ts[np.minimum(endd[lg] + 1, len(ts) - 1)] // 3600) % 24).astype(int)
        hh, hc = np.unique(hr, return_counts=True)
        o = np.argsort(-hc)[:5]
        P(f"    reopen hour (UTC) of holes>=6 bars, top5: " + ", ".join(f"{int(hh[i])}h x{int(hc[i]):,}" for i in o))
    P("")
    del z, ts, c, mag, flat

P(f"[probe {time.time()-T0:.1f}s]")
open(os.path.join(D, "rf105_probe.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf105_probe.md")
