# -*- coding: utf-8 -*-
"""
[cycle123 補遺 c123d] 2026-12-18 — **自分の結論への最強の反証**を数字で当てる。

c123 の主判定（NULL）は「OOS 予測 RMSE」という道具で出た。だがその道具は、
A と B の予測がほぼ一致する地点（段差の 3 年後）で比べるので、**構造的に鈍い**（c123c T1）。
段差仮説と トレンド仮説が**最も違う場所は転換点そのもの**である。
そこに検出力を全部置く道具（局所ジャンプ統計量）なら、答えが出るかもしれない。

U1 局所ジャンプ: J(q) = mean(κ, q..q+3) − mean(κ, q-4..q-1) を全四半期で計算し、2020Q1 の順位を見る
U2 最大 |J| の位置（＝データが選ぶ転換点）と 2020Q1 の比較
U3 J(2020Q1) の帰無較正（循環ブロック・ブート）

**これは事後探索であり、本サイクルの判定語を変えない。** 結果は次サイクルの事前固定（H124-A）へ回す。
読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/c123d_counter_local_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}; ASSETS = ["XAU", "US500", "US100"]
rng = np.random.default_rng(777123)


def quarters(sym, n=128, gap=12, minw=60):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    keep = (np.arange(len(idx)) - first) < (cnt[g] // n) * n
    sel = idx[keep]; Wn = len(sel) // n
    u = (d[sel].reshape(Wn, n) > 0).sum(axis=1) / n
    t = td[sel].reshape(Wn, n)[:, 0]
    dt = t.astype("datetime64[s]")
    yr = dt.astype("datetime64[Y]").astype(int) + 1970
    mo = dt.astype("datetime64[M]").astype(int) % 12
    key = yr * 4 + (mo // 3)
    out = []
    for k in np.unique(key):
        m = key == k
        if m.sum() < minw:
            continue
        out.append((k / 4.0 + 0.125, float(np.var(u[m], ddof=1) / (0.25 / n))))
    a = np.array(out, float); return a[:, 0], a[:, 1]


def jumps(k, h=4):
    """J(q) = mean(k[q:q+h]) - mean(k[q-h:q]) 。戻りは index q=h..n-h に対応"""
    c = np.concatenate(([0.0], np.cumsum(k)))
    n = len(k); qs = np.arange(h, n - h + 1)
    fwd = (c[qs + h] - c[qs]) / h
    bwd = (c[qs] - c[qs - h]) / h
    return qs, fwd - bwd


say(f"# [c123d 補遺・自己反証] 転換点に検出力を置く道具なら答えは出るか — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("**事後探索（憲章5条）。本サイクルの判定語を変えない。** 次サイクルの事前固定 H124-A の素材。")
say("")
say("## U1/U2. 局所ジャンプ J(q)=mean(κ,q..q+3)−mean(κ,q−4..q−1)")
say("")
say("| 資産 | n_q | **J(2020Q1)** | J の sd | 2020Q1 の \\|J\\| 順位 (1=最大) | 全候補数 | **データが選ぶ最大 \\|J\\| の四半期** | その J |")
say("|---|---|---|---|---|---|---|---|")
U = {}
for s in ASSETS:
    t, k = quarters(s)
    qs, J = jumps(k)
    tq = t[qs]
    i20 = int(np.argmin(np.abs(tq - 2020.125)))
    rank = int((np.abs(J) >= abs(J[i20])).sum())
    imax = int(np.argmax(np.abs(J)))
    U[s] = dict(n_q=len(k), t_at=float(tq[i20]), J20=float(J[i20]), sd=float(J.std(ddof=1)),
                rank=rank, ncand=len(J), t_max=float(tq[imax]), J_max=float(J[imax]))
    say(f"| {s} | {len(k)} | **{J[i20]:+.4f}** | {J.std(ddof=1):.4f} | **{rank}** | {len(J)} | "
        f"**{tq[imax]:.2f}（{int(tq[imax])}Q{int(round((tq[imax]%1-0.125)*4))+1}）** | {J[imax]:+.4f} |")
OUT["U12"] = U
say("")

say("## U3. J(2020Q1) の帰無較正（循環ブロック・ブート / ブロック長 4 / 2000 反復）")
say("")
say("| 資産 | J(2020Q1) | 帰無 5-95pct | 両側 p（素点） | 最大統計量 p（多重検定補正） |")
say("|---|---|---|---|---|")
NB = 2000; BL = 4
U3 = {}
for s in ASSETS:
    t, k = quarters(s)
    qs, J = jumps(k); tq = t[qs]
    i20 = int(np.argmin(np.abs(tq - 2020.125)))
    obs = J[i20]; obs_max = float(np.max(np.abs(J)))
    n = len(k); nbl = int(np.ceil(n / BL))
    nulls = np.empty(NB); nulls_max = np.empty(NB)
    for i in range(NB):
        st = rng.integers(0, n, size=nbl)
        idx = (st[:, None] + np.arange(BL)[None, :]).ravel()[:n] % n
        _, Jn = jumps(k[idx])
        nulls[i] = Jn[i20]; nulls_max[i] = np.max(np.abs(Jn))
    p = float((np.abs(nulls) >= abs(obs)).mean())
    pmax = float((nulls_max >= obs_max).mean())
    U3[s] = dict(obs=float(obs), lo=float(np.percentile(nulls, 5)), hi=float(np.percentile(nulls, 95)),
                 p=p, obs_max=obs_max, p_max=pmax)
    say(f"| {s} | {obs:+.4f} | [{np.percentile(nulls,5):+.4f}, {np.percentile(nulls,95):+.4f}] | "
        f"**{p:.4f}** | **{pmax:.4f}** |")
OUT["U3"] = U3
say("")
say("**最大統計量 p** = 「どこかに転換点があるか」を全四半期走査の多重性込みで問うたもの（2020Q1 に限定しない）。")
say("")

say("## 観測: 年平均 κ（転換の形を資産ごとに見る）")
say("")
for s in ASSETS:
    t, k = quarters(s)
    yr = np.floor(t).astype(int)
    say(f"- **{s}**: " + " ".join(f"{y}:{k[yr==y].mean():.3f}" for y in np.unique(yr)))
say("")
say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "c123d_counter_local_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "c123d_counter_local.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/c123d_counter_local_result.md")
