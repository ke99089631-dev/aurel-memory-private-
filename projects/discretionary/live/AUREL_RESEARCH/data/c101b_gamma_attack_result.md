# c101b - attacking gamma (the log-phi loading)

## A - where do the phi<1 setups live? (composition, before any coefficient)

n = 19404 ; phi<1: 777 (4.00%)

| JST hour | n total | n(phi<1) | share phi<1 | median n_act | share of all phi<1 |
|---|---|---|---|---|---|
| 0 | 1244 | 1 | 0.000 | 13.0 | 0.001 |
| 1 | 1040 | 1 | 0.000 | 13.0 | 0.001 |
| 2 | 902 | 3 | 0.000 | 13.0 | 0.004 |
| 3 | 879 | 1 | 0.000 | 3.0 | 0.001 |
| 4 | 762 | 2 | 0.000 | 10.0 | 0.003 |
| 6 | 245 | 35 | 0.002 | 13.0 | 0.045 |
| 7 | 449 | 393 | 0.020 | 6.0 | 0.506 |
| 8 | 624 | 279 | 0.014 | 8.0 | 0.359 |
| 9 | 655 | 51 | 0.003 | 12.0 | 0.066 |
| 12 | 598 | 2 | 0.000 | 13.0 | 0.003 |
| 13 | 503 | 1 | 0.000 | 13.0 | 0.001 |
| 14 | 587 | 1 | 0.000 | 13.0 | 0.001 |
| 17 | 964 | 1 | 0.000 | 10.0 | 0.001 |
| 19 | 788 | 2 | 0.000 | 12.0 | 0.003 |
| 21 | 1042 | 2 | 0.000 | 12.0 | 0.003 |
| 22 | 1260 | 1 | 0.000 | 13.0 | 0.001 |
| 23 | 1431 | 1 | 0.000 | 10.0 | 0.001 |

extreme leverage rows (n_act <= 4): 226 (1.16% of all, 29.1% of phi<1); their |log phi| mean 1.638
sum of (log phi)^2 contributed by n_act<=4: 82.1% of total

## B - gamma under 7 attacks (all: Y ~ eta*logATR + gamma*X_phi + b2*logprice)

| attack | window | n | gamma | boot se | 95% CI | z |
|---|---|---|---|---|---|---|
| A0 baseline (c101 S1) | IS 2010-2017 | 8503 | -0.2601 | 0.0160 | [-0.2901, -0.2285] | -16.29 |
| A0 baseline (c101 S1) | OOS 2018-26H1 | 10901 | -0.4330 | 0.0200 | [-0.4679, -0.3922] | -21.61 |
| A0 baseline (c101 S1) | ALL 16y | 19404 | -0.3768 | 0.0155 | [-0.4085, -0.3456] | -24.26 |
| A1 drop n_act<=4 | IS 2010-2017 | 8428 | -0.2079 | 0.0262 | [-0.2557, -0.1582] | -7.94 |
| A1 drop n_act<=4 | OOS 2018-26H1 | 10750 | -0.3216 | 0.0408 | [-0.3975, -0.2377] | -7.89 |
| A1 drop n_act<=4 | ALL 16y | 19178 | -0.2829 | 0.0289 | [-0.3404, -0.2287] | -9.79 |
| A2 drop n_act<=8 | IS 2010-2017 | 8370 | -0.1750 | 0.0876 | [-0.3440, -0.0219] | -2.00 |
| A2 drop n_act<=8 | OOS 2018-26H1 | 10625 | -0.1053 | 0.0792 | [-0.2534, +0.0441] | -1.33 |
| A2 drop n_act<=8 | ALL 16y | 18995 | -0.1870 | 0.0603 | [-0.3005, -0.0680] | -3.10 |
| A3 winsor log phi at p5 of negatives | IS 2010-2017 | 8503 | -0.2619 | 0.0152 | [-0.2911, -0.2321] | -17.17 |
| A3 winsor log phi at p5 of negatives | OOS 2018-26H1 | 10901 | -0.4330 | 0.0212 | [-0.4746, -0.3917] | -20.46 |
| A3 winsor log phi at p5 of negatives | ALL 16y | 19404 | -0.3771 | 0.0168 | [-0.4120, -0.3457] | -22.43 |
| A4 binary 1{phi<1} (not log) | IS 2010-2017 | 8503 | +0.1427 | 0.0170 | [+0.1108, +0.1746] | +8.40 |
| A4 binary 1{phi<1} (not log) | OOS 2018-26H1 | 10901 | +0.2856 | 0.0232 | [+0.2388, +0.3316] | +12.29 |
| A4 binary 1{phi<1} (not log) | ALL 16y | 19404 | +0.2361 | 0.0173 | [+0.2015, +0.2676] | +13.63 |
| A5 drop JST hours 5-7 (feed break) | IS 2010-2017 | 7897 | -0.2724 | 0.0212 | [-0.3099, -0.2299] | -12.86 |
| A5 drop JST hours 5-7 (feed break) | OOS 2018-26H1 | 10206 | -0.4420 | 0.0310 | [-0.5028, -0.3808] | -14.25 |
| A5 drop JST hours 5-7 (feed break) | ALL 16y | 18103 | -0.3944 | 0.0206 | [-0.4345, -0.3563] | -19.15 |
| A6 only JST hours 5-7 | IS 2010-2017 | 606 | -0.2385 | 0.0360 | [-0.3065, -0.1684] | -6.62 |
| A6 only JST hours 5-7 | OOS 2018-26H1 | 695 | -0.4165 | 0.0343 | [-0.4791, -0.3488] | -12.16 |
| A6 only JST hours 5-7 | ALL 16y | 1301 | -0.3558 | 0.0242 | [-0.3988, -0.3059] | -14.69 |

A7 = beta_phi itself (the economically meaningful null: does the walls' width load on phi at all?)

| window | n | beta_A | beta_phi | boot se(beta_phi) | 95% CI | |beta_phi| 95% upper |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | +0.2325 | **-0.0276** | 0.0111 | [-0.0485, -0.0073] | 0.0485 |
| OOS 2018-26H1 | 10901 | +0.4150 | **-0.0179** | 0.0153 | [-0.0480, +0.0096] | 0.0480 |
| ALL 16y | 19404 | +0.3481 | **-0.0287** | 0.0112 | [-0.0515, -0.0071] | 0.0515 |

## C - the placebo is DEGENERATE: centre gamma on it

P1 permutes log phi inside (year x JST hour). But phi<1 is concentrated in a few hours,
so permutation inside those cells barely moves the values -> P1 keeps the cell-level loading
and only destroys the WITHIN-cell placement. Report the centred estimate explicitly.

| window | gamma | gamma_P1 (mean of 20 permutations) | sd over perms | centred gamma - gamma_P1 |
|---|---|---|---|---|
| IS 2010-2017 | -0.2601 | -0.1219 | 0.0090 | **-0.1382** |
| OOS 2018-26H1 | -0.4330 | -0.2082 | 0.0139 | **-0.2248** |
| ALL 16y | -0.3768 | -0.1809 | 0.0087 | **-0.1958** |

stronger placebo (destroys the hour concentration too): permute log phi inside YEAR only

| window | gamma_P3 (year-only permutation, mean of 20) | sd |
|---|---|---|
| IS 2010-2017 | -0.0036 | 0.0129 |
| OOS 2018-26H1 | +0.0046 | 0.0153 |
| ALL 16y | +0.0028 | 0.0092 |

## D - does the correction change anything where the engine actually lives?

for phi == 1, A == ATR14 exactly, so the corrected instrument equals the old one.
| window | share phi==1 | median |log phi| over phi<1 | implied log-relw correction at median phi<1 |
|---|---|---|---|
| IS 2010-2017 | 0.9644 | 0.4418 | +0.1149 log (= +12.2% in relw) |
| OOS 2018-26H1 | 0.9565 | 0.5596 | +0.2423 log (= +27.4% in relw) |
| ALL 16y | 0.9600 | 0.5596 | +0.2108 log (= +23.5% in relw) |

## E - sanity: is this only about stop width, or does R/hold also live in activity time?

| outcome | window | n | coef on log phi (ATR + price controlled) | se | 95% CI |
|---|---|---|---|---|---|
| log hold_bars | IS 2010-2017 | 8503 | +0.2762 | 0.0728 | [+0.1300, +0.4084] |
| log hold_bars | OOS 2018-26H1 | 10901 | +0.1586 | 0.0619 | [+0.0455, +0.2942] |
| log hold_bars | ALL 16y | 19404 | +0.2014 | 0.0476 | [+0.1183, +0.2988] |
| R | IS 2010-2017 | 8503 | -0.1295 | 0.0680 | [-0.2714, -0.0046] |
| R | OOS 2018-26H1 | 10901 | +0.0299 | 0.0515 | [-0.0797, +0.1285] |
| R | ALL 16y | 19404 | -0.0276 | 0.0426 | [-0.1156, +0.0487] |

elapsed 42.9 s