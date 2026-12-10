# c101 - time deformation: ATR14 = A x phi, and which component the walls track

pre-registration: data/c101_prereg.md (written before this run)
bars 1728576 (2010-01-01 .. 2026-06-30) | setups 19404 (dropped 0 for n_act=0 / non-finite)

## 0 - power confession, printed BEFORE any coefficient (prereg sec.5)

distribution of n_act (active bars out of the 14 that define ATR14), at entry:
| n_act | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| setups | 3 | 81 | 93 | 49 | 43 | 42 | 40 | 58 | 58 | 55 | 52 | 86 | 117 | 18627 |

**phi == 1.0 (fully active window) in 18627 / 19404 = 96.00% of setups.**

| window | n | n(phi<1) | median phi | sd(log phi) | sd(log ATR) | rho(log phi, log ATR) |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | 303 | 1.0000 | 0.1734 | 0.5665 | +0.4034 |
| OOS 2018-26H1 | 10901 | 474 | 1.0000 | 0.2115 | 0.7778 | +0.2905 |
| REC 2024-26H1 | 4005 | 200 | 1.0000 | 0.2133 | 0.7504 | +0.2850 |
| ALL 16y | 19404 | 777 | 1.0000 | 0.1958 | 0.7252 | +0.3031 |

| window | n | median phi288 | sd(log phi288) | rho(log phi288, log ATR) |
|---|---|---|---|---|
| IS 2010-2017 | 8503 | 0.9583 | 0.5740 | +0.1296 |
| OOS 2018-26H1 | 10901 | 0.9583 | 0.5880 | +0.0302 |
| REC 2024-26H1 | 4005 | 0.9583 | 0.5969 | -0.0078 |
| ALL 16y | 19404 | 0.9583 | 0.5820 | +0.0550 |

## 1 - S0 (clock, the cycle100 reproduction), S1 (main), S2 (reparametrisation)

S0: Y = log(risk/price) ~ eta*log ATR14 + b2*log price   [reproduces cycle100 DATA_MAP sec.E]

| window | n | eta (clock) | boot se | 95% CI | MDE 2.80se |
|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | **+0.1982** | 0.0080 | [+0.1837, +0.2142] | 0.0223 |
| OOS 2018-26H1 | 10901 | **+0.3459** | 0.0124 | [+0.3198, +0.3722] | 0.0348 |
| REC 2024-26H1 | 4005 | **+0.5355** | 0.0214 | [+0.4924, +0.5772] | 0.0599 |
| ALL 16y | 19404 | **+0.2936** | 0.0089 | [+0.2762, +0.3119] | 0.0249 |

(cycle100 reference, same data/instrument: IS +0.1982 | OOS +0.4239(2018-26) | REC +0.5355 | 16y +0.2936)

S1 (MAIN): Y ~ eta*log ATR14 + **gamma*log phi** + b2*log price

| window | n | eta | **gamma** | boot se | 95% CI | MDE | |gamma| 95% upper |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | +0.2325 | **-0.2601** | 0.0151 | [-0.2904, -0.2309] | 0.0422 | 0.2904 |
| OOS 2018-26H1 | 10901 | +0.4150 | **-0.4330** | 0.0207 | [-0.4746, -0.3914] | 0.0580 | 0.4746 |
| REC 2024-26H1 | 4005 | +0.6362 | **-0.6012** | 0.0372 | [-0.6690, -0.5297] | 0.1040 | 0.6690 |
| ALL 16y | 19404 | +0.3481 | **-0.3768** | 0.0152 | [-0.4044, -0.3448] | 0.0427 | 0.4044 |

S2 (identical regression, other parametrisation): Y ~ beta_A*log A + beta_phi*log phi + b2*log price
  identity: beta_A = eta(S1), beta_phi = eta(S1) + gamma

| window | beta_A | beta_phi | beta_phi - beta_A = gamma |
|---|---|---|---|
| IS 2010-2017 | +0.2325 | -0.0276 | -0.2601 |
| OOS 2018-26H1 | +0.4150 | -0.0179 | -0.4330 |
| REC 2024-26H1 | +0.6362 | +0.0350 | -0.6012 |
| ALL 16y | +0.3481 | -0.0287 | -0.3768 |

## 2 - S3: the confound. is gamma just the clock (hour of day)?

| window | n | gamma (no FE) | gamma (JST hour FE, 23 dummies) | boot se | 95% CI | ratio |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | -0.2601 | **-0.2848** | 0.0172 | [-0.3153, -0.2508] | 1.10 |
| OOS 2018-26H1 | 10901 | -0.4330 | **-0.5139** | 0.0256 | [-0.5660, -0.4680] | 1.19 |
| REC 2024-26H1 | 4005 | -0.6012 | **-0.7206** | 0.0546 | [-0.8248, -0.6143] | 1.20 |
| ALL 16y | 19404 | -0.3768 | **-0.4177** | 0.0185 | [-0.4508, -0.3831] | 1.11 |

## 3 - S4: is the ACTIVITY-TIME elasticity more window-invariant than the clock one?

| window | eta_clock (S0) | beta_A alone (Y ~ log A + log price) | boot se |
|---|---|---|---|
| IS 2010-2017 | +0.1982 | **+0.2315** | 0.0093 |
| OOS 2018-26H1 | +0.3459 | **+0.4147** | 0.0136 |
| REC 2024-26H1 | +0.5355 | **+0.6364** | 0.0198 |

spread(eta_clock) = 0.3373 ; spread(beta_A) = 0.4049 ; ratio = 1.201
prereg H101-B: SUPPORTED if ratio <= 0.50 ; REJECTED if ratio >= 0.75
verdict H101-B: **REJECTED**

## 4 - placebos (prereg P1/P2) and a positive control

| spec | window | n | gamma | boot se | 95% CI |
|---|---|---|---|---|---|
| P1 phi permuted in (year x JST hour) | ALL 16y | 19404 | -0.1761 | 0.0151 | [-0.2057, -0.1437] |
| P1 phi permuted in (year x JST hour) | IS 2010-2017 | 8503 | -0.1129 | 0.0170 | [-0.1509, -0.0832] |
| P1 phi permuted in (year x JST hour) | OOS 2018-26H1 | 10901 | -0.2117 | 0.0215 | [-0.2558, -0.1724] |
| P2 random activity mask (rate preserved) | ALL 16y | 19403 | -0.1685 | 0.0140 | [-0.1929, -0.1414] |
| PC injected gamma* = -0.30 | ALL 16y | 19404 | -0.6768 | 0.0165 | [-0.7060, -0.6413] |
| PC injected gamma* = -0.30 | IS 2010-2017 | 8503 | -0.5601 | 0.0160 | [-0.5914, -0.5308] |

(the positive control must recover approx -0.30 + the true gamma; it shows the estimator
 and the day-cluster bootstrap can see an effect of that size at this sd(log phi).)

## 5 - POST-HOC (origin: after seeing sec.0; labelled as such, prereg sec.8 limit 3)

phi over 14 bars is degenerate at the operating point. The economically distinct question
that survives is the DAY-SCALE activity regime: phi288 (active share of the last 24 h).
This hypothesis is POST-HOC. Its break condition is fixed here before reading the table:
  H101-D supported only if gamma288 has the SAME sign in IS and OOS, |gamma288| >= 0.10 in both,
  |z| >= 2.0 in IS and >= 1.5 in OOS, and the P1-style permuted placebo gives |gamma| < 0.5*|gamma288|.

| window | n | eta | **gamma288** | boot se | 95% CI | MDE |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | +0.1973 | **+0.0063** | 0.0032 | [-0.0002, +0.0130] | 0.0089 |
| OOS 2018-26H1 | 10901 | +0.3454 | **+0.0103** | 0.0058 | [-0.0016, +0.0208] | 0.0163 |
| REC 2024-26H1 | 4005 | +0.5359 | **+0.0206** | 0.0103 | [+0.0017, +0.0404] | 0.0289 |
| ALL 16y | 19404 | +0.2932 | **+0.0050** | 0.0042 | [-0.0035, +0.0134] | 0.0118 |
| P1b phi288 permuted in (year x JST hour) | ALL 16y | 19404 | -0.0063 | 0.0036 | [-0.0126, +0.0010] |
| P1b phi288 permuted in (year x JST hour) | IS 2010-2017 | 8503 | -0.0028 | 0.0036 | [-0.0101, +0.0039] |

wall_kind stability of gamma288 (ALL 16y):
  mid    n  5926  gamma288 -0.0054  se 0.0066  CI [-0.0182, +0.0073]
  outer  n 13478  gamma288 +0.0061  se 0.0045  CI [-0.0017, +0.0151]

## 6 - H101-C: the activity map of our three M5 assets (new DATA_MAP instrument fact)

activity = |delta close| > 0 on the M5 grid (close-only proxy, comparable across the 3 npz).

| market | bars | span | overall active share |
|---|---|---|---|
| XAU | 1728576 | 2010-01-01..2026-06-30 | 0.6744 |
| US500 | 1481760 | 2012-01-01..2026-06-09 | 0.5358 |
| US100 | 1521504 | 2012-01-01..2026-06-30 | 0.5488 |

### active share by UTC hour
| UTC h | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XAU | 0.71 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.69 | 0.68 | 0.68 | 0.31 | 0.49 | 0.69 |
| US500 | 0.47 | 0.47 | 0.46 | 0.46 | 0.45 | 0.46 | 0.56 | 0.61 | 0.62 | 0.61 | 0.61 | 0.61 | 0.61 | 0.63 | 0.67 | 0.69 | 0.68 | 0.67 | 0.67 | 0.66 | 0.35 | 0.07 | 0.30 | 0.45 |
| US100 | 0.48 | 0.48 | 0.48 | 0.48 | 0.48 | 0.48 | 0.57 | 0.63 | 0.63 | 0.63 | 0.63 | 0.63 | 0.63 | 0.65 | 0.68 | 0.69 | 0.69 | 0.68 | 0.67 | 0.67 | 0.34 | 0.07 | 0.31 | 0.48 |

hour-profile Spearman: XAU~US500 0.520 | XAU~US100 0.508 | US500~US100 0.988

### active share by year
| market | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XAU | 0.71 | 0.70 | 0.69 | 0.67 | 0.67 | 0.67 | 0.67 | 0.66 | 0.67 | 0.66 | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 |
| US500 | - | - | 0.19 | 0.44 | 0.61 | 0.47 | 0.41 | 0.38 | 0.54 | 0.59 | 0.63 | 0.65 | 0.65 | 0.64 | 0.65 | 0.65 | 0.64 |
| US100 | - | - | 0.18 | 0.42 | 0.63 | 0.48 | 0.41 | 0.40 | 0.58 | 0.65 | 0.65 | 0.65 | 0.65 | 0.65 | 0.65 | 0.65 | 0.65 |

### active share on weekdays, excluding the UTC 18-21 maintenance/thin block
| market | active share (Mon-Fri, UTC h not in 18..21) |
|---|---|
| XAU | 0.7930 |
| US500 | 0.6346 |
| US100 | 0.6525 |

## 7 - verdict against the pre-registered rules

gamma IS -0.2601 CI [-0.2904,-0.2309] (|.| upper 0.2904) ; OOS -0.4330 CI [-0.4746,-0.3914] (|.| upper 0.4746)

**verdict H101-A: SUPPORTED (pending S3/P1/P2 legs above)**

elapsed 64.9 s