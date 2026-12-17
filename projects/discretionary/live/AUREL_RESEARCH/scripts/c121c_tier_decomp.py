# -*- coding: utf-8 -*-
"""
[c121c 研究レーン] 2026-12-18 — c121b が偶然掘り当てた 2 つの穴を塞ぐ。
(a) 「時計プロキシ」は時計ではなかった: 窓は非零 128 本 ≈ 10.7h で、2018 以降セッション構造が規則化
    （rf117d）しているため、**窓中央 UTC 時は年あたり 4〜5 値しかない ＝ 実質「セッション内の何番目の窓か」**。
    その 2 群の実測中央スプレッドが 1.49 vs 3.46（2.3 倍）だった ⇒ **スプレッドは日内の階層（tier）で決まる。**
(b) ならば「2025 の半減」は (i) 各 tier 内でのコスト低下か、(ii) 窓の tier 構成比の変化（合成効果）か。
    これは c120/c119 の「時代勾配」解釈の土台なので、Oaxaca 型で厳密に分解する。
既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用 / 本番ファイル無変更。
出力: data/c121c_tier_decomp_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
GAP = 12; N = 128; T_OOS = 1711929600


def build(sym, n=N):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    # セッション内での窓の通し番号（= tier の正体を確かめるため）
    gg = grp[sel][::n]
    seq = np.zeros(W, dtype=int)
    for i in range(1, W):
        seq[i] = seq[i - 1] + 1 if gg[i] == gg[i - 1] else 0
    return dict(W=W, d=d[sel].reshape(W, n), ts=td[sel].reshape(W, n),
                dp=np.abs(np.diff(cl))[sel].reshape(W, n), seq=seq)


def kap(S):
    return float(np.var((S > 0).mean(axis=1), ddof=1)) / (0.25 / S.shape[1])


say(f"# [c121c] 「時計」の正体 ＝ セッション内 tier ／ 2025 の半減は水準低下か構成変化か — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

B = build("US100")
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); smed = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
ok = (nop > 0) & np.isfinite(smed) & (smed > 0)
look = {int(a): float(b) for a, b in zip(sts[ok], smed[ok])}
SP = np.array([[look.get(int(t), np.nan) for t in row] for row in B["ts"]], dtype=float)
use = np.isfinite(SP).mean(axis=1) >= 0.9
spread = np.nanmedian(SP[use], axis=1); dpm = np.median(B["dp"][use], axis=1)
T = B["ts"][use]; S = np.where(B["d"][use] > 0, 1.0, -1.0); seq = B["seq"][use]
yr = np.array([int(time.strftime("%Y", time.gmtime(t))) for t in T[:, 0]])
h0 = np.array([int(time.strftime("%H", time.gmtime(t))) for t in T[:, 0]])
hm = np.array([int(time.strftime("%H", time.gmtime(t))) for t in T[:, N // 2]])

say(f"窓 = {int(use.sum()):,}（US100・スプレッド有効・2022-01〜2026-06）")
say("")
say("## 1. 「時計」の正体 — 窓中央 UTC 時 × セッション内通し番号")
say("")
say("| 窓中央 UTC 時 | W | セッション内 seq の内訳 | 中央スプレッド | 中央\\|ΔP\\| | κ |")
say("|---|---|---|---|---|---|")
t1 = []
for h in sorted(set(hm.tolist())):
    m = hm == h
    if m.sum() < 20: continue
    cs = {int(s): int((seq[m] == s).sum()) for s in sorted(set(seq[m].tolist()))}
    t1.append(dict(hour=int(h), W=int(m.sum()), seq=cs, spread=float(np.median(spread[m])),
                   dp=float(np.median(dpm[m])), kappa=kap(S[m])))
    say(f"| {h:02d} | {m.sum():,} | " + ", ".join(f"seq{k}:{v}" for k, v in cs.items())
        + f" | {np.median(spread[m]):.2f} | {np.median(dpm[m]):.3f} | {kap(S[m]):.4f} |")
OUT["hour_table"] = t1
say("")
say("| セッション内 seq | W | 中央スプレッド | 中央\\|ΔP\\| | κ | 年別 W |")
say("|---|---|---|---|---|---|")
t2 = []
for s in sorted(set(seq.tolist())):
    m = seq == s
    if m.sum() < 20: continue
    yw = {int(y): int(((yr == y) & m).sum()) for y in sorted(set(yr.tolist()))}
    t2.append(dict(seq=int(s), W=int(m.sum()), spread=float(np.median(spread[m])),
                   dp=float(np.median(dpm[m])), kappa=kap(S[m]), year_W=yw))
    say(f"| {s} | {m.sum():,} | {np.median(spread[m]):.2f} | {np.median(dpm[m]):.3f} | {kap(S[m]):.4f} | "
        + ", ".join(f"{k}:{v}" for k, v in yw.items()) + " |")
OUT["seq_table"] = t2
say("")

# ===== 2. tier = 窓中央 UTC 時（実質 2 群）での年次推移 =====
tiers = sorted(set(hm.tolist()))
tiers = [h for h in tiers if (hm == h).sum() >= 20]
say("## 2. tier（窓中央 UTC 時）× 年 の中央スプレッド — 半減は**どの tier で**起きたか")
say("")
say("| 年 | W | 全体中央 | " + " | ".join(f"h={h:02d}" for h in tiers) + " |")
say("|---|---|---|" + "---|" * len(tiers))
grid = {}
for y in sorted(set(yr.tolist())):
    m = yr == y
    if m.sum() < 100: continue
    cells = []
    for h in tiers:
        mm = m & (hm == h)
        cells.append(float(np.median(spread[mm])) if mm.sum() >= 15 else float("nan"))
    grid[int(y)] = dict(W=int(m.sum()), all=float(np.median(spread[m])), cells=cells,
                        shares=[float(((m) & (hm == h)).sum() / m.sum()) for h in tiers])
    say(f"| {y} | {m.sum():,} | {np.median(spread[m]):.2f} | "
        + " | ".join("—" if not np.isfinite(c) else f"{c:.2f}" for c in cells) + " |")
OUT["tier_year_grid"] = grid
say("")
say("| 年 | " + " | ".join(f"h={h:02d} 構成比" for h in tiers) + " |")
say("|---|" + "---|" * len(tiers))
for y, v in grid.items():
    say(f"| {y} | " + " | ".join(f"{s:.3f}" for s in v["shares"]) + " |")
say("")

# ===== 3. Oaxaca 分解（平均で厳密に分解・中央値は参考） =====
A = yr <= 2024; Bm = yr >= 2025
say("## 3. ★Oaxaca 分解 — 2022-24 → 2025-26 のスプレッド低下は「tier 内の水準低下」か「構成比の変化」か")
say("")
mA, mB = float(spread[A].mean()), float(spread[Bm].mean())
wA = np.array([float((A & (hm == h)).sum() / A.sum()) for h in tiers])
wB = np.array([float((Bm & (hm == h)).sum() / Bm.sum()) for h in tiers])
sA = np.array([float(spread[A & (hm == h)].mean()) if (A & (hm == h)).sum() else 0.0 for h in tiers])
sB = np.array([float(spread[Bm & (hm == h)].mean()) if (Bm & (hm == h)).sum() else 0.0 for h in tiers])
within = float(np.sum(wA * (sB - sA)))
mix = float(np.sum((wB - wA) * sA))
inter = float(np.sum((wB - wA) * (sB - sA)))
say(f"平均スプレッド: 2022-24 **{mA:.3f}** → 2025-26 **{mB:.3f}**（Δ = **{mB-mA:+.3f}**、{(mB/mA-1)*100:+.1f}%）")
say("")
say("| 成分 | 値 | Δ に占める割合 |")
say("|---|---|---|")
for k, v in [("tier 内の水準低下 (within)", within), ("構成比の変化 (mix)", mix), ("交互作用 (interaction)", inter)]:
    say(f"| {k} | {v:+.4f} | {v/(mB-mA)*100:+.1f}% |")
say(f"| **合計** | **{within+mix+inter:+.4f}** | 100% |")
say("")
say("| tier | 2022-24 構成比 | 2025-26 構成比 | 2022-24 平均スプレッド | 2025-26 平均スプレッド | tier 内変化率 |")
say("|---|---|---|---|---|---|")
for i, h in enumerate(tiers):
    say(f"| h={h:02d} | {wA[i]:.3f} | {wB[i]:.3f} | {sA[i]:.3f} | {sB[i]:.3f} | "
        + (f"{(sB[i]/sA[i]-1)*100:+.1f}%" if sA[i] else "—") + " |")
OUT["oaxaca"] = dict(meanA=mA, meanB=mB, within=within, mix=mix, interaction=inter,
                     tiers=[int(h) for h in tiers], wA=wA.tolist(), wB=wB.tolist(),
                     sA=sA.tolist(), sB=sB.tolist())
say("")

# ===== 4. c121b §2 の nan を正す（時計プロキシの年中央値は構成でしか動かない） =====
say("## 4. c121b §2 の `nan` の正体（訂正）")
say("")
tabIS = {}
is_m = T[:, 0] < T_OOS
for h in tiers:
    m = is_m & (hm == h)
    if m.sum() >= 10: tabIS[h] = float(np.median(spread[m]))
gl = float(np.median(spread[is_m]))
pred = np.array([tabIS.get(int(h), gl) for h in hm])
py = {int(y): float(np.median(pred[yr == y])) for y in grid}
say(f"時計プロキシ（IS 当てはめ）の**年中央値** = " + " / ".join(f"{y}:{v:.2f}" for y, v in py.items())
    + f"。相異値 = **{len(set(py.values()))}** 個 ⇒ 年中央値の Spearman は**同値過多で定義不能**"
    f"（c121b §2 の `nan` / `p=0.0000` はこの定義不能であり、有意性ではない）。")
say("")
say("**これ自体が結論**: 時計プロキシは「hour → 固定値」の写像なので、**年をまたぐ水準は hour の構成比でしか動けない。"
    "構成比がほぼ一定なら、定義上、時代の水準シフトを検出できない。**")
OUT["clock_year_medians"] = py
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・本番ファイル無変更。")
open(os.path.join(DATA, "c121c_tier_decomp_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c121c_tier_decomp.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c121c_tier_decomp_result.md")
