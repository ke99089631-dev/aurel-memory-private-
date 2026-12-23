# -*- coding: utf-8 -*-
"""
[rf134c] 2026-12-23 反証レーン — RF3（時代ラベルの選択＝ローリング 78 か月窓）＋ RF4（順序情報ゼロのプラセボ）。

標的: c134 §6 の唯一の生存セル **XAU OOS 2020-2026H1 の A = +0.232**。
事前固定: data/rf134_prereg.md §2 RF3 / RF4。

関数の出典（方法論 448）:
  load / windows / rec_count / Ntot = scripts/rf133_common.py L18-56（= c133c L28-51 とビット単位同一）
  ac / trend_ma / stat_resid_ac1 / monthly 規約 = scripts/c134_monthly_state.py L58-117
出力: data/rf134c_rolling_placebo.json / .md
既存 npz のみ・新規 scan ゼロ・MT5 非接続・R 不使用・発注ゼロ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
sys.path.insert(0, HERE)
from rf133_common import load, windows, Ntot          # c133c とビット単位同一

T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

MA = 13; MIN_W = 20; B_PERM = 40; N_WIN = 128
CLAIM = 0.232; T2020 = 1577836800
WIN_MO = 78          # 標的セルの月数
PLACEBO_DRAWS = 5
RES = {}


# ---------- c134_monthly_state.py L58-86 と同一（改変禁止） ----------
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


def stat_resid_ac1(ser):
    return ac(ser - trend_ma(ser), 1)


def monthly_mean(delta, t0, mask, min_w=MIN_W):
    mo = np.asarray(t0, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    um = np.unique(mo[mask]); ser = []; keys = []; ns = []
    for k in um:
        s = mask & (mo == k)
        nw = int(s.sum())
        if nw >= min_w:
            ser.append(float(delta[s].mean())); keys.append(int(k)); ns.append(nw)
    return np.asarray(ser), np.asarray(keys), np.asarray(ns)


say("# [rf134c] RF3（ローリング 78 か月）/ RF4（順序ゼロ・プラセボ） — " + time.strftime('%Y-%m-%d %H:%M'))
say("")
say("事前固定: `data/rf134_prereg.md` §2。標的 = c134 §6 `XAU OOS A=+0.232`。既存 npz のみ・R 不使用。")
say("")

# ================= RF3: ローリング 78 か月窓 =================
Z = np.load(os.path.join(DATA, "c134_delta_cache.npz"))
dl = Z["XAU_delta"]; t0 = Z["XAU_t0"]
ser_all, keys_all, ns_all = monthly_mean(dl, t0, np.ones(len(t0), bool))
say("## RF3（補遺 D2 遵守: R でも勝率でもない**構造統計**なので長期窓を母数に使う。長期平均を edge 判定に流用しない）")
say("")
say(f"- XAU 全史の月次系列: **{len(ser_all)} か月**（キー {keys_all[0]}–{keys_all[-1]} / 暦 {keys_all[-1]-keys_all[0]+1} か月 / 欠損 {keys_all[-1]-keys_all[0]+1-len(ser_all)}）")
roll = []
for s in range(0, len(ser_all) - WIN_MO + 1):
    seg = ser_all[s:s + WIN_MO]
    roll.append(dict(start=int(keys_all[s]), end=int(keys_all[s + WIN_MO - 1]),
                     A=float(stat_resid_ac1(seg)), raw=float(ac(seg, 1))))
rv = np.array([r["A"] for r in roll], float)
frac = float(np.mean(rv >= CLAIM))
pct = float((rv < CLAIM).mean() * 100)
oos_start = int(np.searchsorted(keys_all, 600))
say(f"- **{len(roll)} 本**の 78 か月窓（1 か月刻み・**重複しているので独立本数は約 {len(ser_all)//WIN_MO} 本**）")
say("")
say("| 統計 | 値 |")
say("|---|---|")
say(f"| ローリング `A` の中央値 | **{np.median(rv):+.3f}** |")
say(f"| 5–95 パーセンタイル | [{np.percentile(rv,5):+.3f}, {np.percentile(rv,95):+.3f}] |")
say(f"| 最小 / 最大 | {rv.min():+.3f} / {rv.max():+.3f} |")
say(f"| **`A >= +0.232` の割合** | **{frac:.1%}** |")
say(f"| +0.232 のパーセンタイル順位 | **{pct:.0f}** |")
say(f"| 標的窓（2020-01 開始, index {oos_start}）の `A` | {roll[oos_start]['A']:+.3f} |")
say(f"| 在窓（2010-01 開始, index 0）の `A`（78 か月版） | {roll[0]['A']:+.3f} |")
say("")
# 開始年ごとの要約
say("| 窓の開始年 | 本数 | `A` の中央値 | `A` の範囲 |")
say("|---|---|---|---|")
yr = np.array([1970 + r["start"] // 12 for r in roll])
for y in np.unique(yr):
    v = rv[yr == y]
    say(f"| {y} | {len(v)} | {np.median(v):+.3f} | [{v.min():+.3f}, {v.max():+.3f}] |")
rf3_broken = bool(frac >= 0.33)
RES["RF3"] = dict(n_windows=len(roll), median=float(np.median(rv)), p5=float(np.percentile(rv, 5)),
                  p95=float(np.percentile(rv, 95)), min=float(rv.min()), max=float(rv.max()),
                  frac_ge_claim=frac, percentile_of_claim=pct,
                  target_window_A=roll[oos_start]["A"], first_window_A=roll[0]["A"],
                  roll=roll, broken=rf3_broken)
say("")
say(f"- **RF3 判定**: BROKEN 条件（`A >= +0.232` の窓が 33% 以上）→ 実測 **{frac:.1%}** → **{'BROKEN' if rf3_broken else '不発火'}**")
say("")

# ================= RF4: 順序情報ゼロのプラセボ =================
say("## RF4 — プラセボ（観測側を窓内置換 1 ドローに差し替え ＝ 真の順序情報が構成的にゼロ）")
say("")
say("配信特性・月内窓数・ボラ構造・月数・集計規約・統計量は**完全に同一**。違いは「実順序か置換順序か」だけ。")
say("")
D = load("XAU"); w = windows(D, n=N_WIN)
X = w["X"]; mask = (w["t0"] >= T2020)
say(f"- 窓 {w['W']:,} 本 / 標的期間の窓 {int(mask.sum()):,} 本（c134 と同一構成: 8,500 / —）")
# 実順序の再計算（G0 の二重確認）
rg0 = np.random.default_rng(20261223)
acc = np.zeros(X.shape[0])
for _ in range(B_PERM):
    P = rg0.random(X.shape).argsort(axis=1)
    acc += Ntot(np.take_along_axis(X, P, axis=1))
d_real = Ntot(X) - acc / B_PERM
s_real, _, _ = monthly_mean(d_real, w["t0"], mask)
A_real = stat_resid_ac1(s_real)
say(f"- 実順序の再計算（seed 20261223・c134 と同一）: `A` = **{A_real:+.3f}**（c134 = +0.232 / キャッシュ非依存の二重確認）")
say("")
say("| プラセボ draw | 月数 | 生 ac1 | **`A`** | >= +0.232? |")
say("|---|---|---|---|---|")
PL = []
for k in range(PLACEBO_DRAWS):
    rg = np.random.default_rng(31400 + k)
    P0 = rg.random(X.shape).argsort(axis=1)
    X0 = np.take_along_axis(X, P0, axis=1)          # 観測側 = 置換 1 ドロー
    acc = np.zeros(X.shape[0])
    for _ in range(B_PERM):
        P = rg.random(X.shape).argsort(axis=1)
        acc += Ntot(np.take_along_axis(X0, P, axis=1))
    d_pl = Ntot(X0) - acc / B_PERM
    s_pl, _, _ = monthly_mean(d_pl, w["t0"], mask)
    Ap = stat_resid_ac1(s_pl); rp = ac(s_pl, 1)
    PL.append(dict(draw=k, months=len(s_pl), raw=float(rp), A=float(Ap), delta_mean=float(d_pl.mean())))
    say(f"| {k} | {len(s_pl)} | {rp:+.3f} | **{Ap:+.3f}** | {'**YES**' if Ap>=CLAIM else 'no'} |")
pa = np.array([p["A"] for p in PL], float)
say("")
say(f"- プラセボ `A` の平均 **{pa.mean():+.3f}** / sd {pa.std(ddof=1):.3f} / 範囲 [{pa.min():+.3f}, {pa.max():+.3f}]")
say(f"- プラセボの `delta` 平均 = {np.mean([p['delta_mean'] for p in PL]):+.4f}（実順序は −3.0 付近 ＝ 順序情報が構成的に消えていることの確認）")
rf4_broken = bool(pa.mean() >= 0.116 or (pa >= CLAIM).sum() >= 2)
RES["RF4"] = dict(A_real_recomputed=float(A_real), placebo=PL, mean=float(pa.mean()),
                  sd=float(pa.std(ddof=1)), n_ge_claim=int((pa >= CLAIM).sum()), broken=rf4_broken)
say(f"- **RF4 判定**: BROKEN 条件（平均 ≥ +0.116 または 5 本中 2 本以上が ≥ +0.232）→ **{'BROKEN' if rf4_broken else '不発火'}**")
say("")

# 重複・先読みの構造チェック
say("## 付随: 重複／先読みの構造チェック")
say("")
say(f"- 窓は `reshape` による**非重複**（同一 index は 1 窓にしか入らない）⇒ 隣接月が同じバーを共有しない: 構造上 **PASS**")
say(f"- `delta` は窓内情報のみ・月平均は当月の窓のみ ⇒ 月次系列の生成に先読みなし")
say(f"- ただし `A` は**中心化 MA13**（±6 か月の未来）を引くので**因果的に計算できない記述統計**。実運用には使えない（c134 §5-2 の前向き予測が独立にこれを示している）")
say("")
say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz のみ・新規 scan ゼロ・R 不使用。")

open(os.path.join(DATA, "rf134c_rolling_placebo.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "rf134c_rolling_placebo.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
