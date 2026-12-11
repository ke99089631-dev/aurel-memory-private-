# refute_c102a - the wall/range dissociation vs the MIN_SL_W = 3.0 floor

sample rebuilt to c102d spec: n = 19,231, W=288, GAP=15 (274 bars, no lookahead), Y = log(risk/price), controls = logA, logphi, logP. Day-cluster bootstrap B=300.
frozen params of the path cache = {'MIN_SL_W': 3.0, 'FEED_TOL': 0.1, 'TRIG_SPREAD': 0.22, 'MAX_HOLD': 288}  <- MIN_SL_W = 3.0
censored share (risk <= 3.0) = 0.2570  (4,943 of 19,231)

## 0. replication of c102d (must match: b_A 0.1696/0.3733/0.6355/0.3002, ratio 0.053/0.115/0.127/0.069)

| window | n | b_A [95%] | b_phi [95%] | ratio | 95% CI(ratio) |
|---|---|---|---|---|---|
| IS 2010-2017 | 8,438 | **+0.1696** [+0.144,+0.196] | **+0.0090** [+0.0011,+0.0157] | **+0.053** | [+0.007,+0.094] |
| OOS 2018-26H1 | 10,793 | **+0.3733** [+0.332,+0.418] | **+0.0429** [+0.0334,+0.0534] | **+0.115** | [+0.088,+0.146] |
| recent 2024-26H1 | 3,967 | **+0.6355** [+0.565,+0.706] | **+0.0806** [+0.0580,+0.1043] | **+0.127** | [+0.094,+0.163] |
| 16y pooled | 19,231 | **+0.3002** [+0.274,+0.328] | **+0.0206** [+0.0123,+0.0290] | **+0.069** | [+0.041,+0.097] |

## 1. ATTACK P1/P2 - same regression on the UNCENSORED subsample only (risk > 3.0)

| window | n | b_A [95%] | b_phi [95%] | ratio | 95% CI(ratio) | censored share dropped |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 5,965 | **+0.2028** [+0.175,+0.230] | **+0.0153** [+0.0056,+0.0257] | **+0.075** | [+0.028,+0.128] | 0.293 |
| OOS 2018-26H1 | 8,323 | **+0.3926** [+0.345,+0.447] | **+0.0522** [+0.0405,+0.0651] | **+0.133** | [+0.101,+0.169] | 0.229 |
| recent 2024-26H1 | 3,415 | **+0.6130** [+0.535,+0.689] | **+0.0874** [+0.0614,+0.1112] | **+0.143** | [+0.107,+0.177] | 0.139 |
| 16y pooled | 14,288 | **+0.3271** [+0.295,+0.360] | **+0.0300** [+0.0199,+0.0392] | **+0.092** | [+0.060,+0.121] | 0.257 |

## 1b. harder clearance of the floor (risk >= 3.6 = floor + ~1 median-abs step)

| window | n | b_A [95%] | b_phi [95%] | ratio | 95% CI(ratio) |
|---|---|---|---|---|---|
| IS 2010-2017 | 3,332 | **+0.2032** [+0.168,+0.244] | **+0.0326** [+0.0183,+0.0451] | **+0.160** | [+0.090,+0.227] |
| OOS 2018-26H1 | 5,987 | **+0.4157** [+0.360,+0.476] | **+0.0719** [+0.0545,+0.0883] | **+0.173** | [+0.131,+0.216] |
| recent 2024-26H1 | 2,982 | **+0.6017** [+0.526,+0.675] | **+0.0991** [+0.0706,+0.1239] | **+0.165** | [+0.121,+0.209] |
| 16y pooled | 9,319 | **+0.3583** [+0.313,+0.396] | **+0.0532** [+0.0400,+0.0677] | **+0.149** | [+0.112,+0.190] |

## 2. censored (Tobit) MLE - left censoring at c_i = log(3.0 / price_i), varies by obs

| window | n | Tobit b_A | Tobit b_phi | **Tobit ratio** | OLS ratio | sigma | converged |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8,438 | +0.2111 | +0.0138 | **+0.065** | +0.053 | 0.3233 | True |
| OOS 2018-26H1 | 10,793 | +0.4217 | +0.0534 | **+0.127** | +0.115 | 0.4365 | True |
| recent 2024-26H1 | 3,967 | +0.6804 | +0.0915 | **+0.135** | +0.127 | 0.4968 | True |
| 16y pooled | 19,231 | +0.3516 | +0.0303 | **+0.086** | +0.069 | 0.3989 | True |

## 3. ATTACK P3 (decisive) - apply the SAME 3.0 floor to the RANGE, whose law is KNOWN here

The range over the same 274 bars gives ratio ~0.45 (c102c/e). Scale it into price units by a
constant k per window so that the share hitting the 3.0 floor EQUALS the wall's censored share,
then re-run the identical regression. If the ratio collapses toward the wall's value, the
dissociation is the floor, not the object.

| window | n | target cens | k | realised cens | ratio UNCENSORED | ratio WITH 3.0 floor | b_A unc | b_A floored | wall ratio |
|---|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8,438 | 0.293 | 0.2557 | 0.293 | **+0.423** [+0.406,+0.435] | **+0.149** [+0.122,+0.183] | +1.088 | +0.689 | +0.053 |
| OOS 2018-26H1 | 10,793 | 0.229 | 0.2146 | 0.229 | **+0.465** [+0.452,+0.480] | **+0.302** [+0.278,+0.327] | +1.041 | +0.813 | +0.115 |
| recent 2024-26H1 | 3,967 | 0.139 | 0.1501 | 0.140 | **+0.448** [+0.429,+0.464] | **+0.326** [+0.292,+0.356] | +1.124 | +0.967 | +0.127 |
| 16y pooled | 19,231 | 0.257 | 0.2369 | 0.257 | **+0.449** [+0.438,+0.460] | **+0.240** [+0.219,+0.260] | +1.058 | +0.754 | +0.069 |

### 3b. floor severity sweep on the same known-law object (16y sample)

| imposed censoring share | k | ratio | 95% CI | b_A |
|---|---|---|---|---|
| 0.00 | 1.0000 | **+0.449** | [+0.440,+0.461] | +1.058 |
| 0.05 | 0.4658 | **+0.357** | [+0.342,+0.373] | +0.920 |
| 0.10 | 0.3513 | **+0.309** | [+0.290,+0.324] | +0.874 |
| 0.20 | 0.2639 | **+0.259** | [+0.239,+0.275] | +0.795 |
| 0.26 | 0.2360 | **+0.239** | [+0.220,+0.259] | +0.753 |
| 0.35 | 0.2009 | **+0.213** | [+0.193,+0.230] | +0.683 |
| 0.50 | 0.1579 | **+0.177** | [+0.152,+0.198] | +0.567 |
| 0.65 | 0.1225 | **+0.144** | [+0.113,+0.175] | +0.447 |

## 4. placebo and positive control (ATTACK P4)

| test | b_A | b_phi | ratio | 95% CI(ratio) | expected |
|---|---|---|---|---|---|
| placebo: permute risk within year | +0.1009 | +0.0010 | +0.010 | [-0.062,+0.092] | ~0 / undefined |
| placebo: permute risk within year x jh | +0.0893 | +0.0277 | +0.310 | [+0.217,+0.410] | ~0 / undefined |
| pos.control Y*=1.0logA+0.5logphi, noise=wall resid sd | +1.0155 | +0.5046 | **+0.497** | [+0.490,+0.505] | 0.500 |
| pos.control, noiseless | +1.0000 | +0.5000 | **+0.500** | [+0.500,+0.500] | 0.500 |
| pos.control + 3.0 floor at cens=0.258 | +0.7153 | +0.2175 | **+0.304** | [+0.287,+0.324] | 0.500 if floor harmless |
| pos.control + 3.0 floor at cens=0.294 | +0.6820 | +0.2005 | **+0.294** | [+0.275,+0.315] | 0.500 if floor harmless |

runtime 26.4s