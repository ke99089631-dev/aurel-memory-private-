# rf108a - breaking cycle108 1-4: is the 26-34% an ARROW, or the operator's side effects?

Pre-registered in `data/rf108_prereg.md` before any number existed.  Engine copied verbatim from
`c108d_zeta_arrow.py` (STEP 17, LW 274, GAPB 15); NDRAW 20 (c108d used 10), paired day-block bootstrap 400 reps, seed 1080104.

## 0. operator check - does the placebo keep the arrow?  (K-2 is void if it does not)

| arm | Gamma(1) IS | Gamma(1) OOS | hour-of-day label preserved | arrow |
|---|---|---|---|---|
| real | -0.0377 | -0.1563 | 100.0% | intact |
| year-reversed | +0.0721 | +0.3579 | nan% | FLIPPED |
| shift_day (+61d, hours KEPT) | +0.0493 | -0.4070 | 100.0% | intact |
| shift_half (+61d12h, hours OFF) | -0.0064 | -0.1736 | 0.0% | intact |

## K-4 - the sample leak (diagnostic, not a break condition)

| arm | base n | finite V & V>0 | PHI>0 | price>0 | wkf<=0 |
|---|---|---|---|---|---|
| real | 58,688 | 87,921 | 87,921 | 101,664 | 58,781 |
| year-reversed | 50,508 | 87,919 | 87,919 | 101,664 | 58,781 |
| shift_day (+61d, hours KEPT) | 46,020 | 87,950 | 87,950 | 101,664 | 58,781 |
| shift_half (+61d12h, hours OFF) | 50,020 | 87,951 | 87,951 | 101,664 | 58,781 |

## 1. zeta per arm  (20 iid-sign null draws; **se(zeta)** = day-clustered delta method)

| window | arm | REAL zeta | **se(zeta)** | iid-sign null (sd) | gap | n |
|---|---|---|---|---|---|---|
| IS 2010-17 | real | +0.4797 | **0.0232** | +0.5843 (0.0255) | **+0.1046** | 28,385 |
| IS 2010-17 | year-reversed | +0.5316 | **0.0096** | +0.6045 (0.0067) | **+0.0729** | 25,775 |
| IS 2010-17 | shift_day (+61d, hours KEPT) | +0.5574 | **0.0078** | +0.6039 (0.0053) | **+0.0465** | 23,670 |
| IS 2010-17 | shift_half (+61d12h, hours OFF) | +0.5466 | **0.0084** | +0.6071 (0.0056) | **+0.0606** | 25,056 |
| OOS 2018-26H1 | real | +0.4917 | **0.0214** | +0.5728 (0.0228) | **+0.0811** | 30,303 |
| OOS 2018-26H1 | year-reversed | +0.4961 | **0.0085** | +0.5530 (0.0141) | **+0.0568** | 24,733 |
| OOS 2018-26H1 | shift_day (+61d, hours KEPT) | +0.5316 | **0.0088** | +0.5786 (0.0088) | **+0.0470** | 22,350 |
| OOS 2018-26H1 | shift_half (+61d12h, hours OFF) | +0.5229 | **0.0106** | +0.5850 (0.0145) | **+0.0621** | 24,964 |
| IS 2010-17 | year-reversed, price pinned | +0.5320 | **0.0095** | +0.6047 (0.0065) | **+0.0727** | 28,385 |
| OOS 2018-26H1 | year-reversed, price pinned | +0.5021 | **0.0083** | +0.5547 (0.0143) | **+0.0526** | 30,303 |

## 2. K-1 - the z that c108d would have reported with the error of REAL zeta included

`dz = (null_a - null_b) - (zeta_a - zeta_b)`.  c108d's se covers only the first bracket.
Paired day-block bootstrap (400 reps, days resampled jointly so the arms stay correlated)
gives the se of the second bracket, which carries most of dz.

| window | arm | dz | c108d se (null only) | se(zeta_a-zeta_b) boot | **full se** | c108d z | **honest z** |
|---|---|---|---|---|---|---|---|
| IS 2010-17 | year-reversed | +0.0317 | 0.0059 | 0.0264 | **0.0271** | +5.4 | **+1.2** |
| IS 2010-17 | shift_day (+61d, hours KEPT) | +0.0581 | 0.0058 | 0.0249 | **0.0255** | +10.0 | **+2.3** |
| IS 2010-17 | shift_half (+61d12h, hours OFF) | +0.0440 | 0.0058 | 0.0256 | **0.0263** | +7.6 | **+1.7** |
| OOS 2018-26H1 | year-reversed | +0.0243 | 0.0060 | 0.0236 | **0.0243** | +4.1 | **+1.0** |
| OOS 2018-26H1 | shift_day (+61d, hours KEPT) | +0.0341 | 0.0055 | 0.0230 | **0.0236** | +6.3 | **+1.4** |
| OOS 2018-26H1 | shift_half (+61d12h, hours OFF) | +0.0190 | 0.0060 | 0.0250 | **0.0257** | +3.1 | **+0.7** |

## 3. K-2 - arrow-preserving placebo vs the reversal

| window | reversal gap-loss | shift_day | shift_half | placebo mean / reversal | pre-fixed verdict |
|---|---|---|---|---|---|
| IS 2010-17 | +0.0317 (+30%) | +0.0581 | +0.0440 | **+161%** | **BROKEN (>=50%)** |
| OOS 2018-26H1 | +0.0243 (+30%) | +0.0341 | +0.0190 | **+109%** | **BROKEN (>=50%)** |

runtime 141.6 s
