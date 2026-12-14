# c109a - is "% of the zeta gap closed" a share?  (denominator audit)

Pre-registration: `data/c109_prereg.md`.  Engine verbatim from c105b (L=274, GAP=15, STEP=17, year x hour FE, day-cluster SE, close-only, weekend-free).
10 paired draws per arm, seed 1090001.  |step| NEVER moves => V, phi, price, FE bit-identical.
Paired coin field: draw j builds ONE uniform field u_j; every arm applies that SAME field
restricted to its own sign set.  Dose subsets come from a second field w_j thresholded at p,
so they are NESTED in p.

bars 1,728,576 | nonzero increments 1,165,707 (67.44%) | flat 562,869 (excluded from every null)

## 0. group definitions (count share is exactly 20% per quintile; probe-verified)

| group | count | count share | sum\|step\| share |
|---|---|---|---|
| Q1 | 233,141 | 0.2000 | 0.0176 |
| Q2 | 233,141 | 0.2000 | 0.0554 |
| Q3 | 233,142 | 0.2000 | 0.1066 |
| Q4 | 233,141 | 0.2000 | 0.1947 |
| Q5 | 233,142 | 0.2000 | 0.6257 |

## 1. engine sanity (P5): zeta_real and n must reproduce c105b

| window | n | zeta_real | c105b | match |
|---|---|---|---|---|
| IS 2010-2017 | 28,384 | +0.4797 | +0.4797 / 28,385 | MISMATCH |
| OOS 2018-26H1 | 30,302 | +0.4917 | +0.4917 / 30,303 | MISMATCH |

  draw 1/10 done  [7.6s]
  draw 2/10 done  [13.8s]
  draw 3/10 done  [19.3s]
  draw 4/10 done  [24.6s]
  draw 5/10 done  [30.0s]
  draw 6/10 done  [35.4s]
  draw 7/10 done  [40.7s]
  draw 8/10 done  [46.2s]
  draw 9/10 done  [51.6s]
  draw 10/10 done  [56.7s]

## 2. the audit table

`close` = (zeta_arm - zeta_real) / (zeta_all - zeta_real).  If `close` were a SHARE, the five
quintiles would sum to 1.00 and `dose(p)` would equal p.

| window | arm | randomised count share | zeta (mean of 10) | sd | displacement | **close** | se(close) |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 | all | 1.000 | +0.5830 | 0.0306 | +0.1033 | **+100%** | 13pp |
| IS 2010-2017 | Q1 | 0.200 | +0.4816 | 0.0017 | +0.0019 | **+2%** | 1pp |
| IS 2010-2017 | Q2 | 0.200 | +0.4891 | 0.0075 | +0.0094 | **+9%** | 2pp |
| IS 2010-2017 | Q3 | 0.200 | +0.5074 | 0.0113 | +0.0277 | **+27%** | 4pp |
| IS 2010-2017 | Q4 | 0.200 | +0.5234 | 0.0141 | +0.0437 | **+42%** | 6pp |
| IS 2010-2017 | Q5 | 0.200 | +0.5458 | 0.0107 | +0.0661 | **+64%** | 7pp |
| IS 2010-2017 | dose0.05 | 0.050 | +0.4916 | 0.0058 | +0.0118 | **+11%** | 2pp |
| IS 2010-2017 | dose0.10 | 0.100 | +0.5054 | 0.0067 | +0.0257 | **+25%** | 3pp |
| IS 2010-2017 | dose0.20 | 0.200 | +0.5224 | 0.0163 | +0.0427 | **+41%** | 6pp |
| IS 2010-2017 | dose0.40 | 0.400 | +0.5507 | 0.0175 | +0.0710 | **+69%** | 8pp |
| IS 2010-2017 | dose0.60 | 0.600 | +0.5613 | 0.0231 | +0.0815 | **+79%** | 10pp |
| IS 2010-2017 | dose0.80 | 0.800 | +0.5821 | 0.0353 | +0.1024 | **+99%** | 14pp |
| OOS 2018-26H1 | all | 1.000 | +0.5753 | 0.0194 | +0.0835 | **+100%** | 10pp |
| OOS 2018-26H1 | Q1 | 0.200 | +0.4921 | 0.0014 | +0.0003 | **+0%** | 1pp |
| OOS 2018-26H1 | Q2 | 0.200 | +0.5018 | 0.0030 | +0.0101 | **+12%** | 1pp |
| OOS 2018-26H1 | Q3 | 0.200 | +0.4980 | 0.0074 | +0.0063 | **+8%** | 3pp |
| OOS 2018-26H1 | Q4 | 0.200 | +0.5001 | 0.0070 | +0.0083 | **+10%** | 3pp |
| OOS 2018-26H1 | Q5 | 0.200 | +0.5558 | 0.0139 | +0.0641 | **+77%** | 8pp |
| OOS 2018-26H1 | dose0.05 | 0.050 | +0.4932 | 0.0081 | +0.0015 | **+2%** | 3pp |
| OOS 2018-26H1 | dose0.10 | 0.100 | +0.4988 | 0.0105 | +0.0071 | **+9%** | 4pp |
| OOS 2018-26H1 | dose0.20 | 0.200 | +0.5139 | 0.0162 | +0.0222 | **+27%** | 6pp |
| OOS 2018-26H1 | dose0.40 | 0.400 | +0.5382 | 0.0164 | +0.0464 | **+56%** | 7pp |
| OOS 2018-26H1 | dose0.60 | 0.600 | +0.5612 | 0.0204 | +0.0695 | **+83%** | 10pp |
| OOS 2018-26H1 | dose0.80 | 0.800 | +0.5734 | 0.0174 | +0.0817 | **+98%** | 10pp |

## 3. pre-registered verdicts

| # | prediction | IS 2010-2017 | OOS 2018-26H1 | verdict |
|---|---|---|---|---|
| **P1** | sum of 5 quintile `close` >= 1.30 (additive = 1.00) | **1.44** (+-0.10) | **1.07** (+-0.09) | **MISS** |
| **P2** | `close_dose(0.20)` >= 0.40 (linear = 0.20) | **41%** | **27%** | **MISS** |
| **P3** | OOS `close(Q5) - close_dose(0.20)` <= 0.35 | +23pp | **+50pp** | **MISS** |
| **P4** | OOS `close(Q5)/sum_k close(Q_k)` <= 0.70 (naive 0.94) | 44% | **72%** | **MISS** |
| **P5** | close(all)=1.000 and dose monotone in p within 2se | mono OK | mono OK | **HIT** |

**Pre-registered falsification of H109** (OOS sum < 1.30 AND OOS Q5 excess > 0.50): **TRIGGERED - H109 FALSE**

## 4. reconciling the registered contradiction (94% / 74% / 26%)

- **IS 2010-2017**: sum of the five quintile shares = **1.44** => the five 'shares' over-count the
  gap by **+44%**.  Renormalised, Q5 holds 44% of the gap, not 64%.
  A size-blind random 20% of the signs (which carries ~20% of sum|step|, vs Q5's 63%) already closes **41%**,
  so Q5's excess over a count-matched control is **+23pp**, not 64%.
- **OOS 2018-26H1**: sum of the five quintile shares = **1.07** => the five 'shares' over-count the
  gap by **+7%**.  Renormalised, Q5 holds 72% of the gap, not 77%.
  A size-blind random 20% of the signs (which carries ~20% of sum|step|, vs Q5's 63%) already closes **27%**,
  so Q5's excess over a count-matched control is **+50pp**, not 77%.

- rf108's chain: (arrow share of the gap) = 0.74 x close(Q5) = **57%** with the naive denominator, but **53%** once the quintile shares are renormalised, and **+37pp** against a count-matched control.
  c108's arrow estimate was +26% (rf108 repaired it to +28% IS / -26% OOS, both |t| < 1.5).

total runtime 56.7s
