# c105b - targeted sign null: is the range shrinkage carried by the BIG increments?

Design parity with c104c (L=274, GAP=15, STEP=17, year x hour FE, day-cluster SE, close-only,
weekend-free). 10 draws per variant. |step| never moves => V, phi, price, FE bit-identical.

  N3-all   : randomise the sign of EVERY increment            (= c104c's null)
  N3-big   : randomise the sign of the TOP-QUINTILE |step| only, all other signs REAL
  N3-small : randomise the sign of the BOTTOM-80% |step| only, all other signs REAL

Pre-registered P5: N3-big closes >=50% of the REAL -> N3-all gap; N3-small closes <50%.
Pre-registered P6: US500 OOS shows no significant movement in either variant.

| market | window | n | **REAL** | **N3-all** | gap | N3-big | 閉じた% | N3-small | 閉じた% | big が動かす Σ\|step\| 份 | 比例超過 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| XAU | IS 2010-2017 | 28,385 | **+0.4797** | **+0.5867** (sd 0.0272) | +0.1070 | +0.5636 (sd 0.0223) | **78%** | +0.5521 (sd 0.0202) | **68%** | 0.625 | 1.25x |
| XAU | OOS 2018-26H1 | 30,303 | **+0.4917** | **+0.5725** (sd 0.0219) | +0.0808 | +0.5681 (sd 0.0130) | **94%** | +0.5135 (sd 0.0116) | **27%** | 0.625 | 1.51x |
| US500 | OOS 2022-26H1 | 15,622 | **+0.6056** | **+0.6341** (sd 0.0467) | +0.0285 | +0.6125 (sd 0.0333) | **24%** | +0.6066 (sd 0.0143) | **3%** | 0.625 | 0.39x |

「閉じた%」= (variant - REAL) / (N3-all - REAL)。100% ＝ その符号群だけで全部説明できる。
「比例超過」= 閉じた% ÷ その群が担う Σ|step| 份。1.0 なら大きさに比例しただけ・>1 なら
              大きい増分の符号構造に**集中**している。

total runtime 39.2s