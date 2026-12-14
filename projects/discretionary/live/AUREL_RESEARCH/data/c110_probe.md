# c110_probe - composition inventory (NO zeta computed anywhere in this script)

npz `data/macro/XAU_m5_ohlc.npz` | bars 1,728,576 | 2010-01-01 .. 2026-06-30
nonzero |step| bars 1,165,707 (67.44%) | flat 32.56%
anchors (STEP=17, L=274, GAP=15) 101,664

## 1. the construction defect rf109 1-1 found, restated

| window | bars(nz) | anchors | median \|step\| | **Q5 count share GLOBAL cut** | **Q5 count share WITHIN cut** |
|---|---|---|---|---|---|
| IS 2010-2017 | 568,820 | 49,164 | 0.3100 | **13.3%** | **20.00%** |
| OOS 2018-26H1 | 596,887 | 52,500 | 0.4610 | **26.4%** | **20.00%** |
| W1 2010-2013 | 288,314 | 24,413 | 0.3750 | **18.1%** | **20.00%** |
| W2 2014-2017 | 280,506 | 24,751 | 0.2660 | **8.4%** | **20.00%** |
| W3 2018-2021 | 280,896 | 24,751 | 0.3300 | **15.5%** | **20.00%** |
| W4 2022-26H1 | 315,991 | 27,749 | 0.6370 | **36.0%** | **20.00%** |

global 80th pct of |step| = 0.9630; per-window 80th pct = IS 0.7430 / OOS 1.2200 / W1 0.9000 / W2 0.6000 / W3 0.8100 / W4 1.6700

## 2. what the within-window cut does NOT fix: the magnitude share

| window | Q5 mag share GLOBAL | Q5 mag share WITHIN | Q1..Q5 mag shares (within cut) |
|---|---|---|---|
| IS 2010-2017 | 46.1% | **57.2%** | 2.095 / 6.516 / 12.412 / 21.805 / 57.172 |
| OOS 2018-26H1 | 71.3% | **63.7%** | 1.671 / 5.263 / 10.228 / 19.092 / 63.746 |
| W1 2010-2013 | 54.3% | **57.2%** | 2.007 / 6.460 / 12.381 / 21.945 / 57.207 |
| W2 2014-2017 | 33.4% | **54.9%** | 2.318 / 7.091 / 13.143 / 22.585 / 54.864 |
| W3 2018-2021 | 50.5% | **57.6%** | 2.131 / 6.463 / 12.183 / 21.600 / 57.622 |
| W4 2022-26H1 | 79.5% | **63.2%** | 1.706 / 5.384 / 10.418 / 19.305 / 63.188 |

spread of Q5 mag share over W1..W4:  GLOBAL cut 46.2pp  ->  WITHIN cut **8.3pp**

=> the within-window re-cut equalises COUNT exactly (20.00% everywhere) but leaves a
   residual magnitude-share dispersion.  Whatever survives after the re-cut therefore
   cannot be blamed on 'Q5 was 26.4% of the bars OOS but 8.4% in W2'.

probe runtime 1.9s  (ZERO zeta / close / gap computed)
