# c102c - matched-horizon decomposition: the counter-argument, in code

Y = log( range[t-288, t-15] / price ); A and phi measured over the SAME 274 bars.
Benchmarks: b_phi = b_A (clock vol sufficient) | b_phi = 0.5*b_A (random walk in activity time,
Clark/Mandelbrot subordination) | b_phi = 0 (geometry rides A only = the c101/c102 reading).

| market | window | n | median phi | sd(log phi) | **b_A** | **b_phi** | boot se | 95% CI | b_phi / b_A | nearest benchmark |
|---|---|---|---|---|---|---|---|---|---|---|
| US500 | IS 2018-2021 | 19,106 | 0.839 | 0.6943 | **+1.0264** | **+0.5629** | 0.0079 | [+0.5495, +0.5776] | **+0.548** | RW 0.5*b_A |
| US500 | OOS 2022-26H1 | 22,629 | 0.916 | 0.6919 | **+1.0060** | **+0.6046** | 0.0073 | [+0.5914, +0.6181] | **+0.601** | RW 0.5*b_A |
| US100 | IS 2018-2021 | 20,537 | 0.916 | 0.6937 | **+0.9717** | **+0.5903** | 0.0065 | [+0.5775, +0.6029] | **+0.608** | RW 0.5*b_A |
| US100 | OOS 2022-26H1 | 23,118 | 0.920 | 0.6894 | **+0.9753** | **+0.6112** | 0.0059 | [+0.6009, +0.6230] | **+0.627** | RW 0.5*b_A |
| XAU | IS 2010-2017 | 43,953 | 0.956 | 1.4142 | **+1.0712** | **+0.4930** | 0.0027 | [+0.4873, +0.4979] | **+0.460** | RW 0.5*b_A |
| XAU | OOS 2018-26H1 | 43,957 | 0.956 | 0.7107 | **+1.0876** | **+0.5096** | 0.0032 | [+0.5030, +0.5153] | **+0.469** | RW 0.5*b_A |

t=11.0s

## Reading

At the 70-minute horizon (c101 gold / c102 indices) b_phi/b_A was 0.08-0.27.
At the MATCHED (1-day) horizon the same ratio is printed above. If it jumps to ~0.5 or ~1.0,
the '70-min dilution cannot move a 1-day container' artifact explains the earlier result and
the 'geometry rides A only' reading must be downgraded to 'horizon-mismatch'.

total runtime 11.0s