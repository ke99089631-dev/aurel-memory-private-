# c100c — live (floorless) vs cache (floored) elasticity on the shared ATR14 instrument

ATR14 built on 1728576 M5 bars, 2010-01-01 .. 2026-06-30  (SMA of true range; the engine may use Wilder
smoothing - a level difference, which a log-log slope is largely insensitive to; logged as a caveat.)

cache trades with a fresh ATR14 at entry: 19404 / 19404
live setups with entry/sl/atr14: 609  (2026-09-15 .. 2026-12-10)  lanes: {'3': 609}
live status mix: {'closed': 556, 'invalid': 53}

NOTE: elasticity is a property of the SETUP geometry, so all logged setups are usable
      (no need to condition on closed/outcome) - this avoids the survivorship question entirely.

## 1 — the two families on the shared instrument

| family | n | median risk USD | median ATR14 USD | median price | median relw bp | stick at 3.0 USD | sd log ATR |
|---|---|---|---|---|---|---|---|
| cache 2010-17 | 8503 | 3.39 | 1.07 | 1313 | 25.80 | 0.2939 | 0.5665 |
| cache 2018-26 | 10901 | 3.76 | 1.54 | 1910 | 19.88 | 0.2289 | 0.7778 |
| cache 2024+ | 4005 | 4.89 | 2.68 | 3304 | 16.06 | 0.1393 | 0.7504 |
| cache ALL | 19404 | 3.56 | 1.29 | 1673 | 23.33 | 0.2574 | 0.7252 |
| live ALL | 609 | 4.63 | 4.35 | 4038 | 11.66 | 0.2956 | 0.3897 |
| live M5 lanes | 609 | 4.63 | 4.35 | 4038 | 11.66 | 0.2956 | 0.3897 |

live ATR14 support [1.49, 21.44] USD ; cache ATR14 support [0.01, 50.72] USD
cache trades inside the live ATR band: 7962 (41.0%) ; of those in 2024+: 3185

## 2 — eta_ATR = d log risk / d log ATR14  (the PRIMARY out-of-sample comparison)

| sample | n | days | eta_ATR | day-block SE | 95% CI | stick |
|---|---|---|---|---|---|---|
| cache 2010-17 | 8503 | 2160 | +0.2047 | 0.0087 | [+0.1876, +0.2210] | 0.294 |
| cache 2018-26 | 10901 | 2299 | +0.4239 | 0.0116 | [+0.4002, +0.4454] | 0.229 |
| cache 2024+ | 4005 | 691 | +0.5948 | 0.0168 | [+0.5595, +0.6270] | 0.139 |
| cache ALL 16y | 19404 | 4459 | +0.3656 | 0.0099 | [+0.3468, +0.3854] | 0.257 |
| cache in live ATR band | 7962 | 2696 | +0.6955 | 0.0117 | [+0.6730, +0.7173] | 0.169 |
| cache 2024+ in live band | 3185 | 647 | +0.7314 | 0.0147 | [+0.7049, +0.7619] | 0.097 |
| LIVE all lanes | 609 | 68 | +0.5894 | 0.1101 | [+0.3744, +0.8011] | 0.296 |
| LIVE M5 lanes | 609 | 68 | +0.5894 | 0.1112 | [+0.3787, +0.8051] | 0.296 |

LIVE - cache ALL 16y : d = +0.2239  SE 0.1105  z +2.03  MDE(2.80SE) 0.3095
LIVE - cache in live ATR band : d = -0.1061  SE 0.1107  z -0.96  MDE(2.80SE) 0.3100
LIVE - cache 2024+ in live band : d = -0.1419  SE 0.1111  z -1.28  MDE(2.80SE) 0.3110

prereg Q4 (live eta > cache-ALL eta): live +0.5894 vs cache +0.3656 -> HIT

## 3 — the GATE number on both families: d log relw / d log ATR14 (price controlled)

| sample | n | b1 (ATR) | day-block SE | 95% CI | b2 (price) |
|---|---|---|---|---|---|
| cache 2010-17 | 8503 | +0.1982 | 0.0085 | [+0.1821, +0.2160] | -0.9118 |
| cache 2018-26 | 10901 | +0.3459 | 0.0130 | [+0.3200, +0.3715] | -0.7666 |
| cache 2024+ | 4005 | +0.5355 | 0.0225 | [+0.4913, +0.5810] | -0.7712 |
| cache ALL 16y | 19404 | +0.2936 | 0.0089 | [+0.2759, +0.3102] | -0.7802 |
| cache in live ATR band | 7962 | +0.6605 | 0.0141 | [+0.6311, +0.6882] | -0.9352 |
| LIVE all lanes | 609 | +0.5068 | 0.1096 | [+0.3016, +0.7289] | -2.9739 |
| LIVE M5 lanes | 609 | +0.5068 | 0.1053 | [+0.3067, +0.7148] | -2.9739 |

## 4 — mechanism, run forwards: impose the cache's 3.0 USD floor on the LIVE family

| imposed floor | live stick | eta_ATR | gate b1 |
|---|---|---|---|
| 0.0 | 0.000 | +0.5894 | +0.5068 |
| 3.0 | 0.296 | +0.4334 | +0.3852 |
| 4.5 | 0.483 | +0.3295 | +0.2958 |
| 6.0 | 0.621 | +0.2467 | +0.2222 |

(cycle97 measured that 26.6%% of live M5 stops sit BELOW the cache floor; imposing the
 floor is therefore the exact operation that maps the live family onto the cache family.)

## 5 — placebo: shuffle ATR14 within day (live) / within month (cache)

live within-day shuffle: eta mean +0.2680 sd 0.0901 95% [+0.0931, +0.4461]  (real +0.5894)
cache within-month shuffle: eta mean +0.2448 sd 0.0020 95% [+0.2409, +0.2490]  (real +0.3656)

elapsed 44.6 s