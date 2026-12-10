# REFUTE c101 - attack A (floor censoring + calendar identification)

reproduction check (must equal c101 to 4 dp): gamma IS -0.2601 | OOS -0.4330 | 16y -0.3768
c101 reported:                                        -0.2601 |  -0.4330 |  -0.3768

## T1 - the dependent variable is left-censored at MIN_SL_W = 3.0

censored (risk exactly at the floor): 4994 / 19404 = 0.2574
**for censored rows, R2 of Y on the CONTROL log(price) alone = 1.000000, slope -1.000000**
   -> those 4994 rows are an exact identity Y = log(3.0) - log(price). They carry zero
      information about log ATR, log A or log phi, yet c101 fits them as live data.

where the floor bites, by window and by activity:
| cell | n | censored share | median ATR (USD) | median risk | median risk/ATR |
|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | 0.2939 | 1.065 | 3.392 | 3.40 |
| OOS 2018-26H1 | 10901 | 0.2289 | 1.545 | 3.758 | 2.67 |
| REC 2024-26H1 | 4005 | 0.1393 | 2.676 | 4.891 | 2.03 |
| ALL 16y | 19404 | 0.2574 | 1.289 | 3.560 | 2.98 |
| n_act 1-8  (thin) | 409 | 0.2347 | 0.295 | 3.401 | 12.12 |
| n_act 9-13 (thin) | 368 | 0.3370 | 0.873 | 3.223 | 4.02 |
| n_act 14 (phi=1) | 18627 | 0.2563 | 1.315 | 3.572 | 2.94 |

the mechanism in one line: in thin windows ATR14 = A*phi is DILUTED toward 0 (median
0.206 USD at n_act<=4) while the stop width cannot go below 3.0 USD. log(risk/price)
therefore sits far above anything log ATR predicts, and the coefficient on log phi MUST
come out negative. That is the floor, not the clock.

### T1-a  OLS vs censored-regression (Tobit) MLE, S1: Y ~ eta*logATR + gamma*logphi + logprice

| window | n | eta OLS | eta Tobit | gamma OLS | **gamma Tobit** | boot se (Tobit) | 95% CI (Tobit) |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | +0.2325 | +0.2696 | -0.2601 | **-0.3182** | 0.0195 | [-0.3600, -0.2764] |
| OOS 2018-26H1 | 10901 | +0.4150 | +0.4708 | -0.4330 | **-0.4972** | 0.0225 | [-0.5371, -0.4524] |
| REC 2024-26H1 | 4005 | +0.6362 | +0.6892 | -0.6012 | **-0.6419** | 0.0423 | [-0.7205, -0.5660] |
| ALL 16y | 19404 | +0.3481 | +0.3977 | -0.3768 | **-0.4411** | 0.0180 | [-0.4739, -0.4056] |

### T1-b  the headline: beta_phi = eta + gamma (c101: ~0, |95%% upper| <= 0.052, = 8-22%% of beta_A)

| window | beta_A OLS | beta_phi OLS | beta_A Tobit | **beta_phi Tobit** | boot se | 95% CI | \|bphi\|/\|bA\| |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 | +0.2325 | -0.0276 | +0.2696 | **-0.0486** | 0.0171 | [-0.0816, -0.0139] | 0.180 |
| OOS 2018-26H1 | +0.4150 | -0.0179 | +0.4708 | **-0.0265** | 0.0160 | [-0.0536, +0.0080] | 0.056 |
| REC 2024-26H1 | +0.6362 | +0.0350 | +0.6892 | **+0.0473** | 0.0354 | [-0.0172, +0.1121] | 0.069 |
| ALL 16y | +0.3481 | -0.0287 | +0.3977 | **-0.0434** | 0.0129 | [-0.0652, -0.0148] | 0.109 |

### T1-c  uncensored subsample only (OLS). NOTE: truncating on Y is itself biased;
###       this is a direction check, the Tobit above is the estimate.

| window | n uncens | eta | gamma | beta_phi | boot se(gamma) | 95% CI(gamma) |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 6004 | +0.2746 | -0.2946 | -0.0201 | 0.0171 | [-0.3266, -0.2601] |
| OOS 2018-26H1 | 8406 | +0.4345 | -0.4450 | -0.0106 | 0.0210 | [-0.4852, -0.4107] |
| REC 2024-26H1 | 3447 | +0.6211 | -0.5986 | +0.0225 | 0.0393 | [-0.6758, -0.5246] |
| ALL 16y | 14410 | +0.3774 | -0.3986 | -0.0212 | 0.0171 | [-0.4302, -0.3660] |

## T2 - is log(phi) just the 5-minute slot of day?

log phi = PHI_HAT(slot, leave-one-out mean) + RESID(day-specific)
sd(log phi) 0.1958 = sd(calendar) 0.1584 + sd(day-specific) 0.1175  | corr -0.015

| window | n | gamma_calendar (slot LOO mean) | 95% CI | **gamma_dayspecific (resid)** | 95% CI |
|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | -0.2646 | [-0.2973, -0.2277] | **-0.2540** | [-0.2887, -0.2188] |
| OOS 2018-26H1 | 10901 | -0.4153 | [-0.4676, -0.3580] | **-0.4680** | [-0.5441, -0.3833] |
| REC 2024-26H1 | 4005 | -0.5518 | [-0.6521, -0.4597] | **-0.7081** | [-0.8574, -0.5525] |
| ALL 16y | 19404 | -0.3847 | [-0.4206, -0.3515] | **-0.3630** | [-0.3972, -0.3251] |

### T2-b  the same question as a fixed-effect estimate: gamma WITHIN slot-of-day
###       (c101's S3 used 24 JST-hour dummies; 97.6% of the phi<1 mass is inside 4 hours)

| window | n | gamma (no FE) | gamma (JST hour FE) | **gamma (288 slot-of-day FE)** | boot se | 95% CI |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | -0.2601 | -0.2848 | **-0.2855** | 0.0183 | [-0.3211, -0.2520] |
| OOS 2018-26H1 | 10901 | -0.4330 | -0.5139 | **-0.5189** | 0.0445 | [-0.6070, -0.4336] |
| REC 2024-26H1 | 4005 | -0.6012 | -0.7206 | **-0.7947** | 0.0819 | [-0.9666, -0.6419] |
| ALL 16y | 19404 | -0.3768 | -0.4177 | **-0.4025** | 0.0221 | [-0.4438, -0.3555] |

### T2-c  slot FE *and* censoring removed together (the two attacks combined, OLS on uncensored)

| window | n | gamma | boot se | 95% CI | beta_phi | share of c101 gamma left |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 6004 | -0.3162 | 0.0219 | [-0.3612, -0.2769] | -0.0127 | 1.22 |
| OOS 2018-26H1 | 8406 | -0.5517 | 0.0484 | [-0.6541, -0.4631] | -0.0714 | 1.27 |
| REC 2024-26H1 | 3447 | -0.8138 | 0.0949 | [-0.9696, -0.6090] | -0.1330 | 1.35 |
| ALL 16y | 14410 | -0.4292 | 0.0247 | [-0.4821, -0.3871] | -0.0110 | 1.14 |

## T4 - P4, the null c101 did not run: permute log phi WITHIN (slot-of-day x year)

rule 303 (c101's own, written this cycle): print the share of var(regressor) that
survives INSIDE the permutation strata before trusting a placebo.

| permutation strata | share of var(log phi) retained inside strata | used by |
|---|---|---|
| year only | 0.9960 | c101 P3 ('the correct null', gave ~0.000) |
| year x JST hour | 0.4151 | c101 P1 (prereg, gave 43-49% of gamma) |
| year x slot-of-day | 0.1494 | **P4 (this lane)** |
| slot-of-day only | 0.3455 | - |

| spec | window | gamma | boot se | 95% CI | /c101 gamma |
|---|---|---|---|---|---|
| P4 (slot-preserving null) | IS 2010-2017 | -0.1776 | 0.0180 | [-0.2142, -0.1451] | 0.68 |
| P4 (slot-preserving null) | OOS 2018-26H1 | -0.3746 | 0.0254 | [-0.4233, -0.3263] | 0.87 |
| P4 (slot-preserving null) | REC 2024-26H1 | -0.4956 | 0.0454 | [-0.5869, -0.4123] | 0.82 |
| P4 (slot-preserving null) | ALL 16y | -0.3013 | 0.0169 | [-0.3352, -0.2701] | 0.80 |

## T3 - H101-B 'REJECTED (ratio 1.20)' is a scale artifact

| window | eta_clock | beta_A | beta_A/eta | sd(logATR) | sd(logA) | G_clock | G_act |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 | +0.1982 | +0.2315 | 1.168 | 0.5665 | 0.5213 | +0.1123 | +0.1207 |
| OOS 2018-26H1 | +0.3459 | +0.4147 | 1.199 | 0.7778 | 0.7444 | +0.2691 | +0.3087 |
| REC 2024-26H1 | +0.5355 | +0.6364 | 1.189 | 0.7504 | 0.7192 | +0.4018 | +0.4577 |

raw coefficient units : spread(eta) 0.3373  spread(beta_A) 0.4049  **ratio 1.201**  (c101: 1.201 -> 'REJECTED')
1-sd units G=b*sd(x)  : spread(G_clock) 0.2895  spread(G_act) 0.3371  **ratio 1.164**
coefficient of variation across the 3 windows: eta 0.4698 vs beta_A 0.4743

bootstrap of the ratio c101 compared to its 0.75 rejection line:
  raw units : median 1.201  95% CI [1.114, 1.294]   P(ratio < 0.75) = 0.000
  1-sd units: median 1.164  95% CI [1.110, 1.221]   P(ratio < 0.75) = 0.000

elapsed 119.4 s