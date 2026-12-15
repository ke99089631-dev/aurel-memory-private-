# rf110e -- K6 / K2b / the arithmetic   (post-processing only: NO npz, NO zeta, NO draws)

## K6. c110's headline gap, seed block by seed block (its own raw draws, RoM)

| c110 seed block | close(Q5;W3) | close(Q5;W4) | **gap** |
|---|---|---|---|
| block 1 (seed 1100001) | +23% | +64% | **+41pp** |
| block 2 (seed 1100002) | +40% | +93% | **+53pp** |
| block 3 (seed 1100003) | +5% | +65% | **+60pp** |
| **pooled 15 draws (c110's headline)** | +24% | +74% | **+50pp** |

**band of the gap over c110's 3 seed blocks = +41pp .. +60pp = width 19pp**
**K6 verdict: SURVIVED** (prereg: BROKEN if band >= 30pp; SURVIVED if < 20pp)

With 5 draws -- the draw count c105..c109 actually used -- the gap c110 would have reported is
one of +41pp, +53pp, +60pp depending only on which seed ran first.

## K2b. Bonferroni over the 15 pairs c110's own 6 windows make available

| window | close(Q5) | nominal 95% Fieller | **Bonferroni Fieller (alpha=0.05/15, z=2.713)** |
|---|---|---|---|
| IS 2010-2017 | +91% | [+81, +103] | [+77, +107] |
| OOS 2018-26H1 | +74% | [+64, +84] | [+61, +88] |
| W1 2010-2013 | +80% | [+65, +99] | [+60, +108] |
| W2 2014-2017 | +87% | [+76, +98] | [+72, +103] |
| W3 2018-2021 | +24% | [+1, +44] | [-12, +52] |
| W4 2022-26H1 | +74% | [+60, +89] | [+56, +96] |

pairs disjoint at nominal 95% = **5/15**;  under Bonferroni = **5/15**
**W3 vs W4 specifically: nominal disjoint, Bonferroni STILL disjoint**
**K2b verdict: SURVIVED** (prereg: BROKEN if the W3-W4 pair is not significant under Bonferroni)

Caveat against myself: the W3/W4 pair was nominated by rf109 1-5 before c110 ran, so it is
not purely a max-selection from these 15.  But rf109 1-5 itself came from splitting the OOS,
and rf110a shows the 2021 boundary beats it -- the selection happened one level up.

## K3'. the arithmetic of c110 1-4's "6/6 windows have Sigma >= 1.15"

c110's six windows are IS 2010-2017, OOS 2018-26H1, W1 2010-2013, W2 2014-2017,
W3 2018-2021, W4 2022-26H1.  **IS = W1 u W2 and OOS = W3 u W4 exactly**: the six windows
are four disjoint samples plus two unions of them.  A sign statement over them is a sign
statement over **n = 4**, not n = 6:  one-sided p = 2^-4 = **0.0625**, not 2^-6 = 0.0156.
**c110 1-4's 'super-additivity is universal' was never significant at 5% even on its own terms.**

Adding my 8 disjoint 2-year halves (rf110b): Sigma < 1.00 in **2/8** ['H6 2020-2021', 'H8 2024-26H1'];  normalised cut (rf110c): ['W3 2018-2021', 'H6 2020-2021']

## D. the denominator one level below c110's windows

c110b D1 concluded "every window has t_B >= 5.8, the mean denominator is far from zero
everywhere" -- from its own six windows.  One level down:

**B comes from the `all` arm (scramble every nonzero bar), so it is a property of the WINDOW
and does not depend on the quintile cut -- one B per year, two close(Q5) values.**

| year | **B = mean(zeta_all) - zeta_real** | close(Q5) within-window cut | close(Q5) normalised cut |
|---|---|---|---|
| Y2018 | +0.1371 | +84% | +72% |
| Y2019 | +0.1501 | +75% | +81% |
| Y2020 | -0.0302 | +153% | +169% |  **<- DENOMINATOR IS NEGATIVE: there is no gap to apportion**
| Y2021 | +0.0889 | +95% | +78% |
| Y2022 | +0.1212 | +81% | +111% |
| Y2023 | +0.0771 | +68% | +136% |
| Y2024 | +0.1651 | +113% | +112% |
| Y2025 | +0.0826 | +99% | +109% |
| Y2026 | +0.0715 | +87% | +117% |

**1 of 9 single-year windows have a NEGATIVE denominator** (sign-scrambling
LOWERS zeta rather than raising it).  `close` is defined as a share of a gap that, at this
granularity, is not always positive.  Every `close` number in c105..c110 is conditional on a
denominator sign that was only ever checked at the 4-year and 8-year granularity.

