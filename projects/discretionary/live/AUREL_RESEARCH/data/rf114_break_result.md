# rf114 - breaking cycle114 (the variance-budget clock)

## 0. BREAK CRITERIA, FIXED BEFORE ANY NUMBER BELOW WAS COMPUTED

| id | attack | BROKEN if |
|---|---|---|
| B0 | replication gate | I cannot reproduce c114b A1 (0.339 / 0.752) within +-0.010 |
| B1 | cache ceiling / censoring | >=25% of OOS paths have the budget clock unresolvable inside the stored path |
| B2 | look-till-exit clock (k=L, ZERO variance info, pure look-ahead) | its D <= D(budget) in both windows |
| B3 | aligned-but-dumb clocks | any of them reaches ratio <= 1.15x the real ratio in BOTH windows |
| B4 | entry-hour partition dependence | OOS ratio >= 1.00 under any equally defensible 8-group partition |
| B5 | regime subsets (4 blocks) | >=1 block has ratio >= 1.00 |
| B6 | n-weighted dispersion | OOS ratio >= 0.95 |
| B7 | month-block bootstrap CI on the ratio | 90% CI of the OOS ratio contains 1.00 |
| B8 | doubled execution cost in the start threshold | OOS ratio >= 0.95 |
| B9 | horizon claim (1-5 'effect dies at 4h') | >50% of OOS paths are ceiling-bound at c=48 |
| B10 | P3 independence | an aligned-but-dumb clock also reaches P3 sd ratio <= 0.85 in both windows |

## B0 - replication gate

| window | n | D(bar) | D(budget) | ratio | c114b A1 | delta |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | 0.0936 | 0.0318 | **0.339** | 0.339 | +0.000 |
| OOS 2018-2026H1 | 10901 | 0.0685 | 0.0515 | **0.752** | 0.752 | -0.000 |

B0: **PASS** - c114b A1 reproduced; every number below is computed on the same objects.

## B1 - ATTACK: the stored path is TRUNCATED at 49 bars, and the budget clock runs into that ceiling

c114 §7-4 left the truncation rule unexplained. It is exact:
  **len(mfe) == min(hold+1, 49) for 19404 / 19404 paths** -> the cache stores at most 49 bars (~4h) of every path.
  hold max 288 but len(mfe) max 49; 4601 paths (23.7%) are cut by the ceiling, not by their exit.

So `k = min(k_budget, L)` is NOT 'the position had already closed' (what the prereg §3 assumed when it
called the measurement censoring-free). For a quiet entry hour the budget clock needs ~1/0.25 = 4x more
bars than the bar clock, i.e. ~48 - exactly the ceiling. Where it cannot resolve, the clock silently
becomes **'look at the whole stored path'**, whose length is set by the realised exit, not by variance.

| window | n | budget clock UNRESOLVED inside stored path (k_req>L) | of which ceiling-bound (L==49) | median k_req(12) |
|---|---|---|---|---|
| IS 2010-2017 | 8503 | 2120 (**24.9%**) | 85 | 10 |
| OOS 2018-2026H1 | 10901 | 4031 (**37.0%**) | 91 | 10 |

| 3h group | n (OOS) | median k_req(12) | unresolved %% (OOS) | F(bar,12) OOS | F(budget,12) OOS |
|---|---|---|---|---|---|
| 00-02h | 1295 | 15 | 49.2% | 0.4502 | 0.4703 |
| 03-05h | 1021 | 18 | 49.3% | 0.4094 | 0.4897 |
| 06-08h | 1512 | 11 | 44.9% | 0.4643 | 0.4484 |
| 09-11h | 1406 | 11 | 38.1% | 0.4438 | 0.4139 |
| 12-14h | 2003 | 4 | 28.7% | 0.5582 | 0.4199 |
| 15-17h | 1730 | 7 | 21.8% | 0.4497 | 0.3584 |
| 18-20h | 1227 | 14 | 35.0% | 0.3439 | 0.3496 |
| 21-23h | 707 | 17 | 41.7% | 0.3494 | 0.3791 |

Decomposition of F(budget,12) into the part the clock actually resolved and the part it did not:

| window | share resolved | F(budget) \| resolved | share unresolved | F(budget) \| unresolved | F(bar) \| unresolved |
|---|---|---|---|---|---|
| IS 2010-2017 | 0.751 | 0.2516 | 0.249 | 0.5288 | 0.5061 |
| OOS 2018-2026H1 | 0.630 | 0.3655 | 0.370 | 0.5001 | 0.4855 |

Ratio recomputed on paths where BOTH clocks resolve strictly inside the stored path (k_req<=L and L>=12):
(caveat, stated up front: this conditions on hold, which is outcome-correlated. It is applied identically
 to both clocks, so the *comparison* is apples-to-apples, but the subsample is not the population.)

| window | n kept | D(bar) | D(budget) | **ratio** | vs as-is |
|---|---|---|---|---|---|
| IS 2010-2017 | 5366 | 0.1042 | 0.0225 | **0.216** | 0.339 |
| OOS 2018-2026H1 | 5565 | 0.0990 | 0.0579 | **0.585** | 0.752 |

B1 verdict: unresolved share OOS = 37.0% (threshold 25%) -> **BROKEN**

## B2 - ATTACK: a clock with ZERO variance information reproduces the collapse

The 'look-till-exit' clock: k = L for every path. It contains no profile, no hour, no variance -
only the realised exit (pure look-ahead). If it collapses the curves as well as the budget clock does,
then what the budget clock buys in quiet hours is *more look*, not *the right clock*.

| window | D(bar) | D(budget) | D(look-till-exit) | exit/bar | budget/bar |
|---|---|---|---|---|---|
| IS 2010-2017 | 0.0936 | 0.0318 | 0.0640 | **0.683** | 0.339 |
| OOS 2018-2026H1 | 0.0685 | 0.0515 | 0.0430 | **0.628** | 0.752 |

B2 verdict: look-till-exit D <= budget D in both windows -> **survived**

## B3 - ATTACK: c114 §1-4 only tried MIS-aligned placebos. Here are ALIGNED but dumb ones.

Every control in c114 §1-4 (shift +6h/+12h, time-reverse, US500) breaks the alignment. None of them
keeps the alignment and throws away the variance detail. These four do:

per-group constant dilation c_g (3h groups, median k_req(12) on IS only): 00-02h:15 03-05h:19 06-08h:11 09-11h:11 12-14h:4 15-17h:7 18-20h:14 21-23h:16
binary clock levels: quiet 0.2289 / active 1.7714 (ratio 7.74x) | rank clock keeps order only | 2-harmonic clock = DC+2 daily harmonics, identical every weekday

| clock | variance info retained | IS ratio | OOS ratio | <=1.15x real in BOTH? |
|---|---|---|---|---|
| **XAU full 336-bin variance profile (c114)** | everything | **0.339** | **0.752** | - |
| per-group constant dilation (8 ints) | none (8 fitted ints) | 0.419 | 0.670 | no |
| binary two-level aligned | 2 levels | 0.594 | 0.989 | no |
| rank-only (order kept, magnitudes destroyed) | order only | 0.633 | 0.818 | no |
| 2 daily harmonics (no weekend structure) | smooth daily only | 0.599 | 0.804 | no |

B3 verdict: an aligned clock that throws the variance detail away matches the real one -> **survived**

## B4 - ATTACK: the ratio is a dispersion across an ARBITRARY entry-hour partition

c114 reports one partition (jh//3). The 3h boundaries at 00/03/06... are not privileged.

| partition | n groups | IS ratio | OOS ratio | OOS >= 1.00? |
|---|---|---|---|---|
| jh//3 (c114) | 8 | 0.339 | **0.752** | no |
| boundary +1h | 8 | 0.283 | **0.594** | no |
| boundary +2h | 8 | 0.289 | **0.738** | no |
| equal-count 8 (by hour) | 8 | 0.373 | **0.669** | no |
| 4 groups of 6h | 4 | 0.324 | **0.761** | no |
| 12 groups of 2h | 12 | 0.346 | **0.667** | no |

B4 verdict: **survived (sign is partition-stable)**

## B5 - ATTACK: regime subsets (c114 only ever split 2010-2017 / 2018-2026)

| block | n | D(bar) | D(budget) | **ratio** | >=1.00? |
|---|---|---|---|---|---|
| 2010-2013 | 4863 | 0.0921 | 0.0338 | **0.367** | no |
| 2014-2017 | 3640 | 0.1001 | 0.0394 | **0.394** | no |
| 2018-2021 | 4436 | 0.0764 | 0.0343 | **0.449** | no |
| 2022-2026H1 | 6465 | 0.0689 | 0.0614 | **0.892** | no |

B5 verdict: **survived**

## B6 - ATTACK: D is an UNWEIGHTED sd across groups, so a 600-path group counts as much as a 3000-path one

| window | D_w(bar) | D_w(budget) | **ratio (n-weighted)** | ratio (unweighted, c114) |
|---|---|---|---|---|
| IS 2010-2017 | 0.0907 | 0.0281 | **0.310** | 0.339 |
| OOS 2018-2026H1 | 0.0653 | 0.0460 | **0.705** | 0.752 |

B6 verdict: **survived**

## B7 - ATTACK: c114 quotes the ratio as a POINT ESTIMATE with no interval anywhere

Month-block bootstrap (resample calendar months with replacement, B=800), 8-group reading:

| window | point | boot median | **90% CI** | P(ratio >= 1.00) | P(ratio > 0.70) |
|---|---|---|---|---|---|
| IS 2010-2017 | 0.339 | 0.362 | **[0.265, 0.482]** | 0.000 | 0.000 |
| OOS 2018-2026H1 | 0.752 | 0.762 | **[0.614, 0.913]** | 0.005 | 0.767 |

B7 verdict: **survived (OOS CI excludes 1.00)**

## B8 - ATTACK: double the execution cost (c114 §7-5 admits zero cost was applied)

`mfe` is in R, and `risk` is the per-path R denominator in USD, so a USD cost converts exactly:
round-trip spread measured in c113 = 0.32 USD -> cost_R = 0.32/risk. Doubled = 0.64/risk.
risk: p10 3.00 / median 3.56 / p90 6.73 USD -> cost_R median 0.0899 (1x), 0.1798 (2x)

| start threshold | IS D(bar) | IS ratio | OOS D(bar) | **OOS ratio** |
|---|---|---|---|---|
| 0.5R (c114) | 0.0936 | **0.339** | 0.0685 | **0.752** |
| 0.5R + 1x cost | 0.0872 | **0.338** | 0.0702 | **0.692** |
| 0.5R + 2x cost | 0.0784 | **0.320** | 0.0694 | **0.636** |
| 0.5R + 4x cost | 0.0611 | **0.277** | 0.0625 | **0.575** |

B8 verdict: **survived**

## B9 - ATTACK: c114 §1-5 ('the effect dies by 4 hours') is the 49-bar ceiling, not the market

At clock c the budget clock needs ~c/w bars. The quiet groups have w~0.25, so c=48 needs ~192 bars.
The cache stores 49. The two clocks are therefore FORCED to converge as c grows - with no market content.

| c | median k_req (OOS) | ceiling-bound share OOS (k_req>L) | k_req>49 share OOS | OOS ratio (c114 A3) |
|---|---|---|---|---|
| 6 | 5 | **19.2%** | 0.5% | 0.695 |
| 12 | 10 | **37.0%** | 1.0% | 0.752 |
| 24 | 20 | **57.6%** | 2.2% | 0.874 |
| 48 | 40 | **82.2%** | 32.4% | 0.960 |

B9 verdict: **BROKEN (the horizon decay is mechanical)**

## B10 - ATTACK: is P3 independent evidence, or a restatement of P1?

P3 measures sd of P(R>0 | non-starter) across groups. The non-starter SET changes with the clock, so any
clock that equalises the non-start RATE across hours equalises how adversely selected the non-starters are.

| clock | variance info | IS sd | OOS sd | IS ratio | OOS ratio | <=0.85 both? |
|---|---|---|---|---|---|---|
| bar (baseline) | - | 0.0682 | 0.0572 | 1.000 | 1.000 | - |
| budget (c114) | full | 0.0354 | 0.0331 | **0.519** | **0.580** | **YES** |
| per-group constant dilation | 8 ints | 0.0348 | 0.0333 | **0.510** | **0.582** | **YES** |
| binary two-level | 2 levels | 0.0427 | 0.0287 | **0.626** | **0.503** | **YES** |
| look-till-exit (k=L) | NONE | 0.0602 | 0.0517 | **0.883** | **0.905** | no |

B10 verdict: **BROKEN (P3 is not independent evidence for a VARIANCE clock)**

## multiple testing - the size of the specification family actually explored

ratio cells computed in this file (partitions x windows + dumb clocks x windows): n=20, median 0.616, min 0.283, max 0.989, share >= 1.00 = 0.0%
c114 pre-registered 3 predictions and reported 2 hits; P1 (the main one) MISSED at the prereg-mandated 8 groups.

## VERDICT TABLE

| attack | result |
|---|---|
| B1 cache ceiling / censoring | **BROKEN** |
| B2 look-till-exit clock | survived |
| B3 aligned-but-dumb clocks | survived |
| B4 partition dependence | survived |
| B5 regime subsets | survived |
| B6 n-weighted D | survived |
| B7 bootstrap CI | survived |
| B8 doubled cost | survived |
| B9 horizon artefact | **BROKEN** |
| B10 P3 independence | **BROKEN** |

hits 3 / 10

runtime 7.3 s