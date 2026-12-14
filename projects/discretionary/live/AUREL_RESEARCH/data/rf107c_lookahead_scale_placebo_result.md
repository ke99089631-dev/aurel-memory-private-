# rf107c - look-ahead, scale robustness, and the magnitude-order placebo

seed 7010703. Pre-registration `data/rf107_prereg.md`.

## K-R4 - the one surviving cross-sectional effect under CAUSAL (not year-internal) state cuts

c107 1-5 recut the state quintiles inside each year. That still uses within-year future bars. Here the cut points for year Y come only from bars strictly before Y.

| window | cut rule | pooled grad | annual mean | annual se | t | years neg |
|---|---|---|---|---|---|---|
| IS 2010-2017 | year-internal (c107 1-5) | -0.0084 | -0.0083 | 0.0021 | **-3.89** | 8/8 |
| IS 2010-2017 | CAUSAL expanding (mine) | -0.0068 | -0.0084 | 0.0039 | **-2.15** | 5/6 |
| OOS 2018-2026H1 | year-internal (c107 1-5) | +0.0042 | +0.0037 | 0.0024 | **+1.57** | 4/9 |
| OOS 2018-2026H1 | CAUSAL expanding (mine) | -0.0021 | +0.0139 | 0.0081 | **+1.73** | 1/8 |

**K-R4 verdict**: IS causal gradient -0.0084 with 5/6 years negative => **FIRES**
[1.9s]

## K-R5 - cost-doubling analog: is there a gap to explain at scales other than L=274?

| L | n windows | zeta REAL | iid null (10 draws, sd) | **gap** | gap / sd |
|---|---|---|---|---|---|
| 137 | 33,679 | +0.5111 | +0.5759, 0.0199 | **+0.0648** | +3.3 |
| 274 | 30,302 | +0.4917 | +0.5736, 0.0238 | **+0.0819** | +3.4 |
| 548 | 23,204 | +0.4293 | +0.5372, 0.1044 | **+0.1079** | +1.0 |

**K-R5 verdict**: gaps = L=137: +0.0648, L=274: +0.0819, L=548: +0.1079 => does not fire (gap >= 0.04 and same-signed at all three scales)
[17.8s]

## K-R6 - placebo on the OTHER factor: real signs kept, magnitudes reordered within 274-bar blocks

If the real sign sequence needs the real magnitude ORDER to deliver its zeta, then the object is a sign x magnitude interaction, not a sign process - and the whole rf105/c105/c107 search space is mis-scoped. V and PHI are recomputed from the permuted series (c107 1-0: V must be the same window's first moment of the path actually being measured).

| draw | corr(V real, V permuted) | zeta REAL-signs + permuted mags | iid-signs + permuted mags (2 draws) | gap at this permutation |
|---|---|---|---|---|
| 1 | 0.9926 | +0.5473 | +0.5878 | **+0.0405** |
| 2 | 0.9914 | +0.5491 | +0.5649 | **+0.0157** |
| 3 | 0.9916 | +0.5232 | +0.5725 | **+0.0493** |
| 4 | 0.9923 | +0.5297 | +0.5436 | **+0.0138** |
| 5 | 0.9915 | +0.5480 | +0.5964 | **+0.0484** |

- mean gap with magnitudes reordered = **+0.0336** (sd 0.0175 over 5 permutations) vs real-order gap **+0.0873** => **38% retained**
- validity check corr(V real, V permuted) min = **0.9914** (pre-registered requirement >= 0.95)
- **K-R6 verdict**: does not fire

total runtime 25.7s