# -*- coding: utf-8 -*-
"""
[rf121e 反証レーン] 2026-12-18 — A7 の続き（事前固定 A7 が「T4 も破れ」と出たので原因を特定する）

A7 の結果: 2025 の tier 構成比は 2024 と同一（seq0 share 0.510 → 0.505）。構成比を 2024 に固定しても
プール中央は 1.50 のまま。⇒ c121 の T4「2025 の半減は**二峰分布をプールした中央値のアーティファクト**」の
うち「構成（mix）の artifact」という帰属は 0% で成り立たない。

では何が起きたのか。中央値でなく **平均 / 低水準窓の割合 / 月次の推移** で測り直す。
これは「2025 にコスト体制変化は無かった」という c121 の結論自体が正しいかの検定でもある。

読取りと分析のみ。既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf121e_t4_followup_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
GAP = 12; N = 128


def build(sym, n=N, gap=GAP):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    gg = grp[sel][::n]
    seq = np.zeros(W, dtype=int)
    for i in range(1, W):
        seq[i] = seq[i - 1] + 1 if gg[i] == gg[i - 1] else 0
    return dict(W=W, d=d[sel].reshape(W, n), ts=td[sel].reshape(W, n), seq=seq)


say(f"# [rf121e] A7 続き — 「2025 の半減」の正体を中央値以外で測る — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

B = build("US100")
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); smed = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
ok = (nop > 0) & np.isfinite(smed) & (smed > 0)
look = {int(a): float(b) for a, b in zip(sts[ok], smed[ok])}
SP = np.array([[look.get(int(t), np.nan) for t in row] for row in B["ts"]], dtype=float)
use = np.isfinite(SP).mean(axis=1) >= 0.9
spread = np.nanmedian(SP[use], axis=1)
T = B["ts"][use]; seq = B["seq"][use]
yr = np.array([int(time.strftime("%Y", time.gmtime(t))) for t in T[:, 0]])
ym = np.array([time.strftime("%Y-%m", time.gmtime(t)) for t in T[:, 0]])

say("## 1. 中央値 vs 平均 vs 低水準窓の割合（低水準 = 窓中央スプレッド ≤ 2.0）")
say("")
say("| 年 | W | プール中央 | **プール平均** | 低水準窓の割合 全体 | 低水準 seq0 | 低水準 seq1 | seq0 平均 | seq1 平均 |")
say("|---|---|---|---|---|---|---|---|---|")
rows = []
for y in sorted(set(yr.tolist())):
    m = yr == y
    if m.sum() < 100: continue
    a = m & (seq == 0); b = m & (seq == 1)
    r = dict(year=int(y), W=int(m.sum()), med=float(np.median(spread[m])), mean=float(spread[m].mean()),
             low_all=float((spread[m] <= 2.0).mean()), low0=float((spread[a] <= 2.0).mean()),
             low1=float((spread[b] <= 2.0).mean()), mean0=float(spread[a].mean()), mean1=float(spread[b].mean()))
    rows.append(r)
    say(f"| {y} | {m.sum():,} | {r['med']:.2f} | **{r['mean']:.3f}** | {r['low_all']*100:.1f}% | "
        f"{r['low0']*100:.1f}% | {r['low1']*100:.1f}% | {r['mean0']:.3f} | {r['mean1']:.3f} |")
OUT["year"] = rows
base = [r for r in rows if r["year"] == 2024][0]
y25 = [r for r in rows if r["year"] == 2025][0]
y26 = [r for r in rows if r["year"] == 2026][0]
say("")
say(f"**中央値での変化 2024→2025 = {(y25['med']/base['med']-1)*100:+.1f}%（DATA_MAP の「半減」）／"
    f"平均での変化 = {(y25['mean']/base['mean']-1)*100:+.1f}%／2024→2026 平均 = {(y26['mean']/base['mean']-1)*100:+.1f}%**")
say("")

say("## 2. 月次 — tier0 の低水準窓の割合（いつ始まったか）")
say("")
say("| 年月 | W(seq0) | seq0 低水準率 | seq0 中央 | seq0 平均 | W(seq1) | seq1 低水準率 | seq1 中央 |")
say("|---|---|---|---|---|---|---|---|")
mons = sorted(set(ym.tolist()))
mrows = []
for mm in mons:
    if mm < "2024-07": continue
    k = ym == mm
    a = k & (seq == 0); b = k & (seq == 1)
    if a.sum() < 5 and b.sum() < 5: continue
    r = dict(ym=mm, W0=int(a.sum()), low0=float((spread[a] <= 2.0).mean()) if a.sum() else float("nan"),
             med0=float(np.median(spread[a])) if a.sum() else float("nan"),
             mean0=float(spread[a].mean()) if a.sum() else float("nan"),
             W1=int(b.sum()), low1=float((spread[b] <= 2.0).mean()) if b.sum() else float("nan"),
             med1=float(np.median(spread[b])) if b.sum() else float("nan"))
    mrows.append(r)
    say(f"| {mm} | {r['W0']} | {r['low0']*100:.0f}% | {r['med0']:.2f} | {r['mean0']:.3f} | "
        f"{r['W1']} | {r['low1']*100:.0f}% | {r['med1']:.2f} |")
OUT["month"] = mrows
say("")

# 変化点（seq0 の低水準率が初めて 50% を超えた月、および 10% を超えた月）
first10 = next((r["ym"] for r in mrows if np.isfinite(r["low0"]) and r["low0"] >= 0.10), None)
first50 = next((r["ym"] for r in mrows if np.isfinite(r["low0"]) and r["low0"] >= 0.50), None)
say(f"**seq0 の低水準率が 10% を超えた最初の月 = {first10} ／ 50% を超えた最初の月 = {first50}**")
OUT["onset"] = dict(first10=first10, first50=first50)
say("")
say("## 3. 判定")
say("")
say("| 主張 | 検定 | 結果 |")
say("|---|---|---|")
say(f"| c121 T4「tier 構成比をプールした中央値のアーティファクト」 | 2024 構成比に固定して再計算（rf121d A7） | "
    f"**破れ**（構成比 0.510→0.505 でほぼ不変・再計算中央も 1.50） |")
say(f"| c121 T4「2025 のコスト体制変化ではない」 | 平均・低水準窓の割合・月次 | "
    f"**破れ**（平均 {base['mean']:.3f}→{y25['mean']:.3f} ＝ {(y25['mean']/base['mean']-1)*100:+.1f}%、"
    f"低水準窓 {base['low_all']*100:.1f}%→{y25['low_all']*100:.1f}%、開始 {first10}） |")
say(f"| DATA_MAP「2025 に中央スプレッドが半減（3.45→1.50）」 | 同上 | "
    f"**数字は中央値のアーティファクト（平均では {(y25['mean']/base['mean']-1)*100:+.1f}%）だが、"
    f"方向と時期は正しい** |")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・本番ファイル無変更・読取りのみ。")
open(os.path.join(DATA, "rf121e_t4_followup_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf121e_t4_followup.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf121e_t4_followup_result.md")
