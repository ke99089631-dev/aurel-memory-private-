# rf110b -- K1b / K2a / K3, and the per-year diagnostic rf110a forced onto the table

Pre-registration `data/rf110_prereg.md`.  Engine verbatim from `c110a_within_window_cut.py`
(L=274, GAP=15, STEP=17, year x hour FE, day-cluster SE, close-only, weekend-free).
3 blocks x 5 draws = 15; seeds [1101001, 1101002, 1101003].  RoM + Fieller.
Within-window quintile cut in every window (count share exactly 20.00% everywhere).

  block 1/3 seed 1101001  draw 1/5  [6.2s]
  block 1/3 seed 1101001  draw 2/5  [10.3s]
  block 1/3 seed 1101001  draw 3/5  [14.4s]
  block 1/3 seed 1101001  draw 4/5  [18.9s]
  block 1/3 seed 1101001  draw 5/5  [24.4s]
  block 2/3 seed 1101002  draw 1/5  [29.2s]
  block 2/3 seed 1101002  draw 2/5  [33.3s]
  block 2/3 seed 1101002  draw 3/5  [37.6s]
  block 2/3 seed 1101002  draw 4/5  [41.7s]
  block 2/3 seed 1101002  draw 5/5  [45.9s]
  block 3/3 seed 1101003  draw 1/5  [50.2s]
  block 3/3 seed 1101003  draw 2/5  [56.7s]
  block 3/3 seed 1101003  draw 3/5  [61.4s]
  block 3/3 seed 1101003  draw 4/5  [65.6s]
  block 3/3 seed 1101003  draw 5/5  [69.8s]

## 1. the within-window cut on 2-year halves: close(Q5), Sigma, and `Q5`'s physical size

| half | n | Q5 sum|step| share | **close(Q5)** | Fieller 95% | Q1 | Q2 | Q3 | Q4 | **Sigma** | se |
|---|---|---|---|---|---|---|---|---|---|---|
| H1 2010-2011 | 7,140 | 58.4% | **+68%** | [+35, +103] | +1% | +4% | +51% | +34% | **1.57** | 0.28 |
| H2 2012-2013 | 6,942 | 55.8% | **+78%** | [+70, +88] | +4% | +8% | +20% | +36% | **1.45** | 0.12 |
| H3 2014-2015 | 7,155 | 55.2% | **+94%** | [+80, +111] | +3% | -1% | +17% | +45% | **1.59** | 0.14 |
| H4 2016-2017 | 7,147 | 54.5% | **+75%** | [+56, +94] | +4% | -5% | +32% | -1% | **1.05** | 0.16 |
| H5 2018-2019 | 7,141 | 53.8% | **+77%** | [+68, +87] | +3% | +15% | +19% | +29% | **1.44** | 0.07 |
| H6 2020-2021 | 7,174 | 55.3% | **-124%** | [+nan, +nan] | -195% | +144% | -499% | -174% | **-8.47** | 21.31 |
| H7 2022-2023 | 7,117 | 53.8% | **+89%** | [+71, +109] | +11% | +11% | -13% | +34% | **1.33** | 0.16 |
| H8 2024-26H1 | 8,870 | 61.4% | **+81%** | [+69, +94] | +1% | -19% | -12% | +48% | **0.99** | 0.08 |

**K3: halves with Sigma < 1.00 = 2/8 ['H6 2020-2021', 'H8 2024-26H1']; of these, 0 are below 1.0 by >= 2 se []**
**K3 verdict: BROKEN** (prereg: BROKEN if >= 1 half has Sigma < 1.00) -- c110 1-4 claimed 'all windows Sigma >= 1.15,
super-additivity is universal, only its size varies'.

## 2. K1b -- differences INSIDE one of c110's own 'regimes'

| c110 window | half A | close(Q5) | half B | close(Q5) | **|gap|** | se | Fieller of A vs B disjoint? | gap CI covers 0? |
|---|---|---|---|---|---|---|---|---|
| W3 2018-2021 | H5 2018-2019 | +77% | H6 2020-2021 | -124% | **201pp** | 470pp | no | yes |
| W4 2022-26H1 | H7 2022-2023 | +89% | H8 2024-26H1 | +81% | **8pp** | 11pp | no | yes |

**K1b: max same-regime gap g_within = 201pp** (c110's between-regime claim: 50pp)
**K1b verdict: INCONCLUSIVE** -- prereg self-binding clause: a gap >= 30pp whose CI COVERS 0 does NOT break C1; resolved-at-95% = False

## 3. K2a -- how cheap is 'the two Fieller intervals do not overlap'?

pairs of the 8 halves with **disjoint nominal 95% Fieller** = **0/28** (0%): []
pairs still disjoint under **Bonferroni (alpha = 0.05/28, z = 3.153)** = **0/28**
**K2a verdict: SURVIVED** (prereg: BROKEN if >= 8/28 nominally disjoint; SURVIVED if <= 3/28)

## 4. per-year close(Q5) -- is 'W3 2018-2021' a regime, or is it 2020?

| year | n | **close(Q5)** | Fieller 95% | se |
|---|---|---|---|---|
| Y2018 | 3,562 | **+84%** | [+72, +103] | 7pp |
| Y2019 | 3,579 | **+75%** | [+63, +90] | 7pp |
| Y2020 | 3,594 | **+153%** | [+66, +624] | 65pp |
| Y2021 | 3,580 | **+95%** | [+67, +160] | 19pp |
| Y2022 | 3,567 | **+81%** | [+55, +115] | 15pp |
| Y2023 | 3,550 | **+68%** | [+24, +99] | 16pp |
| Y2024 | 3,579 | **+113%** | [+92, +137] | 11pp |
| Y2025 | 3,528 | **+99%** | [+69, +135] | 16pp |
| Y2026 | 1,763 | **+87%** | [+56, +164] | 21pp |

c110's W3 years ['Y2018:+84%', 'Y2019:+75%', 'Y2020:+153%', 'Y2021:+95%']
c110's W4 years ['Y2022:+81%', 'Y2023:+68%', 'Y2024:+113%', 'Y2025:+99%', 'Y2026:+87%']
range inside W3 = 77pp ; range inside W4 = 45pp ; W4 mean - W3 mean = -12pp

total runtime 69.8s
