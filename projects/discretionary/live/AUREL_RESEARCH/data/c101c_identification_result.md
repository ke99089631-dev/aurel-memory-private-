# c101c - where is gamma identified, and is the index activity drift a feed defect?

## A - gamma with the post-break hours removed (the strongest counter-argument, in code)

87% of the phi<1 setups sit in JST 6-9 = UTC 21-24 = the daily feed/exchange break window.
If 'activity time' is separable from 'post-break', gamma must survive their removal.

| sample | n | n(phi<1) | sd(log phi) | gamma | boot se | 95% CI |
|---|---|---|---|---|---|---|
| all hours | 19404 | 777 | 0.1958 | -0.3768 | 0.0157 | [-0.4068, -0.3488] |
| drop JST 7 | 18955 | 384 | 0.1182 | -0.3909 | 0.0209 | [-0.4300, -0.3520] |
| drop JST 7-8 | 18331 | 105 | 0.0376 | -0.4667 | 0.0899 | [-0.5188, -0.1312] |
| drop JST 6-9 (whole break vicinity) | 17431 | 19 | 0.0143 | -0.2816 | 0.1939 | [-0.3647, +0.4582] |

concentration: share of total (log phi)^2 carried by JST 6-9 = 0.995

## B - is the US500/US100 activity drift (0.19 in 2012 -> 0.65 in 2021+) a feed defect?

restricted to US cash hours (UTC 14-20) on weekdays, so sessions cannot explain it.

| market | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XAU | 0.80 | 0.79 | 0.78 | 0.77 | 0.77 | 0.78 | 0.78 | 0.77 | 0.77 | 0.77 | 0.78 | 0.78 | 0.78 | 0.77 | 0.78 | 0.78 | 0.78 |
| US500 | - | - | 0.65 | 0.68 | 0.73 | 0.72 | 0.71 | 0.67 | 0.69 | 0.68 | 0.73 | 0.73 | 0.72 | 0.72 | 0.72 | 0.72 | 0.72 |
| US100 | - | - | 0.64 | 0.67 | 0.73 | 0.73 | 0.71 | 0.70 | 0.71 | 0.72 | 0.73 | 0.73 | 0.73 | 0.72 | 0.72 | 0.72 | 0.73 |

| market | bars in US cash hours per year (sanity: is the grid itself filled?) |
|---|---|
| XAU | 2010:21840 2011:21840 2012:22008 2013:20748 2014:21924 2015:21924 2016:21840 2017:21924 2018:21924 2019:21924 2020:22008 2021:21840 2022:21840 2023:21840 2024:22008 2025:21756 2026:10836 |
| US500 | 2012:22008 2013:21924 2014:21168 2015:21924 2016:21840 2017:21924 2018:21924 2019:21924 2020:16212 2021:21336 2022:20832 2023:21924 2024:22008 2025:21924 2026:9576 |
| US100 | 2012:22008 2013:21924 2014:21924 2015:21924 2016:21336 2017:21924 2018:21924 2019:21924 2020:22008 2021:21840 2022:21672 2023:21924 2024:22008 2025:21924 2026:10836 |

elapsed 11.7 s