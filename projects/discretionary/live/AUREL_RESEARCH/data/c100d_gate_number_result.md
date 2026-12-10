# c100d — the measurement-invariant gate number, and what the 0.2-0.6 band was made of

cache n = 19404 (fresh ATR14) ; live n = 609 (2026-09-15..2026-12-10)

## A — why an ELASTICITY is not transportable, and what is

An elasticity eta = d log relw / d log V depends on the instrument V only through its
own log-dispersion once you ask the gate question ('what does a +1 sd move of my
volatility predictor do to the stop width?'). The transportable quantity is
    G = eta * sd(log V)  =  d log relw per 1 sd of log V   [dimensionless, per-sd]

| sample | instrument | n | eta (relw, price ctrl) | sd(log V) | G = eta*sd | 95% CI on G |
|---|---|---|---|---|---|---|
| cache 2010-17 | ATR14 | 8503 | +0.1982 | 0.5665 | **+0.1123** | [+0.1028, +0.1229] |
| cache 2018-26 | ATR14 | 10901 | +0.3459 | 0.7778 | **+0.2691** | [+0.2455, +0.2927] |
| cache 2024+ | ATR14 | 4005 | +0.5355 | 0.7504 | **+0.4018** | [+0.3610, +0.4431] |
| cache ALL 16y | ATR14 | 19404 | +0.2936 | 0.7252 | **+0.2129** | [+0.1977, +0.2304] |
| cache in live ATR band | ATR14 | 7962 | +0.6605 | 0.4932 | **+0.3257** | [+0.3025, +0.3500] |
| **LIVE (floorless)** | ATR14 | 609 | +0.5068 | 0.3897 | **+0.1975** | [+0.1143, +0.2763] |
| LIVE, no price ctrl | ATR14 | 609 | +0.6313 | 0.3897 | **+0.2460** | [+0.1589, +0.3359] |
| cache ALL 16y | daily vol_usd | 19337 | +0.2197 | 0.6249 | **+0.1373** | [+0.1193, +0.1563] |
| cache 2024+ | daily vol_usd | 4005 | +0.3770 | 0.6381 | **+0.2406** | [+0.1909, +0.2943] |

sd(log ATR14): live 0.3897 vs cache 2024+ 0.7504 vs cache 16y 0.7252
=> the live window is only 3 months, so its instrument disperses ~half as much as the
   cache's 16 years. The ELASTICITIES agree; the per-sd responses G must not be compared
   across windows of different length without saying so.

CAVEAT (live price control): log price has sd 0.0576 over the live window (3 months) vs 0.3718
  -> the live b2(price) = -2.97 in c100c is a collinear artefact of a 3-month price range,
     not a measurement. Both the price-controlled and uncontrolled live rows are printed.

## B — accounting: what was the 0.2 -> 0.6 band actually made of?

S (OOS - IS) = +0.2192 ; S_rec (2024+ - IS) = +0.3901  [ATR14 instrument]

channel 1 LEVEL (curvature eta2 = +0.15471, convex): local eta at median ATR
  IS 1.07 USD -> +0.2530 | OOS 1.54 USD -> +0.3680 | 2024+ 2.68 USD -> +0.5381
  level-only prediction: OOS +0.1150 (52.5% of S) | 2024+ +0.2850 (73.1% of S_rec)

channel 2 FLOOR RELIEF (calibrated forward on the live family, which has no floor):
  live eta +0.5894 -> imposing the 3.0 USD floor +0.4334  (cost -0.1560 at stick 0.296)
  => d eta / d stick = -0.5279 per unit stick share
  cache stick: IS 0.2939 -> OOS 0.2289 (-0.0650) -> 2024+ 0.1393 (-0.1546)
  floor-relief prediction: OOS +0.0343 (15.7% of S) | 2024+ +0.0816 (20.9% of S_rec)

| channel | OOS-IS | share of S | 2024+ - IS | share of S_rec |
|---|---|---|---|---|
| 1 level (curvature) | +0.1150 | 52.5% | +0.2850 | 73.1% |
| 2 floor relief | +0.0343 | 15.7% | +0.0816 | 20.9% |
| residual (unexplained) | +0.0698 | 31.9% | +0.0234 | 6.0% |
| **total S** | +0.2192 | 100% | +0.3901 | 100% |

(the two channels are not orthogonal - the floor binds more at low ATR - so these shares
 are an attribution, not a variance decomposition. Both are signed the same way, so the
 residual is the honest remainder.)

## C — the corrected reading of the c99 gate

c99 wrote: '+-1sd RSJ -> implied relative stop width IS +0.11~+0.32%% / OOS -0.26~-0.77%%',
using the c37 band eta in [0.2, 0.6], and concluded 'eta 0.2 => CLOSED, eta 0.6 => UNDECIDABLE'.

The eta that belongs in that conversion is the one at the engine's OPERATING POINT
(floorless, current ATR level) = **+0.5068** [+0.3016, +0.7289] (live, price-controlled),
not the 16-year pooled +0.2936 and certainly not the 2010-2017 low-ATR floored +0.1982.

  c99 IS cell rescaled from eta 0.2 to eta 0.507: 0.279% .. 0.811%
  c99 OOS cell rescaled from eta 0.2 to eta 0.507: -0.659% .. -1.951%

c99's own MDE for that cell was 0.36-1.07%% (IS) / 0.52-1.57%% (OOS). Rescaled effects stay
INSIDE the MDE band => the correct word for the c99 gate is **UNDECIDABLE**, not 'closed'.
This is exactly what REFUTE c99 §6 demanded (never write 'closed' when the MDE covers the gate).

elapsed 35.2 s