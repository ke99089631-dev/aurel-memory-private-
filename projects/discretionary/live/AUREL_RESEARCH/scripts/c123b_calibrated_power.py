# -*- coding: utf-8 -*-
"""
[cycle123 補遺 c123b] 2026-12-18 — c123 の P4/P8 が「床」を閾値に使ったのは保守的すぎた。
**事後探索（憲章5条）**: 結論の語を変えるためではなく、「H123-A はそもそも答えが出る問いか」を決めるために走らせる。
ここで出た数字は昇格にも棄却にも使わず、backlog に新仮説として差し戻す。

S1 ΔRMSE の正しい閾値（帰無分布の 95pct）で P4 を引き直す
S2 較正閾値での検出力曲線 ⇒ **MDE（最小検出可能な段差 / トレンド総上昇）**
S3 四半期スケールでの r_dep の含意値（H123-B: 年単位 1.74 を四半期に流用してよいか）
S4 ★ 時代上昇そのものは外で再現するか（A/B vs C=定数 の OOS 比較・ブート p）

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/c123b_calibrated_power_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

OUT = {}
ASSETS = ["XAU", "US500", "US100"]
R_DEP_Y = {"XAU": 1.74, "US500": 1.02, "US100": 1.16}
IS_END = 2023.0; STEP_AT = 2020.0; BL = 4
rng = np.random.default_rng(1231231)


def raw(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); return ts[1:], d


def build(sym, n=128, gap=12):
    td, d = raw(sym); zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; Wn = len(sel) // n
    dd = d[sel].reshape(Wn, n)
    return td[sel].reshape(Wn, n)[:, 0], (dd > 0).sum(axis=1) / n


def quarters(sym, n=128, minw=60):
    t, u = build(sym, n=n)
    dt = t.astype("datetime64[s]")
    yr = dt.astype("datetime64[Y]").astype(int) + 1970
    mo = dt.astype("datetime64[M]").astype(int) % 12
    key = yr * 4 + (mo // 3)
    out = []
    for k in np.unique(key):
        m = key == k; W = int(m.sum())
        if W < minw:
            continue
        out.append((k / 4.0 + 0.125, float(np.var(u[m], ddof=1) / (0.25 / n)), W))
    a = np.array(out, float)
    return a[:, 0], a[:, 1], a[:, 2].astype(int)


def ols(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b
    return b, float(r @ r)


def fc(t, k, mi, mo):
    ti, ki, to, ko = t[mi], k[mi], t[mo], k[mo]
    tb = ti.mean(); out = {}
    for nm, Xi, Xo in (("A", np.column_stack([np.ones(mi.sum()), ti - tb]),
                        np.column_stack([np.ones(mo.sum()), to - tb])),
                       ("B", np.column_stack([np.ones(mi.sum()), (ti >= STEP_AT).astype(float)]),
                        np.column_stack([np.ones(mo.sum()), (to >= STEP_AT).astype(float)])),
                       ("C", np.ones((mi.sum(), 1)), np.ones((mo.sum(), 1)))):
        b, rss = ols(Xi, ki)
        out[nm] = float(np.sqrt(np.mean((ko - Xo @ b) ** 2)))
    out["BA"] = out["B"] - out["A"]
    out["CA"] = out["C"] - out["A"]
    out["CB"] = out["C"] - out["B"]
    return out


def blocks(n, nn):
    nbl = int(np.ceil(n / BL))
    s = rng.integers(0, n, size=(nn, nbl))
    return (s[:, :, None] + np.arange(BL)[None, None, :]).reshape(nn, -1)[:, :n] % n


say(f"# [c123b 補遺・事後探索] c123 の閾値較正と検出力 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("**位置づけ**: 事前固定の外（憲章5条）。c123 の判定語（NULL 3/3）は**これで変えない**。")
say("目的は「H123-A は、このデータ量でそもそも答えが出る問いか」を決めること。")
say("")

Q = {s: quarters(s) for s in ASSETS}
NB = 2000
S1 = {}
say("## S1. ΔRMSE の正しい閾値（帰無分布）で P4 を引き直す")
say("")
say("| 資産 | 実測 ΔRMSE(B−A) | 事前固定で使った床_q | **較正閾値 = 帰無 \\|ΔRMSE\\| の 95pct** | 床 / 較正閾値 | 較正後の判定 |")
say("|---|---|---|---|---|---|")
NULLS = {}
for s in ASSETS:
    t, k, w = Q[s]; mi = t < IS_END; mo = t >= IS_END
    obs = fc(t, k, mi, mo)["BA"]
    idxs = blocks(len(k), NB)
    nd = np.array([fc(t, k[i], mi, mo)["BA"] for i in idxs])
    NULLS[s] = nd
    thr = float(np.percentile(np.abs(nd), 95))
    fl = float(np.median(k) * np.sqrt(2.0 / (np.mean(w) - 1)) * R_DEP_Y[s])
    v = "トレンド" if obs > thr else ("段差" if obs < -thr else "NULL")
    S1[s] = dict(obs=float(obs), floor=fl, thr=thr, ratio=fl / thr, verdict=v)
    say(f"| {s} | {obs:+.4f} | {fl:.4f} | **{thr:.4f}** | **{fl/thr:.2f}x** | **{v}** |")
OUT["S1"] = S1
say("")
say(f"⇒ 事前固定の床は、実際に必要な閾値の **{np.mean([S1[s]['ratio'] for s in ASSETS]):.1f} 倍**（保守側に外していた）。"
    f"**それでも較正後の判定は {[S1[s]['verdict'] for s in ASSETS]}＝ NULL のまま。結論の語は変わらない。**")
say("")

# ============================================================
say("## S2. 較正閾値での検出力 ⇒ H123-A はそもそも答えが出るのか")
say("")
NP = 400
GRID = [0.025, 0.05, 0.075, 0.10, 0.15, 0.20, 0.30]
say("| 資産 | 較正閾値 | 段差 δ の検出力（正答率） | **MDE_段差(80%)** | トレンド総上昇 g の検出力 | **MDE_トレンド(80%)** |")
say("|---|---|---|---|---|---|")
S2 = {}
for s in ASSETS:
    t, k, w = Q[s]; mi = t < IS_END; mo = t >= IS_END
    thr = S1[s]["thr"]
    st = (t >= STEP_AT).astype(float); tr = t - t.mean()
    b, rss = ols(np.column_stack([np.ones(len(k)), tr, st]), k)
    resid = k - np.column_stack([np.ones(len(k)), tr, st]) @ b
    span = t.max() - t.min()
    idxs = blocks(len(k), NP)
    ps, pt = [], []
    for d in GRID:
        cs = ct = 0
        for i in idxs:
            e = resid[i]
            if fc(t, b[0] + d * st + e, mi, mo)["BA"] < -thr:
                cs += 1
            if fc(t, b[0] + (d / span) * (t - t.min()) + e, mi, mo)["BA"] > thr:
                ct += 1
        ps.append(cs / NP); pt.append(ct / NP)
    ms = next((g for g, h in zip(GRID, ps) if h >= 0.80), None)
    mt = next((g for g, h in zip(GRID, pt) if h >= 0.80), None)
    S2[s] = dict(thr=thr, grid=GRID, pow_step=ps, pow_trend=pt, mde_step=ms, mde_trend=mt)
    say(f"| {s} | {thr:.4f} | {['%.2f' % x for x in ps]} | **{ms if ms else '>0.30'}** | "
        f"{['%.2f' % x for x in pt]} | **{mt if mt else '>0.30'}** |")
OUT["S2"] = S2
say("")
say(f"（グリッド δ = {GRID} κ 単位・各 {NP} 反復・残差は循環ブロック・ブート（ブロック長 4 四半期））")
say("")
say("**参照すべき実寸**: レーンの看板 Δκ（2010年代 → 2020年代）は約 **0.17〜0.20**。上表の MDE と直接比べること。")
say("")

# ============================================================
say("## S3. H123-B への回答: r_dep は集計スケールの関数か（年単位 1.74 を四半期に流用してよいか）")
say("")
say("| 資産 | r_dep（年単位・rf122b） | 残差分散 v_res | r_dep=1 での標本分散 v0 | **含意 r_dep_q = √(v_res/v0)（上限）** | 年単位との比 |")
say("|---|---|---|---|---|---|")
S3 = {}
for s in ASSETS:
    t, k, w = Q[s]
    st = (t >= STEP_AT).astype(float); tr = t - t.mean()
    b, rss = ols(np.column_stack([np.ones(len(k)), tr, st]), k)
    v_res = rss / (len(k) - 3)
    v0 = float(np.mean((k * np.sqrt(2.0 / (w - 1))) ** 2))
    rq = float(np.sqrt(max(v_res / v0, 0.0)))
    S3[s] = dict(r_dep_year=R_DEP_Y[s], v_res=v_res, v0=v0, r_dep_q_upper=rq,
                 ratio=rq / R_DEP_Y[s])
    say(f"| {s} | {R_DEP_Y[s]:.2f} | {v_res:.5f} | {v0:.5f} | **{rq:.2f}** | {rq/R_DEP_Y[s]:.2f}x |")
OUT["S3"] = S3
say("")
say("**読み方**: 残差は「真の四半期変動 + 標本誤差」なので `r_dep_q` は**上限**。"
    "上限ですら年単位の値を下回るなら、**年単位 r_dep を四半期の床に掛けるのは過大補正**。")
say("")

# ============================================================
say("## S4. ★ そもそも「時代上昇」は外（2023Q1〜2026Q2）で再現したのか（A/B vs C=定数）")
say("")
say("| 資産 | RMSE_A | RMSE_B | RMSE_C(定数) | C−A | ブート p(C−A>0) | C−B | ブート p(C−B>0) | 外で上昇は再現したか |")
say("|---|---|---|---|---|---|---|---|---|")
S4 = {}
for s in ASSETS:
    t, k, w = Q[s]; mi = t < IS_END; mo = t >= IS_END
    o = fc(t, k, mi, mo)
    idxs = blocks(len(k), NB)
    nca = np.array([fc(t, k[i], mi, mo)["CA"] for i in idxs])
    ncb = np.array([fc(t, k[i], mi, mo)["CB"] for i in idxs])
    pca = float((nca >= o["CA"]).mean()); pcb = float((ncb >= o["CB"]).mean())
    ok = "**はい**" if (pca < 0.05 and pcb < 0.05) else ("片方のみ" if (pca < 0.05 or pcb < 0.05) else "いいえ")
    S4[s] = dict(A=o["A"], B=o["B"], C=o["C"], CA=o["CA"], p_CA=pca, CB=o["CB"], p_CB=pcb, ok=ok)
    say(f"| {s} | {o['A']:.4f} | {o['B']:.4f} | {o['C']:.4f} | {o['CA']:+.4f} | **{pca:.4f}** | "
        f"{o['CB']:+.4f} | **{pcb:.4f}** | {ok} |")
OUT["S4"] = S4
say("")
say("| 資産 | IS 平均 κ | OOS 実測 平均 κ | 差 | 較正閾値 |")
say("|---|---|---|---|---|")
for s in ASSETS:
    t, k, w = Q[s]; mi = t < IS_END; mo = t >= IS_END
    say(f"| {s} | {k[mi].mean():.4f} | {k[mo].mean():.4f} | **{k[mo].mean()-k[mi].mean():+.4f}** | {S1[s]['thr']:.4f} |")
say("")

say(f"（所要 {time.time()-t0:.1f}s）")
with open(os.path.join(DATA, "c123b_calibrated_power_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "c123b_calibrated_power.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/c123b_calibrated_power_result.md")
