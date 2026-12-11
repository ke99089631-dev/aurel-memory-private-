# cycle103 - is R a unit? elasticity of the risk denominator vs of the price excursion

n = 19,403 setups from the existing c1 path cache (no new scan). frozen = {'MIN_SL_W': 3.0, 'FEED_TOL': 0.1, 'TRIG_SPREAD': 0.22, 'MAX_HOLD': 288}.
risk censored at 3.0: share = 0.257. risk median 3.56, max 106.4 (no upper cap in the data).

Every regression: Y ~ 1 + log V + log price, day-block bootstrap (whole JST days resampled),
B = 200. e[.] below is always the log V coefficient = an elasticity.

## 1. The split: does the wall scale with volatility as a price excursion does?

### spec = V15 @entry (primary, overlaps wall)

sd(log V) on the full sample = 0.7213  (identification check first)

| window | n | e[risk] OLS | e[risk] Tobit | e[span_px K=12] | **e[span_R K=12]** | 95% CI | e[span_R K=3] | e[span_R K=72] |
|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8,503 | +0.084 [+0.036,+0.132] | +0.233 [+0.209,+0.253] | +0.369 [+0.293,+0.453] | **+0.294** | [+0.212,+0.376] | +0.177 | +0.645 |
| OOS 2018-26H1 | 10,900 | +0.229 [+0.197,+0.269] | +0.399 [+0.374,+0.433] | +0.439 [+0.395,+0.479] | **+0.210** | [+0.172,+0.255] | +0.104 | +0.671 |
| recent 2024-26H1 | 4,004 | +0.230 [+0.140,+0.313] | +0.590 [+0.543,+0.626] | +0.556 [+0.465,+0.646] | **+0.325** | [+0.231,+0.423] | +0.202 | +0.932 |
| 16y pooled | 19,403 | +0.215 [+0.191,+0.238] | +0.341 [+0.324,+0.362] | +0.340 [+0.314,+0.375] | **+0.128** | [+0.099,+0.157] | +0.054 | +0.514 |

- identity self-check (16y, K=12): e[span_px] - e[risk] = +0.340089 - +0.215123 = +0.124966 vs direct e[span_R] = +0.128101  (|diff| = 3.13e-03)

### spec = V15 @entry-15 (no overlap)

sd(log V) on the full sample = 0.7324  (identification check first)

| window | n | e[risk] OLS | e[risk] Tobit | e[span_px K=12] | **e[span_R K=12]** | 95% CI | e[span_R K=3] | e[span_R K=72] |
|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8,421 | +0.115 [+0.065,+0.161] | +0.215 [+0.198,+0.242] | +0.691 [+0.580,+0.804] | **+0.577** | [+0.482,+0.672] | +0.458 | +0.818 |
| OOS 2018-26H1 | 10,787 | +0.295 [+0.265,+0.330] | +0.360 [+0.335,+0.385] | +0.814 [+0.757,+0.865] | **+0.519** | [+0.464,+0.559] | +0.402 | +0.831 |
| recent 2024-26H1 | 3,963 | +0.401 [+0.317,+0.483] | +0.514 [+0.478,+0.552] | +1.098 [+0.986,+1.204] | **+0.695** | [+0.621,+0.796] | +0.525 | +1.062 |
| 16y pooled | 19,208 | +0.259 [+0.234,+0.285] | +0.311 [+0.297,+0.325] | +0.651 [+0.616,+0.687] | **+0.391** | [+0.354,+0.432] | +0.310 | +0.662 |

- identity self-check (16y, K=12): e[span_px] - e[risk] = +0.651082 - +0.259165 = +0.391917 vs direct e[span_R] = +0.391289  (|diff| = 6.28e-04)

### spec = V274 @entry-15 (c102 spec)

sd(log V) on the full sample = 0.9376  (identification check first)

| window | n | e[risk] OLS | e[risk] Tobit | e[span_px K=12] | **e[span_R K=12]** | 95% CI | e[span_R K=3] | e[span_R K=72] |
|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8,438 | +0.250 [+0.194,+0.305] | +0.067 [+0.057,+0.078] | +1.035 [+0.920,+1.167] | **+0.785** | [+0.674,+0.883] | +0.718 | +0.828 |
| OOS 2018-26H1 | 10,792 | +0.562 [+0.519,+0.606] | +0.133 [+0.113,+0.154] | +1.171 [+1.100,+1.231] | **+0.609** | [+0.565,+0.656] | +0.562 | +0.691 |
| recent 2024-26H1 | 3,966 | +0.949 [+0.859,+1.045] | +0.168 [+0.126,+0.219] | +1.648 [+1.538,+1.763] | **+0.699** | [+0.615,+0.797] | +0.632 | +0.694 |
| 16y pooled | 19,230 | +0.463 [+0.431,+0.493] | +0.111 [+0.099,+0.122] | +0.994 [+0.954,+1.033] | **+0.532** | [+0.502,+0.565] | +0.509 | +0.597 |

- identity self-check (16y, K=12): e[span_px] - e[risk] = +0.994142 - +0.462626 = +0.531516 vs direct e[span_R] = +0.531521  (|diff| = 4.83e-06)

## 2. Censoring robustness (declared bias #1): the floor leans TOWARD H103, so check both ways

| subsample | n | e[risk] | e[span_px K=12] | e[span_R K=12] |
|---|---|---|---|---|
| all rows | 19,403 | +0.215 [+0.195,+0.238] | +0.340 [+0.312,+0.374] | **+0.128** [+0.101,+0.153] |
| uncensored risk > 3.0 | 14,409 | +0.190 [+0.166,+0.219] | +0.332 [+0.301,+0.367] | **+0.146** [+0.117,+0.172] |
| risk >= 3.6 (REFUTE's cell) | 9,376 | +0.122 [+0.098,+0.155] | +0.308 [+0.277,+0.344] | **+0.185** [+0.149,+0.227] |
| risk >= 5.0 | 3,600 | +0.015 [-0.030,+0.061] | +0.322 [+0.271,+0.365] | **+0.306** [+0.252,+0.365] |

## 3. Baseline (vol-free) and placebo P6

- BASELINE X = log(price) only: e_price[risk] = +0.585 [+0.554,+0.627], e_price[span_R] = +0.691 [+0.665,+0.727]  (a pure level story predicts e_price[risk] ~ 1 and e_price[span_R] ~ 0)
- PLACEBO (log V permuted within year x jh): e[risk] = +0.453 [+0.414,+0.486], e[span_R] = +0.403 [+0.380,+0.433]

### 3b. POST-HOC diagnostic (declared post-hoc: P1 missed on the pre-registered primary spec)

P1 wanted e[span_px] ~ 1 and got +0.34 with the 15 bars ENDING AT entry, but +0.65 with the same
15 bars ending at entry-15 and +0.99 with 274 bars. If the retest entry condition selects on the
bars immediately before entry, the adjacent window is a contaminated vol reading and the
contamination must DECAY with the gap. Sweep the gap, 15-bar window, 16y, nothing else changed.

| gap (bars before entry) | sd(log V) | e[risk] | e[span_px K=12] | e[span_R K=12] | corr(logV, log span_px) |
|---|---|---|---|---|---|
| 0 | 0.7187 | +0.212 | **+0.340** [+0.318,+0.363] | +0.128 | +0.781 |
| 3 | 0.7344 | +0.253 | **+0.440** [+0.416,+0.468] | +0.186 | +0.748 |
| 6 | 0.7335 | +0.245 | **+0.487** [+0.455,+0.519] | +0.242 | +0.724 |
| 15 | 0.7321 | +0.260 | **+0.651** [+0.620,+0.685] | +0.391 | +0.646 |
| 30 | 0.7614 | +0.330 | **+0.850** [+0.803,+0.892] | +0.519 | +0.558 |
| 60 | 0.7754 | +0.383 | **+0.816** [+0.776,+0.854] | +0.433 | +0.566 |
| 120 | 0.8323 | +0.448 | **+1.018** [+0.967,+1.062] | +0.570 | +0.473 |

- Tobit convergence flags (section 1): V15/IS=True, V15/OOS=True, V15/recent=True, V15/16y=True, V15/IS=True, V15/OOS=True, V15/recent=True, V15/16y=True, V274/IS=True, V274/OOS=True, V274/recent=True, V274/16y=True

## 4. P5 (operational) - is the ruler what makes the edge look regime dependent?

### deflator from spec `V15 @entry (primary, overlaps wall)`: e_hat = +0.128, median V = 1.286

| year | n | mean R | mean R' (vol-deflated) | median V |
|---|---|---|---|---|
| 2010 | 1,079 | -0.0723 | -0.0757 | 1.106 |
| 2011 | 1,392 | -0.0391 | -0.0406 | 1.452 |
| 2012 | 1,232 | -0.0763 | -0.0806 | 1.216 |
| 2013 | 1,160 | -0.0322 | -0.0360 | 1.214 |
| 2014 | 904 | -0.0340 | -0.0338 | 0.916 |
| 2015 | 911 | -0.0707 | -0.0728 | 0.857 |
| 2016 | 1,083 | +0.0165 | +0.0140 | 0.994 |
| 2017 | 742 | -0.0780 | -0.0837 | 0.731 |
| 2018 | 781 | -0.0597 | -0.0606 | 0.693 |
| 2019 | 894 | -0.0382 | -0.0378 | 0.876 |
| 2020 | 1,518 | -0.0533 | -0.0474 | 1.699 |
| 2021 | 1,243 | -0.0905 | -0.0919 | 1.226 |
| 2022 | 1,336 | -0.0848 | -0.0851 | 1.326 |
| 2023 | 1,124 | -0.0458 | -0.0496 | 1.213 |
| 2024 | 1,428 | -0.0194 | -0.0205 | 1.615 |
| 2025 | 1,700 | +0.0212 | +0.0180 | 2.864 |
| 2026 | 876 | -0.0759 | -0.0702 | 6.168 |

- **between-year sd of mean R: 0.0329 -> 0.0327 after vol-deflation (-0.6%)**. P5 needed <= -20%.

### deflator from spec `V274 @entry-15 (c102 spec)`: e_hat = +0.532, median V = 1.009

| year | n | mean R | mean R' (vol-deflated) | median V |
|---|---|---|---|---|
| 2010 | 1,079 | -0.0723 | +0.1700 | 0.953 |
| 2011 | 1,392 | -0.0391 | -0.2660 | 1.070 |
| 2012 | 1,232 | -0.0763 | -0.0970 | 1.026 |
| 2013 | 1,146 | -0.0274 | -0.0051 | 0.980 |
| 2014 | 887 | -0.0333 | -0.0015 | 0.698 |
| 2015 | 898 | -0.0688 | -0.0809 | 0.675 |
| 2016 | 1,073 | +0.0216 | +0.0223 | 0.792 |
| 2017 | 731 | -0.0774 | -0.1108 | 0.564 |
| 2018 | 772 | -0.0574 | -0.0506 | 0.556 |
| 2019 | 889 | -0.0360 | -0.0367 | 0.647 |
| 2020 | 1,503 | -0.0488 | -0.0309 | 1.393 |
| 2021 | 1,229 | -0.0903 | -0.1019 | 1.034 |
| 2022 | 1,321 | -0.0857 | -0.0722 | 1.136 |
| 2023 | 1,112 | -0.0461 | -0.0837 | 1.007 |
| 2024 | 1,415 | -0.0175 | -0.0037 | 1.465 |
| 2025 | 1,685 | +0.0227 | +0.0177 | 2.408 |
| 2026 | 866 | -0.0861 | -0.0475 | 5.290 |

- **between-year sd of mean R: 0.0345 -> 0.0876 after vol-deflation (+153.7%)**. P5 needed <= -20%.


| window | vol quintile | n | mean R | mean span_R(K=12) |
|---|---|---|---|---|
| recent 2024-26H1 | q1 | 801 | -0.0452 | 1.359 |
| recent 2024-26H1 | q2 | 801 | -0.0168 | 1.851 |
| recent 2024-26H1 | q3 | 800 | +0.0056 | 2.142 |
| recent 2024-26H1 | q4 | 801 | -0.0199 | 2.436 |
| recent 2024-26H1 | q5 | 801 | +0.0035 | 2.596 |
| OOS 2018-26H1 | q1 | 2,180 | -0.0198 | 0.821 |
| OOS 2018-26H1 | q2 | 2,180 | -0.1221 | 1.217 |
| OOS 2018-26H1 | q3 | 2,180 | -0.0492 | 1.571 |
| OOS 2018-26H1 | q4 | 2,180 | +0.0011 | 1.909 |
| OOS 2018-26H1 | q5 | 2,180 | -0.0381 | 2.406 |

## 5. P4 - the LIVE window (2026-09-15 .. 12-10), entirely outside every npz

- live closed reaccel trades with all fields: n = 510; risk median 7.62 (share at 3.0 floor 0.035); tol median 1.46, sd(log tol) 0.647

### 5a. is `retest_tol` a usable volatility proxy? (validated on the Oct-Nov 2026 bar cache)

- overlap n = 178: corr(log retest_tol, log true V15) = **+0.282**, slope d log tol / d log V15 = **+0.486** => tol is a scaled volatility reading, usable in logs.
- **true-bar live leg (n = 178, Oct 6 - Nov 5 2026): e[risk] = -0.191 [-3.540,+4.596], e[span_px K=12] = -2.643 [-5.199,+0.134], e[span_R] = -2.452 [-6.386,-0.041]**

### 5b. full live window with tol as the vol proxy (exit-truncated path metrics - attenuated)

- e[risk | log tol] = **-0.381** [-0.854,+0.326]  (n 510)
- e[span_px = (mfe_R+mae_R)*risk | log tol] = -0.372 [-0.900,+0.267]
- e[span_R = mfe_R+mae_R | log tol] = **+0.009** [-0.673,+0.477]

- like-for-like control: the SAME exit-truncated metric (mfe_R+mae_R) on the 16y cache gives e[span_R] = **+0.084** [+0.063,+0.109] vs the exit-free span_R(K=12) +0.128 => exit truncation attenuates by 34%.

## 6. Multiple testing

- cells computed: 12 (3 specs x 4 windows) x {risk, span_px, span_R} x 3 K + section 2-5. The single primary claim is P3 (e[span_R K=12] >= +0.30 in 4 windows, primary spec), so the family size for the claim is 4.
  - IS 2010-2017: e[span_R] +0.294, 95% [+0.212,+0.376]
  - OOS 2018-26H1: e[span_R] +0.210, 95% [+0.172,+0.255]
  - recent 2024-26H1: e[span_R] +0.325, 95% [+0.231,+0.423]
  - 16y pooled: e[span_R] +0.128, 95% [+0.099,+0.157]

## 7. Pre-registration grading

- MISS  P1 e[span_px] in [0.8,1.2] all windows
- HIT   P2 e[risk] < 0.60 all windows
- MISS  P3 e[span_R] >= 0.30 & CI>0 all windows
- MISS  P4 live sign positive
- MISS  P5 vol-deflation cuts between-year sd by >=20%
- MISS  P6 placebo ~ 0

**pre-registration hit rate = 1/6**

Secondary grading on the V274 spec (NOT the pre-registered primary - reported for honesty, not
claimed as a hit):
- MISS  P1 on V274
- MISS  P2 on V274
- HIT   P3 on V274

runtime 281.9s