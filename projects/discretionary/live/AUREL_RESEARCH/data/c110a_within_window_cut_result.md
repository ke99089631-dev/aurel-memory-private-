# c110a - WITHIN-WINDOW quintile cut (rf109 section 4's top-priority redesign)

Pre-registration `data/c110_prereg.md` (P1..P5 + falsification clause), written after the
1.9 s probe and before this script ran.  Engine verbatim from `rf109a_magmatched.py`
(L=274, GAP=15, STEP=17, year x hour FE, day-cluster SE, close-only, weekend-free).
3 seed blocks x 5 paired draws, seeds [1100001, 1100002, 1100003].

**Declared BEFORE running (prereg section 4): expected se of `Sigma` ~0.07 with 15 pooled draws;
the P1 threshold of 0.40 is decidable, a 0.10-level difference is NOT.**

## 0. P5 engine sanity (n counted from the SAME `ok` mask `fit` uses -- methodology 337)

| window | n | zeta_real | c105b/c109a/rf109a reference | match |
|---|---|---|---|---|
| IS 2010-2017 | 28,384 | +0.4797 | +0.4797 | OK |
| OOS 2018-26H1 | 30,302 | +0.4917 | +0.4917 | OK |
| W1 2010-2013 | 14,082 | +0.5011 | (sub-window) | - |
| W2 2014-2017 | 14,302 | +0.4503 | (sub-window) | - |
| W3 2018-2021 | 14,315 | +0.5158 | (sub-window) | - |
| W4 2022-26H1 | 15,987 | +0.4658 | (sub-window) | - |

  block 1/3 seed 1100001  draw 1/5  [12.3s]
  block 1/3 seed 1100001  draw 2/5  [23.5s]
  block 1/3 seed 1100001  draw 3/5  [34.7s]
  block 1/3 seed 1100001  draw 4/5  [45.4s]
  block 1/3 seed 1100001  draw 5/5  [53.9s]
  block 2/3 seed 1100002  draw 1/5  [62.7s]
  block 2/3 seed 1100002  draw 2/5  [69.9s]
  block 2/3 seed 1100002  draw 3/5  [77.4s]
  block 2/3 seed 1100002  draw 4/5  [84.6s]
  block 2/3 seed 1100002  draw 5/5  [94.5s]
  block 3/3 seed 1100003  draw 1/5  [104.0s]
  block 3/3 seed 1100003  draw 2/5  [113.1s]
  block 3/3 seed 1100003  draw 3/5  [122.6s]
  block 3/3 seed 1100003  draw 4/5  [130.4s]
  block 3/3 seed 1100003  draw 5/5  [137.6s]

## 1. additivity under the WITHIN-WINDOW cut  (count share = 20.00% in EVERY window)

| window | Q1 | Q2 | Q3 | Q4 | Q5 | **Sigma** | pooled se | seed band of Sigma | rf109 GLOBAL-cut Sigma |
|---|---|---|---|---|---|---|---|---|---|
| IS 2010-2017 | +2% | +5% | +24% | +41% | +93% | **1.64** | 0.09 | [1.45, 1.84] | 1.61 |
| OOS 2018-26H1 | +1% | +20% | +12% | +13% | +76% | **1.21** | 0.10 | [1.02, 1.39] | 0.94 |
| W1 2010-2013 | -3% | -17% | +4% | +2% | +148% | **1.36** | 0.50 | [0.52, 1.77] | 1.83 |
| W2 2014-2017 | +3% | +1% | +23% | +21% | +89% | **1.37** | 0.07 | [1.17, 1.51] | 1.48 |
| W3 2018-2021 | -6% | -57% | +5% | -97% | +76% | **-0.79** | 3.73 | [-9.12, 3.98] | 1.10 |
| W4 2022-26H1 | +4% | -9% | +3% | +46% | +78% | **1.22** | 0.10 | [0.97, 1.46] | 0.90 |

**P1: spread of Sigma over W1..W4 = 2.16** (global cut: 0.93)  -> **MISS** (threshold <= 0.40)

## 2. close(Q5) per window under the within-window cut  (band, not just se -- cand. 334)

| window | Q5 mag share (within) | **close(Q5)** | per-block | band | pooled se | rf109 GLOBAL-cut |
|---|---|---|---|---|---|---|
| IS 2010-2017 | 57.2% | **+93%** | +85/+104/+91 | [+85, +104] | 5pp | +68% |
| OOS 2018-26H1 | 63.7% | **+76%** | +60/+91/+77 | [+60, +91] | 5pp | +61% |
| W1 2010-2013 | 57.2% | **+148%** | +89/+240/+115 | [+89, +240] | 53pp | - |
| W2 2014-2017 | 54.9% | **+89%** | +87/+100/+80 | [+80, +100] | 5pp | - |
| W3 2018-2021 | 57.6% | **+76%** | +264/+65/-102 | [-102, +264] | 93pp | +20% |
| W4 2022-26H1 | 63.2% | **+78%** | +67/+94/+72 | [+67, +94] | 7pp | +102% |

**P2: |close(Q5;W4) - close(Q5;W3)| = 2pp +-93pp** (global cut: 82pp)  -> **HIT** (threshold <= 30pp)

**P3: Spearman rho( close(Q5) , within-window Q5 sum|step| share ) over 6 windows = -0.71** -> **MISS** (threshold >= +0.70; n=6, suggestive only)

**P4: OOS Sigma = 1.21 (band [1.02, 1.39], se 0.10)** -> **HIT** (threshold [0.85, 1.25])

## 3. dose curve (size-blind random control) per window, within-window-cut run

| window | p=0.20 | p=0.45 | p=0.60 | p=0.80 |
|---|---|---|---|---|
| IS 2010-2017 | +39% | +80% | +102% | +101% |
| OOS 2018-26H1 | +30% | +72% | +96% | +102% |
| W1 2010-2013 | +92% | +100% | +101% | +78% |
| W2 2014-2017 | +44% | +85% | +112% | +108% |
| W3 2018-2021 | +70% | +8% | +23% | +128% |
| W4 2022-26H1 | +33% | +70% | +92% | +96% |

**P5: zeta_real OK / close(all)=1.000 OK / dose monotone 6/6 windows** -> **HIT**

## 4. pre-registered verdicts

| # | prediction | measured | verdict |
|---|---|---|---|
| P1 | spread of Sigma over W1..W4 <= 0.40 | **2.16** (was 0.93) | **MISS** |
| P2 | \|close(Q5;W4)-close(Q5;W3)\| <= 30pp | **2pp** (was 82pp) | **HIT** |
| P3 | Spearman rho >= +0.70 | **-0.71** | **MISS** |
| P4 | OOS Sigma in [0.85, 1.25] | **1.21** | **HIT** |
| P5 | engine sanity | see section 0/3 | **HIT** |

**Pre-registered falsification clause (P1 MISS *and* P2 MISS => H110 is FALSE): not triggered**

hits 3/5 | total runtime 137.7s
