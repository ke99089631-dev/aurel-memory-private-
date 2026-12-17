# -*- coding: utf-8 -*-
"""
[c119d 研究レーン] 2026-12-17 — c119c が暴いた「N2 は占有時間の帰無として不適格」への対処。
c119c §1 の依存ゼロ合成（iid 符号・|Δ| 列は実データのまま）が ALL で比 0.9544 を出した
＝ **窓内のボラ path の並び（|Δ| の順序）だけで −4.6% の機械項**。これは実データの乖離 −1.6% より大きい。
⇒ 占有時間の正しい帰無は N2（全置換）ではなく **N1 = 符号ランダム化（|Δ| の順序を完全保存）**。
（c117 §1-3 と方法論候補 377 の再演: 普遍則の免疫は「裾」に対してであって「分散 path」に対してではない。）
出力: data/c119d_n1_null_result.md / .json
"""
import os, json, time, math, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1190217)
GAP = 12; T_SPLIT = 1577836800; B = 80
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])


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


def occ(X):
    return (np.cumsum(X, axis=1) > 0.0).mean(axis=1)


def Vf(v):
    return float(np.var(v, ddof=1))


def n1_draws(A, b=B):
    """N1 = |Δ| の順序はそのまま・符号だけ iid ±1"""
    return [occ(A * np.where(rng.random(A.shape) < 0.5, 1.0, -1.0)) for _ in range(b)]


def cmp_cell(sv, draws, m):
    if m.sum() < 50:
        return None
    o = Vf(sv[m]); nn = np.array([Vf(z[m]) for z in draws])
    return dict(W=int(m.sum()), obs=o, n1=float(nn.mean()), ratio=o / nn.mean(),
                n1_sd=float(nn.std(ddof=1)), p=float((nn <= o).mean()))


say(f"# [c119d] 正しい帰無 N1（符号のみランダム化・ボラ path 完全保存）で測り直す — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say(f"N1 = `|Δ|` の**並び順を 1 bit も変えず**符号だけ iid ±1。B={B}。比 = `Var(f+)_obs / Var(f+)_N1`。")
say("")

# ---------- 1. 較正梯子を N1 で引き直す ----------
X128, T128 = build("XAU", 128)
A128 = np.abs(X128)
def sign_markov(shape, rho):
    W, N = shape
    s = np.empty(shape); s[:, 0] = np.where(rng.random(W) < 0.5, 1.0, -1.0)
    flip = rng.random(shape) >= (1.0 + rho) / 2.0
    for k in range(1, N):
        s[:, k] = np.where(flip[:, k], -s[:, k-1], s[:, k-1])
    return s

say("## 1. 較正梯子（帰無を N1 に替えて引き直す・XAU n=128 の |Δ| 列に符号マルコフ）")
say("")
say("| ρ | Var(f+) obs | N1 | **比** | MC sd | p(置換) |")
say("|---|---|---|---|---|---|")
lad = {}
for rho in [-0.4, -0.2, -0.1, 0.0, 0.1, 0.2, 0.4]:
    Xs = A128 * sign_markov(A128.shape, rho)
    sv = occ(Xs); dr = n1_draws(A128, 40)
    c = cmp_cell(sv, dr, np.ones(len(sv), bool))
    lad[f"rho{rho}"] = c
    say(f"| {rho:+.1f} | {c['obs']:.4f} | {c['n1']:.4f} | **{c['ratio']:.4f}** | "
        f"{c['n1_sd']/c['n1']*100:.2f}% | {c['p']:.3f} |")
yv = np.array([lad[f"rho{r}"]["ratio"] for r in [-0.4, -0.2, -0.1, 0.0, 0.1, 0.2, 0.4]])
xr = np.array([-0.4, -0.2, -0.1, 0.0, 0.1, 0.2, 0.4])
mono = all(yv[i] > yv[i+1] for i in range(len(yv)-1))
say("")
say(f"単調減少 = **{mono}** / ρ=0 の較正点 = **{lad['rho0.0']['ratio']:.4f}**（N2 では 0.9544〜0.9652 だった）"
    f" / レンジ {yv[0]-yv[-1]:.4f}")
OUT["ladder_n1"] = lad; OUT["ladder_n1_mono"] = bool(mono)
say("")

# ---------- 2. 実データ ----------
say("## 2. 実データ — `Var(f+)_obs / Var(f+)_N1`（在 2010-19 / 外 2020-26）")
say("")
say("| 資産/n | W | obs | N1 | **比 ALL** | p | 比 IS | p(IS) | 比 OOS | p(OOS) | Δ(OOS−IS) |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
real = {}
for sym, Ns in [("XAU", [32, 64, 128, 256]), ("US500", [128]), ("US100", [128])]:
    for N in Ns:
        X, T = (X128, T128) if (sym == "XAU" and N == 128) else build(sym, N)
        A = np.abs(X); sv = occ(X); dr = n1_draws(A)
        oos = T[:, 0] >= T_SPLIT
        a = cmp_cell(sv, dr, np.ones(len(sv), bool))
        ri = cmp_cell(sv, dr, ~oos); ro = cmp_cell(sv, dr, oos)
        real[f"{sym}_{N}"] = dict(ALL=a, IS=ri, OOS=ro)
        say(f"| {sym}/{N} | {a['W']:,} | {a['obs']:.4f} | {a['n1']:.4f} | **{a['ratio']:.4f}** | {a['p']:.3f} | "
            f"{ri['ratio']:.4f} | {ri['p']:.3f} | {ro['ratio']:.4f} | {ro['p']:.3f} | {ro['ratio']-ri['ratio']:+.4f} |")
        if sym == "XAU" and N == 128:
            keep = (X, T, sv, dr, oos)
OUT["real_n1"] = real
say("")

# ---------- 3. 年ブロック bootstrap ----------
X, T, sv, dr, oos = keep
yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
years = np.array(sorted(set(yr.tolist())))
say("## 3. XAU n=128 — 年ブロック bootstrap 90%CI（400 本）")
say("")
ci = {}
for lab, m in [("ALL", np.ones(len(sv), bool)), ("IS", ~oos), ("OOS", oos)]:
    ysel = [y for y in years if ((yr == y) & m).sum() >= 30]
    pools = {y: np.flatnonzero((yr == y) & m) for y in ysel}
    out = np.empty(400)
    for i in range(400):
        pick = rng.choice(ysel, size=len(ysel), replace=True)
        idx = np.concatenate([pools[y] for y in pick])
        vn = np.mean([Vf(dr[j][idx]) for j in rng.choice(len(dr), 20, replace=False)])
        out[i] = Vf(sv[idx]) / vn
    lo, hi = float(np.quantile(out, 0.05)), float(np.quantile(out, 0.95))
    ci[lab] = dict(lo=lo, hi=hi, point=real["XAU_128"][lab]["ratio"], years=len(ysel))
    say(f"- **{lab}**（{len(ysel)} 年ブロック）: 点 {real['XAU_128'][lab]['ratio']:.4f} / "
        f"90%CI **[{lo:.4f}, {hi:.4f}]** / 1.0 を {'含む' if lo <= 1.0 <= hi else '**除外**'}")
OUT["boot_n1"] = ci
say("")

# ---------- 4. 位置統制（N1 は位置を保存するので交絡しないはず） ----------
say("## 4. 位置四分位（N1 は `argmax|Δ|` の位置を保存するので機械項が出ないはず）")
say("")
A = np.abs(X); jm = np.argmax(A, axis=1); p = (jm + 1.0) / X.shape[1]
qs = np.quantile(p, [0.25, 0.5, 0.75]); pq = np.searchsorted(qs, p, side="right")
say("| 層 | 中央 p | W | 比 | p(置換) |")
say("|---|---|---|---|---|")
cells = []
for q in range(4):
    c = cmp_cell(sv, dr, pq == q)
    cells.append(c)
    say(f"| Q{q+1} | {np.median(p[pq==q]):.3f} | {c['W']:,} | {c['ratio']:.4f} | {c['p']:.3f} |")
d_all = abs(real["XAU_128"]["ALL"]["ratio"] - 1.0)
d_in = sum(abs(c["ratio"] - 1.0) * c["W"] for c in cells) / sum(c["W"] for c in cells)
say("")
say(f"無条件 `|比−1|` = {d_all:.4f} → 層内加重平均 {d_in:.4f} ⇒ **残存 {d_in/d_all*100:.1f}%**"
    f"（N2 では 773.9%・依存ゼロ合成でも 272.6% だった）")
OUT["pos_n1"] = dict(cells=cells, d_all=d_all, d_in=d_in, retained=d_in/d_all)
say("")
say("## 5. 梯子で実測を読む（N1 版・内挿）")
say("")
o = np.argsort(yv)
for lab in ["ALL", "IS", "OOS"]:
    v = real["XAU_128"][lab]["ratio"]
    rh = float(np.interp(v, yv[o], xr[o]))
    say(f"- **{lab}**: 比 {v:.4f} → 含意 ρ(lag1 符号相関) ≈ **{rh:+.3f}**"
        f"{'（梯子の外・外挿禁止）' if (v > yv.max() or v < yv.min()) else ''}")
    OUT.setdefault("implied_n1", {})[lab] = dict(ratio=v, rho=rh)
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")

open(os.path.join(DATA, "c119d_n1_null_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c119d_n1_null.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c119d_n1_null_result.md")
