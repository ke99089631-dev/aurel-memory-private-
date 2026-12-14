# rf108c - repairing c108 1-4 with a within-DAY operator (no flat-block teleportation)

Engine verbatim from c108d (STEP 17, LW 274, GAPB 15).  NDRAW 15, boot 300, seed 1080204.

## D. diagnosis - what the YEAR-local operator broke, and that the DAY-local one does not

| arm | base n | daily closes vs real | weekday windows with PHI < 0.5 |
|---|---|---|---|
| real | 58,688 | max |diff| 0.00e+00 | 550 |
| day_rev (arrow FLIPPED) | 58,758 | max |diff| 9.09e-13 | 496 |
| day_shift+72 (arrow INTACT) | 58,767 | max |diff| 9.09e-13 | 495 |
| day_shift+144 (arrow INTACT) | 58,767 | max |diff| 9.09e-13 | 499 |
| day_shift+216 (arrow INTACT) | 58,767 | max |diff| 9.09e-13 | 550 |

## 0. operator check - Gamma(1) must NEGATE for day_rev and SURVIVE for day_shift

| arm | Gamma(1) IS | Gamma(1) OOS | arrow |
|---|---|---|---|
| real | -0.0377 | -0.1563 | intact |
| day_rev (arrow FLIPPED) | +0.0130 | +0.1296 | FLIPPED |
| day_shift+72 (arrow INTACT) | -0.0394 | -0.1509 | intact |
| day_shift+144 (arrow INTACT) | -0.0445 | -0.1540 | intact |
| day_shift+216 (arrow INTACT) | -0.0466 | -0.1537 | intact |

## 1. zeta per arm

| window | arm | REAL zeta | iid-sign null (sd) | gap | n |
|---|---|---|---|---|---|
| IS 2010-17 | real | +0.4797 | +0.5918 (0.0173) | **+0.1121** | 28,385 |
| IS 2010-17 | day_rev (arrow FLIPPED) | +0.4795 | +0.5627 (0.0309) | **+0.0832** | 28,412 |
| IS 2010-17 | day_shift+72 (arrow INTACT) | +0.4539 | +0.5682 (0.0276) | **+0.1143** | 28,415 |
| IS 2010-17 | day_shift+144 (arrow INTACT) | +0.4735 | +0.5729 (0.0375) | **+0.0995** | 28,415 |
| IS 2010-17 | day_shift+216 (arrow INTACT) | +0.4722 | +0.6019 (0.0257) | **+0.1298** | 28,415 |
| OOS 2018-26H1 | real | +0.4917 | +0.5742 (0.0213) | **+0.0825** | 30,303 |
| OOS 2018-26H1 | day_rev (arrow FLIPPED) | +0.4586 | +0.5568 (0.0178) | **+0.0981** | 30,346 |
| OOS 2018-26H1 | day_shift+72 (arrow INTACT) | +0.4911 | +0.5680 (0.0198) | **+0.0769** | 30,352 |
| OOS 2018-26H1 | day_shift+144 (arrow INTACT) | +0.4945 | +0.5577 (0.0182) | **+0.0632** | 30,352 |
| OOS 2018-26H1 | day_shift+216 (arrow INTACT) | +0.4755 | +0.5656 (0.0204) | **+0.0902** | 30,352 |

## 2. the repaired arrow share, with a paired day-block bootstrap error bar

arrow share = (mean gap of the 3 arrow-INTACT shifts - gap of day_rev) / gap of real.
The shifts and day_rev share the rearrangement; only the arrow differs.

| window | gap real | gap day_rev | gap shifts (sd over 3) | **arrow-attributable** | se (boot) | **t** |
|---|---|---|---|---|---|---|
| IS 2010-17 | +0.1121 | +0.0832 | +0.1145 (0.0152) | **+0.0313 = +28% of the gap** | 0.0241 | **+1.3** |
| OOS 2018-26H1 | +0.0825 | +0.0981 | +0.0768 (0.0135) | **-0.0214 = -26% of the gap** | 0.0223 | **-1.0** |

(c108 1-4 claimed +34% IS / +26% OOS with z +3.8 / +3.6.)

runtime 65.1 s
