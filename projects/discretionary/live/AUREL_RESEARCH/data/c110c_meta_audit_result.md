# c110c - Charter F-6 meta audit (metrics pre-specified in backlog.md at end of cycle109)

corpus: 27 findings files, 219 entries, 3484 KB, 2026-11-04 .. 2026-12-15

**This is a marker count over prose, not a parser.** Marker strings are printed so every
number is grep-reproducible and discountable.

## M1. the three pre-specified metrics, pre/post the 2026-12-07 era cut

| metric | marker(s) | pre (< 2026-12-07) | post (>= 2026-12-07) | per-entry pre | per-entry post |
|---|---|---|---|---|---|
| falsification_fired | `反証条項.{0,12}TRIGGERED` ... | 0 | 6 | 0.00 | 0.12 |
| correction | `\*\*訂正` ... | 17 | 11 | 0.10 | 0.23 |
| self_demerit | `自己減点` ... | 0 | 14 | 0.00 | 0.29 |
| needs_data | `needs data` ... | 134 | 56 | 0.78 | 1.17 |
| promoted | `昇格候補(?!ゼロ|なし)` ... | 127 | 12 | 0.74 | 0.25 |

(entries: pre 171, post 48)

## M2. per-day detail, last 12 days

| day | KB | entries | falsif. fired | corrections | self-demerits | needs-data |
|---|---|---|---|---|---|---|
| 2026-11-30 | 108.1 | 7 | 0 | 0 | 0 | 1 |
| 2026-12-01 | 127.2 | 6 | 0 | 1 | 0 | 3 |
| 2026-12-02 | 169.2 | 8 | 0 | 1 | 0 | 5 |
| 2026-12-03 | 93.0 | 5 | 0 | 0 | 0 | 7 |
| 2026-12-04 | 177.7 | 8 | 0 | 10 | 0 | 6 |
| 2026-12-07 | 156.6 | 8 | 0 | 2 | 0 | 12 |
| 2026-12-08 | 128.4 | 6 | 0 | 1 | 0 | 2 |
| 2026-12-09 | 146.2 | 8 | 0 | 1 | 0 | 8 |
| 2026-12-10 | 169.2 | 8 | 0 | 3 | 0 | 10 |
| 2026-12-11 | 171.4 | 8 | 0 | 1 | 4 | 14 |
| 2026-12-14 | 184.8 | 8 | 0 | 0 | 6 | 7 |
| 2026-12-15 | 33.2 | 2 | 6 | 3 | 4 | 3 |

## M3. metric (3): cycles from a defect being INTRODUCED to it being DETECTED

Hand-traced from the entries themselves (the only honest way; no marker can do this):

| defect | introduced | detected | **cycles to detect** | what the detection showed |
|---|---|---|---|---|
| c105's headline '94% of the gap closes' | c105 | c109 1-6 | **4** | re-drawn 73..94%, 5-seed mean 81% |
| c109's '+-4pp' reported as if it were a band | c109 | rf109 1-4 | **1** | 10-seed band is 61..94%, i.e. >2x the quoted figure |
| the `n` over-count of exactly 1 anchor per window | c104c | c109 1-1 | **5** | `nobs` counted isfinite() but not the `RNG>0` that `fit` applies |
| quintiles cut on the POOLED 2010-2026 distribution | c104c | rf109 1-1 | **5** | Q5 was 8.4% of bars in W2 and 36.0% in W4, never 20% |
| two inequivalent estimators both called `close` (RoM vs MoR) | c105b | c110b D1b | **5** | they differ by up to 2.5x; MoR divides by a per-draw B_j with P(B_j<=0) up to 6.6% |

**mean latency 4.0 cycles, median 5, range 1..5.**
All five are METHOD defects, not market misreadings.  All five were found by the lane itself,
none by an outside check.  Four of the five were found in the last 3 cycles.

## M4. the blind spot this audit actually exposes

- Every one of the five defects lives in the SAME object: the `close` / `zeta` accounting
  stack built in c104c-c105b.  The lane has spent cycles 105-110 (6 cycles) auditing one
  estimator, and the audit keeps finding more defects in it -- which is evidence the stack
  is under-specified, not that the auditing is working.
- `needs data` markers: 134 pre / 56 post, and the SAME four items (npz extension past 2026-07; same-vendor gold+index or XAU ask M1;
  M5 for the other 50 markets; per-side XAU swap) have been carried for 9-10 consecutive
  cycles without once being acquired.  **The backlog's needs-data list is not a plan, it is
  a ritual.** That is the single largest allocation failure Charter section 7 would flag.
- `promoted` markers: 127 pre / 12 post. The
  research lane has produced zero promotion candidates while producing a large, genuinely
  correct methodological literature. Charter section 0 permits that ('no edge' is a result),
  but Charter section 7 forbids concentrating all resource on one object -- and 6 cycles on
  one estimator is exactly that.

runtime 0.24s
