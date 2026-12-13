# -*- coding: utf-8 -*-
"""
cycle106d -- bootstrap CIs for the c106c decomposition, read against the two reference points:
   k = 1.000  -> component is pinned in WALL-CLOCK (no scaling with the bar)
   k = 1.732  -> component scales with per-bar volatility (Brownian, sqrt(3))
Context (read-only read of setup_engine_15m.py, lines 8-13): the M15 lane was CONFIGURED to hold
wall-clock lookback constant (WALL_WIN 200->67, BAND_WIN 48->16, "24h=96bar/4h=16bar ratio") and to
leave the price-unit constants UNCHANGED. So k[pool]~1 is a configuration identity, not a market fact.
This script shows which components are pinned by config and which are free to move.
Read-only.
"""
import json, os, math
import numpy as np

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
OUT = os.path.join(LIVE, "AUREL_RESEARCH", "data")
exec(open(os.path.join(LIVE, "AUREL_RESEARCH", "scripts", "c106c_identification.py"),
          encoding="utf-8").read().split("m5, m15 = load2(")[0])

m5, m15 = load2("setup_ledger.jsonl"), load2("setup_ledger_15m.jsonl")
t0 = max(min(r["entry_time"] for r in m5 if r["entry_time"] > 0),
         min(r["entry_time"] for r in m15 if r["entry_time"] > 0))
m5o = [r for r in m5 if r["entry_time"] >= t0]
m15o = [r for r in m15 if r["entry_time"] >= t0]

COMP = {
    "pool (detector pool width)": lambda r: r["pool"],
    "band up-dn (box full width)": lambda r: abs(r["up"] - r["dn"]),
    "|wall-sl| (stop buffer)": lambda r: abs(r["wall"] - r["sl"]),
    "|entry-wall| (retest fill dist)": lambda r: abs(r["entry"] - r["wall"]),
    "risk |entry-sl|": lambda r: r["risk"],
}
rng = np.random.default_rng(1214)
res = {"reference": {"wallclock_pinned": 1.0, "brownian_sqrt3": math.sqrt(3)},
       "n5": len(m5o), "n15": len(m15o),
       "config_note": "setup_engine_15m.py pins WALL_WIN/BAND_WIN in wall-clock and leaves "
                      "price-unit constants unchanged -> k[pool], k[band], k[|wall-sl|] are identities"}
print(f"n5={len(m5o)} n15={len(m15o)}   reference: k=1.000 (wall-clock pinned) / k=1.732 (Brownian)")
for nm, f in COMP.items():
    a = np.array([f(r) for r in m5o], float)
    b = np.array([f(r) for r in m15o], float)
    a, b = a[np.isfinite(a) & (a > 0)], b[np.isfinite(b) & (b > 0)]
    k = np.median(b) / np.median(a)
    bs = np.array([np.median(rng.choice(b, len(b))) / np.median(rng.choice(a, len(a)))
                   for _ in range(4000)])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    verdict = []
    verdict.append("excl 1.0" if lo > 1.0 else ("incl 1.0" if hi >= 1.0 else "below 1.0"))
    verdict.append("excl 1.732" if hi < 1.732 else "incl 1.732")
    print(f"  {nm:34s} n={len(a):4d}/{len(b):4d}  med {np.median(a):7.3f} -> {np.median(b):7.3f}  "
          f"k={k:.3f}  95%CI [{lo:.3f},{hi:.3f}]  {', '.join(verdict)}")
    res[nm] = dict(n5=len(a), n15=len(b), med5=float(np.median(a)), med15=float(np.median(b)),
                   k=float(k), ci=[float(lo), float(hi)],
                   excludes_1=bool(lo > 1.0), excludes_brownian=bool(hi < 1.732))

# frequency and cost summary (the only operationally real consequences)
d5 = len(set(r["entry_time"] // 86400 for r in m5o))
d15 = len(set(r["entry_time"] // 86400 for r in m15o))
SPREAD = 0.16
c5 = SPREAD / res["risk |entry-sl|"]["med5"]
c15 = SPREAD / res["risk |entry-sl|"]["med15"]
print(f"  consequences: trades/day {len(m5o)/d5:.2f} -> {len(m15o)/d15:.2f} ({len(m15o)/d15/(len(m5o)/d5):.2f}x); "
      f"spread cost {c5:.4f}R -> {c15:.4f}R ({c15/c5:.3f}x); "
      f"spread cost per DAY {c5*len(m5o)/d5:.4f}R -> {c15*len(m15o)/d15:.4f}R")
res["consequences"] = dict(trades_per_day_M5=len(m5o) / d5, trades_per_day_M15=len(m15o) / d15,
                           cost_R_M5=c5, cost_R_M15=c15,
                           cost_R_per_day_M5=c5 * len(m5o) / d5, cost_R_per_day_M15=c15 * len(m15o) / d15)

with open(os.path.join(OUT, "c106d_component_ci.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("saved -> data/c106d_component_ci.json")
