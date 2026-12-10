# c102e - horizon sweep: is the wall/range dissociation about the object or the horizon?

frozen params of the path cache = {'MIN_SL_W': 3.0, 'FEED_TOL': 0.1, 'TRIG_SPREAD': 0.22, 'MAX_HOLD': 288}

Same setups, same bars, same regression `Y ~ b_A*logA + b_phi*logphi + logP`; only W changes.
Benchmarks for ratio b_phi/b_A: 1.0 = clock-sufficient | 0.5 = RW in activity time | 0 = amplitude only.

| W (bars) | ~span | n | median phi | sd(log phi) | **wall: ratio** | 95% CI | **day-range: ratio** | 95% CI |
|---|---|---|---|---|---|---|---|---|
| 72 | 6h | 19,219 | 1.000 | 0.3470 | **+0.182** | [+0.139, +0.221] | **+0.439** | [+0.427, +0.450] |
| 288 | 1d | 19,231 | 0.956 | 0.6821 | **+0.069** | [+0.036, +0.099] | **+0.449** | [+0.440, +0.459] |
| 864 | 3d | 19,398 | 0.792 | 0.4959 | **+0.112** | [+0.076, +0.151] | **+0.465** | [+0.449, +0.485] |
| 2016 | 7d | 19,381 | 0.682 | 0.0565 | **-0.402** | [-0.708, -0.113] | **+0.126** | [-0.006, +0.264] |

(b_A for reference)

| W | wall b_A | wall b_phi | range b_A | range b_phi |
|---|---|---|---|---|
| 72 | +0.3002 | +0.0546 | +1.0287 | +0.4516 |
| 288 | +0.3002 | +0.0206 | +1.0583 | +0.4757 |
| 864 | +0.3399 | +0.0380 | +1.0769 | +0.5006 |
| 2016 | +0.3499 | -0.1408 | +1.0606 | +0.1339 |

wall ratio across horizons: min -0.402 max +0.182   range ratio: min +0.126 max +0.465

VERDICT: counter-argument v2 wins if the wall ratio climbs toward ~0.5 at some horizon; the dissociation is a property of the OBJECT if the wall ratio stays far below the range ratio at EVERY horizon on the same bars.

total runtime 13.3s