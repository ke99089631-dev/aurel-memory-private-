# c103b - does H103 survive year x hour fixed effects? and the repaired live leg

## Q1. Where does log V vary? (decide BEFORE reading any coefficient)

| spec | n | sd(log V) | sd(within year x jh) | within var share | n cells |
|---|---|---|---|---|---|
| V15 @entry | 19,403 | 0.7213 | 0.4128 | **0.327** | 408 |
| V15 @entry-15 | 19,208 | 0.7324 | 0.4173 | **0.325** | 408 |
| V274 @entry-15 | 19,230 | 0.9376 | 0.7066 | **0.568** | 408 |

=> the within share is what the FE regression below uses. c103's placebo kept the between part,
   which is why it returned a LARGE coefficient. c103's P6 verdict 'MISS' stands, but the
   placebo was measuring composition, not leakage.

## Q2. The decisive test: year x jh fixed effects (within-cell), no price control needed

(log price is absorbed by year x jh almost entirely, so FE needs no separate level control;
 the pooled row repeats c103's spec for reference.)

| spec | window | n | e[risk] FE | e[span_px] FE | **gap = span_px - risk** | 95% CI of gap |
|---|---|---|---|---|---|---|
| V15 @entry | IS 2010-2017 | 8,493 | +0.253 [+0.230,+0.278] | +0.709 [+0.673,+0.746] | **+0.456** | [+0.426,+0.487] |
| V15 @entry | OOS 2018-26H1 | 10,885 | +0.432 [+0.406,+0.457] | +0.725 [+0.700,+0.745] | **+0.293** | [+0.268,+0.318] |
| V15 @entry | recent 2024-26H1 | 3,998 | +0.624 [+0.579,+0.663] | +0.778 [+0.739,+0.818] | **+0.153** | [+0.101,+0.192] |
| V15 @entry | 16y pooled | 19,378 | +0.358 [+0.336,+0.376] | +0.718 [+0.698,+0.738] | **+0.360** | [+0.340,+0.379] |
| V15 @entry-15 | IS 2010-2017 | 8,414 | +0.196 [+0.175,+0.221] | +0.491 [+0.445,+0.528] | **+0.295** | [+0.248,+0.326] |
| V15 @entry-15 | OOS 2018-26H1 | 10,772 | +0.369 [+0.342,+0.397] | +0.559 [+0.530,+0.589] | **+0.190** | [+0.160,+0.210] |
| V15 @entry-15 | recent 2024-26H1 | 3,957 | +0.542 [+0.504,+0.582] | +0.636 [+0.592,+0.673] | **+0.094** | [+0.056,+0.122] |
| V15 @entry-15 | 16y pooled | 19,186 | +0.295 [+0.267,+0.321] | +0.530 [+0.498,+0.557] | **+0.235** | [+0.217,+0.254] |
| V274 @entry-15 | IS 2010-2017 | 8,428 | +0.041 [+0.033,+0.051] | +0.132 [+0.113,+0.162] | **+0.091** | [+0.073,+0.109] |
| V274 @entry-15 | OOS 2018-26H1 | 10,777 | +0.097 [+0.081,+0.119] | +0.198 [+0.175,+0.222] | **+0.101** | [+0.087,+0.118] |
| V274 @entry-15 | recent 2024-26H1 | 3,960 | +0.176 [+0.138,+0.216] | +0.245 [+0.212,+0.286] | **+0.069** | [+0.045,+0.093] |
| V274 @entry-15 | 16y pooled | 19,205 | +0.069 [+0.059,+0.076] | +0.165 [+0.151,+0.182] | **+0.096** | [+0.083,+0.109] |

## Q3. A correct placebo (global permutation) + FE placebo

- GLOBAL permutation, pooled spec: e[risk] = +0.0001 [-0.0046,+0.0061], e[span_R] = -0.0004 [-0.0080,+0.0073]
- FE placebo (within-cell deviation shuffled inside its own cell): e[risk] = +0.0032 [-0.0017,+0.0089], e[gap] = +0.0082 [-0.0001,+0.0183]

## Q4. Repaired live leg (2026-09-15..12-10) - no collinear price control

- live n = 510; bar cache covers 5,626 M5 bars; live trades inside it = 172

### Q4a. is `retest_tol` a volatility reading? (diagnostic table, overlap subset)

| true vol window | corr(log tol, log V) | slope | corr(log risk, log V) |
|---|---|---|---|
| mean TR over 14 bars @entry | +0.281 | +0.479 | +0.406 |
| mean TR over 15 bars @entry | +0.289 | +0.501 | +0.399 |
| mean TR over 48 bars @entry | +0.519 | +1.254 | +0.456 |
| mean TR over 288 bars @entry | +0.241 | +1.104 | +0.134 |

### Q4b. true-bar live elasticities, log V alone (W = 48 bars = 4h, the best-correlated window)

- n = 172 (best window = 48 bars by corr with log risk)
- e[risk]    = **+0.866** [+0.537,+1.202]
- e[span_px] = **+0.453** [+0.166,+0.707]
- e[span_R]  = **-0.413** [-0.840,-0.005]   (= span_px - risk)

### Q4c. same spec on the 16y cache, for a like-for-like benchmark

| sample | n | e[risk] | e[span_px] | e[span_R] |
|---|---|---|---|---|
| cache 16y, V48 @entry, no price control | 19,378 | +0.395 | +0.833 | **+0.438** [+0.419,+0.454] |
| cache 2024-26H1, same | 3,998 | +0.632 | +0.853 | **+0.221** [+0.194,+0.245] |
| LIVE 2026 Oct-Nov, same | 172 | +0.866 | +0.453 | **-0.413** [-0.840,-0.005] |

runtime 11.6s