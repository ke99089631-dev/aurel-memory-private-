# refute_c102b - displacement transfer function on a KNOWN-LAW object, and a NULL WALL

sample = the same path-cache setups, restricted to those with 4032 bars of extra history so every displacement uses the identical rows: n = 19,354 (of 19,404).

wall baseline on this row set: b_A +0.3000  b_phi +0.0208  **ratio +0.069** [+0.038,+0.098]   (c102d 16y: 0.300 / 0.021 / 0.069)
censored share on this row set = 0.2571

## 1. ATTACK Q1/Q2 - displace the RANGE's window by D bars, keep (A,phi) at [entry-288, entry-15]

The range's true law on aligned windows is b_A=1, b_phi=0.5 (ratio 0.5). Displacement adds NO
new economics - only measurement misalignment, which is exactly what 'the wall is older than
the window' means. Also shown: the same displaced range passed through the production 3.0 floor.

| D (bars) | ~span | corr(logA,logA_D) | corr(logphi,logphi_D) | b_A | b_phi | **ratio** | 95% CI | **+3.0 floor: ratio** | 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | +1.000 | +1.000 | +1.059 | +0.4757 | **+0.449** | [+0.437,+0.458] | **+0.240** | [+0.221,+0.260] |
| 36 | 3h | +0.946 | +0.968 | +1.054 | +0.9523 | **+0.904** | [+0.847,+0.968] | **+0.193** | [+0.149,+0.230] |
| 72 | 6h | +0.907 | +0.930 | +0.991 | +1.3226 | **+1.335** | [+1.225,+1.440] | **+0.192** | [+0.142,+0.255] |
| 144 | 12h | +0.838 | +0.787 | +0.915 | +1.7999 | **+1.968** | [+1.705,+2.286] | **+0.148** | [+0.084,+0.221] |
| 288 | 1d | +0.713 | +0.548 | +0.669 | +1.7650 | **+2.638** | [+2.028,+3.462] | **+0.046** | [-0.043,+0.148] |
| 432 | 36h | +0.676 | +0.181 | +0.693 | +0.1332 | **+0.192** | [+0.160,+0.232] | **+0.166** | [+0.137,+0.190] |
| 576 | 2d | +0.654 | -0.102 | +0.533 | -0.2108 | **-0.395** | [-0.509,-0.312] | **-0.142** | [-0.179,-0.108] |
| 864 | 3d | +0.634 | -0.209 | +0.409 | -0.2756 | **-0.673** | [-0.951,-0.502] | **-0.222** | [-0.266,-0.187] |
| 1440 | 5d | +0.639 | -0.153 | +0.276 | -0.1670 | **-0.605** | [-1.007,-0.410] | **-0.064** | [-0.102,-0.026] |
| 2016 | 7d | +0.873 | +0.961 | +0.666 | +0.4777 | **+0.717** | [+0.666,+0.771] | **+0.369** | [+0.342,+0.416] |
| 4032 | 14d | +0.835 | +0.937 | +0.542 | +0.4666 | **+0.860** | [+0.771,+0.944] | **+0.456** | [+0.406,+0.503] |

## 2. ATTACK Q3 - analytic attenuation: plim b_hat = Sxx^-1 Sxx(D) . (1, 0.5)

If displacement alone explains the collapse, the measured displaced ratio must equal the
coefficient you get by projecting the TRUE law (1, 0.5) at the displaced window onto the
measured window. No free parameters.

| D | predicted b_A | predicted b_phi | **predicted ratio** | measured ratio | abs diff |
|---|---|---|---|---|---|
| 0 | +1.000 | +0.5000 | **+0.500** | +0.449 | 0.051 |
| 36 | +0.952 | +0.9882 | **+1.038** | +0.904 | 0.135 |
| 72 | +0.886 | +1.3479 | **+1.522** | +1.335 | 0.187 |
| 144 | +0.811 | +1.8010 | **+2.222** | +1.968 | 0.254 |
| 288 | +0.626 | +1.7335 | **+2.768** | +2.638 | 0.129 |
| 432 | +0.675 | +0.1278 | **+0.189** | +0.192 | 0.003 |
| 576 | +0.509 | -0.1972 | **-0.388** | -0.395 | 0.008 |
| 864 | +0.390 | -0.2643 | **-0.678** | -0.673 | 0.005 |
| 1440 | +0.273 | -0.1578 | **-0.578** | -0.605 | 0.027 |
| 2016 | +0.647 | +0.4927 | **+0.762** | +0.717 | 0.045 |
| 4032 | +0.554 | +0.4823 | **+0.870** | +0.860 | 0.010 |

## 3. ATTACK Q4 - a NULL WALL: pure price geometry + the production 3.0 floor, zero content

risk_null = |entry close - extreme of the 274-bar window ending D bars before entry|, where the
extreme is the LOW for BUY and the HIGH for SELL (exactly what a support/resistance level is),
then floored at MIN_SL_W = 3.0 like the real cache. If this reproduces the real wall's
(b_A ~ 0.30, ratio ~0.07), then 'the wall does not count steps' says nothing about walls.

| D (age, bars) | ~span | median risk_null | cens share | b_A | b_phi | **ratio** | 95% CI | real wall |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 12.37 | 0.045 | +0.812 | +0.2852 | **+0.351** | [+0.329,+0.374] | +0.069 (b_A +0.300) |
| 36 | 3h | 12.51 | 0.082 | +0.789 | +0.3530 | **+0.447** | [+0.424,+0.478] | +0.069 (b_A +0.300) |
| 72 | 6h | 12.63 | 0.103 | +0.779 | +0.3780 | **+0.485** | [+0.458,+0.520] | +0.069 (b_A +0.300) |
| 144 | 12h | 12.63 | 0.128 | +0.775 | +0.4026 | **+0.519** | [+0.480,+0.550] | +0.069 (b_A +0.300) |
| 288 | 1d | 12.42 | 0.151 | +0.762 | +0.4061 | **+0.533** | [+0.489,+0.568] | +0.069 (b_A +0.300) |
| 432 | 36h | 13.18 | 0.134 | +0.764 | +0.2067 | **+0.271** | [+0.241,+0.302] | +0.069 (b_A +0.300) |
| 576 | 2d | 14.83 | 0.113 | +0.731 | +0.0849 | **+0.116** | [+0.078,+0.144] | +0.069 (b_A +0.300) |
| 864 | 3d | 17.68 | 0.095 | +0.735 | +0.0217 | **+0.030** | [-0.003,+0.066] | +0.069 (b_A +0.300) |
| 1440 | 5d | 22.32 | 0.074 | +0.753 | -0.0070 | **-0.009** | [-0.042,+0.028] | +0.069 (b_A +0.300) |
| 2016 | 7d | 26.96 | 0.062 | +0.769 | +0.0375 | **+0.049** | [+0.011,+0.084] | +0.069 (b_A +0.300) |
| 4032 | 14d | 36.00 | 0.048 | +0.690 | +0.0194 | **+0.028** | [-0.015,+0.083] | +0.069 (b_A +0.300) |

### 3b. the same null wall WITHOUT the floor (isolates geometry from censoring)

| D | b_A | b_phi | **ratio** | 95% CI |
|---|---|---|---|---|
| 0 | +0.860 | +0.3688 | **+0.429** | [+0.405,+0.454] |
| 288 | +0.877 | +0.5773 | **+0.658** | [+0.602,+0.708] |
| 864 | +0.786 | +0.0133 | **+0.017** | [-0.020,+0.061] |
| 2016 | +0.821 | +0.0480 | **+0.058** | [+0.017,+0.105] |

runtime 40.2s