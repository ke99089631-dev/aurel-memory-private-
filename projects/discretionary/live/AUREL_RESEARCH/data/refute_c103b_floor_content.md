# [REFUTE] cycle103 - attack 2: wall content of the FE gap, and H104 without the blocker

## B0. Independent re-implementation of c103b's headline row (before attacking it)

| quantity | mine | c103b | abs diff |
|---|---|---|---|
| e[risk] FE 16y | +0.358029 | +0.358029 | 0.00e+00 |
| e[span_px] FE 16y | +0.718420 | +0.718420 | 0.00e+00 |
| gap | +0.360391 | +0.360391 | 0.00e+00 |
| n | +19378.000000 | +19378.000000 | 0.00e+00 |

- reproduction OK

## B6. Look-ahead audit (numeric, not prose)

- X window (V15 @entry) uses bar indices [i0-14, i0]; max index used = i0
- Y window (span, K=12) uses [i0+1, i0+12]; min index used = i0+1
- overlap rows = **0** of 19,403 => no forward leakage into X
- entry_time vs bar time: rows where ts[i0] >= entry_time = **0** (should be 0); rows where ts[i0+1] > entry_time = 0
- BUT: the wall that sets `risk` has median effective age 13-15 bars ([REFUTE] c102 section 2-1),
  so the bars that DETERMINE risk sit INSIDE the V15 window. Shared-sample noise inflates
  e[risk] and therefore biases the gap toward 0 => this bias favours c103, not me.
  V15 @entry-15 (no overlap with a 15-bar-old wall) gives gap +0.360 -> +0.235.

## B1. Apply the engine's own floor to an object with NO wall semantics

A plain backward range of A bars ending at i0 - a *range*, the very object c103 contrasts walls
against. Raw it should be near-homogeneous in vol. Then push it through `max(., 3.0)`.

| A (bars) | pinned share after floor | e[raw range] FE | e[floored range] FE | gap vs raw span_px | in c103 band [.29,.46]? |
|---|---|---|---|---|---|
| 3 | 0.621 | +0.895 | **+0.421** | **+0.297** | **YES** |
| 5 | 0.452 | +0.933 | **+0.580** | **+0.138** | no |
| 8 | 0.328 | +0.971 | **+0.713** | **+0.005** | no |
| 13 | 0.210 | +1.032 | **+0.851** | **-0.133** | no |
| 20 | 0.123 | +1.022 | **+0.918** | **-0.200** | no |
| 34 | 0.046 | +0.906 | **+0.878** | **-0.160** | no |

- for reference the real wall: pinned share 0.257, e[risk] FE +0.358, gap +0.360

### B1b. Censoring-MATCHED floored range (per year, scale the range so pinned share = risk's)

- matched floored range (A=13): pinned share 0.258 vs risk 0.257; **e = +0.796** vs real e[risk] +0.358 (diff 0.438); implied gap **-0.078** vs c103's +0.360

### B1c. Does the floored range also reproduce the 17-YEAR trajectory of e[risk]?

| year | pinned share (risk) | e[risk] FE | e[matched floored range] FE | e[raw range] FE |
|---|---|---|---|---|
| 2010 | 0.269 | +0.198 | **+0.869** | +1.152 |
| 2011 | 0.262 | +0.370 | **+0.765** | +1.015 |
| 2012 | 0.299 | +0.279 | **+0.766** | +1.071 |
| 2013 | 0.288 | +0.247 | **+0.730** | +1.052 |
| 2014 | 0.321 | +0.221 | **+0.758** | +1.076 |
| 2015 | 0.324 | +0.157 | **+0.728** | +1.059 |
| 2016 | 0.302 | +0.209 | **+0.777** | +1.051 |
| 2017 | 0.313 | +0.136 | **+0.760** | +1.063 |
| 2018 | 0.301 | +0.139 | **+0.793** | +1.083 |
| 2019 | 0.282 | +0.143 | **+0.772** | +1.003 |
| 2020 | 0.269 | +0.380 | **+0.744** | +0.988 |
| 2021 | 0.274 | +0.275 | **+0.754** | +0.997 |
| 2022 | 0.272 | +0.317 | **+0.783** | +1.057 |
| 2023 | 0.298 | +0.321 | **+0.790** | +1.061 |
| 2024 | 0.242 | +0.351 | **+0.759** | +1.037 |
| 2025 | 0.114 | +0.646 | **+0.911** | +0.999 |
| 2026 | 0.018 | +0.836 | **+0.983** | +0.996 |

- **Pearson(e[risk], e[matched floored range]) over 17 years = +0.769**; Spearman +0.191
- raw (unfloored) range trajectory vs e[risk]: Pearson -0.538  <- the floor is what creates the co-movement

## B2. H104's own prediction, tested with NO re-scan (price-proportional floor)

H104: replace the 3.0 price-unit floor with a price-proportional one (0.25% = 3.0/1200, the 2010
equivalent) and the gap returns to the 2010-24 level (+0.3..+0.5) in all 17 years. For q*price
>= 3.0 this is computable on OBSERVED risk, because observed risk is already >= 3.0.

| year | median price | q*price (q=0.25%) | pinned share under q-floor | gap, 3.0 floor | **gap, q-floor** |
|---|---|---|---|---|---|
| 2010 | 1,209 | 3.02 | 0.230 | +0.520 | **+0.520** |
| 2011 | 1,598 | 3.99 | 0.600 | +0.521 | **+0.543** |
| 2012 | 1,659 | 4.15 | 0.777 | +0.332 | **+0.443** |
| 2013 | 1,373 | 3.43 | 0.514 | +0.399 | **+0.447** |
| 2014 | 1,266 | 3.17 | 0.383 | +0.412 | **+0.424** |
| 2015 | 1,168 | 2.92 | 0.108 | +0.447 | **+0.444** |
| 2016 | 1,255 | 3.14 | 0.336 | +0.542 | **+0.547** |
| 2017 | 1,259 | 3.15 | 0.394 | +0.417 | **+0.422** |
| 2018 | 1,285 | 3.21 | 0.416 | +0.427 | **+0.424** |
| 2019 | 1,439 | 3.60 | 0.604 | +0.580 | **+0.560** |
| 2020 | 1,776 | 4.44 | 0.701 | +0.382 | **+0.503** |
| 2021 | 1,793 | 4.48 | 0.816 | +0.346 | **+0.472** |
| 2022 | 1,808 | 4.52 | 0.794 | +0.343 | **+0.450** |
| 2023 | 1,947 | 4.87 | 0.852 | +0.319 | **+0.470** |
| 2024 | 2,390 | 5.98 | 0.875 | +0.352 | **+0.511** |
| 2025 | 3,352 | 8.38 | 0.829 | +0.124 | **+0.453** |
| 2026 | 4,689 | 11.72 | 0.605 | +0.024 | **+0.366** |

- q-floor gap: 2010-24 mean **+0.479**, 2025-26 mean **+0.410** (H104 predicted >= +0.25 for every year)
- years below +0.25 under the q-floor: []

## B3. The mechanism correlation is 17 points with a bimodal x. Jackknife it.

- full sample (n=17): Pearson **+0.804** (p=0.0001), Spearman **+0.407** (p=0.1051)
- leave-one-year-out Pearson range: **[+0.617, +0.838]**; most influential year = **2026** (drops rho to +0.617)
- dropping {2025, 2026} (the only low-floor years): Pearson **+0.038**, Spearman **+0.136** (n=15)
- year-label permutation p (two-sided, 20k) for Pearson +0.804 = **0.0021**
- how much of the x-variation is 2 points: sd(floor share) all years 0.0762, without 2025/26 **0.0225** (30% of it)

## B4. Twelve alternative in/out splits and regime subsets (does the SIGN survive?)

| subset | n | e[risk] FE | e[span_px] FE | **gap** | 95% CI | sign>0? |
|---|---|---|---|---|---|---|
| odd years | 9,153 | +0.350 | +0.720 | **+0.370** | [+0.344,+0.402] | yes |
| even years | 10,225 | +0.366 | +0.717 | **+0.351** | [+0.316,+0.382] | yes |
| 2010-2014 | 5,757 | +0.288 | +0.732 | **+0.444** | [+0.407,+0.482] | yes |
| 2015-2019 | 4,410 | +0.162 | +0.663 | **+0.501** | [+0.460,+0.539] | yes |
| 2020-2026 | 9,211 | +0.477 | +0.733 | **+0.256** | [+0.230,+0.282] | yes |
| jh tercile low | 6,729 | +0.327 | +0.693 | **+0.365** | [+0.335,+0.396] | yes |
| jh tercile mid | 6,428 | +0.347 | +0.773 | **+0.426** | [+0.391,+0.467] | yes |
| jh tercile high | 6,221 | +0.432 | +0.698 | **+0.266** | [+0.225,+0.303] | yes |
| wall_kind outer | 13,466 | +0.403 | +0.739 | **+0.336** | [+0.314,+0.357] | yes |
| wall_kind inner | 0 | (n<400, skipped) | | | | |
| side BUY | 9,960 | +0.326 | +0.686 | **+0.359** | [+0.330,+0.386] | yes |
| side SELL | 9,418 | +0.394 | +0.742 | **+0.348** | [+0.321,+0.378] | yes |
| 274b trend up | 10,169 | +0.327 | +0.706 | **+0.378** | [+0.348,+0.410] | yes |
| 274b trend down | 9,209 | +0.392 | +0.727 | **+0.335** | [+0.302,+0.364] | yes |
| random day-half A | 9,651 | +0.359 | +0.698 | **+0.339** | [+0.307,+0.368] | yes |
| random day-half B | 9,727 | +0.360 | +0.735 | **+0.375** | [+0.345,+0.406] | yes |

- subsets where the gap's 95% CI includes 0: **0/15**

## B5. How far from the floor does the gap survive? (this cuts AGAINST c103's floor story)

| subsample | n | pinned share | median risk/floor | e[risk] FE | **gap** | 95% CI |
|---|---|---|---|---|---|---|
| all rows | 19,378 | 0.257 | 1.19 | +0.358 | **+0.360** | [+0.341,+0.382] |
| risk > 3.0 | 14,393 | 0.000 | 1.30 | +0.393 | **+0.335** | [+0.313,+0.360] |
| risk > 4.5 (1.5x) | 4,775 | 0.000 | 2.02 | +0.494 | **+0.276** | [+0.242,+0.316] |
| risk > 6.0 (2x) | 2,434 | 0.000 | 2.82 | +0.520 | **+0.260** | [+0.212,+0.313] |
| risk > 9.0 (3x) | 1,070 | 0.000 | 4.23 | +0.489 | **+0.340** | [+0.271,+0.409] |

(Selection on Y is itself biased - these rows are kept conditional on the dependent variable -
 so read this only as 'the gap does not vanish as you walk away from the floor'.)

## Grading (pre-stated bars)

- BREAK  B0 independent reproduction matches to 4dp
- BREAK  B1 a floored WALL-FREE range lands in c103's band AND tracks the 17y trajectory (content broken)
- held   B2 H104's price-proportional-floor prediction fails for 2025/26
- BREAK  B3 the n=17 mechanism correlation does not survive jackknife/2025-26 removal/permutation
- held   B4 the FE gap sign fails in >=2 alternative subsets
- BREAK  B5 the gap survives 3x away from the floor (cuts against c103's own floor story)

runtime 26.7s