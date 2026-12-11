# [REFUTE] cycle104 / attack 1 - small-sample inference on c104c's stored draws

B = 12 draws (seed 104304). Nothing re-simulated here: this is c104c's own output, re-read.

## R2  the reported `z` is a t(B-1) statistic, and the MC error of the null mean is missing

family = 6 cells -> Bonferroni two-sided alpha = 0.05/6 = 0.008333
  normal critical value  |z| > 2.638   <- the line c104 used (quoted as 2.64)
  t(11) critical value   |t| > 3.208   <- the correct line for B=12 draws

| market | window | REAL-null | null sd | c104 `z` | **correct t** | two-sided p(t) | passes Bonferroni (t)? |
|---|---|---|---|---|---|---|---|
| XAU | IS 2010-2017 | -0.0899 | 0.0300 | -3.00 | **-2.88** | 0.0150 | NO |
| XAU | OOS 2018-26H1 | -0.0845 | 0.0204 | -4.14 | **-3.98** | 0.0022 | **YES** |
| US500 | IS 2018-2021 | -0.0229 | 0.0406 | -0.56 | **-0.54** | 0.5984 | NO |
| US500 | OOS 2022-26H1 | -0.0277 | 0.0421 | -0.66 | **-0.63** | 0.5401 | NO |
| US100 | IS 2018-2021 | +0.0626 | 0.0428 | +1.46 | **+1.41** | 0.1875 | NO |
| US100 | OOS 2022-26H1 | +0.0200 | 0.0336 | +0.60 | **+0.57** | 0.5787 | NO |

MC-error inflation of the denominator = sqrt(1+1/12) = 1.0408 (+4.1%).

=> XAU **IS**  : t = -2.88 vs t(11) Bonferroni line 3.208  -> **FAILS**  (raw two-sided p = 0.0150, not < 0.0083)
=> XAU **OOS** : t = -3.98 vs 3.208 -> **CLEARS**

**c104 の『6 セル族の Bonferroni 閾 |z|>2.64 を両窓でクリア』は破壊**: 12 draw で推定した sd を正規分布の臨界値と比べたことによる。t(11) では在窓は通らない（族補正なしの素の p でも 0.0129）。

## R6  pseudo-REAL calibration: is the `z` scale itself sound?

For each cell, put null draw i where REAL sits and build t from the other B-1 draws
(leave-one-out). Under the null these pseudo-t must look like t(B-2) - sd near 1.

| market | window | pseudo-t mean | **pseudo-t sd** | max abs | frac abs>2.64 |
|---|---|---|---|---|---|
| XAU | IS 2010-2017 | -0.008 | **1.104** | 2.02 | 0.000 |
| XAU | OOS 2018-26H1 | -0.056 | **1.182** | 2.88 | 0.083 |
| US500 | IS 2018-2021 | +0.019 | **1.118** | 2.28 | 0.000 |
| US500 | OOS 2022-26H1 | -0.093 | **1.248** | 3.17 | 0.083 |
| US100 | IS 2018-2021 | -0.014 | **1.171** | 2.59 | 0.000 |
| US100 | OOS 2022-26H1 | +0.011 | **1.093** | 1.87 | 0.000 |

pooled over 72 pseudo-REALs: mean -0.024, sd 1.113, frac |t|>2.64 = 0.028 (nominal under t(10) = 0.025)

=> **私の攻撃 R6 は失敗 = z の尺度は健全**（擬似 t の sd = 1.113、事前固定の線 1.5）。問題は分布の裾と族の数だけで、符号置換帰無そのものは偏っていない。

## R3  'only gold departs' is a difference-in-differences that c104 never tested

Gold and index series are independent, so pair draw i of each to get the null of the
DiD (diff_gold - diff_index) directly; sd matches sqrt(sd_g^2+sd_i^2).

| contrast | diff_gold | diff_index | **DiD** | DiD null sd | t | p | separated? |
|---|---|---|---|---|---|---|---|
| XAU IS  vs US500 | -0.0899 | -0.0229 | **-0.0670** | 0.0613 | -1.09 | 0.298 | NO |
| XAU OOS vs US500 | -0.0845 | -0.0277 | **-0.0568** | 0.0460 | -1.23 | 0.243 | NO |
| XAU IS  vs US100 | -0.0899 | +0.0626 | **-0.1525** | 0.0568 | -2.69 | 0.021 | **YES** |
| XAU OOS vs US100 | -0.0845 | +0.0200 | **-0.1045** | 0.0371 | -2.81 | 0.017 | **YES** |

=> 2/4 の対比で |t| > 1.96。US500 との対比は**どちらの窓でも分離しない**。

### R3b  指数の『帰無内』は検出力の不在（MDE 対 金の効果量）

| market | window | n | null sd | MDE (2 sd) | 金の効果 0.085 を検出できるか | 乖離の符号 |
|---|---|---|---|---|---|---|
| US500 | IS 2018-2021 | 13,261 | 0.0406 | 0.0845 | yes | - |
| US500 | OOS 2022-26H1 | 15,621 | 0.0421 | 0.0876 | **NO** | - |
| US100 | IS 2018-2021 | 14,306 | 0.0428 | 0.0890 | **NO** | + |
| US100 | OOS 2022-26H1 | 16,018 | 0.0336 | 0.0699 | yes | + |

金の平均効果量 |0.085| に対し、指数 4 セルの MDE は 0.070〜0.089。
**US500 は在外とも金と同符号（−）で、効果量は金の 1/3。検出力が無いので『帰無内』は『効果が無い』を意味しない。**

## R5-pre  族の大きさの再計算（c104 は 6 と申告）

- c104 §1 の 4 spec x 6 cells: **24**
- c104b A2 活動閾値 k x3: **3**
- c104b A0 定義パリティ x2: **2**
- c104 §5 尺度掃引 L x4 (x2 市場): **8**
- c104c 符号帰無 6 cells: **6**
- 合計 = **43** 本の ζ 推定が本サイクル内で走った（c104c の 6 はその部分集合）。
- 族を 43 とすると Bonferroni 両側 alpha = 0.00116 -> t(11) 臨界 **4.346**
  （正規基準なら |z| > 3.248）
- この族だと **XAU 外の t = -3.98 も t(11) 臨界 4.346 を通らない** ⇒ **NDRAW を増やす以外に救う道は無い**（df が足りない）。これが attack 2 の動機。
