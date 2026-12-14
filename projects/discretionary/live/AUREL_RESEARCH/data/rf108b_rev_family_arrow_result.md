# rf108b - is the lane's rev FAMILY really blind to the arrow?  (attacks c108 T2 / T4)

Statistic = cycle104e lines 61-67 verbatim, generalised to horizon h.  Quintiles are cut inside
each year on the conditioning bar.  `fwd` conditions on the EARLIER bar (what c104e/c105 did);
`bwd` conditions on the LATER bar (= the identical statistic under pure time reversal T).

## 1. the UNCONDITIONAL member - c108 1-3 reproduced (this is an identity, not a finding)

| h | rev fwd (all years) | rev bwd (= under T) | max |diff| over years |
|---|---|---|---|
| 1 | 0.51682484 | 0.51682484 | 0.0e+00 |
| 2 | 0.50858108 | 0.50858108 | 0.0e+00 |
| 3 | 0.50660969 | 0.50660969 | 0.0e+00 |
| 4 | 0.50347798 | 0.50347798 | 0.0e+00 |
| 6 | 0.50126795 | 0.50126795 | 0.0e+00 |
| 12 | 0.49961416 | 0.49961416 | 0.0e+00 |

-> reproduced: the unconditional rev(h) cannot move under T **by construction** (it is a function
   of the unordered pair).  c108 1-3 is an algebraic identity and is **not** attacked here.

## 2. K-3 - the SIZE-CONDITIONED members (cycle105's headline statistic) under the same T

Paired by year: d_y = fwd_y - bwd_y.  t = mean(d)/se(d), se across years.  |t| > 2 breaks T4.

### 2.1  `rev`  (h = 1)

| window | years | cell | fwd (c104e) | bwd (under T) | **fwd - bwd** | se | **t** |
|---|---|---|---|---|---|---|---|
| IS 2010-17 | 8 | Q1 (smallest) | +0.5000 | +0.5103 | **-0.0103** | 0.0019 | **-5.3** |
| IS 2010-17 | 8 | Q2 | +0.5097 | +0.5240 | **-0.0143** | 0.0022 | **-6.6** |
| IS 2010-17 | 8 | Q3 | +0.5182 | +0.5290 | **-0.0108** | 0.0013 | **-8.0** |
| IS 2010-17 | 8 | Q4 | +0.5269 | +0.5310 | **-0.0040** | 0.0013 | **-3.0** |
| IS 2010-17 | 8 | Q5 (LARGEST) | +0.5468 | +0.5074 | **+0.0394** | 0.0023 | **+17.2** |
| IS 2010-17 | 8 | Q5-Q1 | +0.0468 | -0.0029 | **+0.0497** | 0.0035 | **+14.1** |
| OOS 2018-26H1 | 9 | Q1 (smallest) | +0.5008 | +0.5038 | -0.0030 | 0.0023 | -1.3 |
| OOS 2018-26H1 | 9 | Q2 | +0.5070 | +0.5114 | **-0.0044** | 0.0022 | **-2.0** |
| OOS 2018-26H1 | 9 | Q3 | +0.5128 | +0.5175 | -0.0048 | 0.0026 | -1.8 |
| OOS 2018-26H1 | 9 | Q4 | +0.5187 | +0.5247 | **-0.0060** | 0.0025 | **-2.4** |
| OOS 2018-26H1 | 9 | Q5 (LARGEST) | +0.5292 | +0.5111 | **+0.0181** | 0.0026 | **+7.0** |
| OOS 2018-26H1 | 9 | Q5-Q1 | +0.0284 | +0.0073 | **+0.0211** | 0.0037 | **+5.7** |
| ALL 2010-26H1 | 17 | Q1 (smallest) | +0.5004 | +0.5069 | **-0.0064** | 0.0017 | **-3.7** |
| ALL 2010-26H1 | 17 | Q2 | +0.5083 | +0.5173 | **-0.0091** | 0.0019 | **-4.7** |
| ALL 2010-26H1 | 17 | Q3 | +0.5153 | +0.5229 | **-0.0076** | 0.0017 | **-4.6** |
| ALL 2010-26H1 | 17 | Q4 | +0.5225 | +0.5276 | **-0.0051** | 0.0014 | **-3.5** |
| ALL 2010-26H1 | 17 | Q5 (LARGEST) | +0.5375 | +0.5094 | **+0.0281** | 0.0031 | **+8.9** |
| ALL 2010-26H1 | 17 | Q5-Q1 | +0.0371 | +0.0025 | **+0.0346** | 0.0044 | **+7.9** |

### 2.2  `ar`  (h = 1)

| window | years | cell | fwd (c104e) | bwd (under T) | **fwd - bwd** | se | **t** |
|---|---|---|---|---|---|---|---|
| IS 2010-17 | 8 | Q1 (smallest) | +0.0722 | -0.1503 | **+0.2225** | 0.0451 | **+4.9** |
| IS 2010-17 | 8 | Q2 | +0.0033 | -0.1470 | **+0.1503** | 0.0227 | **+6.6** |
| IS 2010-17 | 8 | Q3 | -0.0055 | -0.1336 | **+0.1281** | 0.0105 | **+12.2** |
| IS 2010-17 | 8 | Q4 | -0.0151 | -0.1137 | **+0.0985** | 0.0075 | **+13.1** |
| IS 2010-17 | 8 | Q5 (LARGEST) | -0.0159 | +0.0029 | **-0.0188** | 0.0010 | **-18.9** |
| IS 2010-17 | 8 | Q5-Q1 | -0.0881 | +0.1532 | **-0.2413** | 0.0448 | **-5.4** |
| OOS 2018-26H1 | 9 | Q1 (smallest) | -0.0010 | -0.0415 | +0.0406 | 0.0523 | +0.8 |
| OOS 2018-26H1 | 9 | Q2 | -0.0223 | -0.0758 | **+0.0535** | 0.0162 | **+3.3** |
| OOS 2018-26H1 | 9 | Q3 | -0.0166 | -0.0681 | **+0.0515** | 0.0114 | **+4.5** |
| OOS 2018-26H1 | 9 | Q4 | -0.0184 | -0.0681 | **+0.0498** | 0.0041 | **+12.2** |
| OOS 2018-26H1 | 9 | Q5 (LARGEST) | -0.0159 | -0.0058 | **-0.0101** | 0.0011 | **-9.0** |
| OOS 2018-26H1 | 9 | Q5-Q1 | -0.0149 | +0.0357 | -0.0506 | 0.0522 | -1.0 |
| ALL 2010-26H1 | 17 | Q1 (smallest) | +0.0334 | -0.0927 | **+0.1262** | 0.0407 | **+3.1** |
| ALL 2010-26H1 | 17 | Q2 | -0.0102 | -0.1093 | **+0.0991** | 0.0179 | **+5.5** |
| ALL 2010-26H1 | 17 | Q3 | -0.0114 | -0.0989 | **+0.0876** | 0.0122 | **+7.2** |
| ALL 2010-26H1 | 17 | Q4 | -0.0168 | -0.0896 | **+0.0727** | 0.0073 | **+10.0** |
| ALL 2010-26H1 | 17 | Q5 (LARGEST) | -0.0159 | -0.0017 | **-0.0142** | 0.0013 | **-10.8** |
| ALL 2010-26H1 | 17 | Q5-Q1 | -0.0494 | +0.0910 | **-0.1404** | 0.0412 | **-3.4** |

## 3. self-check - `bwd` recomputed with c108c's own operator (r_T + mirrored masks)

| window | cell | bwd (this script) | same via c108c's r_T | |diff| |
|---|---|---|---|---|
| IS 2010-17 | Q1 | 0.510308 | 0.510308 | 0.0e+00 |
| IS 2010-17 | Q5 | 0.507427 | 0.507427 | 0.0e+00 |
| OOS 2018-26H1 | Q1 | 0.503779 | 0.503779 | 0.0e+00 |
| OOS 2018-26H1 | Q5 | 0.511095 | 0.511095 | 0.0e+00 |

## 4. Gamma(1) is itself a member of this family (exact decomposition, not an analogy)

With (x, xn) = (r_t-1, r_t):  Gamma*sigma^3 = E[xn^2 * x] - E[x^2 * xn]
  = E[xn^2] * (size-weighted mean of the EARLIER return, weight = later size^2)
  - E[x^2]  * (size-weighted mean of the LATER   return, weight = earlier size^2)
i.e. exactly the fwd/bwd asymmetry of a magnitude-weighted signed statistic.

| window | Gamma(1) direct | via the decomposition | |diff| |
|---|---|---|---|
| IS 2010-17 | -0.037737 | -0.037737 | 0.0e+00 |
| OOS 2018-26H1 | -0.156313 | -0.156313 | 0.0e+00 |

runtime 12.8 s
