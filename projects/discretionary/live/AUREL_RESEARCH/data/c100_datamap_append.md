
---

## cycle100 追記（2026-12-10）— 計測器の在庫・被覆の穴・換算器の定数

### A. ★被覆の穴（最重要・これを知らないと在外検定が静かに壊れる）

**履歴側の計測器は 1 つもライブ窓を覆っていない。**

| 資源 | 最終時刻 | ライブ窓（2026-09-15〜現在）の被覆 | 区分 |
|---|---|---|---|
| `data/macro/XAU_m5_ohlc.npz` | **2026-06-30 23:55** | **なし** | 実験可（2010-01-01〜2026-06-30・1,728,576 本・ts/open/high/low/close） |
| `data/macro/XAU_m5_close.npz` | 2026-06-30 23:55 | なし | 実験可（同期間） |
| `data/macro/XAU_daily_er.csv` | **known 2026-07-01** | **なし**（6,002 行・`day,ts_last,known,lc,er20,er60,vol20,p_*`。`lc` は **log price**・`vol20` は日次対数リターン sd） | 実験可（〜2026-07-01） |
| `data/macro/GVZCLS.csv` | 2026-11-09 | 部分（9/15〜11/9） | 実験可 |
| `data/c1_reaccel_paths_2010_2026.json` | entry 2026-06-30 | なし | 実験可（19,404 本・`frozen {MIN_SL_W 3.0, FEED_TOL 0.1, TRIG_SPREAD 0.22, MAX_HOLD 288}`） |
| `setup_ledger.jsonl`（本番・読取のみ） | **継続中（追記式）** | 全部 | 実験可（下記 C） |

⇒ **ライブ↔履歴を同時期で対照する手段は現在ゼロ**（cycle97 が「重なり 0 秒」と書いた件の一般形）。**ライブ窓の分析は台帳内蔵の特徴量だけで行うこと。**
⇒ **needs data ★最優先**: `XAU_m5_ohlc.npz` と `XAU_daily_er.csv` の 2026-07-01 以降への延長（AUREL main がオフラインで構築）。

### B. ★罠: `known <= t` は先読みを防ぐが「古すぎ」を防がない（方法論 302）

終わった系列に `searchsorted(..., 'right')-1` を当てると、**系列終了後の全標本に最終行が無言で付く**。cycle100 では**ライブ 556 本すべてに 2026-07-01 の 1 行**が付き、スクリプトは `usable 556/556` と印字した（x の分散が消えて bootstrap が空になりクラッシュして初めて発覚）。
**必須**: 鮮度ガード（daily なら `age <= 7 日`、M5 なら `age <= 1 時間`）＋ `n_usable` と同時に **`median age` を印字**。

### C. ライブ影台帳 `setup_ledger.jsonl` の特徴量（＝ ライブ窓で唯一使える計測器群）

- 畳み込み規則（cycle97 §1-0 の正本）: `kind=='setup'` を初期状態 → **同 `target` の `kind=='update'`** を時刻順に適用。`setup` 側のキーは **`id`**、`update` 側は **`target`**。
- `kind=='setup'` のキー: `id, kind, lane, pool, side, dir, wall, wall_kind, zone, mid, up, dn, entry, sl, tp, entry_time, entry_jst, entry_mode, break_time, break_jst, jst_hour, touch2, chase, reaccel, pred, v1, status, outcome, R, exit, exit_reason, exit_time, hold_bars, mfe_R, mae_R, logged_at, features`
- `features` の中身（**setup 時点で既知 = 先読みなし**）: **`atr14`**（M5 ATR・USD）・`break_str_atr`・`break_body_ratio`・`break_depth_pool`・`momentum20_pct`・`wall_touches`・`tightness_pct`・`reject_wick_ratio`
- `kind=='update'` の追加キー: `slip_pt, sl_slip_pt, slip_src, spread_pt, tp_fill_ok, chase_frozen, reaccel_frozen, frozen, waiting_resolved`
- 2026-12-10 時点の規模: 13,897 行 → 畳み込み **745 setup**／`entry`+`sl` を持つ **556**／`features.atr14` も持つ **609**（status: closed 556・invalid 53）。`lane` は**全部 '3'**（M5/15m の分離は `lane` ではできない・未確認）。
- **幾何（stop 幅・壁）の問いは `status` で絞らなくてよい**（setup 時に決まる量なのでサバイバーシップが入らない）。出口・R の問いは closed 畳み込みが必要。
- ライブ族の設計: 中位 risk 4.63 USD・**relw 11.66 bp**（cache 23.33 bp の約半分）・**3.0 USD 未満が 29.6%**（cache の床の下＝ cache に対応物が 0 本）・**床なし**。

### D. ★再構成できる計測器: M5 ATR14（両族で共有できる唯一の計測器）

`XAU_m5_ohlc.npz` から `TR = max(H−L, |H−C_prev|, |L−C_prev|)` の **SMA(14)**、entry 直前に閉じた足まで。**約 10 s**（19,404 本への付与込み）。実装 = `scripts/c100c_live_oos_atr.py` / `c100d_gate_number.py`。
- エンジンが Wilder 平滑なら水準は少しずれる（log-log の傾きには概ね無害）＝ **未確認の caveat**。
- 分布: 中位 ATR14 は cache 2010-17 **1.07** → 2018-26H1 **1.54** → 2024+ **2.68** → **live 4.35 USD**。sd(log ATR) は live **0.3897** vs cache 2024+ 0.7504 vs cache 16y 0.7252（**live は 3 か月窓なので分散が約半分 ＝ 検出力の制約**）。

### E. ★換算器（門）の定数 — 測定済みの値を正本としてここに置く

**`b1 = d log(相対 stop 幅) / d log(volatility)`（price 統制）。門は「±1sd の予測子 → implied relw %」の判定に使う。**

| 標本 | 計測器 | b1 | 95% CI |
|---|---|---|---|
| **★LIVE（床なし・現稼働点・門に使う値）** | ATR14 | **+0.5068** | **[+0.3016, +0.7289]** |
| LIVE（price 統制なし） | ATR14 | +0.6313 | — |
| cache 2024-2026H1 | ATR14 | +0.5355 | [+0.4913, +0.5810] |
| cache ∩ live ATR 帯 | ATR14 | +0.6605 | [+0.6311, +0.6882] |
| cache 16y プール（**門に使用禁止**） | ATR14 | +0.2936 | [+0.2759, +0.3102] |
| cache 2010-2017（**門に使用禁止**） | ATR14 | +0.1982 | [+0.1821, +0.2160] |
| cache 16y / 2024+ | daily vol_usd | +0.2186 / +0.3770 | [+0.1565,+0.2757] / — |
| cache 16y / 2024+ | GVZ（前日・IV） | +0.3979 / +1.2909 | — |

- **禁止（新・方法論 301）**: **16 年一括の η（+0.294）や 2010-2017 の η（+0.198）を門に使うこと。** log risk は log ATR に対して**凸**（η2 **+0.1547**）なので「16 年の η」は 16 年の ATR 分布で積分した平均局所傾きであり、**ライブが一度も居ない低 ATR 帯の重みを含む**。門換算の前に **(a) 稼働点の x 中位 (b) その点の局所 η (c) 計測器名** を印字。
- **計測器依存**: 同一標本で b1 は計測器により **3 倍**動く（近年 vol20 +0.377 / ATR +0.536 / GVZ +1.291）。1sd 正規化 `G = b1·sd(log V)` でも近年 0.241 vs 0.402 で **1.7 倍差** ⇒ **G も不変量ではない（未解決）**。
- **床の交絡（再利用可能な定数）**: `dη/d(床張付率) = −0.5279`（床の無い live 族に 3.0/4.5/6.0 USD 床を課して実測）。cache の床張付率は **IS 0.2939 / OOS 0.2289 / 2024+ 0.1393**、年別は 2010 0.273 → 2015 0.324（最大）→ 2024 0.242 → 2025 0.115 → **2026 0.018**。
- **cache の frozen 定数は年ごとに別の制約**（cycle98 の指摘の定量版）: `MIN_SL_W = 3.0` は固定 USD なので価格 3.86 倍の 16 年で意味が変わる。**床張付率は log vol 十分位でほぼ平坦**（1 位 0.321 → 9 位 0.198・10 位のみ 0.057）＝ **床は低ボラ選択的ではない**（壁の狭さはボラでは説明されない）。
