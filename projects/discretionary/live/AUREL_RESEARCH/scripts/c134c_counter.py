# -*- coding: utf-8 -*-
"""
[c134c] 2026-12-23 cycle134 — 自分の結論に対する**最も重大な反証をコードで**（補遺 C）＋ F2/F4 の修理後再評価。
  (A) 唯一生き残ったセル（XAU 外 A=+0.232）は **1 年の人工物か**（leave-one-year-out）。
  (B) 主表の見出し（生 ac1 +0.44/+0.60 → MA13 残差 +0.06/+0.23）は「どれだけがトレンドか」を分散で言い直す。
  (C) F2/F4 を **c134b D1 で修理した信頼性**（ランダム分割 SB）で再評価。
      split-half 信頼性(SB) は定義上『月平均分散のうち真の分散の割合』＝ **雑音込み ac1 の上限そのもの**。
      事前固定の判定は変えない（数字を見てから条項を緩めない）。修理は**記録**であって**差し替えではない**。
既存キャッシュのみ・新規 scan ゼロ・R(損益) 不使用・発注ゼロ。
出力: data/c134c_counter.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}
MIN_W = 20; MA = 13; T2020 = 1577836800; T2023 = 1672531200
ASSETS = ["XAU", "US500", "US100"]


def ac(v, k=1):
    v = np.asarray(v, float)
    if len(v) < k + 8: return np.nan
    a, b = v[:-k], v[k:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))


def trend_ma(ser, w=MA):
    n = len(ser); h = w // 2; out = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - h), min(n, i + h + 1)
        out[i] = ser[lo:hi].mean()
    return out


Z = np.load(os.path.join(DATA, "c134_delta_cache.npz"))
MAIN = json.load(open(os.path.join(DATA, "c134_monthly_state.json"), encoding="utf-8"))
FWD = json.load(open(os.path.join(DATA, "c134b_forward.json"), encoding="utf-8"))

say("# [c134c] 最も重大な反証をコードで ＋ F2/F4 の修理後再評価 — " + time.strftime('%Y-%m-%d %H:%M'))
say("")

# ---------- (A) leave-one-year-out ----------
say("## (A) 反証 — 唯一生き残ったセル `XAU 外 A=+0.232` は **1 年の人工物か**（leave-one-year-out）")
say("")
d = Z["XAU_delta"]; t0 = Z["XAU_t0"]
mo = np.asarray(t0, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
yr = np.asarray(t0, dtype="datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
LOO = {}
for lab, m in [("IS 2010-2019", t0 < T2020), ("OOS 2020-2026H1", t0 >= T2020)]:
    um = np.unique(mo[m])
    ks = [k for k in um if (m & (mo == k)).sum() >= MIN_W]
    ser = np.asarray([float(d[m & (mo == k)].mean()) for k in ks])
    yk = np.asarray([int(np.asarray(k, dtype="datetime64[M]").astype("datetime64[Y]").astype(int)) + 1970 for k in ks])
    full = ac(ser - trend_ma(ser), 1)
    rows = []
    for y in np.unique(yk):
        s2 = ser[yk != y]
        rows.append((int(y), float(ac(s2 - trend_ma(s2), 1)), int((yk == y).sum())))
    vals = np.asarray([r[1] for r in rows])
    LOO[lab] = dict(full=full, rows=rows, min=float(np.nanmin(vals)), max=float(np.nanmax(vals)),
                    sign_flip=bool(np.nanmin(vals) * full < 0))
    say(f"**{lab}** — 全期間 A = **{full:+.3f}** / 1 年抜きの範囲 **[{np.nanmin(vals):+.3f}, {np.nanmax(vals):+.3f}]** "
        f"/ 符号反転する年: {[r[0] for r in rows if r[1]*full < 0] or 'なし'}")
    say("")
    say("| 抜いた年 | " + " | ".join(str(r[0]) for r in rows) + " |")
    say("|---|" + "---|" * len(rows))
    say("| A（その年を抜く） | " + " | ".join(f"{r[1]:+.3f}" for r in rows) + " |")
    say("")
RES["LOO"] = LOO

# ---------- (B) トレンドが月次分散のどれだけか ----------
say("## (B) 見出しの言い直し — 月次 delta の分散のうち、13 か月トレンドが占める割合")
say("")
say("| 資産 | 期間 | 生 ac1 | **A(MA13残差 ac1)** | トレンドの分散割合 | 生→A で消えた割合 |")
say("|---|---|---|---|---|---|")
VB = {}
for a in ASSETS:
    dd = Z[f"{a}_delta"]; tt = Z[f"{a}_t0"]
    mo2 = np.asarray(tt, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    eras = ([("IS 2010-2019", tt < T2020), ("OOS 2020-2026H1", tt >= T2020)] if a == "XAU"
            else [("IS' 2020-2022", (tt >= T2020) & (tt < T2023)), ("OOS' 2023-2026H1", tt >= T2023)])
    for lab, m in eras:
        um = np.unique(mo2[m]); ks = [k for k in um if (m & (mo2 == k)).sum() >= MIN_W]
        if len(ks) < 16: continue
        ser = np.asarray([float(dd[m & (mo2 == k)].mean()) for k in ks])
        tr = trend_ma(ser); res = ser - tr
        r0, r1 = ac(ser, 1), ac(res, 1)
        share = float(tr.var() / ser.var())
        VB[f"{a}|{lab}"] = dict(raw=r0, A=r1, trend_var_share=share,
                                killed=float(1 - r1 / r0) if abs(r0) > 1e-9 else None)
        say(f"| {a} | {lab} | {r0:+.3f} | **{r1:+.3f}** | {share:.0%} | "
            f"{(f'{1-r1/r0:+.0%}' if abs(r0) > 1e-9 else 'n/a')} |")
RES["trend_share"] = VB
say("")

# ---------- (C) F2/F4 の修理後再評価 ----------
say("## (C) F2/F4 の修理後再評価 — split-half 信頼性(SB) ＝ 定義上『雑音込み ac1 の上限』そのもの")
say("")
say("**判定は変えない**（事前固定の条項を数字を見てから緩めない・cycle132 と同じ規律）。これは**記録**。")
say("")
say("| 資産 | 期間 | 生 ac1 | 上限: 事前固定の分散分解 | 上限: **奇/偶 R(SB)（事前固定・alias 済）** | 上限: **ランダム分割 R(SB)（修理後）** | F4 登録時 | **F4 修理後** |")
say("|---|---|---|---|---|---|---|---|")
F4 = {}
for key, cell in MAIN["cells"].items():
    d1 = FWD["D1_reliability"].get(key, {})
    raw = cell["raw_ac1"]; c_old = cell["ceiling"]
    sb_oe = d1.get("sb_oe"); sb_rn = d1.get("sb_rand")
    fire_old = bool(raw > c_old)
    fire_new = bool(sb_rn is not None and raw > sb_rn)
    F4[key] = dict(raw=raw, ceiling_prereg=c_old, sb_oddeven=sb_oe, sb_random=sb_rn,
                   fire_prereg=fire_old, fire_repaired=fire_new)
    a, lab = key.split("|")
    say(f"| {a} | {lab} | {raw:+.3f} | {c_old:.3f} | {sb_oe:+.3f} | **{sb_rn:+.3f}** | "
        f"{'FIRE' if fire_old else 'no'} | **{'FIRE' if fire_new else 'no'}** |")
RES["F4_repaired"] = F4
say("")
say("- **F2（信頼性 < 0.30）**: 事前固定の推定量（奇/偶）では `XAU 在 = 0.245` → **発火**。")
say("  修理後（ランダム分割）は `0.548` → 発火しない。**事前固定どおり発火として記録し、判定は維持する。**")
say("- **F4（生 ac1 が上限を超える）**: 修理後の上限でも **指数 外' の 2 セルは超えたまま** ＝ 指数の月次 delta は")
say("  『遅い信号 + 月をまたいで独立な雑音』の分解に収まらない。指数セルでは主張しない。")
say("")

say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュのみ・新規 scan ゼロ・R(損益) 不使用。")
open(os.path.join(DATA, "c134c_counter.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "c134c_counter.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
