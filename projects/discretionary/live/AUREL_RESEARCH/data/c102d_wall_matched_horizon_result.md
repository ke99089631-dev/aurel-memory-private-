# c102d - does the WALL WIDTH obey the activity-time random-walk law?

n = 19,231 setups (dropped 173); window = bars [entry-288, entry-15] (274 bars, ends 15 bars before entry = no lookahead); Y = log(risk/price); log price controlled.
median phi(274) = 0.956, sd(log phi) = 0.6821  (vs the 14-bar phi: phi=1 share 0.966, sd 0.1944)

## Matched horizon (A and phi over the same 274 bars as the implied container)

| window | n | **b_A** | **b_phi** | boot se | 95% CI(b_phi) | **ratio b_phi/b_A** | 95% CI(ratio) | nearest benchmark |
|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8,438 | **+0.1696** | **+0.0090** | 0.0041 | [+0.0008, +0.0165] | **+0.053** | [+0.005, +0.102] | 0 A-only |
| OOS 2018-26H1 | 10,793 | **+0.3733** | **+0.0429** | 0.0052 | [+0.0327, +0.0531] | **+0.115** | [+0.088, +0.143] | 0 A-only |
| recent 2024-26H1 | 3,967 | **+0.6355** | **+0.0806** | 0.0117 | [+0.0571, +0.1014] | **+0.127** | [+0.091, +0.155] | 0 A-only |
| 16y pooled | 19,231 | **+0.3002** | **+0.0206** | 0.0044 | [+0.0122, +0.0298] | **+0.069** | [+0.039, +0.098] | 0 A-only |

## Same setups, 70-minute horizon (c101's spec, re-run here for a like-for-like contrast)

| window | n | b_A(14) | b_phi(14) | boot se | 95% CI | ratio |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 8,438 | +0.2334 | -0.0340 | 0.0115 | [-0.0566, -0.0110] | -0.146 |
| OOS 2018-26H1 | 10,793 | +0.4182 | -0.0289 | 0.0155 | [-0.0596, +0.0012] | -0.069 |
| recent 2024-26H1 | 3,967 | +0.6423 | +0.0147 | 0.0299 | [-0.0417, +0.0727] | +0.023 |
| 16y pooled | 19,231 | +0.3499 | -0.0378 | 0.0115 | [-0.0612, -0.0177] | -0.108 |

## wall_kind split (matched horizon, 16y)

| wall_kind | n | b_A | b_phi | ratio | 95% CI(ratio) |
|---|---|---|---|---|---|
| mid | 5,867 | +0.2943 | +0.0086 | **+0.029** | [-0.023, +0.076] |
| outer | 13,364 | +0.3147 | +0.0272 | **+0.087** | [+0.054, +0.121] |

total runtime 10.0s