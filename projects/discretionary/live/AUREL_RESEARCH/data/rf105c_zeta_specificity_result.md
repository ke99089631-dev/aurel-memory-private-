# rf105c - ATTACK A3: specificity of the big/small sign decomposition

Real |step| kept bit-identical; signs synthesised from a KNOWN process. Same engine as c105b.

N3-all (iid signs, 10 draws) = **+0.5783** (sd 0.0249)  [rf105b +0.5811 / c105b +0.5725 - same quantity, different seeds]

## A3-1 calibration of the size-blind sign process

| p (size-blind reversal prob) | synthetic zeta (3 draws) | gap = N3-all - zeta | realised G |
|---|---|---|---|
| 0.515 | +0.5630 | **+0.0153** | -0.0005 |
| 0.530 | +0.5732 | **+0.0051** | -0.0009 |
| 0.550 | +0.5900 | **-0.0117** | +0.0002 |
| 0.580 | +0.5646 | **+0.0137** | -0.0008 |
| 0.620 | +0.5647 | **+0.0136** | -0.0023 |

target gap = +0.0893 (rf105b, same engine) => **p\* = 0.515** (gap +0.0153); realised G = -0.0005 = size conditioning is ZERO by construction.

[calibration 14.0s]

## A3-2 c105b's decomposition applied to sign processes whose truth we know

5 synthetic sign draws x 2 permutation draws per variant.

| sign process | size conditioning? | realised G | zeta | gap | N3-big | **close_big** | N3-small | **close_small** |
|---|---|---|---|---|---|---|---|---|
| S-uniform (p*) | NONE by construction | +0.0002 | +0.5811 | -0.0028 | +0.5787 | **85%** | +0.5947 | **-484%** |
| S-sized (observed profile) | the observed gradient | +0.0283 | +0.5676 | +0.0106 | +0.5738 | **58%** | +0.5835 | **149%** |
| REAL gold (c105b published) | unknown - the question | +0.0284 | +0.4917 | +0.0808 | +0.5681 | **94%** | +0.5135 | **27%** |
| REAL gold (rf105b, fresh seed) | unknown - the question | +0.0284 | +0.4917 | +0.0893 | +0.5594 | **76%** | +0.5016 | **11%** |

total runtime 35.0s