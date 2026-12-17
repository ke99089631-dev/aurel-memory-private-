# -*- coding: utf-8 -*-
"""
[rf121c 反証レーン] 2026-12-18 — A4: 擬似反復。T1 の「90%CI 非重複 ⇒ 差は本物」は窓ブート依存。
事前固定 = data/rf121_prereg.md A4。

c121 §5 は自分の (A1) を ICC/design effect で無効化した（「置換検定は交換可能性を仮定するので、
セル構造があるときは無効」）。しかし**同じ刃を T1 の CI には当てていない**。
(a) セッション・ブロック / 年ブロック・ブートで Δκ_tier の 90%CI
(b) プラセボ tier（2 窓セッション内で seq ラベルをランダム入替・B=2000）＝ 厳密な帰無
(c) 3 資産の実効独立本数 Neff（年次 κ 系列の相関から）

読取りと分析のみ。既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf121c_inference_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1212181)
GAP = 12; N = 128; T_SPLIT = 1577836800
B_BOOT = 2000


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
    return dict(W=W, d=d[sel].reshape(W, n), ts=td[sel].reshape(W, n), seq=seq, sess=gg, n=n)


def kap_p(p, n=N):
    if p.size < 30: return float("nan")
    return float(np.var(p, ddof=1)) / (0.25 / n)


say(f"# [rf121c] A4 擬似反復 — T1 の「CI 非重複」は窓ブート依存か — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/rf121_prereg.md` A4。**合否固定: 年ブロックで 90%CI が 0 を含む資産 ≥2/3 ⇒ T1 過大主張。"
    "プラセボ p ≥ 0.05 が ≥2/3 ⇒ 同じく破れ。Neff ≤ 2.0 ⇒「3/3 複製」は縮小要求。**")
say("")

ALL = {}
yearly = {}
for sym in ["XAU", "US500", "US100"]:
    Bd = build(sym)
    p = (np.where(Bd["d"] > 0, 1.0, -1.0) > 0).mean(axis=1)
    seq = Bd["seq"]; sess = Bd["sess"]
    yr = np.array([int(time.strftime("%Y", time.gmtime(t))) for t in Bd["ts"][:, 0]])
    m01 = np.isin(seq, [0, 1])
    obs = kap_p(p[seq == 1]) - kap_p(p[seq == 0])

    # ---- (a1) 窓ブート（c121d と同じ・再現用） ----
    i0 = np.flatnonzero(seq == 0); i1 = np.flatnonzero(seq == 1)
    v = np.empty(B_BOOT)
    for b in range(B_BOOT):
        v[b] = kap_p(p[i1[rng.integers(0, i1.size, i1.size)]]) - kap_p(p[i0[rng.integers(0, i0.size, i0.size)]])
    ci_w = (float(np.percentile(v, 5)), float(np.percentile(v, 95)))

    # ---- (a2) セッション・ブロックブート（セッション単位で再抽出・窓の組は保つ） ----
    us = np.unique(sess)
    # セッション -> 窓 index のリスト（CSR 風）
    order = np.argsort(sess, kind="stable")
    ss = sess[order]
    starts = np.searchsorted(ss, us, side="left"); ends = np.searchsorted(ss, us, side="right")
    vs = np.empty(B_BOOT)
    for b in range(B_BOOT):
        pick = rng.integers(0, us.size, us.size)
        idxs = np.concatenate([order[starts[k]:ends[k]] for k in pick])
        sq = seq[idxs]; pp = p[idxs]
        vs[b] = kap_p(pp[sq == 1]) - kap_p(pp[sq == 0])
    ci_s = (float(np.percentile(vs, 5)), float(np.percentile(vs, 95)))

    # ---- (a3) 年ブロックブート ----
    uy = np.unique(yr)
    yidx = {int(y): np.flatnonzero(yr == y) for y in uy}
    vy = np.empty(B_BOOT)
    for b in range(B_BOOT):
        pick = rng.integers(0, uy.size, uy.size)
        idxs = np.concatenate([yidx[int(uy[k])] for k in pick])
        sq = seq[idxs]; pp = p[idxs]
        vy[b] = kap_p(pp[sq == 1]) - kap_p(pp[sq == 0])
    ci_y = (float(np.nanpercentile(vy, 5)), float(np.nanpercentile(vy, 95)))

    say(f"## {sym} — Δκ_tier（全期間・seq1 − seq0）= **{obs:+.4f}**（W seq0 {i0.size:,} / seq1 {i1.size:,}）")
    say("")
    say("| ブートの単位 | 90%CI | 0 を含むか | 幅 |")
    say("|---|---|---|---|")
    for nm, ci in [("窓（c121d の方法）", ci_w), ("セッション", ci_s), ("**年（最も保守的）**", ci_y)]:
        inc = (ci[0] <= 0 <= ci[1])
        say(f"| {nm} | [{ci[0]:+.4f}, {ci[1]:+.4f}] | {'**0 を含む**' if inc else '含まない'} | {ci[1]-ci[0]:.4f} |")
    say("")
    say(f"年ブート CI 幅 / 窓ブート CI 幅 = **{(ci_y[1]-ci_y[0])/(ci_w[1]-ci_w[0]):.2f}x**")
    say("")

    # ---- (b) プラセボ tier: 2 窓セッション内で seq ラベルをランダム入替 ----
    uniq, inv, cnts = np.unique(sess, return_inverse=True, return_counts=True)
    slen = cnts[inv]
    m2 = (slen == 2) & m01
    p2 = p[m2]; sq2 = seq[m2]; ss2 = sess[m2]
    # 各セッションの 2 窓ペア（seq0, seq1）を作る
    o2 = np.argsort(ss2 * 10 + sq2, kind="stable")
    pa = p2[o2].reshape(-1, 2)   # 列 0 = seq0, 列 1 = seq1
    obs2 = kap_p(pa[:, 1]) - kap_p(pa[:, 0])
    nsess = pa.shape[0]
    pl = np.empty(B_BOOT)
    for b in range(B_BOOT):
        flip = rng.random(nsess) < 0.5
        a = np.where(flip, pa[:, 1], pa[:, 0]); c = np.where(flip, pa[:, 0], pa[:, 1])
        pl[b] = kap_p(c) - kap_p(a)
    pval = float((np.abs(pl) >= abs(obs2)).mean())
    say(f"**プラセボ tier（ちょうど 2 窓のセッション {nsess:,} 組・内部でラベルをランダム入替・B={B_BOOT}）**")
    say("")
    say(f"実測 Δκ_tier（この部分集合）= **{obs2:+.4f}** ／ 帰無分布 平均 {pl.mean():+.5f}・sd {pl.std():.5f}・"
        f"90% 区間 [{np.percentile(pl,5):+.4f}, {np.percentile(pl,95):+.4f}]")
    say(f"両側 p = **{pval:.4f}** ⇒ **{'有意（T1 のこの部分は生存）' if pval < 0.05 else '非有意（破れ）'}**"
        f"／ z = {(obs2-pl.mean())/pl.std():+.2f}")
    say("")

    # 年次 κ 系列（Neff 用）
    yk = {}
    for y in uy:
        mm = yr == y
        if mm.sum() >= 120: yk[int(y)] = kap_p(p[mm])
    yearly[sym] = yk
    ALL[sym] = dict(obs=obs, ci_window=list(ci_w), ci_session=list(ci_s), ci_year=list(ci_y),
                    width_ratio=(ci_y[1]-ci_y[0])/(ci_w[1]-ci_w[0]),
                    placebo=dict(obs=obs2, nsess=int(nsess), p=pval,
                                 null_sd=float(pl.std()), null_mean=float(pl.mean()),
                                 z=float((obs2-pl.mean())/pl.std())))

# ---- (c) 3 資産の実効独立本数 ----
say("## (c) 「3 資産で 3/3 複製」の実効独立本数")
say("")
yrs = sorted(set.intersection(*[set(yearly[s].keys()) for s in yearly]))
M = np.array([[yearly[s][y] for y in yrs] for s in ["XAU", "US500", "US100"]])
say(f"共通年 = {yrs[0]}–{yrs[-1]}（{len(yrs)} 年）／年次 κ の相関行列:")
say("")
say("| | XAU | US500 | US100 |")
say("|---|---|---|---|")
C = np.corrcoef(M)
names = ["XAU", "US500", "US100"]
for i, nm in enumerate(names):
    say(f"| {nm} | " + " | ".join(f"{C[i,j]:+.3f}" for j in range(3)) + " |")
off = [C[0, 1], C[0, 2], C[1, 2]]
rbar = float(np.mean(off))
neff = 3.0 / (1.0 + 2.0 * rbar) if (1.0 + 2.0 * rbar) > 0 else float("inf")
# 固有値ベース（rf120 と同じ流儀）
ev = np.linalg.eigvalsh(C); ev = np.clip(ev, 0, None)
neff_ev = float((ev.sum() ** 2) / (ev ** 2).sum())
say("")
say(f"平均オフ対角相関 = **{rbar:+.3f}** ⇒ Neff（等相関近似）= **{neff:.2f}** ／ "
    f"Neff（固有値 ＝ (Σλ)²/Σλ²）= **{neff_ev:.2f}**")
say(f"**事前固定（Neff ≤ 2.0 で縮小要求）: {'縮小要求（「3/3」は実質 ≤2 本）' if min(neff, neff_ev) <= 2.0 else '3 本として扱ってよい'}**")
say("")
# 年次 κ 系列そのものも出す（時代勾配の見える化）
say("| 年 | " + " | ".join(names) + " |")
say("|---|---|---|---|")
for i, y in enumerate(yrs):
    say(f"| {y} | " + " | ".join(f"{M[j,i]:.4f}" for j in range(3)) + " |")
OUT["by_symbol"] = ALL
OUT["neff"] = dict(years=yrs, corr=C.tolist(), rbar=rbar, neff_eq=neff, neff_ev=neff_ev,
                   yearly={k: v for k, v in yearly.items()})
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・本番ファイル無変更・読取りのみ。")
open(os.path.join(DATA, "rf121c_inference_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf121c_inference.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf121c_inference_result.md")
