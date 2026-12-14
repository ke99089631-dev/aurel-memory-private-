# c109b - reproduction band of `close(Q5)` across independent seeds (POST-HOC, declared)

Engine identical to c109a / c105b.  Arms {all, Q5} only, 10 paired draws per seed, seeds [1090011, 1090012, 1090013].
zeta_real: IS +0.4797 / OOS +0.4917

| seed | window | zeta_all | zeta_Q5 | gap | **close(Q5)** | se(close) within seed |
|---|---|---|---|---|---|---|
| 1090011 | IS 2010-2017 | +0.5802 | +0.5523 | +0.1004 | **+72%** | 9pp |
| 1090011 | OOS 2018-26H1 | +0.5907 | +0.5640 | +0.0989 | **+73%** | 9pp |
| 1090012 | IS 2010-2017 | +0.5876 | +0.5509 | +0.1079 | **+66%** | 9pp |
| 1090012 | OOS 2018-26H1 | +0.5705 | +0.5582 | +0.0788 | **+84%** | 14pp |
| 1090013 | IS 2010-2017 | +0.5930 | +0.5559 | +0.1133 | **+67%** | 8pp |
| 1090013 | OOS 2018-26H1 | +0.5815 | +0.5625 | +0.0897 | **+79%** | 11pp |

## between-seed band vs within-seed se (the quantity rf108 said should be measured first)

| window | seeds (close) | **between-seed sd** | mean within-seed se | c109a (seed 1090001) | c105b (seed 105002) |
|---|---|---|---|---|---|
| IS 2010-2017 | 72%, 66%, 67% | **3pp** | 8pp | 64% | 78% |
| OOS 2018-26H1 | 73%, 84%, 79% | **6pp** | 11pp | 77% | 94% |

- **IS 2010-2017**: five independent estimates of the SAME estimand span **64% .. 78%** (sd 6pp over 5 seeds).
- **OOS 2018-26H1**: five independent estimates of the SAME estimand span **73% .. 94%** (sd 8pp over 5 seeds).

runtime 35.8s
