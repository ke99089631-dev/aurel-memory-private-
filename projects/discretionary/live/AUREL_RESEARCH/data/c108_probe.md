# c108 probe - nuisance diagnostics (NO test statistic printed)

Grid/dow convention taken verbatim from c105a: dow = ((ts//86400 + 4) %% 7), weekday = 1..5.
Pair (t-k, t) is usable iff: both bars weekday, same UTC day, ts[t]-ts[t-k] == 300*k,
and both closes finite & > 0.  (flat bars are KEPT in the main spec: they contribute exactly 0)

## XAU
- bars 1,728,576 | 2010-01-01 .. 2026-06-30
- ts diff histogram (top3, seconds:count): 300:1,728,556, 86700:17, 345900:1
- weekday bars 1,234,368 (71.41%) | flat (|r|==0) among weekday+finite: 7.05%
- UTC session-days with >=50 weekday bars: 4,286

## US500
- bars 1,481,760 | 2012-01-01 .. 2026-06-09
- ts diff histogram (top3, seconds:count): 300:1,481,735, 86700:16, 1037100:2
- weekday bars 1,056,960 (71.33%) | flat (|r|==0) among weekday+finite: 25.74%
- UTC session-days with >=50 weekday bars: 3,670

## US100
- bars 1,521,504 | 2012-01-01 .. 2026-06-30
- ts diff histogram (top3, seconds:count): 300:1,521,495, 86700:6, 259500:2
- weekday bars 1,086,048 (71.38%) | flat (|r|==0) among weekday+finite: 23.99%
- UTC session-days with >=50 weekday bars: 3,771

## usable pair counts per lag (whole sample, weekday & same-UTC-day & contiguous)

| market | k=1 | k=2 | k=3 | k=6 | k=12 | days used (k=1) |
|---|---|---|---|---|---|---|
| XAU | 1,230,081 | 1,225,795 | 1,221,509 | 1,208,651 | 1,182,935 | 4,286 |
| US500 | 1,053,290 | 1,049,620 | 1,045,950 | 1,034,940 | 1,012,920 | 3,670 |
| US100 | 1,082,277 | 1,078,506 | 1,074,735 | 1,063,422 | 1,040,796 | 3,771 |

## per-year sigma of 5-min log return (bp) and usable k=1 pairs  [scale nuisance only]

| market | year | sigma_bp | pairs k=1 | days |
|---|---|---|---|---|
| XAU | 2010 | 5.999 | 74,906 | 261 |
| XAU | 2011 | 7.559 | 74,620 | 260 |
| XAU | 2012 | 5.349 | 74,907 | 261 |
| XAU | 2013 | 7.065 | 71,176 | 248 |
| XAU | 2014 | 5.121 | 74,907 | 261 |
| XAU | 2015 | 5.260 | 74,907 | 261 |
| XAU | 2016 | 5.707 | 74,907 | 261 |
| XAU | 2017 | 3.764 | 74,620 | 260 |
| XAU | 2018 | 3.618 | 74,907 | 261 |
| XAU | 2019 | 4.265 | 74,907 | 261 |
| XAU | 2020 | 7.373 | 75,194 | 262 |
| XAU | 2021 | 5.117 | 74,907 | 261 |
| XAU | 2022 | 5.551 | 74,620 | 260 |
| XAU | 2023 | 4.593 | 74,333 | 259 |
| XAU | 2024 | 5.092 | 75,194 | 262 |
| XAU | 2025 | 6.564 | 74,046 | 258 |
| XAU | 2026 | 11.995 | 37,023 | 129 |
| US500 | 2012 | 7.004 | 74,907 | 261 |
| US500 | 2013 | 3.931 | 74,907 | 261 |
| US500 | 2014 | 4.215 | 72,324 | 252 |
| US500 | 2015 | 5.677 | 74,907 | 261 |
| US500 | 2016 | 5.611 | 74,907 | 261 |
| US500 | 2017 | 2.584 | 74,620 | 260 |
| US500 | 2018 | 6.165 | 74,907 | 261 |
| US500 | 2019 | 4.535 | 74,907 | 261 |
| US500 | 2020 | 13.183 | 55,678 | 194 |
| US500 | 2021 | 4.809 | 73,185 | 255 |
| US500 | 2022 | 8.835 | 70,889 | 247 |
| US500 | 2023 | 4.819 | 74,620 | 260 |
| US500 | 2024 | 4.387 | 75,194 | 262 |
| US500 | 2025 | 6.822 | 74,907 | 261 |
| US500 | 2026 | 5.558 | 32,431 | 113 |
| US100 | 2012 | 6.649 | 74,907 | 261 |
| US100 | 2013 | 4.450 | 74,907 | 261 |
| US100 | 2014 | 5.034 | 74,907 | 261 |
| US100 | 2015 | 6.570 | 74,907 | 261 |
| US100 | 2016 | 6.319 | 72,324 | 252 |
| US100 | 2017 | 3.661 | 74,620 | 260 |
| US100 | 2018 | 7.930 | 74,907 | 261 |
| US100 | 2019 | 5.756 | 74,907 | 261 |
| US100 | 2020 | 12.694 | 75,194 | 262 |
| US100 | 2021 | 6.664 | 74,907 | 261 |
| US100 | 2022 | 11.406 | 74,046 | 258 |
| US100 | 2023 | 6.533 | 74,620 | 260 |
| US100 | 2024 | 6.230 | 75,194 | 262 |
| US100 | 2025 | 8.323 | 74,907 | 261 |
| US100 | 2026 | 7.618 | 37,023 | 129 |

## budget: one full XAU per-day sufficient-statistic pass over 5 lags = 0.82 s
total probe 4.0 s
