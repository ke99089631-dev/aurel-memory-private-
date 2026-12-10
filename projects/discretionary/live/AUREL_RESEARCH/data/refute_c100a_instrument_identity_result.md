# REFUTE c100 / A — is the 'shared instrument' shared?

alignment check: entry_time - bts[i] == 300 for 19404 / 19404 trades  (bts = bar OPEN grid)
=> c100c's atr[i] averages bars i-13..i, i.e. it INCLUDES the break bar.
   the engine averages bars i-14..i-1, i.e. it EXCLUDES the break bar.

cache usable n = 19401

live n = 611  (2026-09-15 .. 2026-12-10, 68 days)

live atr14 support = [1.49, 21.44] USD (published band)

## A1 — eta_x = d log risk / d log x, by instrument variant and window

| instrument variant | 2010-17 | 2018-26 | 2024+ | 16y pool | in live band | n(band) |
|---|---|---|---|---|---|---|
| A  SMA(TR,14) incl break bar  [= c100c] | +0.2084 | +0.4239 | +0.5948 | +0.3676 | +0.6955 | 7962 |
| B  mean(HL,14) incl break bar | +0.2044 | +0.4224 | +0.5934 | +0.3644 | +0.6964 | 7931 |
| C  mean(HL,14) EXCL break bar [= engine-exact] | +0.1969 | +0.4135 | +0.5765 | +0.3567 | +0.6862 | 8016 |
| D  SMA(TR,14) EXCL break bar | +0.2006 | +0.4151 | +0.5781 | +0.3598 | +0.6858 | 8039 |

spread across instrument variants (same rows, same window):
  IS    min +0.1969  max +0.2084  range 0.0115
  OOS   min +0.4135  max +0.4239  range 0.0104
  REC   min +0.5765  max +0.5948  range 0.0183
  ALL   min +0.3567  max +0.3676  range 0.0108
  BAND  min +0.6858  max +0.6964  range 0.0106

## A2 — the two headline comparisons under each cache-side instrument

live eta (replicated) = +0.5902  day-block SE 0.1112   [c100c: +0.5894 / 0.1101]

| cache-side instrument | cache 16y | z(live-16y) | cache in live band | z(live-band) | VERDICT on c100 §1-4 |
|---|---|---|---|---|---|
| A  SMA(TR,14) incl break bar  [= c100c] | +0.3676 | +2.00 | +0.6955 | -0.94 | both agree => no asymmetry |
| B  mean(HL,14) incl break bar | +0.3644 | +2.02 | +0.6964 | -0.95 | as published |
| C  mean(HL,14) EXCL break bar [= engine-exact] | +0.3567 | +2.09 | +0.6862 | -0.86 | as published |
| D  SMA(TR,14) EXCL break bar | +0.3598 | +2.06 | +0.6858 | -0.86 | as published |

## A3 — the break bar's own range inside x (mechanical coupling to the stop)

  IS   corr(log risk, log break-bar range) = +0.2804 ; share of x(A) made of the break bar = 0.062
  REC  corr(log risk, log break-bar range) = +0.3481 ; share of x(A) made of the break bar = 0.066
  ALL  corr(log risk, log break-bar range) = +0.3759 ; share of x(A) made of the break bar = 0.063

  => including the break bar puts a term that is itself ~0.5-correlated with log risk
     into the regressor. eta(incl) - eta(excl), same estimator:
     TR  : 16y +0.3676 -> +0.3598   (delta -0.0078)
     HL  : 16y +0.3644 -> +0.3567   (delta -0.0077)

## A4 — timeframe identification via the one instrument that spans BOTH windows (GVZ)

GVZ coverage: 2008-06-03 .. 2026-11-09 (n=4641)
cache rows with fresh GVZ: 19401/19401 ; live rows with fresh GVZ: 438/611 (GVZ ends before the live tail)

cache calibration  log(mean HL14 / price) = -9.9746 +0.9714 * log GVZ   (n=19401, R2 0.212)
live rows used for the bridge: 438 (median GVZ 23.38)
predicted median live log(x/price) = -6.9128 -> 9.95 bp ; OBSERVED -6.9300 -> 9.78 bp
observed / predicted = **0.973 x**
  sqrt-time reading: 1.00 = engine bars are M5 ; 1.73 = 15m ; 2.45 = 30m ; 0.58 = 1m
  implied bar minutes (if range ~ sqrt(t)) = 4.7 min
  bridge self-check on cache 2025-2026H1 (same estimator, known M5): obs/pred = 1.024 x

elapsed 18.8 s