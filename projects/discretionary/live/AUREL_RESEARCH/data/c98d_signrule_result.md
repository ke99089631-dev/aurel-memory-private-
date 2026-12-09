# c98d - sign rule (corrected) and OOS power

CORRECTED rule: R-unit inflates the side with the NARROWER relative stop
  => flip requires sign(d_R) == -sign(dlog relw), i.e. d_R * dlog_relw < 0

| contrast | d_R | d_bp | dlog relw | flip | d_R*dlr<0 | rule holds |
|---|---|---|---|---|---|---|
| Q1|T_full | +0.0868 | -0.7447 | -0.2815 | FLIP | True | YES |
| Q1|T_IS | -0.0442 | -0.2011 | +0.1040 | - | True | (n/a) |
| Q1|T_OOS | +0.1245 | +0.5837 | -0.2247 | - | True | (n/a) |
| Q2|T_full | +0.0572 | -0.0091 | -0.2815 | FLIP | True | YES |
| Q2|T_IS | -0.0307 | -0.0166 | +0.1040 | - | True | (n/a) |
| Q2|T_OOS | +0.0758 | +0.0229 | -0.2247 | - | True | (n/a) |
| Q3|T_full | +0.0987 | -2.1483 | -0.2721 | FLIP | True | YES |
| Q3|T_IS | -0.0942 | -0.9720 | +0.1009 | - | True | (n/a) |
| Q3|T_OOS | +0.1654 | +0.7928 | -0.2182 | - | True | (n/a) |
| Q5|T_full | +0.0221 | -1.6820 | -0.2638 | FLIP | True | YES |
| Q5|T_IS | -0.0329 | +0.0485 | +0.1074 | FLIP | True | YES |
| Q5|T_OOS | +0.0425 | -0.4609 | -0.2142 | FLIP | True | YES |
| Q3/H 全期間 | -0.0571 | +0.8599 | +0.1177 | FLIP | True | YES |
| Q3/H 在 IS 2010-17 | -0.0276 | +1.1440 | +0.1012 | FLIP | True | YES |
| Q3/H 外 OOS 2018-26 | -0.0713 | +0.5580 | +0.1125 | FLIP | True | YES |
| Q3/H 年バランス(全期間) | -0.0363 | +1.1385 | +0.1177 | FLIP | True | YES |

**flips obeying the corrected rule = 10/10** (c98c printed 6/12 under a BACKWARDS rule;
 that 6 was the count of NON-flip rows, so c98c's section 3 number is void.)

## OOS power: can the within-window bp contrasts even see the full-window effect?

| Q | window | d_bp | 2SE(=MDE) | |d_bp|>=MDE | MDE / |d_bp(T_full)| |
|---|---|---|---|---|---|
| Q1 | T_full | -0.7447 | 0.5606 | True | 0.75 |
| Q1 | T_IS | -0.2011 | 0.8521 | False | 1.14 |
| Q1 | T_OOS | +0.5837 | 0.7232 | False | 0.97 |
| Q2 | T_full | -0.0091 | 0.0159 | False | 1.75 |
| Q2 | T_IS | -0.0166 | 0.0239 | False | 2.64 |
| Q2 | T_OOS | +0.0229 | 0.0208 | True | 2.30 |
| Q3 | T_full | -2.1483 | 0.7530 | True | 0.35 |
| Q3 | T_IS | -0.9720 | 1.0992 | False | 0.51 |
| Q3 | T_OOS | +0.7928 | 0.9682 | False | 0.45 |
| Q5 | T_full | -1.6820 | 0.3553 | True | 0.21 |
| Q5 | T_IS | +0.0485 | 0.5006 | False | 0.30 |
| Q5 | T_OOS | -0.4609 | 0.5007 | False | 0.30 |

MDE ratio > 1 means the within-window test could NOT have detected an effect
the size of the full-window one => 'no OOS flip' is partly a POWER failure, not absence.
