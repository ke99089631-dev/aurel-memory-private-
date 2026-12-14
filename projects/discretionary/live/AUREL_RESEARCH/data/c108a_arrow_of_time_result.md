# c108a - the arrow of time at M5 (PRE-REGISTERED main test)

Gamma(k) = [E r_t^2 r_{t-k} - E r_t r_{t-k}^2] / sigma_y^3 ; year = unit of inference.
Null N_TR = exact day-reversal (A_d <-> B_d), 200 draws, seed 1080001. Null centre is 0 by construction.

## 1. main cells (k=1, 5-minute arrow)

| market | window | yrs | **Gamma(1)** | 95% CI | L(1) | M(1) | neg yrs | null mean | null sd | **z** | yr sd / null sd |
|---|---|---|---|---|---|---|---|---|---|---|---|
| XAU | IS <=2017 | 8 | **-0.0377** | [-0.1325,+0.0570] | -0.0369 | +0.0008 | 4/8 | +0.01238 | 0.06630 | **-0.6** | 0.73 |
| XAU | OOS >=2018 | 9 | **-0.1563** | [-0.2543,-0.0583] | -0.1323 | +0.0240 | 8/9 | -0.00512 | 0.03909 | **-4.0** | 1.28 |
| US500 | IS <=2017 | 6 | **-0.2428** | [-0.7859,+0.3003] | -0.0993 | +0.1435 | 4/6 | +0.00689 | 0.22301 | **-1.1** | 1.24 |
| US500 | OOS >=2018 | 9 | **-0.1187** | [-0.3023,+0.0649] | -0.0227 | +0.0960 | 7/9 | -0.00231 | 0.08096 | **-1.5** | 1.16 |
| US100 | IS <=2017 | 6 | **-0.3579** | [-0.4541,-0.2618] | -0.1604 | +0.1976 | 6/6 | -0.00564 | 0.08893 | **-4.0** | 0.55 |
| US100 | OOS >=2018 | 9 | **-0.1292** | [-0.2683,+0.0099] | -0.0439 | +0.0854 | 6/9 | +0.00122 | 0.08505 | **-1.5** | 0.83 |

Bonferroni(6) threshold for the 6 judged cells: |z| >= 2.64.

## 2. P3 null calibration: |null mean| <= 0.1*|Gamma_US500(1)|max = 0.02428

- violations: **0** / 6  -> P3 PASS

## 3. lag profile (k = 1,2,3,6,12 bars = 5..60 min)

| market | window | Gamma(1) | Gamma(2) | Gamma(3) | Gamma(6) | Gamma(12) |
|---|---|---|---|---|---|---|
| XAU | IS <=2017 | -0.0377 | -0.0206 | -0.0491 | -0.0326 | -0.0765 |
| XAU | OOS >=2018 | -0.1563 | -0.0934 | -0.0533 | -0.0740 | -0.0352 |
| US500 | IS <=2017 | -0.2428 | -0.1628 | -0.1402 | -0.0538 | +0.0119 |
| US500 | OOS >=2018 | -0.1187 | +0.3577 | +0.1489 | -0.0868 | +0.1346 |
| US100 | IS <=2017 | -0.3579 | -0.0708 | -0.2283 | +0.0464 | -0.0567 |
| US100 | OOS >=2018 | -0.1292 | +0.0975 | -0.0639 | -0.1276 | -0.0155 |

## 4. per-year Gamma(1)  [D2: regime structure printed, NOT used as an edge claim]

- **XAU**: 2010:-0.1753 2011:-0.1343 2012:+0.0303 2013:+0.1928 2014:+0.0691 2015:-0.1730 2016:+0.0289 2017:-0.1405 2018:-0.0682 2019:-0.0655 2020:-0.2816 2021:-0.2436 2022:-0.2029 2023:+0.1532 2024:-0.1270 2025:-0.2205 2026:-0.3505
- **US500**: 2012:+0.3924 2013:-0.3784 2014:-0.1081 2015:+0.2764 2016:-1.5009 2017:-0.1380 2018:-0.1351 2019:+0.0409 2020:-0.7533 2021:-0.1577 2022:-0.0213 2023:-0.0839 2024:-0.0239 2025:+0.2939 2026:-0.2279
- **US100**: 2012:-0.2600 2013:-0.4369 2014:-0.2038 2015:-0.3238 2016:-0.3908 2017:-0.5323 2018:-0.1903 2019:-0.0226 2020:-0.6159 2021:-0.2358 2022:+0.0238 2023:-0.0921 2024:-0.1556 2025:+0.0674 2026:+0.0582

## 5. C1 (pre-registered) - tail artefact? winsorise |r| at year-internal 99.5%

| market | window | Gamma(1) raw | Gamma(1) winsorised | ratio | verdict |
|---|---|---|---|---|---|
| XAU | IS <=2017 | -0.0377 | -0.0314 | +0.83 | survives |
| XAU | OOS >=2018 | -0.1563 | -0.0740 | +0.47 | survives |
| US500 | IS <=2017 | -0.2428 | -0.0584 | +0.24 | TAIL ARTEFACT (|ratio|<0.3) |
| US500 | OOS >=2018 | -0.1187 | -0.0480 | +0.40 | survives |
| US100 | IS <=2017 | -0.3579 | -0.0857 | +0.24 | TAIL ARTEFACT (|ratio|<0.3) |
| US100 | OOS >=2018 | -0.1292 | -0.0559 | +0.43 | survives |

note: sigma_y is kept at the RAW value so the two columns are in the same units.

## 6. C2 (pre-registered) - staleness artefact? re-pair on the NON-FLAT chain

| market | flat% | window | Gamma(1) raw | Gamma(1) non-flat chain | ratio | sign flip? |
|---|---|---|---|---|---|---|
| XAU | 7.0% | IS <=2017 | -0.0377 | -0.0462 | +1.22 | no |
| XAU | 7.0% | OOS >=2018 | -0.1563 | -0.1751 | +1.12 | no |
| US500 | 25.7% | IS <=2017 | -0.2428 | -156.5476 | +644.82 | no |
| US500 | 25.7% | OOS >=2018 | -0.1187 | -0.0666 | +0.56 | no |
| US100 | 24.0% | IS <=2017 | -0.3579 | -0.7293 | +2.04 | no |
| US100 | 24.0% | OOS >=2018 | -0.1292 | -0.0535 | +0.41 | no |

## 7. C3 (pre-registered) - within-year shuffle placebo (order fully destroyed)

| market | window | placebo mean Gamma | placebo sd | N_TR null sd | real Gamma |
|---|---|---|---|---|---|
| XAU | IS <=2017 | +0.00201 | 0.01694 | 0.06630 | -0.0377 |
| XAU | OOS >=2018 | -0.00068 | 0.00980 | 0.03909 | -0.1563 |
| US500 | IS <=2017 | +0.04444 | 0.13498 | 0.22301 | -0.2428 |
| US500 | OOS >=2018 | -0.00232 | 0.01940 | 0.08096 | -0.1187 |
| US100 | IS <=2017 | +0.02766 | 0.08245 | 0.08893 | -0.3579 |
| US100 | OOS >=2018 | +0.00565 | 0.01620 | 0.08505 | -0.1292 |

## 8. pre-registered predictions - hit / miss

- **P1** (index Gamma(1)<0, CI excludes 0, both windows, both indices): **MISS**
- **P2** (XAU |Gamma| < 0.5*min(index) [thr=0.0594] OR sign differs): small=False sign-differs=False -> **MISS**
- **P3** (null centred): **HIT**
- **P4** (|Gamma(12)| < |Gamma(1)| on P1 cells): **HIT**
- **P5** (|L(1)| > 2|M(1)| on P1 cells): **MISS**
- overall verdict rule P1 & P2 & P3: **FALSE**

runtime 71.1 s
