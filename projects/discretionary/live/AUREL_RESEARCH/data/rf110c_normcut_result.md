# rf110c -- K4: causal, window-free, BETTER-balanced group definition

u_i = |step_i| / mean(|step| over the previous 274 bars); global quintiles of u.
Composition (from the pre-zeta probe): Q5 count share 19.45-20.55% (spread 1.10pp),
Q5 sum|step| share spread 3.6pp -- vs c110's within-window cut 0.00pp / 7.7-8.3pp.
**This cut dominates c110's on the very residual c110 section 5 named as its own worst**
**weakness, and unlike c110's it uses no window-internal information.**
Engine verbatim from `c110a_within_window_cut.py`.  3 blocks x 5 draws, seeds [1101001, 1101002, 1101003].  RoM + Fieller.

  block 1/3 seed 1101001  draw 1/5  [5.1s]
  block 1/3 seed 1101001  draw 2/5  [8.2s]
  block 1/3 seed 1101001  draw 3/5  [11.3s]
  block 1/3 seed 1101001  draw 4/5  [14.3s]
  block 1/3 seed 1101001  draw 5/5  [19.3s]
  block 2/3 seed 1101002  draw 1/5  [22.8s]
  block 2/3 seed 1101002  draw 2/5  [26.2s]
  block 2/3 seed 1101002  draw 3/5  [29.6s]
  block 2/3 seed 1101002  draw 4/5  [33.0s]
  block 2/3 seed 1101002  draw 5/5  [36.3s]
  block 3/3 seed 1101003  draw 1/5  [40.1s]
  block 3/3 seed 1101003  draw 2/5  [43.9s]
  block 3/3 seed 1101003  draw 3/5  [47.2s]
  block 3/3 seed 1101003  draw 4/5  [52.5s]
  block 3/3 seed 1101003  draw 5/5  [58.0s]

## 1. close(Q_k) under the causal normalised cut

| window | n | Q5 count share | Q5 mag share | Q1 | Q2 | Q3 | Q4 | **Q5** | Fieller(Q5) | **Sigma** | se | c110 within-cut Q5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 28,384 | 19.81% | 47.9% | +1% | +3% | +17% | +36% | **+90%** | [+81, +99] | **1.47** | 0.09 | +91% |
| OOS 2018-26H1 | 30,302 | 20.18% | 46.2% | -1% | -1% | +7% | +10% | **+95%** | [+84, +106] | **1.10** | 0.08 | +74% |
| W1 2010-2013 | 14,082 | 19.70% | 47.8% | +2% | +8% | +18% | +51% | **+90%** | [+77, +104] | **1.69** | 0.16 | +80% |
| W2 2014-2017 | 14,302 | 19.92% | 48.1% | +0% | -1% | +17% | +25% | **+90%** | [+80, +100] | **1.31** | 0.07 | +87% |
| W3 2018-2021 | 14,315 | 20.28% | 46.9% | -1% | +3% | +18% | +11% | **+70%** | [+50, +90] | **1.00** | 0.14 | +24% |
| W4 2022-26H1 | 15,987 | 20.09% | 45.9% | -1% | -4% | -2% | +11% | **+114%** | [+96, +136] | **1.18** | 0.11 | +74% |
| H5 2018-2019 | 7,141 | 20.55% | 47.1% | +2% | +11% | +16% | +38% | **+78%** | [+66, +91] | **1.45** | 0.07 | - |
| H6 2020-2021 | 7,174 | 20.01% | 46.8% | -106% | -153% | +33% | -647% | **-211%** | [+nan, +nan] | **-10.84** | 26.73 | - |
| H7 2022-2023 | 7,117 | 20.48% | 47.7% | +3% | +7% | -21% | +31% | **+124%** | [+95, +170] | **1.44** | 0.23 | - |
| H8 2024-26H1 | 8,870 | 19.79% | 45.4% | -3% | -9% | +9% | +3% | **+109%** | [+90, +131] | **1.08** | 0.11 | - |

**K4: close(Q5;W3) = +70%  close(Q5;W4) = +114%  gap = +44pp +-14pp; Fieller disjoint = YES**
(c110's within-window cut on the same two windows: +24% vs +74%, gap +50pp, disjoint YES)
**K4 verdict: SURVIVED** (prereg: BROKEN if |gap| <= 25pp or sign flips; SURVIVED if >= +40pp)

**K3 under this cut: windows with Sigma < 1.00 = 2/10 ['W3 2018-2021', 'H6 2020-2021']**

total runtime 58.1s
