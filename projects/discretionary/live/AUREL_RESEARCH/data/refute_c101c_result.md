# REFUTE c101 - attack C (is log phi provably the post-settlement ramp?)

dead bars (TR==0): 553968 / 1728576 = 0.3205 | dead runs: 4815
dead-run length distribution: median 12 | p90 588 | max 917
  runs >= 6 bars (>=30 min, i.e. a session/settlement break): 4008 (83.2% of runs, 99.8% of dead bars)
  runs <= 2 bars (isolated quiet prints): 703 (14.6% of runs, 0.2% of dead bars)

## V1 - what kind of dead bars make the phi<1 setups?

| longest dead run inside the 14-bar window | n setups | share of phi<1 | share of total (log phi)^2 |
|---|---|---|---|
| 1-2 bars (isolated quiet prints) | 61 | 0.079 | 0.0023 |
| 3-5 bars | 17 | 0.022 | 0.0036 |
| 6-11 bars | 76 | 0.098 | 0.1023 |
| >=12 bars (full settlement break) | 471 | 0.606 | 0.8386 |

**phi<1 setups NOT touching a session break (longest dead run <= 2 bars): 61 of 777 = 7.9%, carrying 0.23% of the total (log phi)^2.**

## V2 - inside the break-touching setups, is log phi the post-break ramp?

break-touching phi<1 setups with the break end inside the window: n = 699
**R2 of log phi on 'bars since break end' (FE, 24 levels) = 0.9903**
  linear fit: log phi = -0.8267 -0.0007 * (bars since break end), R2 = 0.0100, rho = -0.1001

| bars since break end | n | mean log phi | implied n_act | mean Y resid vs clock |
|---|---|---|---|---|
| -875 | 1 | -0.0741 | 13.0 | -0.3734 |
| -599 | 1 | -0.0741 | 13.0 | +0.0898 |
| -588 | 1 | -0.0741 | 13.0 | +1.7153 |
| -587 | 11 | -0.0741 | 13.0 | -0.0285 |
| -286 | 3 | -2.6391 | 1.0 | +1.1117 |
| -41 | 1 | -0.0741 | 13.0 | +0.0736 |
| -35 | 3 | -0.0741 | 13.0 | +0.2733 |
| -23 | 2 | -0.0741 | 13.0 | +0.0425 |
| -11 | 30 | -0.0741 | 13.0 | -0.0615 |
| -10 | 2 | -1.2528 | 4.0 | +0.4248 |
| 0 | 7 | -1.8880 | 2.1 | +0.5537 |
| 1 | 1 | -1.5404 | 3.0 | +0.5516 |
| 2 | 84 | -1.8964 | 2.1 | +0.6398 |
| 3 | 82 | -1.5404 | 3.0 | +0.4831 |

## V3 - can gamma be identified on the NON-break thin setups? (the only in-data rescue)

sample: all setups except break-touching thin ones -> n 18705, n(phi<1) 78, sd(log phi) 0.01545
gamma OLS -0.4442 | **gamma Tobit -0.4228** | boot se 0.2478 | 95% CI [-0.9349, +0.0047] | MDE 0.6940
c101's own band for a CLOSURE was |95% upper| < 0.10 ; here |95% upper| = 0.9349

and the mirror: the break-touching thin setups ALONE (plus all phi=1 setups)
  n 19326, n(phi<1) 699 : gamma OLS -0.3772 | gamma Tobit -0.4418 | 95% CI [-0.4756, -0.4108]

## V4 - a split c101 never used: DST half-years (orthogonal to its IS/OOS windows)

| split | n | n(phi<1) | gamma OLS | gamma Tobit | boot se | 95% CI | beta_phi Tobit |
|---|---|---|---|---|---|---|---|
| Apr-Oct (US DST) | 11406 | 439 | -0.3370 | **-0.4028** | 0.0183 | [-0.4372, -0.3667] | -0.0308 |
| Nov-Mar (US standard) | 7998 | 338 | -0.4285 | **-0.4894** | 0.0310 | [-0.5474, -0.4315] | -0.0605 |
| Apr-Oct, IS only | 4860 | 165 | -0.2648 | **-0.3291** | 0.0278 | [-0.3753, -0.2774] | -0.0452 |
| Apr-Oct, OOS only | 6546 | 274 | -0.3786 | **-0.4438** | 0.0300 | [-0.5000, -0.3825] | -0.0160 |
| Nov-Mar, IS only | 3643 | 138 | -0.2485 | **-0.2967** | 0.0325 | [-0.3552, -0.2320] | -0.0546 |
| Nov-Mar, OOS only | 4355 | 200 | -0.4947 | **-0.5561** | 0.0382 | [-0.6342, -0.4954] | -0.0386 |

elapsed 91.5 s