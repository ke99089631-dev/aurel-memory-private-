# -*- coding: utf-8 -*-
"""
[c119f 研究レーン] 2026-12-17 — c119d の生存数字（Var(f+)_obs/N1 ≈ 0.98）を 2 つに分解する。
N1  = |Δ| の順序保存・符号 iid ±1（p=1/2） … 窓内の正の本数 k+ は Binomial(n,1/2)
N1' = |Δ| の順序保存・**符号の多重集合（= k+）を窓ごとに固定**し位置だけ置換
 ⇒ 比(obs/N1')  = 並び順 ＋ 符号×大きさの結合 だけ
 ⇒ 比(N1'/N1)   = 窓ごとの k+ の散らばり（静的な計数の性質）だけ
あわせて、c119b の梯子が ρ に反応しなかった逆説（N1 帰無では平坦）をこの分解で説明できるかを見る。
出力: data/c119f_decompose_result.md / .json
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
    return d[sel].reshape(W, N), td[sel].reshape(W, N)


def occV(X):
    return float(np.var((np.cumsum(X, axis=1) > 0.0).mean(axis=1), ddof=1))


def kplus(X):
    return (X > 0).mean(axis=1)


say(f"# [c119f] 生存数字の分解 — 並び順か、k+ の散らばりか — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("| 資産/n | W | Var(f+) obs | N1' (k+固定) | N1 (iid符号) | **obs/N1'** | **N1'/N1** | obs/N1 | Var(k+/n) obs | N1 | 比 |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
OUT["cells"] = {}
for sym, Ns in [("XAU", [128, 256]), ("US500", [128]), ("US100", [128])]:
    for N in Ns:
        X, T = build(sym, N)
        A = np.abs(X); S = np.sign(X)
        vo = occV(X); ko = float(np.var(kplus(X), ddof=1))
        v1p, v1, k1 = [], [], []
        for _ in range(B):
            v1p.append(occV(A * rng.permuted(S, axis=1)))
            Xi = A * np.where(rng.random(A.shape) < 0.5, 1.0, -1.0)
            v1.append(occV(Xi)); k1.append(float(np.var(kplus(Xi), ddof=1)))
        m1p, m1, mk = float(np.mean(v1p)), float(np.mean(v1)), float(np.mean(k1))
        r = dict(W=int(X.shape[0]), V_obs=vo, V_n1p=m1p, V_n1=m1,
                 obs_over_n1p=vo/m1p, n1p_over_n1=m1p/m1, obs_over_n1=vo/m1,
                 k_obs=ko, k_n1=mk, k_ratio=ko/mk,
                 p_n1p=float((np.array(v1p) <= vo).mean()))
        OUT["cells"][f"{sym}_{N}"] = r
        say(f"| {sym}/{N} | {r['W']:,} | {vo:.4f} | {m1p:.4f} | {m1:.4f} | **{r['obs_over_n1p']:.4f}** | "
            f"**{r['n1p_over_n1']:.4f}** | {r['obs_over_n1']:.4f} | {ko:.5f} | {mk:.5f} | {r['k_ratio']:.3f} |")
say("")
x = OUT["cells"]["XAU_128"]
say(f"**分解（XAU n=128）**: obs/N1 = {x['obs_over_n1']:.4f} = "
    f"（並び順＋符号×大きさの結合）{x['obs_over_n1p']:.4f} × （k+ の散らばり）{x['n1p_over_n1']:.4f}")
say(f"obs/N1' の置換 p = {x['p_n1p']:.3f} / `Var(k+/n)` は obs {x['k_obs']:.5f} vs N1 {x['k_n1']:.5f}（比 {x['k_ratio']:.3f}）")
say("")

# 梯子の逆説の確認: 符号マルコフ合成で同じ分解
say("## 梯子の逆説 — 符号マルコフ合成（XAU n=128 の |Δ|）で同じ分解をすると")
say("")
X, T = build("XAU", 128); A = np.abs(X)
def sign_markov(shape, rho):
    W, N = shape
    s = np.empty(shape); s[:, 0] = np.where(rng.random(W) < 0.5, 1.0, -1.0)
    flip = rng.random(shape) >= (1.0 + rho) / 2.0
    for k in range(1, N):
        s[:, k] = np.where(flip[:, k], -s[:, k-1], s[:, k-1])
    return s
say("| ρ | Var(f+) | obs/N1' | N1'/N1 | obs/N1 | Var(k+/n) 比 |")
say("|---|---|---|---|---|---|")
OUT["ladder_dec"] = {}
for rho in [-0.4, 0.0, 0.4]:
    Xs = A * sign_markov(A.shape, rho); Ss = np.sign(Xs)
    vo = occV(Xs); ko = float(np.var(kplus(Xs), ddof=1))
    v1p = np.mean([occV(A * rng.permuted(Ss, axis=1)) for _ in range(40)])
    v1, k1 = [], []
    for _ in range(40):
        Xi = A * np.where(rng.random(A.shape) < 0.5, 1.0, -1.0)
        v1.append(occV(Xi)); k1.append(float(np.var(kplus(Xi), ddof=1)))
    m1, mk = float(np.mean(v1)), float(np.mean(k1))
    OUT["ladder_dec"][f"rho{rho}"] = dict(V=vo, a=vo/v1p, b=v1p/m1, c=vo/m1, k=ko/mk)
    say(f"| {rho:+.1f} | {vo:.4f} | {vo/v1p:.4f} | {v1p/m1:.4f} | {vo/m1:.4f} | {ko/mk:.3f} |")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")
open(os.path.join(DATA, "c119f_decompose_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c119f_decompose.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c119f_decompose_result.md")
