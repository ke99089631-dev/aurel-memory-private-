# REFUTE c101 probe

frozen params in the path cache: {"MIN_SL_W": 3.0, "FEED_TOL": 0.1, "TRIG_SPREAD": 0.22, "MAX_HOLD": 288}
bars 1728576  2010-01-01 00:00 .. 2026-06-30 23:55   (full calendar grid would be 6002 days x 288)
bar spacing: unique steps [300, 86700, 173100, 345900] (counts [1728556, 17, 1, 1])

## 1 - reproduction of c101 sec.0
setups 19404  dropped 0  phi==1 share 0.9600
sd(log phi) 0.1958  sd(log ATR) 0.7252  rho +0.3031   [c101: 0.1958 / 0.7252 / +0.303]
  IS   n  8503  eta +0.2325  gamma -0.2601   [c101 gamma: IS -0.2601 OOS -0.4330 16y -0.3768]
  OOS  n 10901  eta +0.4150  gamma -0.4330   [c101 gamma: IS -0.2601 OOS -0.4330 16y -0.3768]
  16y  n 19404  eta +0.3481  gamma -0.3768   [c101 gamma: IS -0.2601 OOS -0.4330 16y -0.3768]

## 2 - LEFT CENSORING of the dependent variable at MIN_SL_W (c101 never checks this)

MIN_SL_W = 3.0000
risk quantiles (USD): 3.000 3.000 3.000 3.000 3.000 3.560 4.475 9.504 106.408
**share of setups exactly AT the floor (risk <= MIN_SL_W+1e-9) = 0.2574 (4994 / 19404)**
floored share by window: IS 0.2939 | OOS 0.2289 | REC 0.1393
floored share: phi==1 0.2563 (n 18627) | phi<1 0.2831 (n 777)
floored share by n_act bucket:
   n_act  1- 4  n   226  floored 0.1637  median risk 3.547  median ATR 0.206
   n_act  5- 8  n   183  floored 0.3224  median risk 3.270  median ATR 0.479
   n_act  9-12  n   251  floored 0.3108  median risk 3.237  median ATR 0.791
   n_act 13-13  n   117  floored 0.3932  median risk 3.142  median ATR 1.026
   n_act 14-14  n 18627  floored 0.2563  median risk 3.572  median ATR 1.315

## 3 - c101's weekday map  wd = ((ts//86400 + 4) %% 7), used as 'wd<=4 = Mon-Fri, 0=Mon'

  2026-12-07 (Mon)  true idx(0=Mon) 0   c101 wd 1   c101 keeps it as 'weekday'? YES
  2026-12-08 (Tue)  true idx(0=Mon) 1   c101 wd 2   c101 keeps it as 'weekday'? YES
  2026-12-09 (Wed)  true idx(0=Mon) 2   c101 wd 3   c101 keeps it as 'weekday'? YES
  2026-12-10 (Thu)  true idx(0=Mon) 3   c101 wd 4   c101 keeps it as 'weekday'? YES
  2026-12-11 (Fri)  true idx(0=Mon) 4   c101 wd 5   c101 keeps it as 'weekday'? no
  2026-12-12 (Sat)  true idx(0=Mon) 5   c101 wd 6   c101 keeps it as 'weekday'? no
  2026-12-13 (Sun)  true idx(0=Mon) 6   c101 wd 0   c101 keeps it as 'weekday'? YES

## 4 - is log(phi) a CALENDAR variable? (slot of day = 5-min bucket, 288 of them)

number of distinct slots used by setups: 288
**var(log phi) explained by slot-of-day fixed effects alone: R2 = 0.6545**
   (i.e. only 34.5% of the variation in log phi is day-specific given the clock slot)
   within the phi<1 subsample only: slot-FE R2 = 0.8023 (n 777, slots 55)

## 5 - phi288: what carries its variation?
sd(log phi288) = 0.5820 ; median phi288 = 0.9583
| true weekday | n | median phi288 | mean log phi288 |
|---|---|---|---|
| Mon | 4196 | 0.5382 | -0.8496 |
| Tue | 3853 | 0.9583 | -0.0594 |
| Wed | 3807 | 0.9583 | -0.0440 |
| Thu | 3842 | 0.9583 | -0.0386 |
| Fri | 3411 | 0.9583 | -0.0432 |
| Sat | 3 | 0.8715 | -0.1375 |
| Sun | 292 | 0.0538 | -2.9556 |
**var(log phi288) explained by day-of-week alone: R2 = 0.6483**

elapsed 2.3 s