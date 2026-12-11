# refute_c102d - short object vs long phi: the horizon mismatch at the scale that matters

n = 19,119. X = (logA, logphi) over the 274 bars ending at entry-15, HELD FIXED in every
row below - exactly the X of c102d. Only the Y window changes. All windows end at entry-15.

## 1. ATTACK U3 (self-check) - the recovered age, split by whether `risk` is pinned at the floor

For the 25.8% of rows with risk == 3.0 exactly, `wall = entry +/- 3.0` is NOT the real wall
level, so their age is not trustworthy. Uncensored rows are the honest measurement.

| subsample | n | p25 | median | p75 | p90 | share age <= 274 |
|---|---|---|---|---|---|---|
| all rows | 19,039 | 7 | **15** | 34 | 95 | 0.955 |
| uncensored risk > 3.0 | 14,161 | 6 | **13** | 27 | 61 | 0.969 |
| risk >= 3.6 | 9,249 | 5 | **10** | 19 | 39 | 0.983 |
| censored risk == 3.0 | 4,878 | 12 | **25** | 69 | 222 | 0.913 |

## 2. ATTACK U1 (decisive) - shrink ONLY the Y window; X stays the 274-bar (A, phi)

| Y window (bars) | ~span | median range | n | b_A | b_phi | **ratio** | 95% CI | nearest of {0,0.5,1.0} |
|---|---|---|---|---|---|---|---|---|
| 3 | 15m | 2.08 | 18,823 | +0.7735 | +0.0742 | **+0.096** | [+0.083,+0.112] | 0 A-only |
| 6 | 30m | 2.99 | 18,934 | +0.7662 | +0.0643 | **+0.084** | [+0.071,+0.100] | 0 A-only |
| 15 | 75m | 4.75 | 19,097 | +0.7665 | +0.0743 | **+0.097** | [+0.084,+0.110] | 0 A-only |
| 30 | 2.5h | 6.70 | 19,101 | +0.7869 | +0.1134 | **+0.144** | [+0.128,+0.159] | 0 A-only |
| 72 | 6h | 10.29 | 19,108 | +0.8755 | +0.2159 | **+0.247** | [+0.234,+0.259] | 0 A-only |
| 144 | 12h | 13.81 | 19,108 | +0.9734 | +0.3243 | **+0.333** | [+0.322,+0.346] | 0.5 RW |
| 274 | 22.8h | 19.03 | 19,119 | +1.0607 | +0.4760 | **+0.449** | [+0.438,+0.459] | 0.5 RW |

real wall on this row set: ratio +0.069   (c102d 16y pooled: +0.069)

### 2b. same sweep, but the Y range is also passed through the 3.0 floor (full production analogue)

| Y window | k | cens share | b_A | **ratio** | 95% CI |
|---|---|---|---|---|---|
| 6 | 1.5756 | 0.257 | +0.6113 | **+0.057** | [+0.043,+0.071] |
| 15 | 0.9709 | 0.257 | +0.6182 | **+0.071** | [+0.057,+0.086] |
| 30 | 0.6760 | 0.257 | +0.6326 | **+0.099** | [+0.083,+0.113] |
| 72 | 0.4412 | 0.257 | +0.6939 | **+0.151** | [+0.136,+0.169] |
| 274 | 0.2368 | 0.257 | +0.7557 | **+0.240** | [+0.223,+0.256] |

## 3. ATTACK U2 - give every row a Y window of exactly ITS OWN recovered wall age

- age-matched range: n 19,060  b_A +0.4979  b_phi +0.1299  **ratio +0.261** [+0.230,+0.294]
- age-matched range, uncensored rows only: n 14,151  **ratio +0.185** [+0.154,+0.215]   (real wall, same rows: +0.100)

## 4. ATTACK U4 - identification audit: where does sd(log phi) = 0.68 come from?

| subsample | n | share | sd(log phi) | median phi | wall ratio | 95% CI | range274 ratio |
|---|---|---|---|---|---|---|---|
| all | 19,119 | 1.000 | **0.6829** | 0.9562 | **+0.069** | [+0.040,+0.100] | +0.449 |
| phi >= 0.99 (no closure) | 2,395 | 0.125 | **0.0028** | 1.0000 | **+20.061** | [+4.917,+39.813] | +1.090 |
| phi in [0.9, 0.99) | 12,266 | 0.642 | **0.0090** | 0.9562 | **-2.385** | [-4.317,-0.442] | +0.467 |
| phi < 0.90 (closure in window) | 4,458 | 0.233 | **1.0678** | 0.5036 | **+0.143** | [+0.104,+0.185] | +0.459 |

- rows with phi < 0.90 are 0.233 of the sample but carry **0.899 of the total (log phi)^2** => the 274-bar phi is identified almost entirely off closure windows.

runtime 24.7s