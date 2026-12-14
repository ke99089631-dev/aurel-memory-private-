# c107 PROBE - apparatus + census (NO reversal rate, NO zeta printed)

## 1. grid
- file `data/macro/XAU_m5_ohlc.npz`, rows = 1,728,576
- coverage 2010-01-01T00:00:00 .. 2026-06-30T23:55:00
- dt==300s rows 1,728,556 / 1,728,575 (padded equal-spaced grid)
- flat bars (|dp|==0) = 0.3256 of all rows

## 2. how the regression is built (verbatim from c105b/rf105c `prep`+`fit`)
- window: range is taken over level[pos-288 .. pos-288+274-1]  (L=274 bars), decision point `pos`, GAP=15, STEP=17
- V[pos] = mean(|dp|) over mag[pos-288 .. pos-15]  => **V spans EXACTLY the same 274 bars as the range**
- PHI[pos] = fraction of non-flat bars over the same 274 bars
- Y = log(range/price); regressors = log V, log PHI, log price; year x hour fixed effects (demeaned); SE clustered by day
- zeta = 1 + b_phi / b_V   (a RATIO of slopes, i.e. a scaling exponent, not a level)
- base filter: V>0, PHI>0, price>0, weekend fraction of the window == 0

## 3. state variable used by cycle107 (bar level, causal, same construction as V)
- Vbar[t] = Sfull[t]/274 = mean |dp| over the trailing 274 bars ENDING at t (identical formula to V, shifted)
- finite Vbar rows 1,728,303; non-flat rows 1,165,707

## 4. census: windows and the 5x5 cells
- IS 2010-2017: windows n=28,385, day clusters=2,018, year x hour FE cells=192
- OOS 2018-2026H1: windows n=30,303, day clusters=2,152, year x hour FE cells=216

**IS 2010-2017**  pairs n=561,784
- |dp| quintile cuts (USD): 0.102, 0.230, 0.408, 0.743
- Vbar quintile cuts (USD/bar): 0.2777, 0.3602, 0.4451, 0.5633

| size q \ state q | V1 | V2 | V3 | V4 | V5 | row n |
|---|---|---|---|---|---|---|
| Q1 | 27,856 | 27,075 | 22,793 | 19,662 | 14,108 | 111,494 |
| Q2 | 26,165 | 26,018 | 23,140 | 20,572 | 15,678 | 111,573 |
| Q3 | 24,178 | 24,409 | 23,889 | 22,328 | 18,219 | 113,023 |
| Q4 | 20,293 | 20,850 | 23,332 | 24,555 | 23,714 | 112,744 |
| Q5 | 13,737 | 13,916 | 19,172 | 25,340 | 40,785 | 112,950 |
| col n | 112,229 | 112,268 | 112,326 | 112,457 | 112,504 | 561,784 |

- min cell 13,737; cells with n<500: 0/25 (=> size and state are correlated but NOT collinear; off-diagonal mass 74.5%)

**OOS 2018-2026H1**  pairs n=590,497
- |dp| quintile cuts (USD): 0.151, 0.340, 0.620, 1.220
- Vbar quintile cuts (USD/bar): 0.3035, 0.4893, 0.6467, 0.9369

| size q \ state q | V1 | V2 | V3 | V4 | V5 | row n |
|---|---|---|---|---|---|---|
| Q1 | 36,774 | 30,175 | 23,613 | 18,029 | 8,776 | 117,367 |
| Q2 | 32,945 | 29,334 | 24,754 | 20,104 | 10,306 | 117,443 |
| Q3 | 24,909 | 26,633 | 26,966 | 24,718 | 14,577 | 117,803 |
| Q4 | 16,203 | 21,273 | 27,093 | 30,175 | 24,211 | 118,955 |
| Q5 | 6,845 | 10,453 | 15,728 | 25,233 | 60,670 | 118,929 |
| col n | 117,676 | 117,868 | 118,154 | 118,259 | 118,540 | 590,497 |

- min cell 6,845; cells with n<500: 0/25 (=> size and state are correlated but NOT collinear; off-diagonal mass 68.9%)

## 5. cost of one fit (seconds) - value NOT printed
- one synthetic sign draw + rng_of + fit = **0.49s** (n used 30,302, clusters 2,152)
- => a 5-draw variant costs ~2s; budget 3 min allows roughly 349 fits

total probe runtime 2.3s