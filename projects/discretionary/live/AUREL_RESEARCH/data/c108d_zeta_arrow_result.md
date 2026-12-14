# c108d - P6(b) decisive: does the zeta gap carry an arrow of time?  (year-local reversal)

Reversal applied WITHIN EACH CALENDAR YEAR: year composition, FE cells and base mask are
unchanged; only the ORDER of the increments inside the year is reversed.  Gamma(1) negates
under this operator, rev(h) is invariant under it -- so it is a genuine arrow-flip.
10 iid-sign null draws per arm, seed 1080004.

## 0. operator sanity check

| window | Gamma(1) real | Gamma(1) year-reversed | sum |
|---|---|---|---|
| IS <=2017 | -0.0377 | +0.0721 | +0.0343 |
| OOS >=2018 | -0.1563 | +0.3579 | +0.2016 |

(the year-reversed series is a PRICE path built from reversed increments, so its returns are
 r[n-i] on a different price level -- the negation is approximate, not exact, at 4 decimals.)

## 1. zeta, real vs year-reversed

| window | arm | REAL zeta | iid-sign null (sd) | **gap** | n |
|---|---|---|---|---|---|
| IS 2010-17 | real | +0.4797 | +0.5774 (0.0265) | **+0.0977** | 28,385 |
| IS 2010-17 | year-reversed | +0.5316 | +0.5964 (0.0068) | **+0.0648** | 25,775 |
| IS 2010-17 | year-reversed, price pinned | +0.5320 | +0.6004 (0.0070) | **+0.0683** | 28,385 |
| OOS 2018-26H1 | real | +0.4917 | +0.5658 (0.0151) | **+0.0741** | 30,303 |
| OOS 2018-26H1 | year-reversed | +0.4961 | +0.5508 (0.0083) | **+0.0547** | 24,733 |
| OOS 2018-26H1 | year-reversed, price pinned | +0.5021 | +0.5532 (0.0119) | **+0.0510** | 30,303 |

- **IS 2010-17**: gap real **+0.0977** vs year-reversed **+0.0648** -> difference +0.0330 (se 0.0086, z +3.8); share of the gap that is time-IRREVERSIBLE = **+34%**;  price-pinned arm +0.0683
- **OOS 2018-26H1**: gap real **+0.0741** vs year-reversed **+0.0547** -> difference +0.0194 (se 0.0055, z +3.6); share of the gap that is time-IRREVERSIBLE = **+26%**;  price-pinned arm +0.0510

runtime 32.1 s
