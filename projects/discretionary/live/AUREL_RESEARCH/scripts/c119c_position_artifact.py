# -*- coding: utf-8 -*-
"""
[c119c 研究レーン] 2026-12-17 — c119b (F4)「残存 784.5%」の正体を決める。
問い: 位置 p = argmax|Δ|/n で層別した obs/N2 は「依存」を測っているのか、それとも
      「帰無が p をランダム化している」ことの機械的な言い換えか。
決定実験:
  (a) 同じ |Δ| に iid 符号（ρ=0・依存ゼロ）を張った合成で同じ層別をする → 機械項の大きさ
  (b) 位置を保存する帰無 N3（argmax|Δ| の位置だけ固定して他を置換）で測り直す → 残差
  (c) 同じ 2 つを **記録数**（c117/c118 の統計量）にも当てる → rf118 §4「位置は第 4 の軸」の遡及監査
事前固定 = data/c119_prereg.md §4（自分で名指しした最大の交絡）。既存 npz の読みのみ・新規 scan ゼロ・R 不使用。
出力: data/c119c_position_artifact_result.md / .json
"""
import os, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1190217)
GAP = 12; T_SPLIT = 1577836800; B = 60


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
    S = np.cumsum(X, axis=1)
    return (S > 0.0).mean(axis=1)


def rec(X):
    """c118 の rec_count と同一（記録数）"""
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1).astype(float)


def perm_n2(X):
    return rng.permuted(X, axis=1)


def perm_n3(X, jmax):
    """位置保存の帰無: argmax|Δ| の位置だけ固定し、残り n-1 本を置換"""
    W, N = X.shape
    m = np.ones((W, N), bool); m[np.arange(W), jmax] = False
    others = X[m].reshape(W, N - 1)
    others = rng.permuted(others, axis=1)
    Xp = np.empty_like(X)
    Xp[m] = others.ravel()
    Xp[np.arange(W), jmax] = X[np.arange(W), jmax]
    return Xp


def Vf(v):
    return float(np.var(v, ddof=1))


def run_cells(X, jmax, pq, nullfn, stat, agg):
    """stat: occ|rec, agg: 'var'(窓集合の分散) or 'mean'(窓平均)"""
    sv = stat(X)
    nulls = [stat(nullfn(X)) for _ in range(B)]
    out = {}
    for lab, m in [("ALL", np.ones(X.shape[0], bool))] + [(f"Q{q+1}", pq == q) for q in range(4)]:
        if m.sum() < 50:
            out[lab] = None; continue
        if agg == "var":
            o = Vf(sv[m]); nn = np.array([Vf(z[m]) for z in nulls])
        else:
            o = float(sv[m].mean()); nn = np.array([float(z[m].mean()) for z in nulls])
        out[lab] = dict(W=int(m.sum()), obs=o, null=float(nn.mean()), ratio=o / nn.mean(),
                        null_sd=float(nn.std(ddof=1)))
    return out


def retained(cells):
    d_all = abs(cells["ALL"]["ratio"] - 1.0)
    ws = sum(cells[f"Q{q+1}"]["W"] for q in range(4))
    d_in = sum(abs(cells[f"Q{q+1}"]["ratio"] - 1.0) * cells[f"Q{q+1}"]["W"] for q in range(4)) / ws
    return d_all, d_in, (d_in / d_all if d_all > 0 else float("nan"))


say(f"# [c119c] 位置軸は機械項か — 決定実験 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say(f"帰無 N2 = 窓内全置換（位置を壊す）/ 帰無 N3 = **argmax|Δ| の位置だけ固定**して残り n−1 本を置換。B={B}。")
say("")

X, T = build("XAU", 128)
W, N = X.shape
A = np.abs(X)
jmax = np.argmax(A, axis=1)
p = (jmax + 1.0) / N
qs = np.quantile(p, [0.25, 0.5, 0.75]); pq = np.searchsorted(qs, p, side="right")
oos = T[:, 0] >= T_SPLIT
say(f"XAU n=128 / W = {W:,}（c118 と同一）/ 位置四分位 境界 p = {qs.round(4).tolist()}")
say("")

# iid 符号の合成（依存ゼロ・|Δ| 列は同一・argmax の位置も同一）
Xsyn = A * np.where(rng.random((W, N)) < 0.5, 1.0, -1.0)

say("## 1. 占有時間 `Var(f+)` — 実データ vs 依存ゼロ合成（どちらも帰無 N2）")
say("")
real_n2 = run_cells(X, jmax, pq, perm_n2, occ, "var")
syn_n2 = run_cells(Xsyn, jmax, pq, perm_n2, occ, "var")
say("| 層 | W | 実データ 比 | 依存ゼロ合成 比 | 差（実データ − 合成） |")
say("|---|---|---|---|---|")
for lab in ["ALL", "Q1", "Q2", "Q3", "Q4"]:
    a, b = real_n2[lab], syn_n2[lab]
    say(f"| {lab} | {a['W']:,} | {a['ratio']:.4f} | {b['ratio']:.4f} | {a['ratio']-b['ratio']:+.4f} |")
d1 = retained(real_n2); d2 = retained(syn_n2)
say("")
say(f"残存（層内 / 無条件）: 実データ **{d1[2]*100:.1f}%**（{d1[0]:.4f} → {d1[1]:.4f}）/ "
    f"依存ゼロ合成 **{d2[2]*100:.1f}%**（{d2[0]:.4f} → {d2[1]:.4f}）")
OUT["occ_n2"] = dict(real=real_n2, syn=syn_n2, ret_real=d1[2], ret_syn=d2[2])
say("")

say("## 2. 占有時間 — 位置保存の帰無 N3 で測り直す")
say("")
real_n3 = run_cells(X, jmax, pq, lambda Z: perm_n3(Z, jmax), occ, "var")
syn_n3 = run_cells(Xsyn, jmax, pq, lambda Z: perm_n3(Z, jmax), occ, "var")
say("| 層 | W | 実データ 比 (N3) | 依存ゼロ合成 比 (N3) | 差 |")
say("|---|---|---|---|---|")
for lab in ["ALL", "Q1", "Q2", "Q3", "Q4"]:
    a, b = real_n3[lab], syn_n3[lab]
    say(f"| {lab} | {a['W']:,} | {a['ratio']:.4f} | {b['ratio']:.4f} | {a['ratio']-b['ratio']:+.4f} |")
say("")
say(f"N3 での層内レンジ（Q1−Q4）: 実データ {real_n3['Q1']['ratio']-real_n3['Q4']['ratio']:+.4f} / "
    f"合成 {syn_n3['Q1']['ratio']-syn_n3['Q4']['ratio']:+.4f}  "
    f"（N2 では 実 {real_n2['Q1']['ratio']-real_n2['Q4']['ratio']:+.4f} / 合成 {syn_n2['Q1']['ratio']-syn_n2['Q4']['ratio']:+.4f}）")
OUT["occ_n3"] = dict(real=real_n3, syn=syn_n3)
say("")

say("## 3. ★遡及監査 — 同じ 2 つを **記録数**（c117/c118/rf118 の統計量）に当てる")
say("")
rec_n2_real = run_cells(X, jmax, pq, perm_n2, rec, "mean")
rec_n2_syn = run_cells(Xsyn, jmax, pq, perm_n2, rec, "mean")
rec_n3_real = run_cells(X, jmax, pq, lambda Z: perm_n3(Z, jmax), rec, "mean")
rec_n3_syn = run_cells(Xsyn, jmax, pq, lambda Z: perm_n3(Z, jmax), rec, "mean")
say("| 層 | W | obs/N2 実 | obs/N2 合成 | obs/N3 実 | obs/N3 合成 |")
say("|---|---|---|---|---|---|")
for lab in ["ALL", "Q1", "Q2", "Q3", "Q4"]:
    say(f"| {lab} | {rec_n2_real[lab]['W']:,} | {rec_n2_real[lab]['ratio']:.4f} | {rec_n2_syn[lab]['ratio']:.4f} | "
        f"{rec_n3_real[lab]['ratio']:.4f} | {rec_n3_syn[lab]['ratio']:.4f} |")
say("")
say(f"rf118 §4 が登記した位置レンジ（記録数・obs/N2）: 実データ Q1 {rec_n2_real['Q1']['ratio']:.4f} → "
    f"Q4 {rec_n2_real['Q4']['ratio']:.4f}（レンジ {rec_n2_real['Q4']['ratio']-rec_n2_real['Q1']['ratio']:+.4f}）")
say(f"同じレンジが **依存ゼロの合成** でも: Q1 {rec_n2_syn['Q1']['ratio']:.4f} → Q4 {rec_n2_syn['Q4']['ratio']:.4f}"
    f"（レンジ {rec_n2_syn['Q4']['ratio']-rec_n2_syn['Q1']['ratio']:+.4f}）")
say(f"位置保存の帰無 N3 にすると 実データのレンジは "
    f"{rec_n3_real['Q4']['ratio']-rec_n3_real['Q1']['ratio']:+.4f} に縮む")
OUT["rec"] = dict(n2_real=rec_n2_real, n2_syn=rec_n2_syn, n3_real=rec_n3_real, n3_syn=rec_n3_syn)
say("")

say("## 4. N3 で c118 の看板（時代差・ボラ勾配）は生き残るか")
say("")
v = np.median(A, axis=1)
vq = np.quantile(v, [1/3, 2/3]); vb = np.searchsorted(vq, v, side="right")
rows = []
for nm, nullfn in [("N2 (全置換)", perm_n2), ("N3 (位置保存)", lambda Z: perm_n3(Z, jmax))]:
    sv = rec(X); nulls = [rec(nullfn(X)) for _ in range(B)]
    def rt(m):
        if m.sum() < 50: return float("nan")
        return float(sv[m].mean()) / float(np.mean([z[m].mean() for z in nulls]))
    r = dict(name=nm, IS=rt(~oos), OOS=rt(oos))
    r["gap"] = r["OOS"] - r["IS"]
    for era, mera in [("IS", ~oos), ("OOS", oos)]:
        r[f"T1_{era}"] = rt((vb == 0) & mera); r[f"T3_{era}"] = rt((vb == 2) & mera)
        r[f"grad_{era}"] = r[f"T1_{era}"] - r[f"T3_{era}"]
    rows.append(r)
say("| 帰無 | obs/null IS | OOS | Δ_era | 勾配 T1−T3 (IS) | 勾配 (OOS) |")
say("|---|---|---|---|---|---|")
for r in rows:
    say(f"| {r['name']} | {r['IS']:.4f} | {r['OOS']:.4f} | {r['gap']:+.4f} | {r['grad_IS']:+.4f} | {r['grad_OOS']:+.4f} |")
OUT["c118_under_n3"] = rows
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")

open(os.path.join(DATA, "c119c_position_artifact_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c119c_position_artifact.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c119c_position_artifact_result.md")
