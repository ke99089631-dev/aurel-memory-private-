# c114b - prereg-mandated 8-group reading + attacks on my own c114a result

## A0 - a cache defect found by the (S5) assert: `jh` in c1_reaccel_paths is NOT UTC
cache `jh` minus recomputed UTC hour, distribution: +9h:19404
-> mismatches 19404/19404 in c114a. The offset is a **constant +9h with no DST switching => `jh` is JST (Japan hour)**, not UTC.
   c114a and this file use the recomputed UTC hour, which is the SAME clock as `XAU_m5_ohlc.npz['ts']`.
   Sanity: the quietest entry hour in that clock is 21:00 (weight 0.250 = the 17:00-ET rollover handoff) and the
   busiest is 14:00 (3.563 = NY open after the 13:30 data release) -> the recomputed clock IS UTC. **DATA_MAP defect.**

## A1 - PRIMARY per prereg (S2): 8 groups of 3 hours (24-group min n was 113 < 200)

| window | n | min group n | D(bar) | D(budget) | **ratio** | excess-sd ratio | alpha\* |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | 611 | 0.0936 | 0.0318 | **0.339** | 0.303 | **1.00** |
| OOS 2018-2026H1 | 10901 | 707 | 0.0685 | 0.0515 | **0.752** | 0.739 | **0.75** |

prereg P1 (ratio <= 0.70 both windows, 8-group reading) -> **MISS**
prereg P2 (alpha* in [0.6,1.6] both windows) -> **HIT**
window dependence of the magnitude: ratio_IS 0.339 vs ratio_OOS 0.752 = 2.22x -> **do not quote a single ratio**

## A2 - ATTACK: hour-COHERENT placebo clocks (the permutation placebo of c114a was too weak)

The permutation placebo destroys hour-coherence, so it only shows 'the clock must be hour-aligned'.
It does NOT show that gold's own variance is the right profile. Three harder controls:

US500 cache loaded: 1481760 bars (2012-01..2026-06), IS bars used 628128
corr(log W_XAU, log W_US500) over bins where both > 0 = +0.734

| clock | IS ratio | OOS ratio |
|---|---|---|
| **XAU own variance (c114a)** | **0.339** | **0.752** |
| XAU profile shifted +6h | 1.258 | 1.669 |
| XAU profile shifted +12h | 1.131 | 1.163 |
| XAU profile time-reversed | 0.737 | 0.909 |
| US500 variance profile | 0.964 | 1.024 |

## A3 - ATTACK: is the collapse an artefact of c=12 and start=0.5R?

| c | start R | IS D(bar) | IS ratio | OOS D(bar) | OOS ratio |
|---|---|---|---|---|---|
| 6 | 0.3 | 0.0928 | **0.347** | 0.0818 | **0.678** |
| 6 | 0.5 | 0.0826 | **0.331** | 0.0765 | **0.695** |
| 6 | 1.0 | 0.0336 | **0.254** | 0.0368 | **0.756** |
| 12 | 0.3 | 0.0862 | **0.363** | 0.0657 | **0.771** |
| 12 | 0.5 | 0.0936 | **0.339** | 0.0685 | **0.752** |
| 12 | 1.0 | 0.0497 | **0.274** | 0.0442 | **0.705** |
| 24 | 0.3 | 0.0573 | **0.661** | 0.0479 | **0.828** |
| 24 | 0.5 | 0.0757 | **0.554** | 0.0525 | **0.874** |
| 24 | 1.0 | 0.0512 | **0.401** | 0.0420 | **0.652** |
| 48 | 0.3 | 0.0476 | **0.929** | 0.0367 | **0.957** |
| 48 | 0.5 | 0.0636 | **0.848** | 0.0427 | **0.960** |
| 48 | 1.0 | 0.0522 | **0.683** | 0.0396 | **0.775** |

ratio < 1 in 24 / 24 (c, startR, window) cells; median ratio 0.689; worst 0.960

## A4 - ★ THE ATTACK THAT MATTERS: homogeneity is not usefulness

c114a showed the budget clock makes the non-starter diagnosis *more homogeneous across hours*.
It did NOT show the diagnosis gets *better*. Here is the pooled discrimination of the same diagnosis.
(R enters only as the frequency P(final R > 0 | cell). No mean R. Appendix D2.)

| window | clock | n non-starters | P(R>0\|non-starter) | P(R>0\|started) | **discrimination (pp)** |
|---|---|---|---|---|---|
| IS 2010-2017 | bar | 5424 | 0.3628 | 0.7298 | **+36.70** |
| IS 2010-2017 | budget(cc) | 5776 | 0.3918 | 0.7158 | **+32.40** |
| OOS 2018-2026H1 | bar | 6009 | 0.3052 | 0.6744 | **+36.92** |
| OOS 2018-2026H1 | budget(cc) | 6374 | 0.3263 | 0.6744 | **+34.81** |

  IS 2010-2017: bar clock discriminates +36.70 pp, budget clock +32.40 pp -> budget/bar = 0.88
  OOS 2018-2026H1: bar clock discriminates +36.92 pp, budget clock +34.81 pp -> budget/bar = 0.94

A4 verdict: the budget clock discriminates WORSE pooled -> the collapse buys calibration, not power

## A5 - what the calibration actually buys: the worst entry-hour group's error

| window | clock | pooled F | worst group F | |worst - pooled| | max-min spread |
|---|---|---|---|---|---|
| IS 2010-2017 | bar | 0.3621 | 0.2111 (grp 21-23h) | 0.1510 | 0.2999 |
| IS 2010-2017 | budget(cc) | 0.3207 | 0.2700 (grp 21-23h) | 0.0507 | 0.0778 |
| OOS 2018-2026H1 | bar | 0.4488 | 0.5582 (grp 12-14h) | 0.1094 | 0.2142 |
| OOS 2018-2026H1 | budget(cc) | 0.4153 | 0.4897 (grp 03-05h) | 0.0744 | 0.1401 |

runtime 3.5 s