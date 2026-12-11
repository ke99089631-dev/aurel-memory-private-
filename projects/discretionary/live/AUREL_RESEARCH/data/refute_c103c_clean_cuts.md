# [REFUTE] cycle103 - attack 3: repairing my own attack before I bank it

## C1. Floor exposure cut on the X side only (no selection on `risk`)

Selecting rows by `risk > k*3.0` conditions on the dependent variable; truncating Y from below
attenuates the Y-on-X slope and therefore INFLATES the gap. So my B5 was biased toward my own
conclusion. These cuts use only log V15 (the regressor) and `price` (absorbed by the FE anyway).

| X-side cut | n | pinned share | e[risk] FE | e[span_px] FE | **gap** | 95% CI |
|---|---|---|---|---|---|---|
| log V15 quintile 1 (calmest) | 3,876 | 0.327 | +0.027 | +0.403 | **+0.377** | [+0.314,+0.441] |
| log V15 quintile 2 | 3,875 | 0.333 | +0.200 | +0.664 | **+0.464** | [+0.336,+0.591] |
| log V15 quintile 3 | 3,876 | 0.293 | +0.240 | +0.634 | **+0.394** | [+0.242,+0.561] |
| log V15 quintile 4 | 3,875 | 0.252 | +0.411 | +0.747 | **+0.336** | [+0.219,+0.467] |
| log V15 quintile 5 (wildest) | 3,876 | 0.082 | +0.838 | +0.860 | **+0.021** | [-0.042,+0.074] |
| V15 >= 3.0 (floor <= 1 avg bar) | 2,465 | 0.041 | +0.898 | +0.900 | **+0.002** | [-0.072,+0.069] |
| V15 >= 6.0 (floor <= 1/2 avg bar) | 654 | 0.002 | +0.977 | +0.985 | **+0.008** | [-0.154,+0.130] |
| V15 >= 9.0 (floor <= 1/3 avg bar) | 251 | (n<400) | | | | |

- top log-V15 quintile: pinned share **0.082**, gap **+0.021** [-0.042,+0.074]
- C1 pre-stated bar (gap CI strictly above +0.20 where the floor cannot bind): **held**

## C2. Re-grading my own B1 at MATCHED censoring, and auditing my +0.769

| object (same absolute 3.0 floor, same bars, same FE) | pinned share | e FE | gap vs span_px |
|---|---|---|---|
| the engine's wall (`risk`) | 0.257 | **+0.358** | **+0.360** |
| plain 13-bar backward range, floored at 3.0 | 0.210 | **+0.851** | **-0.133** |
| plain 13-bar backward range, no floor | 0.000 | +1.032 | -0.313 |

=> at comparable censoring (0.210 vs 0.257) the wall-free object sits at +0.851, the wall at +0.358: a **+0.493** difference the floor does NOT produce.

- trajectory Pearson, all 17 years = **+0.769**; **2010-2024 only = -0.149** (n=15); level gap stays +0.521 throughout
- so my +0.769 is driven by the SAME two leverage years (2025, 2026) I used to break c103's +0.804. I apply my own rule to myself.
- C2 pre-stated bar: **WITHDRAW my B1 break**

## C3. Multiple testing on MY tables (day-block bootstrap max-t)

| subset | gap | t = gap/sd_boot | min |gap| needed at max-t 5% |
|---|---|---|---|
| odd years | +0.370 | +25.1 | 0.0444 (passes) |
| even years | +0.351 | +25.3 | 0.0444 (passes) |
| 2010-2014 | +0.444 | +22.2 | 0.0444 (passes) |
| 2015-2019 | +0.501 | +24.7 | 0.0444 (passes) |
| 2020-2026 | +0.256 | +17.2 | 0.0444 (passes) |

- FE-placebo max-|gap| over the 5 period subsets, 95th pct of 200 reps = **0.0444**; the smallest real |gap| among them is **0.256** => all 5 clear the family-wise bar by 6x.

## C4. Two measurement facts for DATA_MAP (byproducts)

- `c1_reaccel_paths_2010_2026.json` wall_kind composition = **{'outer': 13478, 'mid': 5926}** => the 16y path cache contains ZERO `inner` walls. Any inner/outer contrast is untestable on this cache (c103c / my B4 both silently produced an n=0 cell).
- the live bar cache `bars_m5_merged_1008_1105.json` covers 2026-10-08 .. 2026-11-05, i.e. **20 trading days**, not the '2026-09-15..12-10' printed in c103b's Q4 header.

runtime 11.1s