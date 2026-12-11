# [REFUTE] cycle103 - attack 1: is the live sign reversal a window-selection artifact?

- live closed rows with entry/sl/tol = 510; inside the M5 bar cache = 172
- bar cache span: 2026-10-08 .. 2026-11-05  (5,626 bars)
- **A3: the live regression has n = 172 rows but only 20 distinct days** (mean 8.6 setups/day; max in one day = 14)
  c103b drew B=200 day-block resamples from 20 clusters and read the 2.5%/97.5% percentiles; the reported upper bound was -0.005.

## A1. The window curve (c103b searched the four starred rows, then reported only W=48)

| W (bars) | n | corr(log risk, log V) | e[risk] | e[span_px] | **e[span_R]** | 95% CI (B=4000) | covers 0? |
|---|---|---|---|---|---|---|---|
| 6 | 172 | +0.454 | +0.538 | +0.538 | **-0.001** | [-0.226,+0.230] | **YES** |
| 12 | 172 | +0.404 | +0.540 | +0.573 | **+0.033** | [-0.234,+0.268] | **YES** |
| 14 * | 172 | +0.406 | +0.544 | +0.570 | **+0.026** | [-0.229,+0.262] | **YES** |
| 15 * | 172 | +0.399 | +0.543 | +0.572 | **+0.029** | [-0.236,+0.275] | **YES** |
| 24 | 172 | +0.457 | +0.687 | +0.578 | **-0.109** | [-0.447,+0.201] | **YES** |
| 36 | 172 | +0.480 | +0.812 | +0.490 | **-0.321** | [-0.710,+0.052] | **YES** |
| 48 * | 172 | +0.456 | +0.866 | +0.453 | **-0.413** | [-0.863,+0.003] | **YES** |
| 72 | 172 | +0.397 | +0.862 | +0.589 | **-0.273** | [-0.832,+0.188] | **YES** |
| 96 | 172 | +0.322 | +0.808 | +0.480 | **-0.329** | [-0.951,+0.204] | **YES** |
| 144 | 172 | +0.244 | +0.740 | +0.815 | **+0.075** | [-0.438,+0.555] | **YES** |
| 288 * | 172 | +0.134 | +0.483 | +0.719 | **+0.236** | [-0.314,+0.830] | **YES** |

- **11/11 windows have a 95% CI covering 0**; **5/11 have a POSITIVE point estimate** (i.e. no reversal at all).
- among the four windows c103b actually searched, corr_risk = {14: 0.406, 15: 0.399, 48: 0.456, 288: 0.134} -> argmax picked 48, whose e[risk] = +0.866 is the largest of the four ({14: 0.544, 15: 0.543, 48: 0.866, 288: 0.483}).

## A2. Bootstrap the procedure AS DEFINED (re-select best-W inside every draw)

- selection-aware 95% CI of e[span_R] = **[-0.871, +0.173]**  (point -0.413)
- how often each window won the argmax inside the bootstrap: {14: 727, 15: 9, 48: 3264, 288: 0}  (W=48 won 82% of draws -> the estimator is not even stable)
- share of draws with e[span_R] >= 0: **0.126** (one-sided bootstrap p for 'reversal is real')

## A4. Bootstrap stability of the ONE cell c103 reported (W=48, fixed)

| seed | B | 95% CI of e[span_R] | upper bound |
|---|---|---|---|
| 10306112 | 200 | [-0.811,-0.034] | -0.0337 |
| 10306112 | 4000 | [-0.881,+0.013] | **>0** |
| 1 | 200 | [-0.997,-0.044] | -0.0440 |
| 1 | 4000 | [-0.871,+0.013] | **>0** |
| 20261211 | 200 | [-0.822,-0.024] | -0.0237 |
| 20261211 | 4000 | [-0.877,+0.010] | **>0** |
| 424242 | 200 | [-0.879,-0.060] | -0.0599 |
| 424242 | 4000 | [-0.897,+0.014] | **>0** |

## A5. Leave-one-day-out jackknife (W=48)

- range of e[span_R] over 20 leave-one-day-out fits: **[-0.507, -0.293]**
- dropping the single day 2026-11-02 moves it to **-0.293** (sign holds)
- days whose removal flips the sign: 0/20

## A6. Does the entry bar itself carry the result? (span start offset)

| span window | n | e[risk] | e[span_px] | e[span_R] |
|---|---|---|---|---|
| bars k0+1 .. k0+12 | 172 | +0.866 | +0.453 | **-0.413** |
| bars k0+2 .. k0+13 | 172 | +0.866 | +0.432 | **-0.434** |
| bars k0+3 .. k0+14 | 172 | +0.866 | +0.412 | **-0.454** |

## A7. Robust / trimmed versions of the same cell (W=48)

- Theil-Sen: e[risk] +0.907 / e[span_px] +0.444 / **e[span_R] -0.384**
- 2% trimmed log V (n=164): e[risk] +0.797 / **e[span_R] -0.382**

## Grading of A1-A5 (pre-stated bars)

- BREAK  A1 majority of windows cover 0 or flip sign
- BREAK  A2 selection-aware CI covers 0
- BREAK  A3 fewer than 25 day clusters
- BREAK  A4 upper bound crosses 0 under some seed
- held   A5 some single day flips the sign

**attack-1 break score = 4/5**

runtime 28.1s