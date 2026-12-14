# c107a - P1: the STATE footprint of the sign dependence (gold M5)

rev = next bar has the opposite sign. 5x5 = |dp_t| quintile x Vbar[t] quintile (window-global cuts).
Inference unit = year (rf105 1-2). Weekend bars excluded to match the regression's base filter.

## IS 2010-2017  (pairs n=552,678, years 8)

| rev: size q \ state q | V1 | V2 | V3 | V4 | V5 | **row (size marg)** | **V5-V1** |
|---|---|---|---|---|---|---|---|
| Q1 | 0.5034 | 0.4998 | 0.4975 | 0.4984 | 0.4951 | **0.4994** | **-0.0082** |
| Q2 | 0.5157 | 0.5096 | 0.5167 | 0.5015 | 0.5031 | **0.5101** | **-0.0126** |
| Q3 | 0.5221 | 0.5239 | 0.5195 | 0.5138 | 0.5082 | **0.5181** | **-0.0139** |
| Q4 | 0.5416 | 0.5383 | 0.5303 | 0.5250 | 0.5123 | **0.5289** | **-0.0293** |
| Q5 | 0.5537 | 0.5594 | 0.5480 | 0.5491 | 0.5315 | **0.5444** | **-0.0222** |
| **col (state marg)** | **0.5230** | **0.5220** | **0.5216** | **0.5193** | **0.5152** | 0.5202 | **-0.0078** |

**P1: within-size state gradient (size quintile held fixed)** - annual inference

| size q | rev(V1) | rev(V5) | **grad = V5-V1** | annual mean | annual se | **t** | years with sign>0 |
|---|---|---|---|---|---|---|---|
| Q1 | 0.5034 | 0.4951 | **-0.0082** | -0.0049 | 0.0047 | **-1.04** | 3/7 |
| Q2 | 0.5157 | 0.5031 | **-0.0126** | -0.0043 | 0.0058 | **-0.74** | 3/7 |
| Q3 | 0.5221 | 0.5082 | **-0.0139** | -0.0141 | 0.0068 | **-2.06** | 1/7 |
| Q4 | 0.5416 | 0.5123 | **-0.0293** | -0.0297 | 0.0068 | **-4.36** | 0/7 |
| Q5 | 0.5537 | 0.5315 | **-0.0222** | -0.0195 | 0.0046 | **-4.26** | 1/7 |
| **marginal (all sizes)** | 0.5230 | 0.5152 | **-0.0078** | -0.0077 | 0.0034 | **-2.26** | 1/7 |

**reference - size gradient G (window-global cuts, not c105a's year-internal cuts)**: pooled +0.0450, annual +0.0482 se 0.0048 **t +10.08**, 8/8 years positive

**K-P1 check**: max |within-size state gradient| = 0.0293 (<0.005 ?) and signs uniform negative => K-P1 **does NOT fire**

## OOS 2018-2026H1  (pairs n=581,945, years 9)

| rev: size q \ state q | V1 | V2 | V3 | V4 | V5 | **row (size marg)** | **V5-V1** |
|---|---|---|---|---|---|---|---|
| Q1 | 0.5031 | 0.4988 | 0.5020 | 0.4990 | 0.4993 | **0.5009** | **-0.0038** |
| Q2 | 0.5155 | 0.5103 | 0.5078 | 0.5031 | 0.5096 | **0.5100** | **-0.0059** |
| Q3 | 0.5287 | 0.5200 | 0.5118 | 0.5176 | 0.5027 | **0.5173** | **-0.0260** |
| Q4 | 0.5244 | 0.5263 | 0.5210 | 0.5152 | 0.5056 | **0.5178** | **-0.0188** |
| Q5 | 0.5263 | 0.5319 | 0.5341 | 0.5243 | 0.5173 | **0.5228** | **-0.0091** |
| **col (state marg)** | **0.5161** | **0.5145** | **0.5141** | **0.5132** | **0.5111** | 0.5138 | **-0.0049** |

**P1: within-size state gradient (size quintile held fixed)** - annual inference

| size q | rev(V1) | rev(V5) | **grad = V5-V1** | annual mean | annual se | **t** | years with sign>0 |
|---|---|---|---|---|---|---|---|
| Q1 | 0.5031 | 0.4993 | **-0.0038** | +0.0158 | 0.0178 | **+0.89** | 3/6 |
| Q2 | 0.5155 | 0.5096 | **-0.0059** | -0.0038 | 0.0070 | **-0.55** | 2/6 |
| Q3 | 0.5287 | 0.5027 | **-0.0260** | -0.0008 | 0.0127 | **-0.06** | 2/6 |
| Q4 | 0.5244 | 0.5056 | **-0.0188** | +0.0022 | 0.0102 | **+0.21** | 3/6 |
| Q5 | 0.5263 | 0.5173 | **-0.0091** | +0.0042 | 0.0052 | **+0.80** | 5/7 |
| **marginal (all sizes)** | 0.5161 | 0.5111 | **-0.0049** | +0.0097 | 0.0049 | **+1.97** | 6/7 |

**reference - size gradient G (window-global cuts, not c105a's year-internal cuts)**: pooled +0.0219, annual +0.0326 se 0.0053 **t +6.16**, 9/9 years positive

**K-P1 check**: max |within-size state gradient| = 0.0260 (<0.005 ?) and signs uniform negative => K-P1 **does NOT fire**

total runtime 3.0s