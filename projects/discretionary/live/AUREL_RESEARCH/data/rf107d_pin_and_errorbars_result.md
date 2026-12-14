# rf107d - pinning the surviving cell + the error bars c107d never printed

OOS 2018-2026H1, seed 7010704, 6 draws per cell. iid null +0.5790, REAL +0.4917, required displacement 0.0873.

## 1. Is cycle107 §5's mechanism ('f が小さくても大きく動く') true? - the f-curve

Block-balanced B=32 inside the lowest-Vbar fraction f of days, iid outside.

| f (days) | share of bars | zeta (mean of 6) | draw sd | displacement | **% of gap** | % of gap per unit f |
|---|---|---|---|---|---|---|
| 0.1 | 0.047 | +0.5663 | 0.0333 | +0.0127 | **15%** | 145 |
| 0.2 | 0.098 | +0.5569 | 0.0275 | +0.0221 | **25%** | 127 |
| 0.3 | 0.148 | +0.5298 | 0.0183 | +0.0492 | **56%** | 188 |
| 0.4 | 0.199 | +0.5083 | 0.0117 | +0.0707 | **81%** | 203 |
| 0.5 | 0.250 | +0.4776 | 0.0105 | +0.1014 | **116%** | 232 |
| 0.7 | 0.352 | +0.4798 | 0.0204 | +0.0992 | **114%** | 162 |
| 0.9 | 0.454 | +0.4798 | 0.0118 | +0.0992 | **114%** | 126 |

- displacement at f=0.1 is **15%** of the gap; at f=0.5 **116%**; at f=0.9 **114%**.
- §5's mechanism requires the curve to be **concave** (small f already buys most of the effect). f=0.1 buys 13% of what f=0.5 buys => the curve is **CONVEX - the mechanism as stated is false**.
[22.4s]

## 2. Full rev(h) fingerprint of the surviving cell vs REAL, with day-block bootstrap bands on REAL

| h | REAL rev(h) | bootstrap se | block lowV f=0.5 B=32 | block lowV f=0.7 B=32 | REAL - best (sigma) |
|---|---|---|---|---|---|
| 1 | **0.5138** | 0.0007 | 0.5077 | 0.5102 | **-5.2** |
| 2 | **0.5058** | 0.0006 | 0.5079 | 0.5109 | **+3.3** |
| 3 | **0.5039** | 0.0006 | 0.5068 | 0.5104 | **+4.5** |
| 4 | **0.5034** | 0.0007 | 0.5068 | 0.5093 | **+5.0** |
| 6 | **0.5011** | 0.0006 | 0.5067 | 0.5094 | **+8.7** |
| 12 | **0.4992** | 0.0007 | 0.5050 | 0.5076 | **+8.2** |
| 24 | **0.4988** | 0.0007 | 0.5018 | 0.5033 | **+4.5** |
| 48 | **0.4993** | 0.0007 | 0.4999 | 0.4999 | **+0.9** |
| 96 | **0.5003** | 0.0007 | 0.5000 | 0.4993 | **-0.5** |

- **block lowV f=0.5 B=32**: sum|rev(h)-REAL| over h>=2 = **0.0236** = **35.5 sigma** summed (c107d's own best, the unmixed B=32, scored 0.0586)
- **block lowV f=0.7 B=32**: sum|rev(h)-REAL| over h>=2 = **0.0403** = **61.0 sigma** summed (c107d's own best, the unmixed B=32, scored 0.0586)

## 3. Re-scoring c107d's discrimination table in sigma units (it was printed without any)

| c107d arm | sum|rev(h)-REAL| over h>=2 | **same sum in sigma** | c107d's verdict | holds? |
|---|---|---|---|---|
| block-balanced B=8 | 0.1410 | **217** | rejected | yes - far outside |
| block-balanced B=32 | 0.0586 | **89** | rejected | yes - far outside |
| block-balanced B=137 | 0.0183 | **27** | rejected | yes - far outside |
| state-gradient A=0.10 (lag-1) | 0.0282 | **43** | rejected | yes - far outside |
| state-gradient A=0.25 (lag-1) | 0.0947 | **146** | rejected | yes - far outside |

(day-block bootstrap se per horizon: h=1: 0.0007, h=2: 0.0006, h=3: 0.0006, h=4: 0.0007, h=6: 0.0006, h=12: 0.0007, h=24: 0.0007, h=48: 0.0007, h=96: 0.0007)

Note: c107 §7 hedged that rev(2)>0.5 is weak, importing cycle105 1-2's 3-7x overdispersion (z ~ +1.2 to +2.9). The day-block bootstrap se for rev(2) is 0.0006, essentially the binomial 0.00066 - there is NO overdispersion in this estimator, so the real z is **+9.0**. cycle107 under-claimed its own evidence.

total runtime 24.7s