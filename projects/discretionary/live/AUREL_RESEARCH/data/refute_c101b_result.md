# REFUTE c101 - attack B (the DATA_MAP instrument fact, and the phi288 closure)

## U1 - the weekday filter c101 used in sec.6 and c101c sec.B

  2026-12-07 Mon : true idx 0 | c101 idx 1 | kept by c101's 'wd<=4 = Mon-Fri'? YES
  2026-12-08 Tue : true idx 1 | c101 idx 2 | kept by c101's 'wd<=4 = Mon-Fri'? YES
  2026-12-09 Wed : true idx 2 | c101 idx 3 | kept by c101's 'wd<=4 = Mon-Fri'? YES
  2026-12-10 Thu : true idx 3 | c101 idx 4 | kept by c101's 'wd<=4 = Mon-Fri'? YES
  2026-12-11 Fri : true idx 4 | c101 idx 5 | kept by c101's 'wd<=4 = Mon-Fri'? NO
  2026-12-12 Sat : true idx 5 | c101 idx 6 | kept by c101's 'wd<=4 = Mon-Fri'? NO
  2026-12-13 Sun : true idx 6 | c101 idx 0 | kept by c101's 'wd<=4 = Mon-Fri'? YES

**c101's 'weekdays' = {Sun, Mon, Tue, Wed, Thu}. Friday is dropped, Sunday is kept.**

## U2 - 'XAU activity is a flat feed constant across all 24 UTC hours'

grids: close npz 1728576 bars (2010-01-01..2026-06-30) | ohlc npz 1728576 bars (2010-01-01..2026-06-30) | same ts? yes
overall active share: |dclose|>0 0.6744 | TR>0 0.6795

| variant | h00 | h01 | h02 | h03 | h04 | h05 | h06 | h07 | h08 | h09 | h10 | h11 | h12 | h13 | h14 | h15 | h16 | h17 | h18 | h19 | h20 | h21 | h22 | h23 | min | max | max-min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c101: |dclose|>0, ALL days | 0.71 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.70 | 0.69 | 0.68 | 0.68 | 0.31 | 0.49 | 0.69 | 0.31 | 0.71 | **0.40** |
| TR>0 (the regressor's own def), ALL days | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.71 | 0.70 | 0.69 | 0.69 | 0.69 | 0.31 | 0.50 | 0.71 | 0.31 | 0.71 | **0.40** |
| TR>0, true Mon-Fri only | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.99 | 0.98 | 0.97 | 0.97 | 0.96 | 0.42 | 0.56 | 0.79 | 0.42 | 0.99 | **0.57** |

excluding only the settlement-break hours (21,22,23 UTC), true Mon-Fri, TR>0:
  range over the remaining 21 hours = 0.9633 .. 0.9900 (spread 0.0268), mean 0.9862
  hours at the extremes: min h20, max h06

Asian vs US comparison on true weekdays (TR>0): h00-07 0.9898 | h08-12 0.9899 | h13-20 0.9803

## U3 - is phi<1 the CME settlement break, and does its UTC hour move with US DST?

| period | h20 | h21 | h22 | h23 | h00 |
|---|---|---|---|---|---|
| Apr-Oct (US DST) | 0.976 | 0.141 | 0.791 | 0.794 | 0.995 |
| Nov-Mar (US standard) | 0.945 | 0.809 | 0.230 | 0.786 | 0.981 |

(if the dead hour moves 21->22 between the two rows, phi<1 is the exchange break and its
 clock position shifts twice a year - so 'post-break' is a moving calendar object, which
 is exactly why a JST-hour FE cannot absorb it.)

## U1b - c101c sec.B redone with the correct Mon-Fri (the 'drift is 100%% off-hours' claim)

| market / filter | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XAU c101 (Sun-Thu) | 0.80 | 0.79 | 0.78 | 0.77 | 0.77 | 0.78 | 0.78 | 0.77 | 0.77 | 0.77 | 0.78 | 0.78 | 0.78 | 0.77 | 0.78 | 0.78 | 0.78 |
| XAU corrected (Mon-Fri) | 1.00 | 0.99 | 0.97 | 0.96 | 0.96 | 0.96 | 0.97 | 0.97 | 0.96 | 0.96 | 0.97 | 0.97 | 0.98 | 0.97 | 0.98 | 0.97 | 0.97 |
| US500 c101 (Sun-Thu) | - | - | 0.65 | 0.68 | 0.73 | 0.72 | 0.71 | 0.67 | 0.69 | 0.68 | 0.73 | 0.73 | 0.72 | 0.72 | 0.72 | 0.72 | 0.72 |
| US500 corrected (Mon-Fri) | - | - | 0.82 | 0.84 | 0.92 | 0.89 | 0.88 | 0.84 | 0.86 | 0.86 | 0.91 | 0.90 | 0.91 | 0.90 | 0.90 | 0.90 | 0.91 |
| US100 c101 (Sun-Thu) | - | - | 0.64 | 0.67 | 0.73 | 0.73 | 0.71 | 0.70 | 0.71 | 0.72 | 0.73 | 0.73 | 0.73 | 0.72 | 0.72 | 0.72 | 0.73 |
| US100 corrected (Mon-Fri) | - | - | 0.80 | 0.82 | 0.92 | 0.90 | 0.89 | 0.88 | 0.89 | 0.90 | 0.91 | 0.91 | 0.91 | 0.90 | 0.90 | 0.90 | 0.90 |

bars per year retained (c101's sanity check 'the grid is full' cannot catch the bug,
because Sun-Thu and Mon-Fri both retain ~5 days x 84 bars x 52 weeks):
  US500 c101 (Sun-Thu)       : 2012:22008 2013:21924 2014:21168 2015:21924 2016:21840 2017:21924 2018:21924 2019:21924 2020:16212 2021:21336 2022:20832 2023:21924 2024:22008 2025:21924 2026:9576
  US500 corrected (Mon-Fri)  : 2012:21924 2013:21924 2014:21168 2015:21924 2016:21924 2017:21840 2018:21924 2019:21924 2020:16296 2021:21420 2022:20748 2023:21840 2024:22008 2025:21924 2026:9492

Sunday-only active share in US cash hours (what c101 mixed in):
  XAU    Sunday 0.0000 (n 72072) vs Friday 0.9612 (n 72072)
  US500  Sunday 0.0000 (n 61992) vs Friday 0.8700 (n 61824)

## U4 - the phi288 CLOSURE re-estimated with the censoring fixed

n 19404 | sd(log phi288) 0.5820 | censored share 0.2574

| window | n | gamma288 OLS | **gamma288 Tobit** | boot se | 95% CI | \|.\| 95% upper | prereg band |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 | 8503 | +0.0063 | **+0.0092** | 0.0054 | [-0.0004, +0.0191] | 0.0191 | 0.10 |
| OOS 2018-26H1 | 10901 | +0.0103 | **+0.0135** | 0.0076 | [-0.0017, +0.0262] | 0.0262 | 0.10 |
| REC 2024-26H1 | 4005 | +0.0206 | **+0.0239** | 0.0134 | [+0.0015, +0.0504] | 0.0504 | 0.10 |
| ALL 16y | 19404 | +0.0050 | **+0.0081** | 0.0048 | [-0.0013, +0.0176] | 0.0176 | 0.10 |

elapsed 47.7 s