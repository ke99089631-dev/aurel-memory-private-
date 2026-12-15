# rf110d -- POST-HOC (not pre-registered): does `close` aggregate?

**Declared: this section was NOT in `data/rf110_prereg.md`.  It was forced onto the table by
rf110a's nested A-series (+84% -> +77% -> +29% as years are added) and rf110b section 4.**
Group definition = the causal normalised global cut of rf110c (INDEPENDENT of the
within-window cut rf110b used), so this is a second cut asking the same question.
3 blocks x 5 draws, seeds [1101001, 1101002, 1101003].  RoM + Fieller.

  block 1/3 seed 1101001  draw 1/5  [2.4s]
  block 1/3 seed 1101001  draw 2/5  [3.3s]
  block 1/3 seed 1101001  draw 3/5  [4.2s]
  block 1/3 seed 1101001  draw 4/5  [5.2s]
  block 1/3 seed 1101001  draw 5/5  [6.1s]
  block 2/3 seed 1101002  draw 1/5  [7.1s]
  block 2/3 seed 1101002  draw 2/5  [8.3s]
  block 2/3 seed 1101002  draw 3/5  [9.9s]
  block 2/3 seed 1101002  draw 4/5  [11.5s]
  block 2/3 seed 1101002  draw 5/5  [12.9s]
  block 3/3 seed 1101003  draw 1/5  [14.1s]
  block 3/3 seed 1101003  draw 2/5  [15.2s]
  block 3/3 seed 1101003  draw 3/5  [16.3s]
  block 3/3 seed 1101003  draw 4/5  [17.5s]
  block 3/3 seed 1101003  draw 5/5  [18.4s]

## 1. per-year close(Q5) under the causal normalised cut

| year | n | zeta_real | B = denominator | **close(Q5)** | Fieller 95% | se | rf110b (within-window cut) |
|---|---|---|---|---|---|---|---|
| Y2018 | 3,562 | +0.3543 | +0.1371 | **+72%** | [+58, +85] | 7pp | +84% |
| Y2019 | 3,579 | +0.4273 | +0.1501 | **+81%** | [+65, +98] | 8pp | +75% |
| Y2020 | 3,594 | +0.6029 | -0.0302 | **+169%** | [+107, +494] | 46pp | +153% |
| Y2021 | 3,580 | +0.5789 | +0.0889 | **+78%** | [+47, +128] | 17pp | +95% |
| Y2022 | 3,567 | +0.4229 | +0.1212 | **+111%** | [+80, +151] | 18pp | +81% |
| Y2023 | 3,550 | +0.5060 | +0.0771 | **+136%** | [+97, +225] | 26pp | +68% |
| Y2024 | 3,579 | +0.3779 | +0.1651 | **+112%** | [+92, +136] | 11pp | +113% |
| Y2025 | 3,528 | +0.5047 | +0.0826 | **+109%** | [+83, +140] | 14pp | +99% |
| Y2026 | 1,763 | +0.4916 | +0.0715 | **+117%** | [+71, +237] | 32pp | +87% |

## 2. the aggregation test: pooled value vs its own parts

| window | pooled close(Q5) | its years | **n-weighted mean of the years** | **B-weighted mean** | pooled - parts | pooled inside the range of its parts? |
|---|---|---|---|---|---|---|
| W3 2018-2021 | **+70%** | +72 / +81 / +169 / +78 | **+100%** | +69% | **-30pp** | **NO** |
| W4 2022-26H1 | **+114%** | +111 / +136 / +112 / +109 / +117 | **+117%** | +116% | **-3pp** | yes |
| OOS 2018-26H1 | **+95%** | +72 / +81 / +169 / +78 / +111 / +136 / +112 / +109 / +117 | **+109%** | +97% | **-14pp** | yes |

**The quantity c110 reads as a regime difference:**
  pooled 4-year windows        : close(Q5;W4) - close(Q5;W3) = **+44pp**
  the same windows, year by year: n-weighted  = **+17pp**  (sign AGREES)

## 3. same test on rf110b's within-window-cut numbers (c110's own cut)

| cut | pooled W3 | years of W3 (mean) | pooled W4 | years of W4 (mean) | pooled gap | yearly gap |
|---|---|---|---|---|---|---|
| c110 within-window (rf110a/b, my seeds) | **+29%** | +102% | **+78%** | +90% | **+49pp** | **-12pp** |
| causal normalised (this script) | **+70%** | +100% | **+114%** | +117% | **+44pp** | **+17pp** |

total runtime 18.4s
