# c107b - transplant the observed sign footprint; does the zeta gap reproduce?

L=274 GAP=15 STEP=17; |step| bit-identical across all arms; seed 1070101; iid 20 draws, each transplant arm 8 draws.

## IS 2010-2017   (windows n=28,385)

- **iid sign null (N3-all)** = +0.5901  (draw sd 0.0288, se 0.0064, 20 draws)
- **REAL zeta** = +0.4797
- **gap to reproduce = +0.1104**

| arm | conditioning | realised size grad | realised state grad | zeta (mean) | draw sd | gap produced | **reproduction** |
|---|---|---|---|---|---|---|---|
| S-size  (row marginal, size only) | size | +0.0454 | +0.0103 | +0.5848 | 0.0180 | +0.0053 | **5%** |
| S-state (col marginal, SIZE-BLIND) | state | -0.0015 | -0.0081 | +0.5869 | 0.0295 | +0.0032 | **3%** |
| S-joint (full 5x5 footprint) | both | +0.0455 | -0.0092 | +0.5714 | 0.0288 | +0.0187 | **17%** |
| *target (real data, c107a)* | *both* | *+0.0450* | *-0.0078* | *+0.4797* | - | *+0.1104* | ***100%*** |

**generator self-check (prereg 5-1)**: S-joint realised size grad +0.0455 vs target +0.0450; realised state grad -0.0092 vs target -0.0078.
**K-P4 check (IS 2010-2017)**: S-joint reproduction 17% -- **FIRES** (<35%: lag-1 sign dependence of ANY conditioning cannot make the gap)

## OOS 2018-2026H1   (windows n=30,303)

- **iid sign null (N3-all)** = +0.5790  (draw sd 0.0241, se 0.0054, 20 draws)
- **REAL zeta** = +0.4917
- **gap to reproduce = +0.0873**

| arm | conditioning | realised size grad | realised state grad | zeta (mean) | draw sd | gap produced | **reproduction** |
|---|---|---|---|---|---|---|---|
| S-size  (row marginal, size only) | size | +0.0230 | +0.0064 | +0.5767 | 0.0235 | +0.0023 | **3%** |
| S-state (col marginal, SIZE-BLIND) | state | -0.0033 | -0.0039 | +0.5809 | 0.0138 | -0.0019 | **-2%** |
| S-joint (full 5x5 footprint) | both | +0.0224 | -0.0051 | +0.5853 | 0.0225 | -0.0063 | **-7%** |
| *target (real data, c107a)* | *both* | *+0.0219* | *-0.0049* | *+0.4917* | - | *+0.0873* | ***100%*** |

**generator self-check (prereg 5-1)**: S-joint realised size grad +0.0224 vs target +0.0219; realised state grad -0.0051 vs target -0.0049.
**K-P4 check (OOS 2018-2026H1)**: S-joint reproduction -7% -- **FIRES** (<35%: lag-1 sign dependence of ANY conditioning cannot make the gap)

## P6 - out-of-sample transplant (IS 5x5 footprint -> OOS data)

- IS 5x5 transplanted into OOS bars: zeta +0.5764 => reproduction **3%**
- OOS's own 5x5 transplanted into OOS bars: reproduction **-7%**
- difference +10 pp => **K-P6 does NOT fire** (threshold +-15 pp)

total runtime 48.5s