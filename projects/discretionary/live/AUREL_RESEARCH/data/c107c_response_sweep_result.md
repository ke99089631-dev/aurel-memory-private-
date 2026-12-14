# c107c - what can move zeta at all? (P5) + existence probe

All arms on **OOS 2018-2026H1** (windows n=30,303), |step| bit-identical, seed 1070203.
Reference points from c107b: iid null **+0.5790**, REAL **+0.4917**, **required displacement = 0.0873**.

## A. uniform-p lag-1 sweep (size-blind AND state-blind) - replication of rf105 1-7

| p (flip prob) | realised lag-1 rev | zeta (3 draws) | displacement from iid |
|---|---|---|---|
| 0.50 | 0.5002 | +0.5791 | **-0.0001** |
| 0.60 | 0.6006 | +0.5766 | **+0.0024** |
| 0.75 | 0.7497 | +0.5649 | **+0.0142** |
| 0.90 | 0.9003 | +0.5487 | **+0.0303** |
| 0.98 | 0.9800 | +0.5478 | **+0.0312** |

- max displacement reachable by uniform lag-1 reversal = **+0.0312** (36% of what is required) [8.2s]

## B. P5 - SIZE-BLIND state-gradient sweep (p_v = clip(0.5 + A*(2-v)/2))

A=0.02 is about twice the observed marginal state gradient; A=1.0 is the physical maximum.

| A | p by state quintile V1..V5 | realised lag-1 rev | realised state grad | zeta (3 draws) | displacement |
|---|---|---|---|---|---|
| 0.02 | 0.52, 0.51, 0.50, 0.49, 0.48 | 0.4999 | -0.0399 | +0.5850 | **-0.0060** |
| 0.10 | 0.60, 0.55, 0.50, 0.45, 0.40 | 0.4992 | -0.1999 | +0.5225 | **+0.0565** |
| 0.25 | 0.75, 0.62, 0.50, 0.38, 0.25 | 0.4995 | -0.4996 | +0.4758 | **+0.1032** |
| 0.50 | 0.99, 0.75, 0.50, 0.25, 0.01 | 0.4991 | -0.9801 | +0.3691 | **+0.2099** |
| 1.00 | 0.99, 0.99, 0.50, 0.01, 0.01 | 0.4989 | -0.9800 | +0.3595 | **+0.2195** |

- max displacement reachable by SIZE-BLIND lag-1 state conditioning = **+0.2195** (252% of required)
- **K-P5 check**: max |displacement| +0.2195 >= 0.05 => does not fire
[15.2s]

## C. POST-HOC - is the c107a state gradient a between-year confound?

State quintiles recut **inside each year** (so the bin cannot proxy for the calendar).

| window | pooled grad (window-global cuts, c107a) | **pooled grad (year-internal cuts)** | annual mean | annual se | t | years neg |
|---|---|---|---|---|---|---|
| IS 2010-2017 | -0.0078 | **-0.0084** | -0.0083 | 0.0021 | **-3.89** | 8/8 |
| OOS 2018-2026H1 | -0.0049 | **+0.0042** | +0.0037 | 0.0024 | **+1.57** | 4/9 |

## D. POST-HOC existence probe - block-balanced signs (long memory, almost no lag-1)

Within each block of B consecutive non-zero bars, exactly half the signs are +1 (random order).
Excess lag-1 reversal is only ~1/(2(B-1)); the path is forced to mean-revert at scale B.

| block B (non-zero bars) | approx. bars of memory | realised lag-1 rev | zeta (3 draws) | displacement | **% of required** |
|---|---|---|---|---|---|
| 8 | ~8 | 0.5626 | +0.5004 | **+0.0786** | **90%** |
| 32 | ~32 | 0.5160 | +0.5037 | **+0.0753** | **86%** |
| 137 | ~137 | 0.5029 | +0.5486 | **+0.0304** | **35%** |
| 274 | ~274 | 0.5019 | +0.5741 | **+0.0049** | **6%** |
| 1096 | ~1096 | 0.5006 | +0.5613 | **+0.0177** | **20%** |
| *REAL gold* | *unknown - the question* | *0.5138* | *+0.4917* | *+0.0873* | *100%* |

- max displacement from block balancing = **+0.0786** (90% of required), at lag-1 reversal rates of 0.5006-0.5626 (REAL is 0.5138).

total runtime 24.4s