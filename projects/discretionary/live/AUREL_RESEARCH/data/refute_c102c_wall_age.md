# refute_c102c - the wall's AGE, recovered without the 'needs field' cache rebuild

wall level identity: wall = entry -/+ risk (BUY/SELL); age = bars back to the most recent bar bracketing that level (searched 8,640 bars = 30 days).
n = 19,119;  age found for 19,039 (0.996); never touched in 30d: 80

## 1. ATTACK S1 - how old are the walls relative to the 274-bar measurement window?

| stat | bars | ~span |
|---|---|---|
| p10 | 4 | 0.01 d |
| p25 | 7 | 0.02 d |
| median | 15 | 0.05 d |
| p75 | 34 | 0.12 d |
| p90 | 95 | 0.33 d |
| share age <= 274 (inside the window) | 0.9549 | |
| share age <= 288 | 0.9564 | |
| share age > 864 (3d) | 0.0172 | |

## 2. ATTACK S2/S3 - the same regression inside age strata; the RANGE is the control

| age stratum | n | **wall b_A** | **wall b_phi** | **wall ratio** | 95% CI | range ratio (control, true 0.5) | 95% CI | cens share |
|---|---|---|---|---|---|---|---|---|
| fresh: age <= 144 (<=12h) | 17,652 | +0.3144 | +0.0231 | **+0.074** | [+0.037,+0.111] | +0.442 | [+0.432,+0.454] | 0.236 |
| age 145-288 (<=1d) | 557 | +0.3072 | -0.2391 | **-0.778** | [-1.376,-0.379] | +0.128 | [-0.128,+0.337] | 0.528 |
| age 289-864 (1-3d) | 503 | +0.0856 | +0.0193 | **+0.225** | [+0.086,+0.436] | +0.469 | [+0.450,+0.492] | 0.499 |

## 3. the cleanest cell: fresh wall (age <= 288) AND clear of the 3.0 floor (risk >= 3.6)

| cell | n | b_A | b_phi | **ratio** | 95% CI | nearest of {0, 0.5, 1.0} |
|---|---|---|---|---|---|---|
| fresh<=288 & risk>=3.6 | 9,104 | +0.3603 | +0.0536 | **+0.149** | [+0.107,+0.186] | 0 A-only |
| fresh<=288 & risk>3.0 | 13,747 | +0.3348 | +0.0305 | **+0.091** | [+0.057,+0.134] | 0 A-only |
| fresh<=144 & risk>=3.6 | 8,998 | +0.3601 | +0.0537 | **+0.149** | [+0.107,+0.197] | 0 A-only |
| old>2880 & risk>=3.6 | 27 | (n<300, skipped) | | | | |

## 4. log(age) entered directly (and interacted with logphi)

- with log(age) added: b_A +0.2834  b_phi +0.0143  ratio **+0.050** [+0.018,+0.084]  (vs 0.069 without)
- interaction logphi x (log age - mean): coef -0.0073  (negative = phi matters LESS for older walls)
- corr(log risk, log age) = -0.3102  <- the mechanical link that contaminates age stratification (reported against myself)

runtime 10.5s