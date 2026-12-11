# c104c - the exact sign-permutation null (V and phi held BIT-IDENTICAL)

Definitional parity: ALL markets close-only (|dclose| steps, close-only range). Weekend-free
windows, year x hour FE, day-cluster SE. L=274, GAP=15, STEP=17, N3 draws = 12.

Null N3: randomise the SIGN of every 5-min increment, keep |increment| in place.
  => identical V, phi, price, FE cells; only the window RANGE changes.
  => tests exactly one thing: does the DIRECTIONAL structure of increments matter?

| market | window | n | clusters | **REAL zeta** | cluster se | **null mean(N3)** | null sd | **REAL - null** | z | perm p (one-sided) | null mean = 0.5? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| XAU | IS 2010-2017 | 28,384 | 2,018 | **+0.4797** | 0.0232 | **+0.5696** | 0.0300 | **-0.0899** | -3.00 | 0.077 | NO (0.570) |
| XAU | OOS 2018-26H1 | 30,302 | 2,152 | **+0.4917** | 0.0214 | **+0.5762** | 0.0204 | **-0.0845** | -4.14 | 0.077 | NO (0.576) |
| US500 | IS 2018-2021 | 13,261 | 940 | **+0.5425** | 0.0385 | **+0.5654** | 0.0406 | **-0.0229** | -0.56 | 0.385 | cannot reject |
| US500 | OOS 2022-26H1 | 15,621 | 1,112 | **+0.6056** | 0.0513 | **+0.6333** | 0.0421 | **-0.0277** | -0.66 | 0.231 | NO (0.633) |
| US100 | IS 2018-2021 | 14,306 | 1,015 | **+0.6606** | 0.0418 | **+0.5980** | 0.0428 | **+0.0626** | +1.46 | 0.846 | NO (0.598) |
| US100 | OOS 2022-26H1 | 16,018 | 1,140 | **+0.6148** | 0.0373 | **+0.5948** | 0.0336 | **+0.0200** | +0.60 | 0.692 | NO (0.595) |

[cells done 32.4s]

## 読み

REAL < null  => 増分の符号構造が器を**縮める**（劣拡散・平均回帰的）。
REAL > null  => 符号構造が器を**広げる**（超拡散・トレンド的）。
REAL = null  => 符号は無関係＝ zeta の水準は振幅分布とクラスタリングだけで決まる（＝ `zeta=0.5` 着地に
                subordination の含意は無い）。
