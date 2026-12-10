# c100 — wall-width volatility elasticity: is the 0.2->0.6 drift a fixed-USD-floor artifact?

frozen = {"MIN_SL_W": 3.0, "FEED_TOL": 0.1, "TRIG_SPREAD": 0.22, "MAX_HOLD": 288}  (FLOOR = 3.0 USD)
trades in cache = 19404 ; usable (known<=entry, vol20>0) = 19337 ; with GVZ = 19337
windows: IS 2010-2017 n=8436 | OOS 2018-2026 n=10901 | RECENT 2024+ n=4005

## STAGE 0 — pre-run prints (design, not outcomes)

| year | n | floor-stick share | median risk USD | median vol_usd | median relw bp | median price |
|---|---|---|---|---|---|---|
| 2010 | 1012 | 0.273 | 3.41 | 10.10 | 28.03 | 1215 |
| 2011 | 1392 | 0.261 | 3.60 | 15.38 | 23.30 | 1599 |
| 2012 | 1232 | 0.299 | 3.43 | 12.69 | 20.52 | 1659 |
| 2013 | 1160 | 0.288 | 3.46 | 13.31 | 24.74 | 1369 |
| 2014 | 904 | 0.321 | 3.30 | 9.12 | 26.06 | 1269 |
| 2015 | 911 | 0.324 | 3.30 | 8.56 | 28.56 | 1167 |
| 2016 | 1083 | 0.302 | 3.36 | 9.92 | 27.28 | 1255 |
| 2017 | 742 | 0.313 | 3.25 | 6.53 | 25.90 | 1256 |
| 2018 | 781 | 0.301 | 3.26 | 6.18 | 25.63 | 1290 |
| 2019 | 894 | 0.282 | 3.36 | 9.10 | 23.88 | 1441 |
| 2020 | 1518 | 0.269 | 3.69 | 14.47 | 20.86 | 1775 |
| 2021 | 1243 | 0.275 | 3.48 | 12.12 | 19.49 | 1792 |
| 2022 | 1336 | 0.272 | 3.57 | 12.65 | 19.86 | 1808 |
| 2023 | 1124 | 0.298 | 3.49 | 12.82 | 18.14 | 1943 |
| 2024 | 1428 | 0.242 | 3.81 | 18.81 | 15.93 | 2390 |
| 2025 | 1700 | 0.115 | 5.00 | 25.28 | 14.87 | 3348 |
| 2026 | 877 | 0.018 | 9.72 | 68.64 | 20.93 | 4681 |

sd(log vol_usd) = 0.6249  sd(log risk) = 0.4077  corr(log vol_usd, log risk) = +0.5493
corr(log price, log vol20) = +0.3095   corr(log price, log vol_usd) = +0.7927
floor-stick share: IS 0.2946 | OOS 0.2289 | RECENT 0.1393  (all 0.2575)
n months = 198 ; median trades/month = 94

### STAGE 0b — does the floor bind SELECTIVELY in low volatility? (decile of log vol_usd)

| decile of vol_usd | n | median vol_usd | stick ALL | stick IS | stick OOS | stick RECENT |
|---|---|---|---|---|---|---|
| 1 | 1933 | 5.85 | 0.321 | 0.330 | 0.310 | n/a |
| 2 | 1935 | 7.32 | 0.309 | 0.315 | 0.295 | n/a |
| 3 | 1933 | 8.90 | 0.309 | 0.307 | 0.314 | 0.333 |
| 4 | 1934 | 10.26 | 0.302 | 0.302 | 0.302 | 0.348 |
| 5 | 1933 | 11.64 | 0.272 | 0.287 | 0.263 | 0.242 |
| 6 | 1931 | 13.21 | 0.291 | 0.327 | 0.261 | 0.233 |
| 7 | 1935 | 15.10 | 0.273 | 0.272 | 0.274 | 0.216 |
| 8 | 1927 | 18.10 | 0.244 | 0.252 | 0.240 | 0.201 |
| 9 | 1942 | 23.61 | 0.198 | 0.192 | 0.199 | 0.186 |
| 10 | 1934 | 49.53 | 0.057 | 0.150 | 0.047 | 0.038 |

tau (smallest log vol_usd s.t. floor-stick < target in ALL windows):
  target 0.02 -> NONE EXISTS
  target 0.05 -> NONE EXISTS
  target 0.10 -> NONE EXISTS
  target 0.15 -> tau 3.1756 (vol_usd 23.94 USD) | kept 2799/19337 (14.5%) | stick IS 0.1492 OOS 0.0915 REC 0.0677
  target 0.20 -> tau 2.8863 (vol_usd 17.93 USD) | kept 4913/19337 (25.4%) | stick IS 0.1913 OOS 0.1373 REC 0.1105
  target 0.25 -> tau 2.5998 (vol_usd 13.46 USD) | kept 8377/19337 (43.3%) | stick IS 0.2496 OOS 0.1829 REC 0.1278

**NO FLOOR-FREE COMMON SUPPORT EXISTS** (the prereg spec C as written is unavailable)
PRIMARY spec C support: tau = 3.1756 (target 0.15) (vol_usd >= 23.94 USD) n=2799 | stick IS 0.149 OOS 0.092 REC 0.068

## 1 — spec A (naive, all trades): c37 reproduction

| window | n | eta(A) | boot SE | 95% CI | stick share |
|---|---|---|---|---|---|
| IS 2010-17 | 8436 | +0.1509 | 0.0271 | [+0.0943, +0.1971] | 0.295 |
| OOS 2018-26 | 10901 | +0.4081 | 0.0394 | [+0.3207, +0.4709] | 0.229 |
| RECENT 2024+ | 4005 | +0.5700 | 0.0466 | [+0.4628, +0.6508] | 0.139 |
| ALL 16y | 19337 | +0.3583 | 0.0345 | [+0.2811, +0.4157] | 0.258 |

S_naive = eta(OOS) - eta(IS) = +0.2572  (boot SE 0.0479, 95% [+0.1560, +0.3458])

## 2 — spec C (PRIMARY, floor-safe common x-support, tau=3.1756)

| window | n | eta(C) | boot SE | 95% CI | stick share |
|---|---|---|---|---|---|
| IS 2010-17 | 362 | -0.1376 | 0.4154 | [-1.5559, +0.2487] | 0.149 |
| OOS 2018-26 | 2437 | +0.7473 | 0.0776 | [+0.6300, +0.9224] | 0.092 |
| RECENT 2024+ | 2037 | +0.7044 | 0.0847 | [+0.5666, +0.9109] | 0.068 |
| ALL 16y | 2799 | +0.7509 | 0.0765 | [+0.6287, +0.9249] | 0.099 |

S_safe = +0.8848  (boot SE 0.4151, 95% [+0.4726, +2.2196], MDE(2.80SE) 1.1623)

### prereg §4 verdict
|S_naive| = 0.2572 ; 0.5*|S_naive| = 0.1286 ; |S_safe| = 0.8848 ; 2*SE(S_safe) = 0.8302 ; MDE = 1.1623
H100-A verdict = **UNDECIDED**
pooled eta(C, 16y) = +0.7509  95% [+0.6287, +0.9249]  width 0.2963  (prereg P6 needs < 0.30)
gate-equivalent t: eta_gate 0.30 / SE = 3.92

## 3 — tau sensitivity (the registered self-attack: C is also a high-vol subset)

| x-quantile cut | tau | n | eta(IS) | eta(OOS) | S | pooled eta | worst stick |
|---|---|---|---|---|---|---|---|
| q0.0 | 0.9500 | 19337 | +0.1509 | +0.4081 | +0.2572 | +0.3583 | 0.295 |
| q0.2 | 2.0864 | 15469 | +0.1986 | +0.4912 | +0.2927 | +0.4479 | 0.284 |
| q0.4 | 2.3955 | 11602 | +0.2748 | +0.5370 | +0.2622 | +0.5217 | 0.269 |
| q0.6 | 2.6415 | 7738 | +0.3133 | +0.6105 | +0.2972 | +0.6005 | 0.237 |
| q0.8 | 3.0188 | 3876 | +0.3855 | +0.7186 | +0.3331 | +0.7248 | 0.179 |

### 3b — tau sensitivity with the ORIGINAL prereg targets (where they exist)

| tau target | tau | n | eta(IS) | eta(OOS) | S | pooled eta |
|---|---|---|---|---|---|---|
| 0.15 | 3.1756 | 2799 | -0.1376 | +0.7473 | +0.8848 | +0.7509 |
| 0.20 | 2.8863 | 4913 | +0.2963 | +0.6842 | +0.3879 | +0.6799 |
| 0.25 | 2.5998 | 8377 | +0.3099 | +0.6018 | +0.2919 | +0.5892 |

## 4 — spec D (Tobit, left-censored at log 3.0) and spec E (y-selected, deliberately biased)

| window | n | eta(A) all | eta(D) tobit | eta(E) risk>floor | n(E) |
|---|---|---|---|---|---|
| IS 2010-17 | 8436 | +0.1509 | +0.1804 | +0.1733 | 5951 |
| OOS 2018-26 | 10901 | +0.4081 | +0.4615 | +0.4120 | 8406 |
| RECENT 2024+ | 4005 | +0.5700 | +0.6234 | +0.5330 | 3447 |
| ALL 16y | 19337 | +0.3583 | +0.4080 | +0.3728 | 14357 |

P4 check: eta(D,IS) - eta(A,IS) = +0.0295 (prereg needs >= +0.05)
P7 check: eta(E) vs eta(C) pooled: E +0.3728 vs C +0.7509 (prereg: E < C)

## 5 — spec B (H100-B: separate price and vol elasticity)

| window | n | b1 log vol20 | b2 log price | eta(A) univar |
|---|---|---|---|---|
| IS 2010-17 | 8436 | +0.1289 | +0.2603 | +0.1509 |
| OOS 2018-26 | 10901 | +0.2450 | +0.5982 | +0.4081 |
| RECENT 2024+ | 4005 | +0.3724 | +0.9298 | +0.5700 |
| ALL 16y | 19337 | +0.2186 | +0.5152 | +0.3583 |
| ALL safe | 2799 | +0.5440 | +0.9005 | +0.7509 |

16y: b1 = +0.2186 (boot SE 0.0312) ; b2 = +0.5152 (boot SE 0.0468)
floor-safe: b1 = +0.5440 ; b2 = +0.9005

## 6 — PL1 (artificial floor raise) : mechanism test

| artificial floor | eta(IS) | eta(OOS) | S | stick IS | stick OOS |
|---|---|---|---|---|---|
| 3.0 | +0.1509 | +0.4081 | +0.2572 | 0.295 | 0.229 |
| 4.5 | +0.0741 | +0.3027 | +0.2286 | 0.855 | 0.674 |
| 6.0 | +0.0355 | +0.2117 | +0.1763 | 0.946 | 0.818 |
| 9.0 | +0.0121 | +0.1146 | +0.1025 | 0.985 | 0.913 |

## 7 — PL2 (within-year shuffle of log vol_usd) : construction check
placebo eta: mean +0.2996  sd 0.0023  95% [+0.2947, +0.3038]  (real +0.3583)

## 8 — spec F (independent instrument: GVZ implied vol, strictly prior day)

| window | n | eta_GVZ (all) | eta_GVZ (floor-safe) |
|---|---|---|---|
| IS 2010-17 | 8436 | +0.2862 | +0.4110 |
| OOS 2018-26 | 10901 | +0.8787 | +1.2412 |
| RECENT 2024+ | 4005 | +1.4120 | +1.5213 |
| ALL | 19337 | +0.6301 | +0.9308 |

note: GVZ is annualised IV in %%, so eta_GVZ is not on the same scale as eta(vol_usd);
      what matters here is whether the IS->OOS DRIFT replicates with an independent instrument.

## 9 — per-year eta (spec A vs spec C) : is the drift monotone?

| year | n(A) | eta(A) | n(C) | eta(C) | stick |
|---|---|---|---|---|---|
| 2010 | 1012 | +0.0709 | 0 | n/a | 0.273 |
| 2011 | 1392 | +0.2451 | 287 | +0.0649 | 0.261 |
| 2012 | 1232 | +0.0668 | 0 | n/a | 0.299 |
| 2013 | 1160 | +0.1281 | 75 | -1.7351 | 0.288 |
| 2014 | 904 | +0.0541 | 0 | n/a | 0.321 |
| 2015 | 911 | +0.0299 | 0 | n/a | 0.324 |
| 2016 | 1083 | +0.0217 | 0 | n/a | 0.302 |
| 2017 | 742 | -0.0556 | 0 | n/a | 0.313 |
| 2018 | 781 | +0.0117 | 0 | n/a | 0.301 |
| 2019 | 894 | +0.0691 | 0 | n/a | 0.282 |
| 2020 | 1518 | +0.1385 | 309 | -0.0998 | 0.269 |
| 2021 | 1243 | +0.0755 | 0 | n/a | 0.275 |
| 2022 | 1336 | +0.0535 | 60 | -1.0763 | 0.272 |
| 2023 | 1124 | +0.1041 | 31 | n/a | 0.298 |
| 2024 | 1428 | +0.0988 | 234 | +0.2745 | 0.242 |
| 2025 | 1700 | +0.4723 | 926 | +0.5322 | 0.115 |
| 2026 | 877 | +0.4972 | 877 | +0.4972 | 0.018 |

Spearman(year, eta(A)) = +0.3260  (n=17)
Spearman(year, eta(C)) = +0.7143  (n=7)
sd across years: eta(A) 0.1504 | eta(C) 0.8611

## 10 — prereg prediction scorecard

- P1 floor share 2010-13>=.25 & 2025+<=.10                : HIT    (0.280 / 0.082)
- P2 c37 reproduced (etaIS<=.45, etaOOS>=.50, S>=.15)     : MISS   (0.1509 / 0.4081 / +0.2572)
- P3 |S_safe| < 0.5|S_naive|                              : MISS   (0.8848 vs 0.1286)
- P4 tobit raises IS slope by >=0.05                      : MISS   (+0.0295)
- P5 b2>b1, b1 in [.2,.7], b2 in [.4,1.0]                 : HIT    (b1 +0.2186 b2 +0.5152)
- P6 pooled eta(C) CI width < 0.30                        : HIT    (0.2963)
- P7 eta(E) < eta(C)                                      : HIT    (+0.3728 vs +0.7509)

elapsed 37.4 s