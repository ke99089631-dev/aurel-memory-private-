# c107d - multi-horizon reversal fingerprint: which candidate class matches REAL gold?

rev(h) = P[sign(dp_t) != sign(dp_{t+h})] on OOS 2018-2026H1 bars. No regression, pure counting.

| sign process | zeta displacement (c107c) | h=1 | h=2 | h=3 | h=4 | h=6 | h=12 | h=24 | h=48 | h=96 |
|---|---|---|---|---|---|---|---|---|---|---|
| REAL gold | +0.0873 | 0.5138 | 0.5058 | 0.5039 | 0.5034 | 0.5011 | 0.4992 | 0.4988 | 0.4993 | 0.5003 |
| block-balanced B=8 | +0.0786 | 0.5629 | 0.5533 | 0.5453 | 0.5360 | 0.5172 | 0.4989 | 0.5007 | 0.5001 | 0.4999 |
| block-balanced B=32 | +0.0753 | 0.5160 | 0.5143 | 0.5149 | 0.5138 | 0.5124 | 0.5104 | 0.5045 | 0.4995 | 0.5000 |
| block-balanced B=137 | +0.0304 | 0.5033 | 0.5035 | 0.5031 | 0.5032 | 0.5033 | 0.5033 | 0.5027 | 0.5030 | 0.5014 |
| state-gradient A=0.10 (lag-1) | +0.0565 | 0.5001 | 0.4900 | 0.4998 | 0.4999 | 0.5001 | 0.5000 | 0.5002 | 0.5000 | 0.4993 |
| state-gradient A=0.25 (lag-1) | +0.1032 | 0.5000 | 0.4392 | 0.4989 | 0.4871 | 0.4975 | 0.5000 | 0.4999 | 0.4999 | 0.4995 |

(n per cell: h=1: 581,945, h=2: 579,801, h=3: 577,662, h=4: 575,536, h=6: 571,326, h=12: 558,607, h=24: 552,400, h=48: 540,431, h=96: 518,708)

## Discrimination - absolute deviation from REAL, summed over h>=2 (the coordinate lag-1 cannot touch)

| sign process | sum_h>=2 |rev(h) - REAL| | rev(1) vs REAL 0.5138 | verdict |
|---|---|---|---|
| block-balanced B=8 | **0.1410** | 0.5629 | too little |
| block-balanced B=32 | **0.0586** | 0.5160 | too much long memory |
| block-balanced B=137 | **0.0183** | 0.5033 | matches the h>=2 shape |
| state-gradient A=0.10 (lag-1) | **0.0282** | 0.5001 | too little |
| state-gradient A=0.25 (lag-1) | **0.0947** | 0.5000 | too little |

**Reference**: a pure lag-1 Markov process predicts rev(h)=0.5000 exactly for every h>=2, so its deviation from REAL over h>=2 is fixed at 0.0172 no matter how it is conditioned.

total runtime 5.4s