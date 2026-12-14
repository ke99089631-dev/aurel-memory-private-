# rf109 probe - composition inventory (NO zeta printed)

npz `data/macro/XAU_m5_ohlc.npz` | bars 1,728,576 | 2010-01-01T00:00:00 .. 2026-06-30T23:55:00
nonzero increments 1,165,707 (67.44%) | flat 562,869

## 0. global quintiles (reproduce c109a section 0)

| group | count | count share | sum|step| share | |step| range |
|---|---|---|---|---|
| Q1 | 233,141 | 0.2000 | 0.0176 | 0.0010..0.1220 |
| Q2 | 233,141 | 0.2000 | 0.0554 | 0.1220..0.2800 |
| Q3 | 233,142 | 0.2000 | 0.1066 | 0.2800..0.5010 |
| Q4 | 233,141 | 0.2000 | 0.1947 | 0.5010..0.9630 |
| Q5 | 233,142 | 0.2000 | 0.6257 | 0.9630..124.2700 |

## A. LOOK-AHEAD CHECK: global quintile membership measured INSIDE each window

The cut is fitted on 2010-2026 (all data, incl. OOS).  If gold's |step| distribution drifts,
the global Q5 is NOT 20% of the bars inside a window, and the count-matched control
(random 20% per window) is not count-matched at all.

| window | nonzero bars | Q1 cnt% | Q2 | Q3 | Q4 | **Q5 cnt%** | **Q5 sum|step|%** | median |step| |
|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 568,820 | 23.5% | 22.4% | 21.5% | 19.2% | **13.3%** | **46.1%** | 0.3100 |
| OOS 2018-26H1 | 596,887 | 16.6% | 17.7% | 18.6% | 20.8% | **26.4%** | **71.3%** | 0.4610 |
| W1 2010-2013 | 288,314 | 20.0% | 20.2% | 20.5% | 21.2% | **18.1%** | **54.3%** | 0.3750 |
| W2 2014-2017 | 280,506 | 27.1% | 24.7% | 22.5% | 17.2% | **8.4%** | **33.4%** | 0.2660 |
| W3 2018-2021 | 280,896 | 21.9% | 21.7% | 21.1% | 19.7% | **15.5%** | **50.5%** | 0.3300 |
| W4 2022-26H1 | 315,991 | 11.9% | 14.1% | 16.3% | 21.7% | **36.0%** | **79.5%** | 0.6370 |

## B. magnitude-matched control: what random dose p carries Q5's sum|step| share?

A random subset of share p of the NONZERO bars carries, in expectation, exactly p of
sum|step| (selection is independent of magnitude).  So the magnitude-matched control
for a group with sum|step| share m is dose(p = m).  c109 ran dose at p in
{0.05,0.10,0.20,0.40,0.60,0.80} and compared Q5 (m=0.626) against dose(0.20) only.

| group | count share | sum|step| share | count-matched dose | **magnitude-matched dose** |
|---|---|---|---|---|
| top10% by \|step\| | 0.100 | 0.4561 | dose(0.100) | **dose(0.456)** |
| top20% by \|step\| | 0.200 | 0.6257 | dose(0.200) | **dose(0.626)** |
| top30% by \|step\| | 0.300 | 0.7385 | dose(0.300) | **dose(0.739)** |
| top40% by \|step\| | 0.400 | 0.8204 | dose(0.400) | **dose(0.820)** |

=> Q5 == top20% (threshold |step| >= 0.9630).  Its magnitude-matched
   control is dose(0.626), NOT dose(0.20).  c109 never ran it
   (registered as its own untested item H109-B).

## C. anchor counts per window (pre-mask, STEP=17)

| window | anchors (year filter only) |
|---|---|
| IS 2010-2017 | 49,164 |
| OOS 2018-26H1 | 52,500 |
| W1 2010-2013 | 24,413 |
| W2 2014-2017 | 24,751 |
| W3 2018-2021 | 24,751 |
| W4 2022-26H1 | 27,749 |

probe runtime 2.0s - NO zeta, NO close, NO gap computed.
