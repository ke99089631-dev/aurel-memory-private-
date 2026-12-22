# -*- coding: utf-8 -*-
"""
[c132b] 2026-12-22 — c132 の F0 発火を修理し、D を攻撃する（事前固定は書き換えない）
A. 修理した校正: μ=0 を 20 反復 → 偏りの点推定と MC SE（c132 の F0 閾値 0.05 は推定量ノイズ 0.10 より狭かった）
B. ★最良の帰無: 実 XAU の |Δ| 並びを保ったまま符号を乱択した系列を「観測」として D を測る
   （ボラ・クラスタリングも裾も実データのまま・符号対称だけ強制 ⇒ D=0 が理論値）
C. 分解: D⁺ = R⁺_obs − R⁺_perm / D⁻ = R⁻_obs − R⁻_perm（どちら側が動いているか）
D. 攻撃: セッション先頭窓の除外（c16/17/18 の「再開 pop」人工物）
E. 年別 D（レジーム依存性・補遺 D2 の作法で窓を切る）
読みのみ・発注ゼロ・R 不使用。出力: data/c132b_attack.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
rng = np.random.default_rng(13201)
GAP = 12; T2020 = 1577836800; N = 128; B = 40

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

def parts(X):
    return rec_count(X).astype(np.float64), rec_count(-X).astype(np.float64)

def perm_parts(X, B, rg):
    W, n = X.shape; up = np.zeros(W); dn = np.zeros(W); st = np.empty(B)
    for b in range(B):
        P = rg.random((W, n)).argsort(axis=1)
        Y = np.take_along_axis(X, P, axis=1)
        u, d = parts(Y); up += u; dn += d; st[b] = (u - d).mean()
    return up / B, dn / B, float(st.std(ddof=1))

def Dstat(X, B=B, rg=None):
    rg = rg or rng
    u, d = parts(X); pu, pd, sd = perm_parts(X, B, rg)
    return dict(D=float(((u - d) - (pu - pd)).mean()), Dp=float((u - pu).mean()),
                Dm=float((d - pd).mean()), sd=sd, W=int(X.shape[0]))

say(f"# [c132b] c132 の F0 修理と D への攻撃 — {time.strftime('%Y-%m-%d %H:%M')}")
say("事前固定 `data/c132_prereg.md` は書き換えない。本節は**事前固定外の補足・攻撃**として記録する。")
say("")

# ---------------------------------------------------------- A. 修理した校正
say("## A. 修理した校正 — μ=0 ガウス iid を 20 反復（c132 の F0 は 1 ドローだけで判定していた）")
reps = []
for i in range(20):
    Xc = rng.standard_normal((3000, N))
    reps.append(Dstat(Xc, B=20)["D"])
reps = np.array(reps)
bias, mcse = float(reps.mean()), float(reps.std(ddof=1) / np.sqrt(len(reps)))
say(f"- 20 反復の D: 平均 **{bias:+.4f}** ± {mcse:.4f}(MC SE)・sd {reps.std(ddof=1):.4f}・範囲 [{reps.min():+.4f}, {reps.max():+.4f}]")
say(f"- ⇒ **推定量の偏りは {bias:+.4f}（0 から {abs(bias)/mcse:.1f} MC SE）**。c132 が見た −0.2667 は "
    f"**1 ドローのノイズ**（1 ドローの sd = {reps.std(ddof=1):.4f}）。")
say(f"- **事前固定 §5 の F0 閾値 0.05 は、推定量自身のノイズ {reps.std(ddof=1):.3f} より狭かった ＝ 設計ミス。**")
say(f"  F0 は約 {(np.abs(reps)>0.05).mean():.0%} の確率で偶然発火する条項だった。**判定は事前固定どおり維持する**（§3 参照）。")
R["A_calib"] = dict(bias=bias, mcse=mcse, sd=float(reps.std(ddof=1)), reps=reps.tolist(),
                    p_fire=float((np.abs(reps) > 0.05).mean()))
say("")

# ---------------------------------------------------------- データ
def load(a):
    z = np.load(os.path.join(MAC, a))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs, re = e[0::2], e[1::2]; brk = rs[(re - rs) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    return dict(d=d, td=td, zero=zero, grp=grp)

def windows(D, n):
    idx = np.flatnonzero(~D["zero"]); g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    return dict(X=D["d"][sel].reshape(W, n), t0=D["td"][sel].reshape(W, n)[:, 0],
                wpos=(pos[keep].reshape(W, n)[:, 0] // n))   # セッション内での窓番号

DX = load("XAU_m5_close.npz"); WX = windows(DX, N)
X = WX["X"]; t0a = WX["t0"]
yr = np.asarray(t0a, dtype="datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
mIS = t0a < T2020; mOOS = ~mIS

# ---------------------------------------------------------- B. 最良の帰無
say("## B. ★最良の帰無 — 実 XAU の `|Δ|` 並び（ボラ・クラスタリングと裾は実データのまま）に符号を乱択して「観測」とする")
say("")
say("符号対称な任意の過程では `E[A]=0` かつ置換も対称 ⇒ **D の理論値は 0**。実データの依存構造を残したまま偏りを測れる唯一の帰無。")
say("")
say("| 窓 | 実データ D | 符号乱択 D（3 シード） | 平均 | 実データは帰無の外か |")
say("|---|---|---|---|---|")
R["B_null"] = {}
for nm, m in [("IS 2010-2019", mIS), ("OOS 2020-2026H1", mOOS)]:
    real = Dstat(X[m])
    aX = np.abs(X[m]); nulls = []
    for s in range(3):
        rg = np.random.default_rng(900 + s)
        sg = rg.integers(0, 2, aX.shape) * 2 - 1
        nulls.append(Dstat(aX * sg, B=20, rg=rg)["D"])
    nm_ = float(np.mean(nulls))
    out = abs(real["D"] - nm_) > 2 * real["sd"]
    say(f"| {nm} | **{real['D']:+.4f}** | {', '.join(f'{v:+.4f}' for v in nulls)} | {nm_:+.4f} | "
        f"{'**YES**（> 2×置換sd {:.4f}）'.format(real['sd']) if out else 'NO'} |")
    R["B_null"][nm] = dict(real=real, nulls=nulls, null_mean=nm_, outside=bool(out))
say("")

# ---------------------------------------------------------- C. 分解
say("## C. 分解 — D のどちら側が動いているか（`D⁺ = R⁺_obs − R⁺_perm` / `D⁻ = R⁻_obs − R⁻_perm`）")
say("| 窓 | 窓数 | R⁺_obs | R⁻_obs | **D⁺** | **D⁻** | D = D⁺−D⁻ |")
say("|---|---|---|---|---|---|---|")
R["C_decomp"] = {}
for nm, m in [("IS 2010-2019", mIS), ("OOS 2020-2026H1", mOOS)]:
    u, d = parts(X[m]); s = Dstat(X[m])
    say(f"| {nm} | {s['W']:,} | {u.mean():.3f} | {d.mean():.3f} | **{s['Dp']:+.4f}** | **{s['Dm']:+.4f}** | {s['D']:+.4f} |")
    R["C_decomp"][nm] = dict(Rp=float(u.mean()), Rm=float(d.mean()), **s)
say("")

# ---------------------------------------------------------- D. 攻撃: セッション先頭窓
say("## D. 攻撃 — セッション先頭窓を落とす（c16/17/18 の「再開 pop +2〜3bp」人工物の検査）")
say("| 窓 | 全窓 D | 先頭窓のみ D | 先頭窓を除いた D | 符号維持? |")
say("|---|---|---|---|---|")
R["D_resume"] = {}
for nm, m in [("IS 2010-2019", mIS), ("OOS 2020-2026H1", mOOS)]:
    f0 = WX["wpos"][m] == 0
    a = Dstat(X[m]); b_ = Dstat(X[m][f0]) if f0.sum() > 50 else None
    c = Dstat(X[m][~f0]) if (~f0).sum() > 50 else None
    say(f"| {nm} | {a['D']:+.4f} (n={a['W']:,}) | "
        f"{(f'{b_['D']:+.4f} (n={b_['W']:,})' if b_ else 'n/a')} | "
        f"{(f'{c['D']:+.4f} (n={c['W']:,})' if c else 'n/a')} | "
        f"{'YES' if c and np.sign(c['D']) == np.sign(a['D']) else 'NO'} |")
    R["D_resume"][nm] = dict(all=a, first=b_, rest=c)
say("")

# ---------------------------------------------------------- E. 年別
say("## E. 年別 D（補遺 D2: 一括で語らず、窓で切って見る）")
say("| 年 | 窓数 | D | 置換 sd |")
say("|---|---|---|---|")
R["E_year"] = {}
for y in np.unique(yr):
    m = yr == y
    if m.sum() < 150: continue
    s = Dstat(X[m], B=20)
    say(f"| {y} | {s['W']:,} | {s['D']:+.4f} | {s['sd']:.4f} |")
    R["E_year"][int(y)] = s
pos = sum(1 for v in R["E_year"].values() if v["D"] > 0)
say("")
say(f"- **D > 0 の年 = {pos}/{len(R['E_year'])}**。")
say("")

say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz の読みのみ・R 不使用。")
open(os.path.join(DATA, "c132b_attack.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "c132b_attack.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
