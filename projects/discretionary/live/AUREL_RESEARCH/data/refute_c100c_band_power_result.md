# REFUTE c100 / C — power of the 'within-band invariance' test, and channel double-counting

cache rows carrying BOTH instruments (daily vol20 + M5 ATR14) = 19337  (IS 8436 / OOS 10901)

replication of c100b spec A: eta IS +0.1509 -> OOS +0.4081 ; S_naive = +0.2572  (c100b: +0.2572)

## C1 — how much VOLATILITY SIGNAL survives inside a band?

A band-conditional regression of log risk on log V can only see the part of the latent
volatility that still varies inside the band. Measure it with the second, independent
instrument: lambda_band = d log V_daily / d log ATR14 inside the band, relative to pooled.

| band vol_usd | n | sd(log vusd) in band | pass-through vusd~ATR | pooled ratio | eta_OLS(vusd) | eta_OLS(ATR) |
|---|---|---|---|---|---|---|
| [4,7) | 2380 | 0.1352 | +0.0263 | 0.045 | -0.0289 | +0.1172 |
| [7,10) | 3957 | 0.1070 | +0.0218 | 0.038 | +0.0899 | +0.1752 |
| [10,14) | 5187 | 0.0964 | +0.0198 | 0.034 | +0.0702 | +0.2097 |
| [14,20) | 3695 | 0.1016 | +0.0290 | 0.050 | +0.3047 | +0.2884 |
| [20,30) | 2199 | 0.1116 | +0.0422 | 0.073 | +0.5228 | +0.3440 |
| [30,80) | 1660 | 0.2873 | +0.2453 | 0.423 | +0.8766 | +0.6600 |

pooled sd(log vusd) 0.6249 ; pooled pass-through +0.5793
=> inside a band the two volatility measurements decouple (pass-through collapses toward 0),
   i.e. what is left varying inside a band is mostly instrument NOISE, not the latent level.

## C2 — IMPLANT a real within-band elasticity change and re-run c100b's own test

| case | pooled within-band diff | SE | z | Cochran Q | bands |z|>=2 | recovered / implanted |
|---|---|---|---|---|---|---|
| observed (c100b) | +0.0714 | 0.0436 | +1.64 | 6.82 | 1/6 | - |
| control: implant via log V_daily (same measurement as detection) | +0.3268 | 0.0437 | +7.48 | 6.69 | 3/6 | 0.99 |
| **implant via log ATR14 (independent measurement of the same latent)** | +0.2372 | 0.0615 | +3.86 | 5.33 | 1/6 | **0.64** |
| implant 2x via log ATR14 | +0.4272 | 0.0814 | +5.25 | 4.84 | 1/6 | 0.69 |

recovery fraction of a REAL within-band change of exactly S = +0.2572 : **64.5%**
=> an implanted 100%-within-band drift shows up in c100b's test as only +0.1658,
   against an observed +0.0714 (SE 0.0436). c100b's own prereg criterion ('>=4 bands with
   |z|<2') is satisfied by the implanted case too: 5/6 bands stay |z|<2 WHEN THE DRIFT IS
   100%% WITHIN-BAND BY CONSTRUCTION. The test cannot separate the two hypotheses it was
   pre-registered to separate.
   implied detectable within-band change (2.8 SE / recovery) = 0.189  vs  S = 0.257

## C3 — channel double-counting: decompose the FLOOR-STICK change the same way

stick IS 0.2946 -> OOS 0.2289  (delta -0.0657)   [c100d used 0.2939 -> 0.2289]

| band | w IS | w OOS | stick IS | stick OOS |
|---|---|---|---|---|
| [4,7) | 0.160 | 0.095 | 0.330 | 0.315 |
| [7,10) | 0.324 | 0.112 | 0.307 | 0.315 |
| [10,14) | 0.284 | 0.256 | 0.307 | 0.264 |
| [14,20) | 0.156 | 0.218 | 0.261 | 0.257 |
| [20,30) | 0.055 | 0.159 | 0.199 | 0.199 |
| [30,80) | 0.022 | 0.135 | 0.158 | 0.053 |

composition (band mix shift) = -0.0458 (70% of the stick change)
within-band stick change     = -0.0209 (32%)
=> the floor-relief channel is driven by the SAME band-weight shift that c100 calls the
   LEVEL channel. 'level 52.5%% + floor 15.7%%' are not two additive channels; the floor
   term is the part of the level shift that acts through the frozen USD constant.
   c100d's note ('the two channels are not orthogonal') understates this: the floor
   channel has almost no independent time variation at all.

## C4 — c100's placebo left 67% of pooled eta standing. Does it reproduce the DRIFT?

within-month shuffle of log ATR14 (instrument the headline uses):
  placebo eta IS +0.0650 (real +0.2047) | OOS +0.2947 (real +0.4239) | placebo S +0.2297 +- 0.0049 (real S +0.2192) -> **105% of the drift survives randomisation**
within-day shuffle of log ATR14 (instrument the headline uses):
  placebo eta IS +0.1202 (real +0.2047) | OOS +0.3485 (real +0.4239) | placebo S +0.2283 +- 0.0043 (real S +0.2192) -> **104% of the drift survives randomisation**

=> the drift is NOT purely a per-setup elasticity: a large share of it is reproduced when
   the setup-level pairing of x and y is destroyed and only the month/day-level
   co-movement of volatility and stop width remains. c100 fact (1) 'the band is real'
   survives as a description of the data, but its interpretation as a change in the
   SETUP-LEVEL elasticity is only partly supported.

elapsed 24.3 s