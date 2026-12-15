# rf110a -- K1: slide the split point c110 never varied (power-matched)

Pre-registration `data/rf110_prereg.md`, written after the 2.1 s composition probe and
before this script ran.  Engine verbatim from `c110a_within_window_cut.py`
(L=274, GAP=15, STEP=17, year x hour FE, day-cluster SE, close-only, weekend-free).
3 seed blocks x 5 paired draws = 15, seeds [1101001, 1101002, 1101003] (same draw
count as c110a).  Estimator RoM only; intervals Fieller.  Within-window quintile cut in
EVERY window, so the count share is exactly 20.00% on both sides of every split point.

## 0. windows and K5 engine sanity (`zeta_real` incl. the clustered se `fit` always discarded)

| window | n | Q5 count share | Q5 sum|step| share | zeta_real | **se(zeta_real)** | c110b ref | match |
|---|---|---|---|---|---|---|---|
| A2019 2018-2018 | 3,562 | 20.00% | 51.5% | +0.3543 | 0.0391 | - | - |
| B2019 2019-26H1 | 26,740 | 20.00% | 63.0% | +0.5053 | 0.0227 | - | - |
| A2020 2018-2019 | 7,141 | 20.00% | 53.8% | +0.4010 | 0.0315 | - | - |
| B2020 2020-26H1 | 23,161 | 20.00% | 62.1% | +0.5167 | 0.0263 | - | - |
| A2021 2018-2020 | 10,735 | 20.00% | 58.9% | +0.4974 | 0.0343 | - | - |
| B2021 2021-26H1 | 19,567 | 20.00% | 63.0% | +0.4855 | 0.0267 | - | - |
| A2022 2018-2021 | 14,315 | 20.00% | 57.6% | +0.5158 | 0.0297 | +0.5158 | OK |
| B2022 2022-26H1 | 15,987 | 20.00% | 63.2% | +0.4658 | 0.0298 | +0.4658 | OK |
| A2023 2018-2022 | 17,882 | 20.00% | 56.9% | +0.5041 | 0.0280 | - | - |
| B2023 2023-26H1 | 12,420 | 20.00% | 63.3% | +0.4735 | 0.0322 | - | - |
| A2024 2018-2023 | 21,432 | 20.00% | 56.4% | +0.5041 | 0.0244 | - | - |
| B2024 2024-26H1 | 8,870 | 20.00% | 61.4% | +0.4614 | 0.0399 | - | - |

  block 1/3 seed 1101001  draw 1/5  [4.7s]
  block 1/3 seed 1101001  draw 2/5  [6.9s]
  block 1/3 seed 1101001  draw 3/5  [9.1s]
  block 1/3 seed 1101001  draw 4/5  [11.5s]
  block 1/3 seed 1101001  draw 5/5  [13.9s]
  block 2/3 seed 1101002  draw 1/5  [16.1s]
  block 2/3 seed 1101002  draw 2/5  [18.4s]
  block 2/3 seed 1101002  draw 3/5  [20.6s]
  block 2/3 seed 1101002  draw 4/5  [22.7s]
  block 2/3 seed 1101002  draw 5/5  [25.1s]
  block 3/3 seed 1101003  draw 1/5  [27.3s]
  block 3/3 seed 1101003  draw 2/5  [29.6s]
  block 3/3 seed 1101003  draw 3/5  [32.0s]
  block 3/3 seed 1101003  draw 4/5  [34.8s]
  block 3/3 seed 1101003  draw 5/5  [37.9s]

## 1. close(Q5) on both sides of every split point  (RoM, Fieller 95%)

| split s | A = 2018..s-1 | close(Q5;A) | Fieller A | B = s..26H1 | close(Q5;B) | Fieller B | **|gap|** | disjoint? |
|---|---|---|---|---|---|---|---|---|
| **2019** | A2019 2018-2018 | +84% | [+72, +103] | B2019 2019-26H1 | +84% | [+75, +96] | **0pp** +-9 | no |
| **2020** | A2020 2018-2019 | +77% | [+68, +87] | B2020 2020-26H1 | +86% | [+77, +96] | **9pp** +-7 | no |
| **2021** | A2021 2018-2020 | +29% | [+14, +45] | B2021 2021-26H1 | +97% | [+85, +111] | **67pp** +-10 | YES |
| **2022** **<- c110's split** | A2022 2018-2021 | +29% | [+13, +45] | B2022 2022-26H1 | +78% | [+66, +92] | **49pp** +-10 | YES |
| **2023** | A2023 2018-2022 | +37% | [+20, +52] | B2023 2023-26H1 | +67% | [+55, +81] | **30pp** +-10 | YES |
| **2024** | A2024 2018-2023 | +45% | [+28, +61] | B2024 2024-26H1 | +81% | [+69, +94] | **36pp** +-10 | YES |

ranking of |gap| : 2021:67pp > 2022:49pp > 2024:36pp > 2023:30pp > 2020:9pp > 2019:0pp

**K1: c110's split (2022) is NOT the max; margin over 2nd = 19pp; other split points with |gap| >= 40pp = 1**
**K1 verdict: BROKEN** (prereg: BROKEN if 2022 is not the max OR >=2 other splits reach 40pp; SURVIVED if max and margin >= 20pp)

**K5: my independent seeds reproduce c110's headline split as +29% vs +78% = 49pp (c110: +24% / +74% = 50pp) -> stable**; zeta_real reproduction OK

## 2. the denominator and the scale of the piece nobody propagated

| window | B = mean(zeta_all) - zeta_real | t_B (draw noise only) | **se(zeta_real) from the clustered VCOV** | B / se(zeta_real) |
|---|---|---|---|---|
| A2019 2018-2018 | +0.1371 | +7.0 | 0.0391 | +3.5 |
| B2019 2019-26H1 | +0.0813 | +13.1 | 0.0227 | +3.6 |
| A2020 2018-2019 | +0.1418 | +13.5 | 0.0315 | +4.5 |
| B2020 2020-26H1 | +0.0691 | +10.6 | 0.0263 | +2.6 |
| A2021 2018-2020 | +0.0700 | +8.5 | 0.0343 | +2.0 |
| B2021 2021-26H1 | +0.0991 | +11.1 | 0.0267 | +3.7 |
| A2022 2018-2021 | +0.0708 | +9.0 | 0.0297 | +2.4 |
| B2022 2022-26H1 | +0.1015 | +11.6 | 0.0298 | +3.4 |
| A2023 2018-2022 | +0.0786 | +10.5 | 0.0280 | +2.8 |
| B2023 2023-26H1 | +0.0973 | +10.7 | 0.0322 | +3.0 |
| A2024 2018-2023 | +0.0778 | +10.7 | 0.0244 | +3.2 |
| B2024 2024-26H1 | +0.1071 | +11.5 | 0.0399 | +2.7 |

`fit()` has returned `(zeta, se)` from `zeta_delta` since c105b but every caller kept only
`zeta`.  The draw-only t_B treats `zeta_real` as a constant; it is an estimate with the se
printed above.  This does not invalidate the randomisation test *within* a window (that test
is conditional on the sample), but a BETWEEN-window comparison is a statement about the DGP,
and no error bar in c105..c110 contains any data-sampling component at all.

total runtime 37.9s
