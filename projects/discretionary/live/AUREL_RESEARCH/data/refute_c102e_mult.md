# refute_c102e - is my break of the '<= 0.155' band multiple-testing safe?

B = 4,000 day-cluster bootstrap draws. 8 cells were examined (4 windows x {risk>3.0, risk>=3.6}),
so the Bonferroni(8) two-sided interval is the 99.375% percentile interval.

| cell | n | ratio | 95% CI | **Bonferroni(8) 99.375% CI** | boot se | clears 0.155 at 95% | at Bonf |
|---|---|---|---|---|---|---|---|
| IS 2010-2017 / risk>3.0 | 5,965 | **+0.075** | [+0.025,+0.123] | **[+0.006,+0.139]** | 0.0250 | no | no |
| OOS 2018-26H1 / risk>3.0 | 8,323 | **+0.133** | [+0.098,+0.169] | **[+0.084,+0.181]** | 0.0181 | YES | YES |
| recent 2024-26H1 / risk>3.0 | 3,415 | **+0.143** | [+0.104,+0.182] | **[+0.088,+0.194]** | 0.0201 | YES | YES |
| 16y pooled / risk>3.0 | 14,288 | **+0.092** | [+0.059,+0.123] | **[+0.045,+0.134]** | 0.0163 | no | no |
| IS 2010-2017 / risk>=3.6 | 3,332 | **+0.160** | [+0.094,+0.233] | **[+0.071,+0.262]** | 0.0357 | YES | YES |
| OOS 2018-26H1 / risk>=3.6 | 5,987 | **+0.173** | [+0.130,+0.217] | **[+0.113,+0.237]** | 0.0220 | YES | YES |
| recent 2024-26H1 / risk>=3.6 | 2,982 | **+0.165** | [+0.120,+0.210] | **[+0.102,+0.227]** | 0.0226 | YES | YES |
| 16y pooled / risk>=3.6 | 9,319 | **+0.149** | [+0.110,+0.188] | **[+0.092,+0.204]** | 0.0201 | YES | YES |

Note: 'clears 0.155' here means the interval's UPPER end exceeds 0.155, i.e. c102's claim
'the 95% upper bound is <= 0.155 in all 4 windows' fails. That is a weaker statement than
'the ratio is above 0.155'. Both are reported so the claim cannot be overstated.

| cell | lower end > 0.155 (the strong claim) |
|---|---|
| IS 2010-2017 | risk>3.0 | 95%: no / Bonf: no |
| OOS 2018-26H1 | risk>3.0 | 95%: no / Bonf: no |
| recent 2024-26H1 | risk>3.0 | 95%: no / Bonf: no |
| 16y pooled | risk>3.0 | 95%: no / Bonf: no |
| IS 2010-2017 | risk>=3.6 | 95%: no / Bonf: no |
| OOS 2018-26H1 | risk>=3.6 | 95%: no / Bonf: no |
| recent 2024-26H1 | risk>=3.6 | 95%: no / Bonf: no |
| 16y pooled | risk>=3.6 | 95%: no / Bonf: no |

runtime 63.2s