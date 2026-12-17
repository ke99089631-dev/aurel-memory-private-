# -*- coding: utf-8 -*-
"""
[c119e 研究レーン] 2026-12-17 — c119d の唯一の生存数字（Var(f+)_obs/N1 < 1）に対する自分の最重大反証。
疑い: `f+` は `S_k > 0` を厳密不等号で数えるので、**S_k がちょうど 0 に戻る（＝始値に厳密に戻る）**
     窓が多いほど f+ は両端から中央へ引かれ、分散が下がる。価格は 0.001 刻みに量子化されているので
     「始値への厳密な再訪」は実データで起きうる。c117 §1-6（同点の効果 > 信号）の再演ではないか。
検定: 実データ vs N1 の **零接触率**（S_k==0 の割合）を比べ、同点を 1/2 に数える `f+' = (#>0 + 0.5#=0)/n`
     で比を測り直す。
出力: data/c119e_zero_touch_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1190217)
GAP = 12; T_SPLIT = 1577836800; B = 80


def build(sym, N):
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
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    # 価格そのものも同じ格子で返す（厳密な零接触は価格で判定するのが正しい）
    return d[sel].reshape(W, N), td[sel].reshape(W, N), cl, sel


def parts(X, tol):
    S = np.cumsum(X, axis=1)
    pos = (S > tol).mean(axis=1)
    zer = (np.abs(S) <= tol).mean(axis=1)
    return pos, zer, (pos + 0.5 * zer)


def Vf(v):
    return float(np.var(v, ddof=1))


say(f"# [c119e] 零接触（始値への厳密な再訪）は c119d の生存数字を説明するか — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say(f"帰無 N1 = `|Δ|` の順序保存・符号のみ iid ±1（B={B}）。`tol` = 判定の許容（0 = 厳密 / 1e-9 = 浮動小数の丸め込み）。")
say("")
say("| 資産/n | W | 零接触率 obs | 零接触率 N1 | 比 | Var(f+) 比（厳密 >0） | **Var(f+') 比（同点 1/2）** | p(f+') |")
say("|---|---|---|---|---|---|---|---|")
OUT["cells"] = {}
for sym, Ns in [("XAU", [128, 256]), ("US500", [128]), ("US100", [128])]:
    for N in Ns:
        X, T, _, _ = build(sym, N)
        A = np.abs(X)
        tol = 1e-12
        po, zo, ho = parts(X, tol)
        vo, vz, vh = Vf(po), float(zo.mean()), Vf(ho)
        nn_p, nn_z, nn_h = [], [], []
        for _ in range(B):
            Xs = A * np.where(rng.random(A.shape) < 0.5, 1.0, -1.0)
            a, b, c = parts(Xs, tol)
            nn_p.append(Vf(a)); nn_z.append(float(b.mean())); nn_h.append(Vf(c))
        nn_p = np.array(nn_p); nn_h = np.array(nn_h); mz = float(np.mean(nn_z))
        r = dict(W=int(X.shape[0]), z_obs=vz, z_n1=mz, z_ratio=(vz/mz if mz > 0 else float("nan")),
                 V_pos_ratio=vo/nn_p.mean(), V_half_ratio=vh/nn_h.mean(),
                 p_half=float((nn_h <= vh).mean()), V_half_obs=vh, V_half_n1=float(nn_h.mean()))
        OUT["cells"][f"{sym}_{N}"] = r
        say(f"| {sym}/{N} | {r['W']:,} | {vz:.5f} | {mz:.5f} | {r['z_ratio']:.3f} | "
            f"{r['V_pos_ratio']:.4f} | **{r['V_half_ratio']:.4f}** | {r['p_half']:.3f} |")
say("")
x = OUT["cells"]["XAU_128"]
say(f"**読み**: XAU n=128 の零接触率は obs {x['z_obs']:.5f} vs N1 {x['z_n1']:.5f}（比 {x['z_ratio']:.3f}）。")
say(f"同点を 1/2 に数えると XAU n=128 の比は {x['V_pos_ratio']:.4f} → **{x['V_half_ratio']:.4f}**"
    f"（変化 {x['V_half_ratio']-x['V_pos_ratio']:+.4f}）。")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")
open(os.path.join(DATA, "c119e_zero_touch_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c119e_zero_touch.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c119e_zero_touch_result.md")
