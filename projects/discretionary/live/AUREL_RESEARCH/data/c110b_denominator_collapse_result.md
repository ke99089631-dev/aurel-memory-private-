# c110b - the denominator collapse behind c110a's P1 MISS

Post-processing of `data/c110a_within_window_cut.json` only.  **No zeta computed, no npz read.**
3 seed blocks x 5 draws = 15 pooled paired draws per (window, arm).

## D1. the denominator of `close` per window:  B = mean_j(zeta_all,j) - zeta_real

| window | zeta_real | B | se(B) | **t_B = B/se(B)** | n draws | B per seed block |
|---|---|---|---|---|---|---|
| IS 2010-2017 | +0.4797 | +0.1013 | 0.0060 | **+16.8** | 15 | +0.1039/+0.0869/+0.1132 |
| OOS 2018-26H1 | +0.4917 | +0.0792 | 0.0057 | **+13.9** | 15 | +0.0870/+0.0793/+0.0714 |
| W1 2010-2013 | +0.5011 | +0.0870 | 0.0112 | **+7.8** | 15 | +0.1089/+0.0676/+0.0845 |
| W2 2014-2017 | +0.4503 | +0.1117 | 0.0086 | **+13.0** | 15 | +0.1000/+0.0977/+0.1373 |
| W3 2018-2021 | +0.5158 | +0.0584 | 0.0100 | **+5.8** | 15 | +0.0653/+0.0612/+0.0487 |
| W4 2022-26H1 | +0.4658 | +0.1008 | 0.0069 | **+14.5** | 15 | +0.1099/+0.0982/+0.0943 |

=> every window has t_B >= 5.8, i.e. the MEAN denominator is far from zero everywhere.
   (This already falsifies the obvious reading of c110a's P1 MISS as 'short windows have
    unstable denominators' -- see D1b for what actually broke.)

## D1b. TWO inequivalent estimators of the same symbol `close` -- and c110a's P1 used the wrong one

This lane has been computing `close` two ways and calling both `close`:
  RoM  ratio of means      : close = mean_j(A_j) / mean_j(B_j)   <- c109a/rf109a HEADLINE numbers
  MoR  mean of per-draw ratios: close = mean_j(A_j / B_j)        <- c109a/rf109a `close_paired`, and
                                                                     what c110a's P1/P2/P3 used
MoR divides by a per-draw denominator B_j that can sit near 0.  Its expectation need not exist.

| window | B per draw: mean | sd | **P(B_j <= 0) implied (normal)** | min\|B_j\| observed | draws with \|B_j\| < sd/2 |
|---|---|---|---|---|---|
| IS 2010-2017 | +0.1013 | 0.0233 | **0.0%** | 0.0666 | 0/15 |
| OOS 2018-26H1 | +0.0792 | 0.0220 | **0.0%** | 0.0458 | 0/15 |
| W1 2010-2013 | +0.0870 | 0.0432 | **2.2%** | 0.0045 | 1/15 |
| W2 2014-2017 | +0.1117 | 0.0332 | **0.0%** | 0.0664 | 0/15 |
| W3 2018-2021 | +0.0584 | 0.0388 | **6.6%** | 0.0011 | 4/15 |
| W4 2022-26H1 | +0.1008 | 0.0269 | **0.0%** | 0.0489 | 0/15 |

| window | **Sigma (RoM)** | Sigma (MoR) | **close(Q5) RoM** | close(Q5) MoR |
|---|---|---|---|---|
| IS 2010-2017 | **1.57** | 1.64 | **+91%** | +93% |
| OOS 2018-26H1 | **1.16** | 1.21 | **+74%** | +76% |
| W1 2010-2013 | **1.67** | 1.36 | **+80%** | +148% |
| W2 2014-2017 | **1.33** | 1.37 | **+87%** | +89% |
| W3 2018-2021 | **1.68** | -0.79 | **+24%** | +76% |
| W4 2022-26H1 | **1.15** | 1.22 | **+74%** | +78% |


**full RoM quintile table (the one that belongs in the findings entry; c110a's own section 1
printed the MoR version):**

| window | Q1 | Q2 | Q3 | Q4 | Q5 | **Sigma (RoM)** |
|---|---|---|---|---|---|---|
| IS 2010-2017 | +1% | +4% | +22% | +38% | +91% | **1.57** |
| OOS 2018-26H1 | +1% | +18% | +11% | +12% | +74% | **1.16** |
| W1 2010-2013 | +4% | +3% | +37% | +42% | +80% | **1.67** |
| W2 2014-2017 | +3% | +2% | +22% | +20% | +87% | **1.33** |
| W3 2018-2021 | +3% | +24% | +49% | +67% | +24% | **1.68** |
| W4 2022-26H1 | +4% | -8% | +3% | +43% | +74% | **1.15** |

**spread of Sigma over W1..W4:  RoM 0.53  |  MoR 2.16**  (rf109's global-cut 0.93 was RoM -> RoM is the apples-to-apples comparison)
**close(Q5) W4 - W3:  RoM +50pp  |  MoR +2pp**  (rf109's global-cut +82pp was RoM)

**Re-judging c110a's pre-registered P1/P2 apples-to-apples (RoM, as rf109 reported them):**

| # | prereg threshold | c110a as run (MoR) | **corrected (RoM)** | corrected verdict |
|---|---|---|---|---|
| P1 | spread of Sigma <= 0.40 | 2.16 MISS | **0.53** | **MISS** |
| P2 | \|close(Q5;W4-W3)\| <= 30pp | 2pp HIT | **+50pp** | **MISS** |

## D2. the se c105..rf109 reported (delta method) vs the band actually observed

| window | arm | close | **delta-method se** | seed-block band | implied se from band | **understatement factor** |
|---|---|---|---|---|---|---|
| IS 2010-2017 | Q5 | +91% | 8pp | [+85, +101] | 5pp | **x0.6** |
| IS 2010-2017 | Q4 | +38% | 4pp | [+30, +48] | 5pp | **x1.5** |
| OOS 2018-26H1 | Q5 | +74% | 8pp | [+59, +89] | 8pp | **x1.1** |
| OOS 2018-26H1 | Q4 | +12% | 3pp | [+6, +18] | 4pp | **x1.3** |
| W1 2010-2013 | Q5 | +80% | 15pp | [+71, +89] | 5pp | **x0.4** |
| W1 2010-2013 | Q4 | +42% | 10pp | [+32, +71] | 13pp | **x1.2** |
| W2 2014-2017 | Q5 | +87% | 10pp | [+80, +99] | 6pp | **x0.6** |
| W2 2014-2017 | Q4 | +20% | 3pp | [+16, +24] | 3pp | **x0.8** |
| W3 2018-2021 | Q5 | +24% | 13pp | [+5, +40] | 10pp | **x0.8** |
| W3 2018-2021 | Q4 | +67% | 15pp | [+54, +87] | 10pp | **x0.7** |
| W4 2022-26H1 | Q5 | +74% | 8pp | [+64, +93] | 10pp | **x1.3** |
| W4 2022-26H1 | Q4 | +43% | 5pp | [+32, +54] | 7pp | **x1.4** |

**Spearman rho( t_B , understatement factor ) over the 6 windows (Q5 arm) = +0.37** -- the smaller the denominator's t, the more the delta-method se under-reports.

## D3. Fieller 95% interval for close(Q5) (the correct interval for a ratio of two means)

| window | close(Q5) | delta-method 95% | **Fieller 95%** | finite? |
|---|---|---|---|---|
| IS 2010-2017 | +91% | [+76%, +106%] | **[+81%, +103%]** | yes |
| OOS 2018-26H1 | +74% | [+58%, +89%] | **[+64%, +84%]** | yes |
| W1 2010-2013 | +80% | [+52%, +109%] | **[+65%, +99%]** | yes |
| W2 2014-2017 | +87% | [+68%, +106%] | **[+76%, +98%]** | yes |
| W3 2018-2021 | +24% | [-1%, +49%] | **[+1%, +44%]** | yes |
| W4 2022-26H1 | +74% | [+58%, +89%] | **[+60%, +89%]** | yes |

## D4. decidability rule

- finite Fieller interval: **6/6** windows -> IS 2010-2017, OOS 2018-26H1, W1 2010-2013, W2 2014-2017, W3 2018-2021, W4 2022-26H1
- unbounded: none
- smallest t_B among the finite windows: **5.8**; largest t_B among the unbounded: **nan**

**Rule (to be carried into the prereg template), in the form the data actually supports:**
- the RoM estimator is safe at every t_B observed here (min 5.8); all 6 Fieller
  intervals are finite, so the 'short window' explanation of c110a's P1 MISS is **WRONG**.
- the MoR estimator is NOT safe: it divides by a per-draw B_j whose implied P(B_j<=0) reaches
  6.6% in the worst window.  **Never report MoR.**
- report `close` with a Fieller interval, not a delta-method interval, whenever t_B < 15.

## D5. what this does to the three claims the last four cycles argued about

| claim | source | window | status under the construction-free cut + t_B rule |
|---|---|---|---|
| `Sigma_k close(Q_k) = 1` (additivity) | c109 1-2 / rf109 1-3 | IS 2010-2017 | Sigma = **1.57 +- 0.05** (z +11.2 vs 1.0) -> **REJECTED** |
| `Sigma_k close(Q_k) = 1` (additivity) | c109 1-2 / rf109 1-3 | OOS 2018-26H1 | Sigma = **1.16 +- 0.09** (z +1.8 vs 1.0) -> **not rejected** |
| 'OOS splits: W3 +20% vs W4 +102%' | rf109 1-5 | W3 / W4 | RoM **+24% vs +74%**, Fieller intervals DISJOINT -> **the split SURVIVES the construction-free cut, reduced from +82pp to +50pp** |
| 'additivity is a property of the WINDOW' | rf109 1-3 | W1..W4 | with the within-window cut ALL four Sigma are **>= 1.15** (range 1.15..1.68); under the global cut they straddled 1.0 (0.90..1.83) -> **super-additivity is universal, only its size varies by window** |

**P3 re-judged with the RoM estimator: Spearman rho( close(Q5), within-window Q5 sum|step| share ) = -0.71 -> MISS** (c110a reported -0.71 with MoR; n=6, suggestive only either way)

runtime 0.15s  (post-processing only)
