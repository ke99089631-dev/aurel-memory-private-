# c102 / H101-E - subordination decomposition in a market where activity and session CAN be separated

step=17 bars (85 min, coprime with 288 -> all intraday slots covered); Y = log(range[t-288, t-15] / close_t); V14/phi from the last 14 bars (no overlap).

loaded US500: n(2018+, usable) = 33,415  dropped 16,799   t=1.6s
loaded US100: n(2018+, usable) = 35,036  dropped 17,499   t=3.1s

## 1. Identification confession (printed before any coefficient)

Gold reference (cycle101): share of sum((log phi)^2) in its top-4 UTC hours = **99.5%**; sd(log phi) 0.196 overall but 0.0143 once JST6-9 removed; phi=1 share 96.0%.

| market | window | n | phi=1 share | median phi | sd(log phi) | rho(log phi, log V14) | top-4h conc. of (log phi)^2 | within (yr x hr) var share | MDE(b_phi)=2.80*se |
|---|---|---|---|---|---|---|---|---|---|
| US500 | IS 2018-2021 | 15,103 | 0.560 | 1.000 | 0.3480 | +0.454 | **84.8%** | 0.522 | 0.0541 |
| US500 | OOS 2022-26H1 | 18,312 | 0.846 | 1.000 | 0.3307 | +0.392 | **96.9%** | 0.489 | 0.0495 |
| US100 | IS 2018-2021 | 16,310 | 0.862 | 1.000 | 0.3389 | +0.344 | **92.5%** | 0.510 | 0.0531 |
| US100 | OOS 2022-26H1 | 18,726 | 0.905 | 1.000 | 0.3295 | +0.374 | **97.9%** | 0.483 | 0.0355 |

t=4.9s

### 1b. Inside one session only (US cash UTC 14-20, weekdays) - the thing gold could not provide

| market | window | n | n(phi<1) | phi=1 share | sd(log phi) |
|---|---|---|---|---|---|
| US500 | IS 2018-2021 | 4,684 | 1,585 | 0.662 | 0.1918 |
| US500 | OOS 2022-26H1 | 5,514 | 557 | 0.899 | 0.1707 |
| US100 | IS 2018-2021 | 5,046 | 545 | 0.892 | 0.1773 |
| US100 | OOS 2022-26H1 | 5,639 | 444 | 0.921 | 0.1658 |

**IDENTIFICATION GATE (prereg s.5) = FAIL** (need top-4h conc < 80% in all cells AND US-cash sd(log phi) >= 0.05 with n(phi<1) >= 500 in all cells)

## 2. Main decomposition  Y ~ bA*logA + bphi*logphi + logP   (S2), with S0/S1 identities

| market | window | n | eta=bA (S0 clock) | **b_phi** | boot se | 95% CI | gamma=b_phi-bA | \|b_phi\| 95% upper / bA | R2(S0) | R2(S2) |
|---|---|---|---|---|---|---|---|---|---|---|
| US500 | IS 2018-2021 | 15,103 | +0.5881 | **+0.0394** | 0.0204 | [+0.0029, +0.0748] | -0.5487 | **0.127** | 0.3300 | 0.3816 |
| US500 | OOS 2022-26H1 | 18,312 | +0.4066 | **-0.0787** | 0.0165 | [-0.1064, -0.0467] | -0.4852 | **0.262** | 0.1984 | 0.2431 |
| US100 | IS 2018-2021 | 16,310 | +0.4930 | **-0.0216** | 0.0189 | [-0.0604, +0.0144] | -0.5146 | **0.123** | 0.2423 | 0.2962 |
| US100 | OOS 2022-26H1 | 18,726 | +0.3586 | **-0.0713** | 0.0143 | [-0.0962, -0.0407] | -0.4299 | **0.268** | 0.1689 | 0.2077 |

t=13.2s

## 3. Attack: is b_phi just a session label?  (S3 hour FE, S4 US cash only, S5 night only)

| market | window | spec | n | bA | **b_phi** | boot se | 95% CI | move toward bA |
|---|---|---|---|---|---|---|---|---|
| US500 | IS 2018-2021 | S3 hour FE | 15,103 | +0.7092 | **+0.1165** | 0.0302 | [+0.0463, +0.1787] | **+0.14** |
| US500 | IS 2018-2021 | S4 US cash | 4,684 | +0.6883 | **+0.0964** | 0.0542 | [-0.0275, +0.1865] | +0.10 |
| US500 | IS 2018-2021 | S5 night | 10,358 | +0.6477 | **+0.0867** | 0.0235 | [+0.0412, +0.1347] | +0.09 |
| US500 | OOS 2022-26H1 | S3 hour FE | 18,312 | +0.5655 | **-0.0607** | 0.0238 | [-0.1123, -0.0237] | **+0.04** |
| US500 | OOS 2022-26H1 | S4 US cash | 5,514 | +0.5757 | **-0.1660** | 0.0422 | [-0.2494, -0.0916] | -0.18 |
| US500 | OOS 2022-26H1 | S5 night | 12,719 | +0.4730 | **-0.0290** | 0.0188 | [-0.0716, +0.0072] | +0.10 |
| US100 | IS 2018-2021 | S3 hour FE | 16,310 | +0.6359 | **+0.0310** | 0.0317 | [-0.0288, +0.0857] | **+0.10** |
| US100 | IS 2018-2021 | S4 US cash | 5,046 | +0.6066 | **-0.0403** | 0.0365 | [-0.1181, +0.0273] | -0.04 |
| US100 | IS 2018-2021 | S5 night | 11,196 | +0.5740 | **+0.0404** | 0.0225 | [-0.0005, +0.0834] | +0.12 |
| US100 | OOS 2022-26H1 | S3 hour FE | 18,726 | +0.5154 | **-0.0255** | 0.0183 | [-0.0649, +0.0085] | **+0.11** |
| US100 | OOS 2022-26H1 | S4 US cash | 5,639 | +0.4586 | **-0.1165** | 0.0340 | [-0.1832, -0.0528] | -0.11 |
| US100 | OOS 2022-26H1 | S5 night | 13,009 | +0.4413 | **-0.0228** | 0.0167 | [-0.0552, +0.0118] | +0.11 |

t=18.7s

## 4. Placebo (year-only strata), positive control, Y-window sensitivity

| market | window | test | b_phi (or gamma) | note |
|---|---|---|---|---|
| US500 | IS 2018-2021 | P1 permute log phi within YEAR | +0.5266 (sd 0.0122) | observed b_phi +0.0394 |
| US500 | IS 2018-2021 | P1b permute within (year x hour) | +0.2687 (sd 0.0124) | degenerate-null check (cycle101 cand.303) |
| US500 | IS 2018-2021 | P2 inject gamma*=-0.30 | -0.2606 | expect -0.2606 |
| US500 | IS 2018-2021 | A1 Y=range[t-84,t-15] | -0.1074 | bA +0.7169; ratio 0.150 |
| US500 | OOS 2022-26H1 | P1 permute log phi within YEAR | +0.3269 (sd 0.0142) | observed b_phi -0.0787 |
| US500 | OOS 2022-26H1 | P1b permute within (year x hour) | +0.1106 (sd 0.0091) | degenerate-null check (cycle101 cand.303) |
| US500 | OOS 2022-26H1 | P2 inject gamma*=-0.30 | -0.3787 | expect -0.3787 |
| US500 | OOS 2022-26H1 | A1 Y=range[t-84,t-15] | -0.3082 | bA +0.6346; ratio 0.486 |
| US100 | IS 2018-2021 | P1 permute log phi within YEAR | +0.4209 (sd 0.0138) | observed b_phi -0.0216 |
| US100 | IS 2018-2021 | P1b permute within (year x hour) | +0.1884 (sd 0.0108) | degenerate-null check (cycle101 cand.303) |
| US100 | IS 2018-2021 | P2 inject gamma*=-0.30 | -0.3216 | expect -0.3216 |
| US100 | IS 2018-2021 | A1 Y=range[t-84,t-15] | -0.2028 | bA +0.6631; ratio 0.306 |
| US100 | OOS 2022-26H1 | P1 permute log phi within YEAR | +0.2878 (sd 0.0111) | observed b_phi -0.0713 |
| US100 | OOS 2022-26H1 | P1b permute within (year x hour) | +0.0876 (sd 0.0104) | degenerate-null check (cycle101 cand.303) |
| US100 | OOS 2022-26H1 | P2 inject gamma*=-0.30 | -0.3713 | expect -0.3713 |
| US100 | OOS 2022-26H1 | A1 Y=range[t-84,t-15] | -0.2703 | bA +0.6116; ratio 0.442 |

t=20.7s

## 5. DATA_MAP row (H102-D): index M5 activity rate, 2018+ only

| market | year | all bars | US cash (UTC14-20, wd) | night (wd) |
|---|---|---|---|---|
| US500 | 2018 | 0.538 | 0.861 | 0.694 |
| US500 | 2019 | 0.592 | 0.856 | 0.799 |
| US500 | 2020 | 0.631 | 0.909 | 0.867 |
| US500 | 2021 | 0.649 | 0.900 | 0.889 |
| US500 | 2022 | 0.648 | 0.907 | 0.898 |
| US500 | 2023 | 0.644 | 0.899 | 0.888 |
| US500 | 2024 | 0.648 | 0.901 | 0.888 |
| US500 | 2025 | 0.646 | 0.897 | 0.886 |
| US500 | 2026 | 0.642 | 0.906 | 0.884 |
| US100 | 2018 | 0.579 | 0.894 | 0.760 |
| US100 | 2019 | 0.646 | 0.900 | 0.887 |
| US100 | 2020 | 0.647 | 0.906 | 0.884 |
| US100 | 2021 | 0.654 | 0.907 | 0.898 |
| US100 | 2022 | 0.650 | 0.909 | 0.898 |
| US100 | 2023 | 0.648 | 0.900 | 0.895 |
| US100 | 2024 | 0.650 | 0.902 | 0.892 |
| US100 | 2025 | 0.648 | 0.898 | 0.891 |
| US100 | 2026 | 0.647 | 0.903 | 0.891 |

UTC hour profile (2018+, weekdays), activity rate:

| market | h00 | h01 | h02 | h03 | h04 | h05 | h06 | h07 | h08 | h09 | h10 | h11 | h12 | h13 | h14 | h15 | h16 | h17 | h18 | h19 | h20 | h21 | h22 | h23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| US500 | 0.93 | 0.93 | 0.92 | 0.92 | 0.90 | 0.92 | 0.93 | 0.96 | 0.96 | 0.96 | 0.96 | 0.96 | 0.96 | 0.97 | 0.98 | 0.97 | 0.97 | 0.95 | 0.94 | 0.94 | 0.48 | 0.08 | 0.48 | 0.73 |
| US100 | 0.95 | 0.95 | 0.95 | 0.95 | 0.95 | 0.95 | 0.96 | 0.98 | 0.98 | 0.98 | 0.98 | 0.98 | 0.98 | 0.99 | 0.99 | 0.99 | 0.99 | 0.97 | 0.95 | 0.95 | 0.48 | 0.08 | 0.50 | 0.76 |

## 6. Verdict against the pre-registered rules

- Identification gate: **FAIL**
- H102-A (geometry rides A only; |b_phi| 95% upper < 0.25*bA in ALL 4 cells): **NOT SUPPORTED**  ratios = US500/IS 2018-2021=0.127, US500/OOS 2022-26H1=0.262, US100/IS 2018-2021=0.123, US100/OOS 2022-26H1=0.268
- H102-B (clock vol sufficient; gamma CI contains 0 i.e. b_phi CI contains bA in all cells): **NOT SUPPORTED**
- Session-alias diagnostic (move of b_phi toward bA under hour FE): US500/IS 2018-2021=+0.14, US500/OOS 2022-26H1=+0.04, US100/IS 2018-2021=+0.10, US100/OOS 2022-26H1=+0.11  => not a pure session alias

total runtime 20.7s