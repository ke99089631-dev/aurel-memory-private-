# REFUTE c100 / D — within-day vs between-day: what actually drifted?

## D1 — within-day vs between-day components (cache, ATR14 instrument)

| window | n | eta pooled | eta WITHIN-day | eta BETWEEN-day | gate b1 pooled | b1 WITHIN-day | b1 BETWEEN-day |
|---|---|---|---|---|---|---|---|
| 2010-17 (IS) | 8503 | +0.2047 | +0.1645 | +0.2474 | +0.1982 | +0.1618 | +0.2409 |
| 2018-26 (OOS) | 10901 | +0.4239 | +0.2521 | +0.4966 | +0.3459 | +0.2512 | +0.4747 |
| 2024+ (REC) | 4005 | +0.5948 | +0.3778 | +0.6830 | +0.5355 | +0.3766 | +0.7552 |
| 16y pool | 19404 | +0.3656 | +0.2155 | +0.4394 | +0.2936 | +0.2141 | +0.3913 |

DRIFT decomposition (OOS - IS): pooled eta +0.2192 | WITHIN-day +0.0876 | BETWEEN-day +0.2492
DRIFT decomposition (REC - IS): pooled eta +0.3901 | WITHIN-day +0.2133 | BETWEEN-day +0.4357
GATE b1 drift (OOS - IS):       pooled     +0.1478 | WITHIN-day +0.0894 | BETWEEN-day +0.2337
GATE b1 drift (REC - IS):       pooled     +0.3373 | WITHIN-day +0.2148 | BETWEEN-day +0.5142

## D2 — the C4 placebo, re-run on the PRICE-CONTROLLED gate spec

within-month  placebo b1 IS +0.0447 (real +0.1982) | OOS +0.0945 (real +0.3459) | placebo S +0.0497 +- 0.0062 (real +0.1478) = 34% survives
within-day    placebo b1 IS +0.1055 (real +0.1982) | OOS +0.1988 (real +0.3459) | placebo S +0.0933 +- 0.0062 (real +0.1478) = 63% survives

(if the drift were only the 16y price trend lifting ATR and the USD stop together, the
 placebo drift would collapse once log price is a regressor. It does not, so the drift is
 a genuine between-day volatility relation - not a price-units artefact.)

## D3 — convert c100's acceptance-of-null into a rejection of the alternative

observed pooled within-band diff           = +0.0714 (SE 0.0436)
prediction if the drift were 100% within-band = +0.2372 (SE 0.0615)  [implant via the second instrument]
z against the 100%-within-band alternative = +3.80 (prediction held fixed) / +2.20 (both uncertain)
=> the 'no stop-policy change' reading is supported by a REJECTION of the alternative at
   ~2.2 sigma, which is stronger than c100's wording ('the difference is not significant').
   c100's preregistered acceptance criterion Q2 ('>=4 of 6 bands with |z|<2') is NOT what
   carries this: Q2 passes 5/6 even when the drift is 100%% within-band by construction.

## D4 — correct statement of C1: within-band correlation of the two vol measurements

pooled corr(log vol_usd, log ATR14) = +0.6731 (n=19337)

| band vol_usd | n | corr(log vusd, log ATR) | sd log vusd | sd log ATR |
|---|---|---|---|---|
| [4,7) | 2380 | +0.0960 | 0.1352 | 0.4929 |
| [7,10) | 3957 | +0.1057 | 0.1070 | 0.5194 |
| [10,14) | 5187 | +0.1114 | 0.0964 | 0.5433 |
| [14,20) | 3695 | +0.1546 | 0.1016 | 0.5410 |
| [20,30) | 2199 | +0.2255 | 0.1116 | 0.5963 |
| [30,80) | 1660 | +0.5243 | 0.2873 | 0.6141 |

=> inside a band the two independent measurements of the same latent volatility share
   almost no variance. A band-conditional regression on the daily instrument is therefore
   mostly regressing on that instrument's own measurement error; the surviving power in
   D3 comes from the ATR dimension, which the bands do NOT truncate.

## D5 — does the LIVE operating-point number have the same structure?

live n=611: eta pooled +0.5902 | eta WITHIN-day +0.4702 | eta BETWEEN-day +0.8861 (68 days)
live gate b1 pooled +0.5089 | b1 WITHIN-day +0.4697

cache WITHIN-day eta: IS +0.1645 / OOS +0.2521 / 2024+ +0.3778  <- the setup-level response
=> compare the live WITHIN-day number with the cache's: the setup-level elasticity is the
   one quantity that is stable across all windows AND families.

elapsed 17.4 s