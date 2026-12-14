# rf107 PRE-REGISTRATION (refutation lane, cycle107)

Written **after** `rf107_probe.py` and **before** computing any reversal rate or any zeta on any
subsample. The probe printed only: bar/window counts, per-year sample sizes, the calendar composition
of the OOS state bins, and timings. It printed **no rev(h) and no zeta**. Not edited after the first
number landed.

## 0. Target

cycle107 §9 registers a **permanent class rejection**:

> **棄却（形で・用量ではなく）: lag-1 二値マルコフ符号過程のクラス全体** ... 「今後『lag-1 の符号反転で
> ζ 乖離を説明する』提案は、この 1 行で閉じてよい。」

Its three load-bearing numbers, all **pooled over OOS 2018-2026H1**:
- required zeta displacement `gap = 0.08728` (c107b: iid null +0.5790 sd .0241, REAL +0.4917)
- observed `rev(2) = 0.5058 > 0.5`
- gap-producing lag-1 arms give `rev(2) = 0.4392 (A=0.25) / 0.4900 (A=0.10)`; "距離 0.067"

Secondary targets: (T2) the one surviving cross-sectional effect, IS state gradient **-0.0084**,
8/8 years negative (c107 1-5); (T3) cycle107's own registered self-refutation §5 ("混合を 1 つも
試していない") and the H107-A design it proposes.

Known constraint I accept and will not re-litigate: a symmetric lag-1 flip chain satisfies
`rev(h) = (1-(1-2p)^h)/2`, and **any mixture over p of such chains still has rev(even h) <= 0.5**
(since `(1-2p)^h >= 0` for even h). So the inequality itself is algebra, not an empirical claim. My
attack is therefore on whether the **empirical** side of the comparison can bear a permanent class
rejection, not on the algebra.

Flat bars are 32.56% of the npz, so calendar-h and chain-step-h differ; I verified from c107's own
printed numbers that the dilution is ~1.1% for h=2 (synthetic A=0.25 gave 0.4392 vs 2-step algebra
0.4385), so I do **not** pursue flat-bar dilution as an attack. Registering that here so I cannot
later claim it.

## 1. Attacks and break conditions (fixed now)

**K-R1 (pooling vs regime - the primary attack).** Both load-bearing numbers are pooled over a
9-year window that cycle105 1-6 already showed is non-stationary (rev halved from 2021) and that
cycle107 1-5 itself registered as calendar-confounded (candidate 326). Compute, per year, in both
windows: `zeta_real`, `zeta_iid` (20 draws), `gap`, `rev(1)`, `rev(2)`, plus `b_V`/`b_phi` so a ratio
blow-up is visible.
- **BREAKS c107 §9** if the gap is carried by years in which `rev(2) <= 0.5`: specifically if
  **>= 50% of the summed positive per-year gap mass sits in years with `rev(2) <= 0.5000`**. Then the
  forbidding constraint and the thing to be explained do not live in the same regime, and the pooled
  rejection is a pooling artifact of the kind c107 banned 15 lines earlier.
- **SURVIVES** if `rev(2) > 0.5` in the majority of gap-carrying years.
- **My prediction (P-R1)**: partial break - `rev(2) > 0.5` concentrated in 2018-2020, gap broad, so
  at least 3 of 9 OOS years carry gap with `rev(2) <= 0.5`.

**K-R2 (is `rev(2) > 0.5` even resolvable).** Day-block bootstrap (resample whole UTC days with
replacement, 2000 reps) of `rev(2)` on pooled OOS. Per rf106 candidate 321 I do **not** shrink alpha
with a multiple-testing correction on a null; I report the interval.
- **BREAKS the support** if the 90% CI covers 0.5000.
- **P-R2**: CI covers 0.5 (c107 §7 already admits z ~ +1.2 to +2.9 under its own overdispersion).

**K-R3 (the mixture escape, run for the lag-1 family - c107 §5 / H107-A).** Mixture sign process:
choose a fraction `f` of **day blocks**; inside them run the state-gradient lag-1 chain at amplitude
`A`; elsewhere p=0.5. Selection modes: (a) random days, (b) lowest-`Vbar` days (predetermined, no
look-ahead). Grid `f in {0.1,0.2,0.3,0.5} x A in {0.25,0.50,1.00}`, 3 draws; same for a block-balanced
mixture at `B=32` as the comparison family. Measure displacement, `rev(1)`, `rev(2)`.
- **BREAKS c107 §9** if any cell reaches **>= 100% of the required displacement** while
  `rev(2) >= 0.5000 - 0.0015` (i.e. inside the real band).
- **BREAKS c107 §5's escape hatch (as stated, for the lag-1 family)** if instead displacement and the
  even-h dip scale together: no cell reaching >= 80% of the gap keeps `rev(2) >= 0.4990`.
- **Range-quantile selection is NOT run**: selecting the mixture's windows by realised log range
  conditions on the regression's own dependent variable. If it works it proves nothing. I register
  this as a design defect in H107-A as written.
- **P-R3**: no rescue for lag-1 (ratio roughly fixed under random selection); `Vbar`-low selection
  improves the ratio but not enough. So I expect to **support** §9 here and **break §5**.

**K-R4 (look-ahead in the conditioning bins).** c107 1-5 recut the state quintiles *inside each year*
- that still uses within-year future information. Recut **causally**: cut points from bars strictly
before the current year (first year flagged and excluded).
- **BREAKS T2** if the IS gradient flips sign or drops below 6/8 negative years under causal cuts.
- **P-R4**: survives (the IS effect looked real), magnitude shrinks < 30%.

**K-R5 (cost-doubling analog).** cycle107 measures no R, so doubling spread/commission is moot; the
analogous stress is the estimator's one free scale. Recompute REAL and iid zeta at
`L in {137, 274, 548}` on OOS (GAP fixed at 15), 10 iid draws each.
- **BREAKS the framing "there is a 0.0873 gap to explain"** if the gap is not >= 0.04 and
  same-signed at all three L.
- **P-R5**: survives at all three, shrinks at L=548.

**K-R6 (placebo on the other factor - does the gap even live in the signs alone).** c107 §8-1's own
stated break condition says that if the mixture fails, "ζ gap の起源は符号の自己相関構造の外（＝大きい足の
並び順）". Test it now instead of next cycle: arm **real signs + magnitudes permuted inside blocks of
274 non-zero bars** (V is the 274-bar mean |dp| so it is near-preserved; I will print the
before/after correlation of V as the validity check), 5 draws.
- **BREAKS the entire search space of rf105/c105/c107** (sign-process-only) if this arm loses
  **>= 70% of the real gap** while V stays >= 0.95 correlated: the real sign sequence would then need
  the real magnitude ordering to deliver its zeta effect, i.e. the object is an interaction, not a
  sign process.
- **P-R6**: loses 20-50% of the gap (partial), not >= 70%.

## 2. Self-checks required before any verdict

- Generator check: every synthetic arm must reproduce its own targeted statistic (realised `rev(1)`
  and realised state gradient printed next to the target), as c107b did.
- Per-year zeta is a ratio of coefficients (Fieller): if `|b_V|` is within 3 se of 0 in a year, that
  year's zeta is reported as `n/a`, not as a number.
- Every post-hoc addition gets labelled POST-HOC in the output, and cannot carry a verdict on its own.
- No multiple-testing correction will be applied to shrink alpha on a null (candidate 321).

## 3. Scope

Read-only. Existing `data/macro/XAU_m5_ohlc.npz` only. No new M5 scan, no new path cache, no MT5,
no ledger, no production file, no orders of any kind. Writes only under `AUREL_RESEARCH/`.
