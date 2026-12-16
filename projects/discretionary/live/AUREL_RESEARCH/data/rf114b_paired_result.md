# rf114b - paired bootstrap on 'dumb clock beats the variance clock out of sample', plus the staleness test

## pre-fixed thresholds (set before running)
| id | test | verdict rule |
|---|---|---|
| C1 | paired OOS ratio difference (real - alternative) | P2 ('variance itself is the clock') BROKEN if the 90% CI of the difference is entirely > 0 for an information-free clock |
| C2 | staleness | if OOS-estimated (look-ahead) weights push the OOS ratio below 0.55, the OOS weakness is staleness, not a weaker clock -> c114 §7-1 CONFIRMED and H114-A answered |

## C1 - PAIRED month-block bootstrap, OOS only (B=2000). Lower ratio = better collapse.

The weights are estimated on IS bars, so the IS ratio is partly in-sample fit. OOS is the honest window.

| clock | OOS point ratio | boot median | 90% CI | diff vs real (real - alt) | **90% CI of diff** | beats real? |
|---|---|---|---|---|---|---|
| **XAU 336-bin variance profile (c114)** | **0.752** | 0.759 | [0.622, 0.918] | - | - | - |
| per-group constant dilation (8 ints, IS-fit) | 0.670 | 0.681 | [0.556, 0.842] | +0.075 | **[+0.017, +0.136]** | **YES (CI>0)** |
| look-till-exit (k=L, no profile at all) | 0.628 | 0.647 | [0.536, 0.765] | +0.113 | **[-0.017, +0.261]** | directionally |
| binary two-level aligned | 0.989 | 0.986 | [0.847, 1.166] | -0.231 | **[-0.324, -0.133]** | no |
| rank-only | 0.818 | 0.825 | [0.743, 0.912] | -0.067 | **[-0.161, +0.048]** | no |

C1 verdict: **BROKEN - an information-free aligned clock beats the variance profile out of sample with the 90% CI of the paired difference entirely above 0**

## C2 - staleness: is the OOS weakness a flatter profile, or a weaker clock? (c114 §7-1 / H114-A)

| block | sd(log W) over populated bins | p90/p10 of W | busiest/quietest 30-min bin |
|---|---|---|---|
| 2010-2013 | 0.818 | 6.86 | 1213.82 |
| 2014-2017 | 0.913 | 8.23 | 16506.75 |
| 2018-2021 | 0.772 | 7.13 | 64.93 |
| 2022-2026 | 0.713 | 5.55 | 69.37 |

OOS ratio with IS-estimated weights (c114, zero look-ahead): **0.752**
OOS ratio with OOS-estimated weights (look-ahead, upper bound on what a perfect profile could do): **0.552**

C2 verdict: **staleness REJECTED - even a look-ahead profile does not recover the IS collapse, so the clock itself is weaker in OOS**

## sanity - randomised group labels (D should be noise, ratio ~1)
randomised-group OOS ratio: 1.399 (expect ~1.0)

runtime 21.0 s