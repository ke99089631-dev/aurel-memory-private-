# c114a - variance-budget clock vs bar clock for the reaccel excursion

prereg: data/c114_prereg.md | c = 12 clock units | started := mfe >= 0.5R | bins = 336 (week x 30min)

bars 1728576 (2010-01-01 .. 2026-06-30) | reaccel paths 19404 (cache generated 2026-11-04 16:13:32)
S5 calendar assert: PASS on 400 sampled timestamps (weekday/hour/minute vs stdlib)
S5 jh recheck: cache jh vs recomputed UTC hour mismatches = 19404 / 19404
len(mfe) vs hold+1: equal 14803 / 19404  (len==hold: 64, other: 4537) -> using len(mfe) as authoritative path length
dropped L==0 paths: 0
flat path bars 446533 | median path length 17 | window IS 2010-2017 n=8503, OOS 2018-2026H1 n=10901

weights estimated on IS bars only (836064 bars, 336/336 bins populated); normalised to bar-count-weighted mean 1
W_cc  min 0.0000  p10 0.0000  median 0.8097  p90 2.5809  max 7.9829
corr(log W_cc, log W_pk) over populated bins = +0.9763
S6 dead-fill: 32.08% of all cache bars have hi==lo; weight mass in bins where dead-fill > 50% of bars = 31.57% of bars

## S1 - power confession, printed BEFORE any budget-clock number (prereg sec.4)

| window | n | groups(n>=200) | min group n | pooled F(bar,12) | **D(bar) raw sd** | excess sd | sampling noise sd |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | 22/24 | 132 | 0.3621 | **0.1081** | 0.1051 | 0.0253 |
| OOS 2018-2026H1 | 10901 | 23/24 | 113 | 0.4488 | **0.0822** | 0.0785 | 0.0244 |

prereg (R3) `D(bar) < 0.03 in both windows` -> not fired (there is room to shrink)
prereg (S2) all 24 groups n>=200 -> FAIL -> would merge to 8 groups

## P1 - does the budget clock collapse the entry-hour curves?

| window | variance def | D(bar) | D(budget) | **ratio** | excess-sd ratio | pooled F(budget,12) | median bars to budget 12 |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 | cc (close-to-close) | 0.1081 | 0.0370 | **0.343** | 0.247 | 0.3207 | 8 |
| IS 2010-2017 | pk (Parkinson) | 0.1081 | 0.0352 | **0.326** | 0.222 | 0.3191 | 8 |
| OOS 2018-2026H1 | cc (close-to-close) | 0.0822 | 0.0535 | **0.650** | 0.604 | 0.4153 | 7 |
| OOS 2018-2026H1 | pk (Parkinson) | 0.0822 | 0.0506 | **0.615** | 0.562 | 0.4128 | 7 |

S4 two-definition check IS 2010-2017: ratio_cc 0.343 vs ratio_pk 0.326 -> discrepancy 1.052x (threshold 1.30x)
S4 two-definition check OOS 2018-2026H1: ratio_cc 0.650 vs ratio_pk 0.615 -> discrepancy 1.057x (threshold 1.30x)
S4 pooled (both windows together): D(bar) 0.0928 -> D(budget,cc) 0.0454 = ratio 0.489

prereg P1 `ratio <= 0.70 in BOTH windows` (cc) -> **HIT**
prereg (R1) `ratio >= 1.0 in OOS` -> not fired

## P2 - the clock exponent alpha (w^alpha); alpha=0 IS the bar clock

| window | a=0.00 | a=0.25 | a=0.50 | a=0.75 | a=1.00 | a=1.25 | a=1.50 | a=2.00 | **alpha\*** |
|---|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 0.1081 | 0.0833 | 0.0680 | 0.0474 | 0.0370 | 0.0442 | 0.0547 | 0.0760 | **1.00** |
| OOS 2018-2026H1 | 0.0822 | 0.0719 | 0.0602 | 0.0534 | 0.0535 | 0.0590 | 0.0704 | 0.0803 | **0.75** |

prereg P2 `alpha* in [0.6, 1.6] in both windows` -> **HIT**   (IS 1.00 / OOS 0.75)
prereg sec.5(b) `alpha* < 0.6 => R-normalisation already did the work, H114 partly rejected` -> not fired

## S3 - placebo clock (random permutation of the 336 weekly weights, B=200)

| window | observed ratio | placebo ratio p05 | median | p95 | one-sided p (placebo <= observed) |
|---|---|---|---|---|---|
| IS 2010-2017 | **0.343** | 0.789 | 0.928 | 1.071 | **0.0000** |
| OOS 2018-2026H1 | **0.650** | 0.855 | 0.992 | 1.150 | **0.0000** |

Holm (2 tests): IS 2010-2017 p=0.0000 -> 0.0000 | OOS 2018-2026H1 p=0.0000 -> 0.0000
prereg (R2) `placebo p >= 0.10` -> not fired

## S6 - is it just 'do not count the weekend'?

share of path bars in the lowest-decile-weight bins: mean 0.007 | paths with none of them: 19064/19404

| subset | window | n | D(bar) | D(budget) | ratio |
|---|---|---|---|---|---|
| all | IS 2010-2017 | 8503 | 0.1081 | 0.0370 | **0.343** |
| all | OOS 2018-2026H1 | 10901 | 0.0822 | 0.0535 | **0.650** |
| paths with NO low-weight bars | IS 2010-2017 | 8332 | 0.1052 | 0.0345 | **0.328** |
| paths with NO low-weight bars | OOS 2018-2026H1 | 10732 | 0.0781 | 0.0501 | **0.641** |

## P3 - the non-starter diagnosis: does the budget clock make its hit-rate homogeneous?
(R is used ONLY as the frequency P(final R > 0 | non-starter). No mean-R / no edge magnitude. Appendix D2.)

| window | clock | pooled P(R>0 \| non-starter) | non-starters n | sd across hours | excess sd | min group n |
|---|---|---|---|---|---|---|
| IS 2010-2017 | bar | 0.3628 | 5424 | **0.0759** | 0.0683 | 116 |
| IS 2010-2017 | budget(cc) | 0.3918 | 5776 | **0.0480** | 0.0343 | 95 |
| OOS 2018-2026H1 | bar | 0.3052 | 6009 | **0.0632** | 0.0554 | 82 |
| OOS 2018-2026H1 | budget(cc) | 0.3263 | 6374 | **0.0358** | 0.0180 | 75 |

prereg P3 `sd_budget <= 0.85 * sd_bar in both windows` -> **HIT**
  IS 2010-2017: 0.0759 -> 0.0480  (ratio 0.632)
  OOS 2018-2026H1: 0.0632 -> 0.0358  (ratio 0.566)

## appendix - start rate by entry hour (descriptive; NOT an entry filter, Appendix D)

| hour UTC | n | IS weight of entry bin | F(bar,12) | F(budget,12) | median bars to budget 12 |
|---|---|---|---|---|---|
| 00 | 655 | 0.918 | 0.4672 | 0.4244 | 8 |
| 01 | 846 | 1.190 | 0.3972 | 0.4220 | 12 |
| 02 | 700 | 0.695 | 0.3514 | 0.4057 | 19 |
| 03 | 598 | 0.489 | 0.2826 | 0.4030 | 22 |
| 04 | 503 | 0.568 | 0.3340 | 0.4533 | 18 |
| 05 | 587 | 0.730 | 0.4242 | 0.4480 | 12 |
| 06 | 749 | 0.896 | 0.4406 | 0.4259 | 10 |
| 07 | 829 | 1.362 | 0.4294 | 0.3824 | 8 |
| 08 | 964 | 1.237 | 0.4191 | 0.4149 | 11 |
| 09 | 857 | 0.995 | 0.3897 | 0.3956 | 12 |
| 10 | 788 | 1.028 | 0.3909 | 0.3794 | 10 |
| 11 | 843 | 1.140 | 0.4650 | 0.3654 | 7 |
| 12 | 1042 | 2.498 | 0.5336 | 0.3916 | 4 |
| 13 | 1260 | 3.213 | 0.5603 | 0.3881 | 4 |
| 14 | 1431 | 3.563 | 0.5171 | 0.3690 | 4 |
| 15 | 1244 | 2.866 | 0.4389 | 0.3191 | 5 |
| 16 | 1040 | 1.937 | 0.4019 | 0.3231 | 7 |
| 17 | 902 | 1.446 | 0.3681 | 0.3304 | 9 |
| 18 | 879 | 1.349 | 0.3561 | 0.3163 | 10 |
| 19 | 762 | 1.155 | 0.3294 | 0.3438 | 14 |
| 20 | 607 | 0.640 | 0.2224 | 0.3163 | 26 |
| 21 | 245 | 0.250 | 0.1918 | 0.3061 | 25 |
| 22 | 449 | 0.637 | 0.2428 | 0.3229 | 19 |
| 23 | 624 | 0.642 | 0.3526 | 0.3413 | 10 |

runtime 12.0 s