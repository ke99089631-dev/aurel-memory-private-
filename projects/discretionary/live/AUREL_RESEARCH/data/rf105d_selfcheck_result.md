# rf105d - self-check of rf105c's generator and of zeta's sensitivity to lag-1 signs

## S1+S3  generator LEVEL check and zeta sensitivity sweep

| p | realised overall rev | rev Q1 | rev Q5 | realised G | zeta (3 draws) | sd |
|---|---|---|---|---|---|---|
| 0.50 | **0.4996** | 0.5004 | 0.4991 | -0.0013 | **+0.5809** | 0.0116 |
| 0.55 | **0.5503** | 0.5505 | 0.5498 | -0.0007 | **+0.5979** | 0.0156 |
| 0.60 | **0.5998** | 0.6004 | 0.5994 | -0.0010 | **+0.5655** | 0.0155 |
| 0.70 | **0.7001** | 0.7001 | 0.7000 | -0.0001 | **+0.5690** | 0.0129 |
| 0.80 | **0.8000** | 0.7996 | 0.7999 | +0.0004 | **+0.5702** | 0.0073 |
| 0.90 | **0.9001** | 0.9000 | 0.8999 | -0.0002 | **+0.5522** | 0.0135 |

S1: 'realised overall rev' must track p. S2: p=0.50 must reproduce N3-all (iid).
S3: if no p reaches the observed REAL zeta = +0.4917, zeta is not a lag-1 sign statistic.

[S1/S3 10.3s]

## S1b  the positive control's realised profile vs the target it was given

| quintile | target rev (c105a OOS) | realised rev |
|---|---|---|
| Q1 | 0.5008 | 0.4998 |
| Q2 | 0.5070 | 0.5091 |
| Q3 | 0.5128 | 0.5125 |
| Q4 | 0.5187 | 0.5199 |
| Q5 | 0.5292 | 0.5307 |

overall rev 0.5145; realised G +0.0309 (target +0.0284); zeta +0.5572

## S4  multi-horizon sign structure: real gold vs the Markov(p) prediction

Markov(p) implies rev(h) = 0.5*(1-(1-2p)^h) -> 0.5 geometrically. Real = XAU OOS 2018-26H1.

| h (bars) | real rev (all) | real rev Q5 | Markov(p=0.5137) rev(h) |
|---|---|---|---|
| 1 | **0.5170** | 0.5298 | 0.5137 |
| 2 | **0.5084** | 0.5169 | 0.4996 |
| 3 | **0.5069** | 0.5101 | 0.5000 |
| 4 | **0.5036** | 0.5079 | 0.5000 |
| 6 | **0.5012** | 0.5053 | 0.5000 |
| 8 | **0.5007** | 0.5038 | 0.5000 |
| 12 | **0.4998** | 0.4993 | 0.5000 |
| 24 | **0.4997** | 0.4976 | 0.5000 |
| 48 | **0.4997** | 0.4990 | 0.5000 |

(these are pooled over the window, not year-aggregated, so they are diagnostics not tests)

total runtime 11.9s