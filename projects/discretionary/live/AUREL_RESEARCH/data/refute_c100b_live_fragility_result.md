# REFUTE c100 / B — fragility of the live operating-point elasticity

live n = %d (c100c logged 609 - the ledger is append-only and still growing: the published
  n is not reproducible by re-running; noted as a reproducibility caveat, not an error)
live status mix: {np.str_('closed'): 558, np.str_('invalid'): 53}

replication: live eta +0.5902 (c100c +0.5894) | live gate b1 +0.5089 (c100c +0.5068)

## B1 — in/out re-splits inside the live window, trims, robust slopes

| live subsample | n | days | eta | day-block SE | gate b1 | theil-sen eta |
|---|---|---|---|---|---|---|
| ALL (published) | 611 | 68 | +0.5902 | 0.0994 | +0.5089 | +0.5444 |
| first half of days | 323 | 35 | +0.2383 | 0.1598 | +0.2402 | +0.2636 |
| second half of days | 288 | 33 | +0.8543 | 0.1384 | +0.7975 | +0.8348 |
| odd calendar days | 286 | 33 | +0.6289 | 0.2221 | +0.5355 | +0.5792 |
| even calendar days | 325 | 35 | +0.5586 | 0.1102 | +0.4873 | +0.5647 |
| Sep+Oct | 337 | 36 | +0.2702 | 0.1518 | +0.2723 | +0.2890 |
| Nov+Dec | 274 | 32 | +0.8408 | 0.1420 | +0.7831 | +0.7934 |
| drop top-decile ATR days | 549 | 68 | +0.4995 | 0.1447 | +0.4458 | +0.5092 |
| x-trim 2.5/97.5 pct | 579 | 67 | +0.6861 | 0.1322 | +0.6095 | +0.6129 |
| risk > 3.0 USD only | 430 | 66 | +0.3601 | 0.0785 | +0.3425 | +0.3504 |
| risk <= 3.0 USD only | 181 | 57 | -0.0984 | 0.1877 | -0.0944 | -0.1133 |
| closed only | 558 | 68 | +0.5997 | 0.0974 | +0.5298 | +0.5678 |
| invalid only | 53 | 30 | +0.6333 | 0.4013 | +0.4431 | +0.5064 |

leave-one-day-out eta: min +0.5505  max +0.6242  (full +0.5902)  max |delta| 0.0396 on 2026-11-20
drop the 3 most influential days (31 rows): eta +0.5902 -> +0.5531 ; gate b1 +0.5089 -> +0.4871
x-dispersion: sd(log ATR) live 0.3891 ; share of the live x-variance between days = 0.352

## B3 — multiplicity over the contrasts c100 §1-4 actually ran

| contrast (live - cache) | cache eta | z | raw p | Holm-adjusted p | sig after Holm? |
|---|---|---|---|---|---|
| cache 2010-17 | +0.2047 | +3.44 | 0.0006 | 0.0034 | YES |
| cache 16y pool | +0.3656 | +2.01 | 0.0449 | 0.2244 | no |
| cache 2018-26 | +0.4239 | +1.48 | 0.1384 | 0.5536 | no |
| cache 2024+ in live band | +0.7314 | -1.25 | 0.2099 | 0.6298 | no |
| cache in live ATR band | +0.6955 | -0.94 | 0.3479 | 0.6958 | no |
| cache 2024+ | +0.5948 | -0.04 | 0.9674 | 0.9674 | no |

=> the only |z|>=2 in c100 §1-4 (live vs the 16y pool) has raw p 0.0449; with the 6 contrasts
   actually computed in the same table its Holm-adjusted p is 0.2244.

## B4 — 'the two families agree' is a non-rejection. TOST equivalence test

| contrast | diff | SE | 90% CI | equivalent at margin 0.10? | at 0.20? | at 0.30? |
|---|---|---|---|---|---|---|
| live - cache 16y pool | +0.2246 | 0.1120 | [+0.0404, +0.4088] | no | no | no |
| live - cache in live ATR band | -0.1053 | 0.1122 | [-0.2899, +0.0793] | no | no | YES |
| live - cache 2024+ in live band | -0.1412 | 0.1124 | [-0.3262, +0.0438] | no | no | no |

=> with 68 days the live sample cannot certify agreement at any margin tighter than the
   0.2->0.6 band the cycle set out to narrow. Non-rejection is not agreement.

## B5 — c100d §A declares G = eta*sd(log V) the transportable quantity. Redo §1-4 on G.

live G = +0.2296  SE 0.0420

| contrast on G | cache G | diff | SE | z | same verdict as on eta? |
|---|---|---|---|---|---|
| live - cache 16y pool | +0.2651 | -0.0355 | 0.0433 | -0.82 | **NO - flips** |
| live - cache in live ATR band | +0.3430 | -0.1134 | 0.0436 | -2.60 | **NO - flips** |
| live - cache 2024+ in live band | +0.4185 | -0.1889 | 0.0444 | -4.25 | **NO - flips** |
| live - cache 2024+ | +0.4463 | -0.2167 | 0.0459 | -4.72 | **NO - flips** |

## B6 — §1-7 rescales a DAILY-vol gate cell with the M5-ATR elasticity

cache rows with a fresh daily vol row: 19337 / 19404
  16y                pass-through d logATR/d logVdaily = +0.7822 | direct b1(daily) +0.2197 | b1(ATR) +0.2935 | chain b1(ATR)*pass +0.2296
  2024+              pass-through d logATR/d logVdaily = +0.8308 | direct b1(daily) +0.3770 | b1(ATR) +0.5355 | chain b1(ATR)*pass +0.4448
  in live ATR band   pass-through d logATR/d logVdaily = +0.4974 | direct b1(daily) +0.2478 | b1(ATR) +0.6605 | chain b1(ATR)*pass +0.3285

c100 §1-7 used eta = +0.5089 (live, M5-ATR instrument).
c99's cell is driven by a DAILY vol predictor, so the matched elasticity is
  b1(ATR, live) x (d log ATR / d log V_daily) = +0.5089 x +0.4974 = **+0.2531**
  cross-check, measured directly on the cache's daily instrument: 16y +0.2197 / 2024+ +0.3770 (c100d §A)

  c100 §1-7 (M5-ATR eta 0.507)     IS 0.280..0.814% (MDE 0.36-1.07) | OOS -0.662..-1.959% (MDE 0.52-1.57) | OOS exceeds MDE? YES
  instrument-matched (0.253)       IS 0.139..0.405% (MDE 0.36-1.07) | OOS -0.329..-0.974% (MDE 0.52-1.57) | OOS exceeds MDE? **NO**
  cache daily 2024+ (0.377)        IS 0.207..0.603% (MDE 0.36-1.07) | OOS -0.490..-1.451% (MDE 0.52-1.57) | OOS exceeds MDE? **NO**
  cache daily 16y (0.220)          IS 0.121..0.352% (MDE 0.36-1.07) | OOS -0.286..-0.846% (MDE 0.52-1.57) | OOS exceeds MDE? **NO**

=> c100 §1-7's correction of its own script ('the OOS cell CAN exceed the MDE, so the gate
   may be open') is produced by carrying an M5-ATR elasticity into a daily-vol conversion.
   Under the instrument-matched elasticity the OOS cell falls back inside the MDE, which is
   the script's original wording. The cycle's own method rule 301 forbids exactly this move.

elapsed 20.9 s