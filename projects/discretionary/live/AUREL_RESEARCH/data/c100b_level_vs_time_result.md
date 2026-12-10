# c100b — level vs time in the wall-width volatility elasticity

daily series coverage: known 2010-01-21 .. 2026-07-01 (n=6002)
cache usable n = 19337 (IS 8436 / OOS 10901 / RECENT 4005)

## 1 — local eta inside ABSOLUTE vol_usd bands (common support, IS vs OOS)

| band vol_usd | n IS | eta IS | SE | n OOS | eta OOS | SE | diff | z | stick IS/OOS |
|---|---|---|---|---|---|---|---|---|---|
| [4,7) | 1347 | -0.1052 | 0.0380 | 1033 | +0.0591 | 0.0472 | +0.1643 | +2.71 | 0.330/0.315 |
| [7,10) | 2735 | +0.0910 | 0.0515 | 1222 | +0.0864 | 0.0741 | -0.0045 | -0.05 | 0.307/0.315 |
| [10,14) | 2393 | +0.0653 | 0.0688 | 2794 | +0.0141 | 0.0835 | -0.0512 | -0.47 | 0.307/0.264 |
| [14,20) | 1315 | +0.3953 | 0.1404 | 2380 | +0.2448 | 0.0930 | -0.1505 | -0.89 | 0.261/0.257 |
| [20,30) | 463 | +0.9475 | 0.6367 | 1736 | +0.3704 | 0.2225 | -0.5770 | -0.86 | 0.199/0.199 |
| [30,80) | 183 | -0.1227 | 3.1159 | 1477 | +0.8083 | 0.1543 | +0.9310 | +0.30 | 0.158/0.053 |

bands with |z| >= 2 : 1 / 6   (prereg Q2 wants >= 4 bands with |z| < 2)
inverse-variance pooled within-band diff = +0.0643 (SE 0.0439, z +1.46) | Cochran Q = 7.06 (df 5, chi2_95 = 11.07)

## 2 — Oaxaca decomposition of the window drift S_naive

S_naive (spec A) = +0.2572  (eta IS +0.1509 -> OOS +0.4081)

| band | w IS | w OOS | eta IS | eta OOS | eta_bar |
|---|---|---|---|---|---|
| [4,7) | 0.160 | 0.095 | -0.1052 | +0.0591 | -0.0230 |
| [7,10) | 0.324 | 0.112 | +0.0910 | +0.0864 | +0.0887 |
| [10,14) | 0.284 | 0.256 | +0.0653 | +0.0141 | +0.0397 |
| [14,20) | 0.156 | 0.218 | +0.3953 | +0.2448 | +0.3200 |
| [20,30) | 0.055 | 0.159 | +0.9475 | +0.3704 | +0.6589 |
| [30,80) | 0.022 | 0.135 | -0.1227 | +0.8083 | +0.3428 |

composition component (band-weight shift x eta_bar) = +0.1094  (42.5% of S_naive)
within-band component (same band, later window)     = -0.0107  (-4.2% of S_naive)
sum = +0.0987  (residual vs S_naive = -0.1585 ; bands do not cover the full support)
month-block bootstrap: composition SE 0.0752 95% [-0.0694, +0.2152] | within SE 0.1070 95% [-0.2220, +0.2217]

prereg §7b: 0.5*S_naive = 0.1286 | composition 0.1094 | |within| 0.0107 | 2SE(within) 0.2139 | MDE(within) 0.2995
**H100-C verdict = UNDECIDED**

## 3 — curvature: is log risk convex in log vol? (Q3)

y ~ +1.8513 + -0.6491*x +0.1731*x^2   (16y, n=19337)
eta2 (quadratic) = +0.17309  boot SE 0.02160  95% [+0.14392, +0.22285]  -> Q3 (eta2>0) HIT
  local eta at IS median x (2.316, vol_usd 10.1) = +0.1526
  local eta at OOS median x (2.677, vol_usd 14.5) = +0.2777
  => level-only prediction of the drift = +0.1251 (vs S_naive +0.2572)

## 4 — the GATE number: d log(relative stop width) / d log vol20, price controlled

| window | n | b1 = d log relw / d log vol20 | boot SE | 95% CI | b2 = d log relw / d log price |
|---|---|---|---|---|---|
| IS 2010-17 | 8436 | +0.1289 | 0.0209 | [+0.0840, +0.1681] | -0.7397 |
| OOS 2018-26 | 10901 | +0.2450 | 0.0500 | [+0.1302, +0.3285] | -0.4018 |
| RECENT 2024+ | 4005 | +0.3724 | 0.0658 | [+0.2113, +0.4754] | -0.0702 |
| ALL 16y | 19337 | +0.2186 | 0.0311 | [+0.1565, +0.2757] | -0.4848 |

identity check: d log relw / d log price = (d log risk / d log price) - 1
  risk-side b2 = +0.5152 ; relw-side b2 = -0.4848 ; difference = -1.0000 (should be -1.0000)

GVZ instrument (same spec, log GVZ instead of log vol20):
  IS 2010-17    n  8436  b1(GVZ) +0.2556  b2(price) -0.7803
  OOS 2018-26   n 10901  b1(GVZ) +0.4698  b2(price) -0.4850
  RECENT 2024+  n  4005  b1(GVZ) +1.2909  b2(price) -0.8530
  ALL           n 19337  b1(GVZ) +0.3979  b2(price) -0.5126

wall_kind split (ALL 16y, spec B on relw):
  mid    n  5904  b1 +0.2153  b2 -0.5339  (univar eta on log vol_usd +0.3339)
  outer  n 13433  b1 +0.2281  b2 -0.4630  (univar eta on log vol_usd +0.3736)

## 5 — OUT-OF-SAMPLE: live shadow ledger (no MIN_SL_W floor), read-only

ledger lines 13897 ; folded setups 745 ; closed with entry&sl 556
live trades with a KNOWN daily vol20 row at entry: 0 / 556 (daily series ends 2026-07-01)
**INSUFFICIENT overlap / no x-variation -> live OOS test NOT RUN with the daily instrument.**
usable live trades after the 7-day freshness guard = 0 (of 556). The daily series ends 2026-07-01
=> the live OOS test is moved to c100c, which uses the ONE instrument both families carry: ATR14.

## 6 — prereg §7b scorecard

- Q1 composition >= 0.5*S_naive            : MISS   (0.1094 vs 0.1286)
- Q2 >=4 bands with |z|<2                  : HIT    (5/6 bands |z|<2)
- Q3 curvature eta2 > 0                    : HIT    (+0.17309 [+0.14392,+0.22285])
- Q4 live eta > cache-all eta              : MISS   (live n/a vs cache +0.3583)
- Q5 gate eta in [0.20,0.55]               : HIT    (16y +0.2186 / recent +0.3724)

elapsed 14.3 s