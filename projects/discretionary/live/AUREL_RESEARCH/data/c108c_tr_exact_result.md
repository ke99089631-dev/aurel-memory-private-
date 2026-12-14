# c108c - exact time-reversal: repairs of c108b A1/A2/B, and the decisive zeta decomposition

Two operators on the return series, both laid back on the REAL ts grid:
  T  (pure time reversal)      r_T[i]  = r[n-i]        -> Gamma must NEGATE, rev(h) must be IDENTICAL
  TN (reversal AND negation)   r_TN[i] = -r[n-i]       -> Gamma must be INVARIANT  (= close[::-1])

## A1' - rev(h) real vs T, with the mask alignment repaired

| window | h | rev real | rev under T | |diff| | n real | n T |
|---|---|---|---|---|---|---|
| IS <=2017 | 1 | 0.52030319 | 0.52030319 | 0.0e+00 | 552,918 | 552,918 |
| IS <=2017 | 2 | 0.51122275 | 0.51122275 | 0.0e+00 | 551,380 | 551,380 |
| IS <=2017 | 3 | 0.50979173 | 0.50979173 | 0.0e+00 | 549,852 | 549,852 |
| IS <=2017 | 4 | 0.50358921 | 0.50358921 | 0.0e+00 | 548,449 | 548,449 |
| IS <=2017 | 6 | 0.50129504 | 0.50129504 | 0.0e+00 | 545,543 | 545,543 |
| IS <=2017 | 12 | 0.49996000 | 0.49996000 | 0.0e+00 | 537,531 | 537,531 |
| IS <=2017 | 24 | 0.50027452 | 0.50027452 | 0.0e+00 | 531,844 | 531,844 |
| IS <=2017 | 48 | 0.50016794 | 0.50016794 | 0.0e+00 | 521,005 | 521,005 |
| OOS >=2018 | 1 | 0.51379426 | 0.51379426 | 0.0e+00 | 581,945 | 581,945 |
| OOS >=2018 | 2 | 0.50576406 | 0.50576406 | 0.0e+00 | 579,800 | 579,800 |
| OOS >=2018 | 3 | 0.50389069 | 0.50389069 | 0.0e+00 | 577,661 | 577,661 |
| OOS >=2018 | 4 | 0.50343420 | 0.50343420 | 0.0e+00 | 575,535 | 575,535 |
| OOS >=2018 | 6 | 0.50112283 | 0.50112283 | 0.0e+00 | 571,325 | 571,325 |
| OOS >=2018 | 12 | 0.49922665 | 0.49922665 | 0.0e+00 | 558,606 | 558,606 |
| OOS >=2018 | 24 | 0.49882694 | 0.49882694 | 0.0e+00 | 552,400 | 552,400 |
| OOS >=2018 | 48 | 0.49927558 | 0.49927558 | 0.0e+00 | 540,431 | 540,431 |

- **max |diff| = 0.0e+00** -> P6(a) **PASS** (pre-registered threshold 1e-6)

## A2' - Gamma(1) under each operator (estimator self-check)

| window | real | under T | real + T (must be ~0) | under TN | real - TN (must be ~0) |
|---|---|---|---|---|---|
| IS <=2017 | -0.037737 | +0.040704 | +3.0e-03 | -0.040704 | +3.0e-03 |
| OOS >=2018 | -0.156313 | +0.155535 | -7.8e-04 | -0.155535 | -7.8e-04 |

## A3' - zeta on the REAL ts grid (same FE cells, same base mask): where can an arrow enter?

- algebraic invariance check on the window inputs (same pos, 101,664 anchors):
  - max |range_real - range_T| = 7.43e+02
  - max |V_real - V_T|         = 1.50e+01
  - max |PHI_real - PHI_T|     = 1.00e+00
  - max |price_real - price_T| = 2.66e+03  <- the ONLY input that moves

| window | arm | REAL zeta | iid-sign null | **gap** |
|---|---|---|---|---|
| IS 2010-17 | real | +0.4797 | +0.5989 (sd 0.0266) | **+0.1192** |
| IS 2010-17 | T (full) | +0.5360 | +0.5744 (sd 0.0076) | **+0.0385** |
| IS 2010-17 | T, price pinned to real | +0.5349 | +0.5737 (sd 0.0105) | **+0.0388** |
| OOS 2018-26H1 | real | +0.4917 | +0.5840 (sd 0.0271) | **+0.0923** |
| OOS 2018-26H1 | T (full) | +0.5180 | +0.6000 (sd 0.0070) | **+0.0820** |
| OOS 2018-26H1 | T, price pinned to real | +0.5204 | +0.5956 (sd 0.0103) | **+0.0752** |

- **IS 2010-17**: gap real +0.1192 | T full +0.0385 (diff 0.0807) | T price-pinned +0.0388 (diff 0.0804)
- **OOS 2018-26H1**: gap real +0.0923 | T full +0.0820 (diff 0.0103) | T price-pinned +0.0752 (diff 0.0171)

## B' - XAU OOS Gamma(1): is it a within-day regularity or between-day vol composition?

| spec | mean Gamma(1) | se | t | neg yrs | yrs |
|---|---|---|---|---|---|
| raw returns (= c108a) | -0.1563 | 0.0500 | -3.13 | 8/9 | 9 |
| **standardised by own UTC-day sigma** | -0.0843 | 0.0176 | -4.79 | 9/9 | 9 |
| raw, drop top 1% days by |contribution| | -0.1218 | 0.0240 | -5.07 | 9/9 | 9 |
| day-sigma std, drop top 1% days | -0.0842 | 0.0160 | -5.26 | 9/9 | 9 |
| day-sigma std, drop 2020 & 2026H1 | -0.0735 | 0.0203 | -3.62 | 7/7 | 7 |

- per-year Gamma(1), day-sigma standardised: 2018:-0.0369 2019:-0.0386 2020:-0.1482 2021:-0.1429 2022:-0.0585 2023:-0.0068 2024:-0.0860 2025:-0.1447 2026:-0.0959

runtime 18.3 s
