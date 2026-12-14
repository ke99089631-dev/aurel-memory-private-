# rf109a - REFUTING cycle109: the magnitude-share-matched control (c109's own H109-B)

Pre-registration: `data/rf109_prereg.md`.  Engine verbatim from `c109a_denominator_audit.py`
(L=274, GAP=15, STEP=17, year x hour FE, day-cluster SE, close-only, weekend-free).
10 paired draws, seed **10900109** (independent of c109's 1090001).
Group cuts: top10 |step|>=1.5670 | top20==Q5 |step|>=0.9630 | top30 |step|>=0.6820 | **Q5_IScut (IS-only 80th pct) |step|>=0.7430**

## 0. composition of each arm INSIDE each window (the quantity c109 assumed was 20%/62.6%)

| window | arm | count share in window | **sum\|step\| share in window** |
|---|---|---|---|
| IS 2010-2017 | Q5 | 13.3% | **46.1%** |
| IS 2010-2017 | top10 | 5.3% | **26.9%** |
| IS 2010-2017 | top30 | 22.6% | **60.8%** |
| IS 2010-2017 | Q5_IScut | 20.0% | **57.2%** |
| OOS 2018-26H1 | Q5 | 26.4% | **71.3%** |
| OOS 2018-26H1 | top10 | 14.5% | **55.5%** |
| OOS 2018-26H1 | top30 | 37.0% | **80.7%** |
| OOS 2018-26H1 | Q5_IScut | 34.3% | **78.6%** |
| W1 2010-2013 | Q5 | 18.1% | **54.3%** |
| W1 2010-2013 | top10 | 7.8% | **33.9%** |
| W1 2010-2013 | top30 | 28.8% | **68.4%** |
| W1 2010-2013 | Q5_IScut | 25.9% | **65.1%** |
| W2 2014-2017 | Q5 | 8.4% | **33.4%** |
| W2 2014-2017 | top10 | 2.6% | **16.2%** |
| W2 2014-2017 | top30 | 16.3% | **49.1%** |
| W2 2014-2017 | Q5_IScut | 14.0% | **44.9%** |
| W3 2018-2021 | Q5 | 15.5% | **50.5%** |
| W3 2018-2021 | top10 | 6.6% | **31.1%** |
| W3 2018-2021 | top30 | 25.2% | **64.5%** |
| W3 2018-2021 | Q5_IScut | 22.5% | **61.1%** |
| W4 2022-26H1 | Q5 | 36.0% | **79.5%** |
| W4 2022-26H1 | top10 | 21.6% | **65.2%** |
| W4 2022-26H1 | top30 | 47.6% | **87.2%** |
| W4 2022-26H1 | Q5_IScut | 44.7% | **85.5%** |

c109 compared OOS `close(Q5)` against `dose(0.20)` calling it count-matched.  In the OOS
window Q5 is 26.4% of the bars and 71.3% of sum|step|, so dose(0.20) is matched on NEITHER.

## 1. R5 engine sanity

| window | n | zeta_real | c105b/c109a reference | match |
|---|---|---|---|---|
| IS 2010-2017 | 28,384 | +0.4797 | +0.4797 | OK |
| OOS 2018-26H1 | 30,302 | +0.4917 | +0.4917 | OK |
| W1 2010-2013 | 14,082 | +0.5011 | (new split) | - |
| W2 2014-2017 | 14,302 | +0.4503 | (new split) | - |
| W3 2018-2021 | 14,315 | +0.5158 | (new split) | - |
| W4 2022-26H1 | 15,987 | +0.4658 | (new split) | - |

  draw 1/10 done  [10.1s]
  draw 2/10 done  [17.9s]
  draw 3/10 done  [27.2s]
  draw 4/10 done  [34.4s]
  draw 5/10 done  [41.6s]
  draw 6/10 done  [49.0s]
  draw 7/10 done  [56.1s]
  draw 8/10 done  [63.8s]
  draw 9/10 done  [71.0s]
  draw 10/10 done  [79.0s]

## 2. the dose curve (size-blind random control) per window

| window | p=0.20 | 0.33 | 0.46 | 0.63 | 0.71 | 0.80 |
|---|---|---|---|---|---|---|
| IS 2010-2017 | +38% | +53% | +68% | +87% | +96% | +104% |
| OOS 2018-26H1 | +31% | +51% | +72% | +87% | +93% | +94% |
| W1 2010-2013 | +41% | +54% | +75% | +90% | +103% | +105% |
| W2 2014-2017 | +34% | +50% | +61% | +84% | +92% | +99% |
| W3 2018-2021 | +25% | +39% | +63% | +89% | +98% | +96% |
| W4 2022-26H1 | +36% | +59% | +78% | +86% | +90% | +92% |

## 3. main arms: close, and the TWO brackets of 'excess over a control'

`cnt-matched` = dose(p = the arm's count share in that window).  `mag-matched` = dose(p = the
arm's sum|step| share in that window) = the control c109 registered as missing (H109-B).

| window | arm | cnt% | mag% | **close** | se | c109-style excess vs dose(0.20) | vs cnt-matched | **vs mag-matched** | paired se of that diff |
|---|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | Q5 | 13.3% | 46.1% | **+68%** | 10pp | +30pp | +42pp | **-0pp** | 11pp |
| IS 2010-2017 | top10 | 5.3% | 26.9% | **+29%** | 8pp | -9pp | +19pp | **-16pp** | 12pp |
| IS 2010-2017 | top30 | 22.6% | 60.8% | **+92%** | 11pp | +54pp | +51pp | **+7pp** | 7pp |
| IS 2010-2017 | Q5_IScut | 20.0% | 57.2% | **+92%** | 11pp | +54pp | +54pp | **+12pp** | 7pp |
| OOS 2018-26H1 | Q5 | 26.4% | 71.3% | **+61%** | 7pp | +30pp | +20pp | **-32pp** | 6pp |
| OOS 2018-26H1 | top10 | 14.5% | 55.5% | **+46%** | 5pp | +15pp | +23pp | **-34pp** | 8pp |
| OOS 2018-26H1 | top30 | 37.0% | 80.7% | **+77%** | 9pp | +45pp | +19pp | **-18pp** | 8pp |
| OOS 2018-26H1 | Q5_IScut | 34.3% | 78.6% | **+70%** | 8pp | +39pp | +17pp | **-24pp** | 8pp |
| W1 2010-2013 | Q5 | 18.1% | 54.3% | **+63%** | 17pp | +22pp | +26pp | **-19pp** | 53pp |
| W1 2010-2013 | top10 | 7.8% | 33.9% | **+6%** | 15pp | -35pp | -10pp | **-49pp** | 62pp |
| W1 2010-2013 | top30 | 28.8% | 68.4% | **+104%** | 23pp | +62pp | +54pp | **+5pp** | 44pp |
| W1 2010-2013 | Q5_IScut | 25.9% | 65.1% | **+111%** | 22pp | +69pp | +64pp | **+17pp** | 19pp |
| W2 2014-2017 | Q5 | 8.4% | 33.4% | **+69%** | 10pp | +35pp | +55pp | **+19pp** | 11pp |
| W2 2014-2017 | top10 | 2.6% | 16.2% | **+49%** | 7pp | +16pp | +45pp | **+22pp** | 8pp |
| W2 2014-2017 | top30 | 16.3% | 49.1% | **+77%** | 8pp | +44pp | +50pp | **+12pp** | 7pp |
| W2 2014-2017 | Q5_IScut | 14.0% | 44.9% | **+76%** | 9pp | +42pp | +52pp | **+16pp** | 9pp |
| W3 2018-2021 | Q5 | 15.5% | 50.5% | **-1%** | 11pp | -26pp | -20pp | **-71pp** | 25pp |
| W3 2018-2021 | top10 | 6.6% | 31.1% | **-4%** | 10pp | -29pp | -13pp | **-41pp** | 24pp |
| W3 2018-2021 | top30 | 25.2% | 64.5% | **+30%** | 14pp | +6pp | +0pp | **-61pp** | 23pp |
| W3 2018-2021 | Q5_IScut | 22.5% | 61.1% | **+7%** | 14pp | -18pp | -21pp | **-80pp** | 27pp |
| W4 2022-26H1 | Q5 | 36.0% | 79.5% | **+103%** | 14pp | +68pp | +40pp | **+11pp** | 9pp |
| W4 2022-26H1 | top10 | 21.6% | 65.2% | **+81%** | 10pp | +45pp | +42pp | **-6pp** | 8pp |
| W4 2022-26H1 | top30 | 47.6% | 87.2% | **+108%** | 15pp | +72pp | +29pp | **+13pp** | 7pp |
| W4 2022-26H1 | Q5_IScut | 44.7% | 85.5% | **+114%** | 15pp | +78pp | +38pp | **+19pp** | 8pp |

## 4. pre-registered verdicts R1-R5

| # | prediction | measured | verdict |
|---|---|---|---|
| **R1** | OOS `close(Q5) - close(dose(m5))` <= +0.10 (c109 reported +50pp vs dose(0.20)) | m5=0.713 -> **-32pp** (paired -32pp +-6pp) | **HIT** |
| **R2** | OOS `\|close(top-x) - close(dose(m_x))\| <= 0.12` for x=10,20,30 | top10 34pp, Q5 32pp, top30 18pp | **MISS** |
| **R3** | sub-window `sum_k close(Q_k)`: `Sigma(W2)-Sigma(W4) >= +0.20` and spread >= 0.30 | W1 1.83 / W2 1.48 / W3 1.10 / W4 0.90 -> diff **+0.58**, spread **0.93** | **HIT** |
| **R4** | OOS `close(Q5_IScut) - close(Q5_global) >= +0.03` | **+9pp** | **HIT** |
| **R5** | zeta_real reproduces, close(all)=1.000, dose monotone within 2se | zeta OK / close(all) OK / mono 6/6 windows | **HIT** |

**Pre-registered falsification of MY attack** (OOS Q5 excess over the mag-matched control > +0.25): **not triggered**

## 5. R3 detail: additivity on a DIFFERENT in/out split

| window | Q1 | Q2 | Q3 | Q4 | Q5 | **Sigma** | +-se | Q5 mag share |
|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | +0% | +10% | +30% | +54% | +68% | **1.61** | 0.12 | 46.1% |
| OOS 2018-26H1 | +2% | +15% | +12% | +4% | +61% | **0.94** | 0.09 | 71.3% |
| W1 2010-2013 | +6% | +8% | +33% | +74% | +63% | **1.83** | 0.22 | 54.3% |
| W2 2014-2017 | -2% | +11% | +31% | +40% | +69% | **1.48** | 0.13 | 33.4% |
| W3 2018-2021 | +4% | +35% | +51% | +21% | -1% | **1.10** | 0.19 | 50.5% |
| W4 2022-26H1 | -0% | +4% | -12% | -4% | +103% | **0.90** | 0.15 | 79.5% |

## 6. R2 detail: is `close` a one-variable function of the randomised sum|step| share?

| window | arm | mag share randomised | close | dose(same mag share) | residual |
|---|---|---|---|---|---|
| IS 2010-2017 | Q1 | 2.9% | +0% | +5% | -5pp |
| IS 2010-2017 | Q2 | 8.7% | +10% | +16% | -7pp |
| IS 2010-2017 | Q3 | 16.1% | +30% | +30% | -0pp |
| IS 2010-2017 | Q4 | 26.2% | +54% | +45% | +9pp |
| IS 2010-2017 | Q5 | 46.1% | +68% | +68% | -0pp |
| IS 2010-2017 | top10 | 26.9% | +29% | +46% | -16pp |
| IS 2010-2017 | top30 | 60.8% | +92% | +84% | +7pp |
| IS 2010-2017 | Q5_IScut | 57.2% | +92% | +80% | +12pp |
| OOS 2018-26H1 | Q1 | 1.2% | +2% | +2% | -0pp |
| OOS 2018-26H1 | Q2 | 3.9% | +15% | +6% | +9pp |
| OOS 2018-26H1 | Q3 | 7.8% | +12% | +12% | -0pp |
| OOS 2018-26H1 | Q4 | 15.9% | +4% | +25% | -21pp |
| OOS 2018-26H1 | Q5 | 71.3% | +61% | +93% | -32pp |
| OOS 2018-26H1 | top10 | 55.5% | +46% | +80% | -34pp |
| OOS 2018-26H1 | top30 | 80.7% | +77% | +94% | -18pp |
| OOS 2018-26H1 | Q5_IScut | 78.6% | +70% | +94% | -24pp |
| W1 2010-2013 | Q1 | 2.0% | +6% | +4% | +2pp |
| W1 2010-2013 | Q2 | 6.6% | +8% | +14% | -6pp |
| W1 2010-2013 | Q3 | 12.9% | +33% | +27% | +6pp |
| W1 2010-2013 | Q4 | 24.2% | +74% | +46% | +28pp |
| W1 2010-2013 | Q5 | 54.3% | +63% | +83% | -19pp |
| W1 2010-2013 | top10 | 33.9% | +6% | +55% | -49pp |
| W1 2010-2013 | top30 | 68.4% | +104% | +99% | +5pp |
| W1 2010-2013 | Q5_IScut | 65.1% | +111% | +94% | +17pp |
| W2 2014-2017 | Q1 | 4.2% | -2% | +7% | -9pp |
| W2 2014-2017 | Q2 | 12.1% | +11% | +20% | -10pp |
| W2 2014-2017 | Q3 | 21.1% | +31% | +35% | -5pp |
| W2 2014-2017 | Q4 | 29.2% | +40% | +45% | -5pp |
| W2 2014-2017 | Q5 | 33.4% | +69% | +50% | +19pp |
| W2 2014-2017 | top10 | 16.2% | +49% | +27% | +22pp |
| W2 2014-2017 | top30 | 49.1% | +77% | +65% | +12pp |
| W2 2014-2017 | Q5_IScut | 44.9% | +76% | +60% | +16pp |
| W3 2018-2021 | Q1 | 2.5% | +4% | +3% | +1pp |
| W3 2018-2021 | Q2 | 7.8% | +35% | +10% | +25pp |
| W3 2018-2021 | Q3 | 14.5% | +51% | +18% | +33pp |
| W3 2018-2021 | Q4 | 24.6% | +21% | +30% | -9pp |
| W3 2018-2021 | Q5 | 50.5% | -1% | +70% | -71pp |
| W3 2018-2021 | top10 | 31.1% | -4% | +37% | -41pp |
| W3 2018-2021 | top30 | 64.5% | +30% | +91% | -61pp |
| W3 2018-2021 | Q5_IScut | 61.1% | +7% | +87% | -80pp |
| W4 2022-26H1 | Q1 | 0.6% | -0% | +1% | -1pp |
| W4 2022-26H1 | Q2 | 2.3% | +4% | +4% | -1pp |
| W4 2022-26H1 | Q3 | 5.1% | -12% | +9% | -21pp |
| W4 2022-26H1 | Q4 | 12.4% | -4% | +22% | -27pp |
| W4 2022-26H1 | Q5 | 79.5% | +103% | +92% | +11pp |
| W4 2022-26H1 | top10 | 65.2% | +81% | +87% | -6pp |
| W4 2022-26H1 | top30 | 87.2% | +108% | +95% | +13pp |
| W4 2022-26H1 | Q5_IScut | 85.5% | +114% | +94% | +19pp |

pooled residual of the one-variable (mag-share) model over 48 arm x window cells: mean -6.5pp, sd 24.5pp, max|resid| 80pp

total runtime 79.1s
