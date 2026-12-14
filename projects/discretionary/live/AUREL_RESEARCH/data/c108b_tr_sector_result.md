# c108b - P6: is the zeta / rev(h) programme confined to the time-reversal SYMMETRIC sector?

XAU M5 npz, 1,728,576 bars. MIRROR = close[::-1] with dow/yr/day mirrored identically.

## A1 - rev(h): sign-disagreement rate at horizon h, real vs mirror

| window | h | rev real | rev mirror | |diff| |
|---|---|---|---|---|
| IS <=2017 | 1 | 0.520303 | 0.520287 | 1.60e-05 |
| IS <=2017 | 2 | 0.511223 | 0.511221 | 1.73e-06 |
| IS <=2017 | 3 | 0.509792 | 0.509818 | 2.63e-05 |
| IS <=2017 | 4 | 0.503589 | 0.503613 | 2.36e-05 |
| IS <=2017 | 6 | 0.501295 | 0.501288 | 7.30e-06 |
| IS <=2017 | 12 | 0.499960 | 0.499993 | 3.26e-05 |
| IS <=2017 | 24 | 0.500275 | 0.500294 | 2.00e-05 |
| IS <=2017 | 48 | 0.500168 | 0.500147 | 2.10e-05 |
| OOS >=2018 | 1 | 0.513794 | 0.513804 | 9.41e-06 |
| OOS >=2018 | 2 | 0.505764 | 0.505780 | 1.64e-05 |
| OOS >=2018 | 3 | 0.503891 | 0.503896 | 5.53e-06 |
| OOS >=2018 | 4 | 0.503434 | 0.503445 | 1.04e-05 |
| OOS >=2018 | 6 | 0.501123 | 0.501100 | 2.28e-05 |
| OOS >=2018 | 12 | 0.499227 | 0.499220 | 6.87e-06 |
| OOS >=2018 | 24 | 0.498827 | 0.498826 | 9.22e-07 |
| OOS >=2018 | 48 | 0.499276 | 0.499286 | 1.05e-05 |

- **max |diff| over 16 cells = 3.26e-05**  (pre-registered P6(a) threshold 1e-6 -> **FAIL**)

## A2 - Gamma(1) real vs mirror (estimator self-check: must be the exact negation)

| window | Gamma real | Gamma mirror | sum (must be ~0) |
|---|---|---|---|
| IS <=2017 | -0.037737 | -0.059599 | -9.73e-02 |
| OOS >=2018 | -0.156313 | -0.151755 | -3.08e-01 |

(the tiny residual is only the UTC-day boundary: mirroring moves which pair sits across midnight)

## A3 - zeta (c107c engine, verbatim): REAL, iid-sign null, and the gap - real vs mirror

| window | | REAL zeta | iid-sign null | **gap** | n windows |
|---|---|---|---|---|---|
| IS 2010-17 | real | +0.4797 | +0.5779 (sd 0.0186) | **+0.0982** | 28,385 |
| IS 2010-17 | mirror | +0.4619 | +0.5974 (sd 0.0171) | **+0.1356** | 28,382 |
| OOS 2018-26H1 | real | +0.4917 | +0.5638 (sd 0.0208) | **+0.0720** | 30,303 |
| OOS 2018-26H1 | mirror | +0.4726 | +0.5613 (sd 0.0204) | **+0.0887** | 30,303 |

- |REAL zeta real - mirror|: IS 0.0178 / OOS 0.0192
- |gap real - gap mirror|:   IS 0.0374 / OOS 0.0167
- pre-registered P6(b) threshold 0.005 -> **FAIL**

## B - robustness of the one surviving cell: XAU OOS Gamma(1)

| spec | mean Gamma(1) | se | t | neg yrs | yrs |
|---|---|---|---|---|---|
| all OOS 2018-26H1 | -0.1563 | 0.0500 | -3.13 | 8/9 | 9 |
| drop 2020 (COVID) | -0.1407 | 0.0538 | -2.61 | 7/8 | 8 |
| drop 2026H1 | -0.1320 | 0.0496 | -2.66 | 7/8 | 8 |
| drop 2020 & 2026H1 | -0.1107 | 0.0516 | -2.14 | 6/7 | 7 |
| **day-sigma standardised** | +nan | nan | +nan | 0/9 | 9 |

- pooled OOS Gamma(1) = **-0.3039**, day-block bootstrap (2000, 2,213 days) se 0.1083, 90% CI [-0.4941, -0.1443], share of draws >= 0: 0.000
- concentration: top 1% of days by |A_d-B_d| (22 days) carry **59.2%** of the total; top 5% carry 83.8%

runtime 14.1 s
