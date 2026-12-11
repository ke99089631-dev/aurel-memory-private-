# c103c - is the wall's volatility sub-elasticity just the 3.0 price-unit floor?

## Z1/Z2. floor share and FE gap, by year

| year | n | median price | floor-pinned share | median risk/price (bp) | e[risk] FE | e[span_px] FE | **gap** |
|---|---|---|---|---|---|---|---|
| 2010 | 1,079 | 1,209 | **0.269** | 28.2 | +0.198 | +0.718 | **+0.520** |
| 2011 | 1,388 | 1,598 | **0.262** | 23.4 | +0.370 | +0.891 | **+0.521** |
| 2012 | 1,228 | 1,659 | **0.299** | 20.5 | +0.279 | +0.611 | **+0.332** |
| 2013 | 1,158 | 1,373 | **0.288** | 24.8 | +0.247 | +0.646 | **+0.399** |
| 2014 | 904 | 1,266 | **0.321** | 26.0 | +0.221 | +0.633 | **+0.412** |
| 2015 | 911 | 1,168 | **0.324** | 28.6 | +0.157 | +0.604 | **+0.447** |
| 2016 | 1,083 | 1,255 | **0.302** | 27.2 | +0.209 | +0.750 | **+0.542** |
| 2017 | 742 | 1,259 | **0.313** | 25.9 | +0.136 | +0.552 | **+0.417** |
| 2018 | 781 | 1,285 | **0.301** | 25.6 | +0.139 | +0.566 | **+0.427** |
| 2019 | 893 | 1,439 | **0.282** | 23.8 | +0.143 | +0.722 | **+0.580** |
| 2020 | 1,515 | 1,776 | **0.269** | 20.8 | +0.380 | +0.762 | **+0.382** |
| 2021 | 1,240 | 1,793 | **0.274** | 19.5 | +0.275 | +0.621 | **+0.346** |
| 2022 | 1,335 | 1,808 | **0.272** | 19.9 | +0.317 | +0.660 | **+0.343** |
| 2023 | 1,123 | 1,947 | **0.298** | 18.1 | +0.321 | +0.640 | **+0.319** |
| 2024 | 1,426 | 2,390 | **0.242** | 15.9 | +0.351 | +0.703 | **+0.352** |
| 2025 | 1,698 | 3,352 | **0.114** | 14.9 | +0.646 | +0.770 | **+0.124** |
| 2026 | 874 | 4,689 | **0.018** | 21.0 | +0.836 | +0.860 | **+0.024** |

- **Spearman rho(floor share, gap) over 17 years = +0.407 (p = 0.1051)**; Pearson +0.804 (p = 0.0001). Z2 pass bar was rho >= +0.50.
- floor share vs 1/price: Spearman rho = +0.735 (Z1)

## Z3. the decisive cut: fit the FE gap where the floor binds least

- lowest-third floor-share years: [2011, 2020, 2024, 2025, 2026]  (shares [0.262, 0.269, 0.242, 0.114, 0.018])
- highest-third floor-share years: [2014, 2015, 2016, 2017, 2018] (shares [0.321, 0.324, 0.302, 0.313, 0.301])

| subsample | n | floor share | e[risk] FE | e[span_px] FE | **gap** | 95% CI of gap |
|---|---|---|---|---|---|---|
| lowest-third floor years | 6,901 | 0.192 | +0.511 | +0.799 | **+0.288** | [+0.263,+0.321] |
| highest-third floor years | 4,421 | 0.312 | +0.180 | +0.640 | **+0.460** | [+0.414,+0.508] |
| uncensored rows only (risk > 3.0, all years) | 14,393 | 0.000 | +0.393 | +0.728 | **+0.335** | [+0.308,+0.357] |
| rows with risk/price > 10bp | 19,033 | 0.253 | +0.344 | +0.717 | **+0.374** | [+0.348,+0.394] |

## Z4. counter-check: price tercile (the floor's exposure) vs calendar

| cut | n | median price | floor share | e[risk] FE | **gap** | 95% CI |
|---|---|---|---|---|---|---|
| price tercile 1 (lowest) | 6,460 | 1,252 | 0.304 | +0.190 | **+0.456** | [+0.422,+0.490] |
| price tercile 2 | 6,459 | 1,672 | 0.281 | +0.303 | **+0.415** | [+0.385,+0.452] |
| price tercile 3 (highest) | 6,459 | 2,412 | 0.187 | +0.543 | **+0.205** | [+0.174,+0.243] |

## Grading of Z1-Z4

- HIT   Z1 floor share tracks 1/price
- MISS  Z2 Spearman(floor share, gap) >= +0.50
- MISS  Z3 gap <= +0.10 in lowest-floor years
- HIT   Z4 gap falls monotonically across price terciles

**c103c hit rate = 2/4**

runtime 5.6s