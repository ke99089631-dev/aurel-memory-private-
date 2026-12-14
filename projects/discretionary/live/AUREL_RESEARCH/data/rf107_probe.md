# rf107_probe - structural facts only (no rev, no zeta printed)

npz bars = 1,728,576; non-zero bars = 1,165,707 (67.44%); flat-bar share = 32.56%
regression windows (base mask) = 58,688; grid STEP=17, L=274, GAP=15

## 1. Per-year sample sizes (is a per-year zeta fit even defined?)

| year | regression windows | distinct hours | distinct days (clusters) | non-zero bars (no weekend) |
|---|---|---|---|---|
| 2010 | 3,570 | 24 | 254 | 73,311 |
| 2011 | 3,570 | 24 | 254 | 72,465 |
| 2012 | 3,570 | 24 | 254 | 71,135 |
| 2013 | 3,372 | 24 | 242 | 65,612 |
| 2014 | 3,577 | 24 | 254 | 69,214 |
| 2015 | 3,578 | 24 | 253 | 69,145 |
| 2016 | 3,581 | 24 | 254 | 69,334 |
| 2017 | 3,567 | 24 | 253 | 68,894 |
| 2018 | 3,562 | 24 | 253 | 69,012 |
| 2019 | 3,579 | 24 | 254 | 68,698 |
| 2020 | 3,594 | 24 | 254 | 69,649 |
| 2021 | 3,580 | 24 | 252 | 69,470 |
| 2022 | 3,567 | 24 | 255 | 69,532 |
| 2023 | 3,550 | 24 | 253 | 68,823 |
| 2024 | 3,579 | 24 | 254 | 69,840 |
| 2025 | 3,528 | 24 | 251 | 68,837 |
| 2026 | 1,764 | 24 | 126 | 34,383 |

Note: inside a single year the `yr*100+hr` fixed effect collapses to an hour fixed effect (<=24 groups), and the day cluster count is the usable degrees of freedom for the SE.

## 2. Calendar composition of the OOS state quintiles (candidate 326's own check line)

Share of each state quintile's bars coming from each year (window-global cuts, as c107a used):

| state bin | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | n |
|---|---|---|---|---|---|---|---|---|---|---|
| V1 | 38.8% | 30.5% | 5.3% | 6.1% | 5.7% | 7.1% | 4.6% | 1.7% | 0.1% | 117,649 |
| V2 | 19.2% | 18.6% | 9.0% | 15.0% | 11.0% | 17.9% | 7.5% | 1.7% | 0.2% | 117,649 |
| V3 | 0.6% | 6.0% | 13.1% | 25.0% | 22.7% | 21.5% | 9.1% | 1.7% | 0.2% | 117,647 |
| V4 | 0.0% | 3.2% | 17.9% | 11.2% | 17.1% | 10.7% | 27.2% | 12.2% | 0.6% | 117,650 |
| V5 | 0.0% | 0.0% | 13.8% | 1.8% | 2.6% | 1.4% | 11.0% | 41.2% | 28.2% | 117,649 |

(If V5 is dominated by a few years, a pooled cross-sectional state effect is a calendar proxy.)

## 3. Timing budget

- rng_of over all 101,664 windows: **0.39s**  (the expensive step; 1 per draw)
- one pooled OOS fit: 0.016s (n=30,302, clusters=2152)
- nine per-year fits off the SAME rng_of: **0.031s total**
=> a 20-draw per-year null costs about 20*(0.39+0.03) = **8s**. Budget is the rng_of, not the fit.

total runtime 1.5s