# rf110 probe -- composition inventory only (NO zeta / close / gap / Sigma computed)

npz `data/macro/XAU_m5_ohlc.npz`  bars = 1,728,576  2010-01-01 .. 2026-06-30
nonzero |step| bars = 1,165,707 (67.44%)   anchors (STEP=17) = 101,664
L=274 GAP=15  base-eligible anchors = 58,688

## A. within-window |step| quintile cut (c110a's design) applied to 2-year halves

| window | anchors(base) | nonzero bars | Q5 count share | Q5 sum|step| share | p80 |step| | median |step| |
|---|---|---|---|---|---|---|
| H1 2010-2011 | 7,140 | 149,103 | 20.00% | 58.4% | 0.9230 | 0.3700 |
| H2 2012-2013 | 6,942 | 139,211 | 20.00% | 55.8% | 0.8780 | 0.3800 |
| H3 2014-2015 | 7,155 | 140,297 | 20.00% | 55.2% | 0.6030 | 0.2620 |
| H4 2016-2017 | 7,148 | 140,209 | 20.00% | 54.5% | 0.5990 | 0.2690 |
| H5 2018-2019 | 7,141 | 139,732 | 20.00% | 53.8% | 0.5330 | 0.2400 |
| H6 2020-2021 | 7,174 | 141,164 | 20.00% | 55.3% | 1.1100 | 0.4800 |
| H7 2022-2023 | 7,117 | 140,365 | 20.00% | 53.8% | 0.9740 | 0.4330 |
| H8 2024-26H1 | 8,871 | 175,626 | 20.00% | 61.4% | 2.4100 | 0.9200 |
| W3 2018-2021 | 14,315 | 280,896 | 20.00% | 57.6% | 0.8100 | 0.3300 |
| W4 2022-26H1 | 15,988 | 315,991 | 20.00% | 63.2% | 1.6700 | 0.6370 |

**spread of Q5 sum|step| share over the 8 halves = 7.7pp** (c110a reported 8.3pp over its 4-year W1..W4)
**p80 |step| over the 8 halves: 0.5330 .. 2.4100 = x4.5** -- 'Q5' is a different physical size in each window under this cut

## B. third group definition: causal volatility-normalised GLOBAL cut

u_i = |step_i| / mean(|step|) over the PREVIOUS 274 bars (strictly causal -- no look-ahead,
no window-internal information).  Global quintiles of u.  This is the first group definition
in this family that is simultaneously (a) causal and (b) not re-estimated inside each window.

eligible bars (nonzero & causal scale available) = 1,164,580  u quintile thresholds = 0.293 / 0.634 / 1.113 / 2.031

| window | Q5(norm) count share | Q5(norm) sum|step| share | Q1..Q5 count shares |
|---|---|---|---|
| H1 2010-2011 | 19.45% | 47.3% | 22.4 / 20.1 / 19.3 / 18.8 / 19.4 |
| H2 2012-2013 | 19.97% | 48.4% | 21.1 / 20.0 / 19.6 / 19.3 / 20.0 |
| H3 2014-2015 | 19.96% | 48.9% | 20.9 / 20.3 / 19.5 / 19.3 / 20.0 |
| H4 2016-2017 | 19.88% | 47.2% | 18.9 / 20.2 / 20.6 / 20.5 / 19.9 |
| H5 2018-2019 | 20.55% | 47.1% | 18.0 / 20.1 / 20.6 / 20.7 / 20.6 |
| H6 2020-2021 | 20.01% | 46.8% | 19.8 / 19.9 / 19.9 / 20.4 / 20.0 |
| H7 2022-2023 | 20.48% | 47.7% | 19.7 / 19.9 / 20.0 / 19.8 / 20.5 |
| H8 2024-26H1 | 19.79% | 45.4% | 19.2 / 19.6 / 20.4 / 21.0 / 19.8 |
| W3 2018-2021 | 20.28% | 46.9% | 18.9 / 20.0 / 20.3 / 20.5 / 20.3 |
| W4 2022-26H1 | 20.09% | 45.9% | 19.5 / 19.8 / 20.2 / 20.5 / 20.1 |

**normalised cut: Q5 count share over the 8 halves = 19.45%..20.55% (spread 1.10pp); Q5 sum|step| share spread = 3.6pp**

runtime 2.1s   (NO zeta computed)
