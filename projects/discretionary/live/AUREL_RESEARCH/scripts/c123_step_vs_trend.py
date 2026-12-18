# -*- coding: utf-8 -*-
"""
[cycle123] 2026-12-18 — H123-A: 看板（κ の時代勾配）は「2020 の段差」か「ゆるい上昇トレンド」か

事前固定 = data/c123_prereg.md（数字を見る前に保存済み）。

P1 rf122 の処方箋「四半期 κ」が段差係数の SE / VIF を本当に改善するか（私の予測: しない）
P2 四半期 κ の分散分解（標本誤差の割合）
P3 在での形状選択（AIC・情報のみ）
P4 ★主判定: 在(≤2022Q4)で A(トレンド)/B(段差)/C(定数) を当てはめ、外(2023Q1〜) の予測 RMSE で勝者を決める
P6 感度 N=64
P7 循環ブロック・ブートによる ΔRMSE の帰無較正
P8 最小検出可能効果（方法論 398）

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/c123_step_vs_trend_result.md / .json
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
R_DEP = {"XAU": 1.74, "US500": 1.02, "US100": 1.16}   # rf122b Q3 実測（年単位基準・流用は §6-1 の既知リスク）
IS_END = 2023.0        # 在 = t < 2023.0（= ≤2022Q4）
STEP_AT = 2020.0       # 段差点（レーン正本の分割 2020-01-01・本サイクルで動かさない）
rng = np.random.default_rng(123123)


# ---------------- 窓構成（c119〜c122 と同一） ----------------
def raw(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl))
    return ts[1:], d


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


def kappa(u, n):
    return float(np.var(u, ddof=1) / (0.25 / n))


def periods(sym, n, per="Q", minw=60):
    """戻り: (t_mid[年単位の小数], kappa, W) の配列"""
    t, u = build(sym, n=n)
    dt = t.astype("datetime64[s]")
    yr = dt.astype("datetime64[Y]").astype(int) + 1970
    mo = dt.astype("datetime64[M]").astype(int) % 12  # 0..11
    if per == "Q":
        key = yr * 4 + (mo // 3); step = 0.25
    else:
        key = yr; step = 1.0
    out = []
    for k in np.unique(key):
        m = (key == k); W = int(m.sum())
        if W < minw:
            continue
        tt = (k / 4.0 if per == "Q" else float(k)) + step / 2.0
        out.append((tt, kappa(u[m], n), W))
    a = np.array(out, float)
    return a[:, 0], a[:, 1], a[:, 2].astype(int)


# ---------------- 回帰ユーティリティ ----------------
def ols(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b; dof = len(y) - X.shape[1]
    s2 = float(r @ r) / dof
    cov = s2 * np.linalg.inv(X.T @ X)
    return b, np.sqrt(np.diag(cov)), float(r @ r), dof


def se_of_step(t, k):
    """κ = a + b*(t - t̄) + c*1[t>=2020] の c の SE と VIF"""
    n = len(k)
    tr = t - t.mean(); st = (t >= STEP_AT).astype(float)
    c = float(np.corrcoef(tr, st)[0, 1]); vif = 1.0 / (1.0 - c ** 2)
    b, se, _, _ = ols(np.column_stack([np.ones(n), tr, st]), k)
    return float(se[2]), vif, float(b[2]), float(b[1]), float(b[2] / se[2])


def aic(rss, n, p):
    return n * np.log(rss / n) + 2 * p


def fit_forecast(t, k, mask_is, mask_oos):
    """A=トレンド B=段差 C=定数 を在で当てはめ、外を予測。戻り: dict"""
    ti, ki = t[mask_is], k[mask_is]
    to, ko = t[mask_oos], k[mask_oos]
    tbar = ti.mean()
    XA_i = np.column_stack([np.ones(len(ti)), ti - tbar])
    XB_i = np.column_stack([np.ones(len(ti)), (ti >= STEP_AT).astype(float)])
    XC_i = np.ones((len(ti), 1))
    res = {}
    for nm, Xi, Xo in (("A", XA_i, np.column_stack([np.ones(len(to)), to - tbar])),
                       ("B", XB_i, np.column_stack([np.ones(len(to)), (to >= STEP_AT).astype(float)])),
                       ("C", XC_i, np.ones((len(to), 1)))):
        b, se, rss, dof = ols(Xi, ki)
        pred = Xo @ b
        res[nm] = dict(coef=b.tolist(), rmse_is=float(np.sqrt(rss / len(ki))),
                       aic_is=aic(rss, len(ki), Xi.shape[1]),
                       rmse_oos=float(np.sqrt(np.mean((ko - pred) ** 2))),
                       pred_oos_mean=float(pred.mean()))
    res["obs_oos_mean"] = float(ko.mean()); res["obs_is_mean"] = float(ki.mean())
    res["d_rmse"] = res["B"]["rmse_oos"] - res["A"]["rmse_oos"]
    return res


def verdict(d_rmse, floor):
    if d_rmse > floor:
        return "トレンド"
    if d_rmse < -floor:
        return "段差"
    return "NULL"


say(f"# [c123] H123-A 段差 vs トレンド — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定: `data/c123_prereg.md`（数字を見る前に保存）。既存キャッシュのみ・新規 scan ゼロ。")
say("")

Q = {}; Y = {}; Q64 = {}
for s in ASSETS:
    Q[s] = periods(s, 128, "Q", 60)
    Y[s] = periods(s, 128, "Y", 200)
    Q64[s] = periods(s, 64, "Q", 120)   # N=64 は窓数が倍になるので最低窓数も倍
say(f"（窓構築 {time.time()-t0:.1f}s）")
say("")

# ============================================================
say("## P1. rf122 の処方箋「四半期 κ」は段差係数の分解能を本当に上げるのか")
say("")
say("| 資産 | 年次 n / 四半期 n | VIF 年次 → 四半期 | SE(段差係数) 年次 → 四半期 | **SE 比** | t(段差,トレンド込) 年次 → 四半期 |")
say("|---|---|---|---|---|---|")
P1 = {}
for s in ASSETS:
    ty, ky, wy = Y[s]; tq, kq, wq = Q[s]
    sy, vy, by, gy, tsy = se_of_step(ty, ky)
    sq, vq, bq, gq, tsq = se_of_step(tq, kq)
    P1[s] = dict(n_y=len(ky), n_q=len(kq), vif_y=vy, vif_q=vq, se_y=sy, se_q=sq,
                 se_ratio=sq / sy, t_y=tsy, t_q=tsq, b_step_y=by, b_step_q=bq,
                 b_trend_y=gy, b_trend_q=gq)
    say(f"| {s} | {len(ky)} / {len(kq)} | {vy:.2f} → {vq:.2f} | {sy:.4f} → {sq:.4f} | "
        f"**{sq/sy:.2f}** | {tsy:+.2f} → {tsq:+.2f} |")
OUT["P1"] = P1
rat = np.array([P1[s]["se_ratio"] for s in ASSETS])
dvif = np.array([abs(P1[s]["vif_q"] - P1[s]["vif_y"]) for s in ASSETS])
p1_pass = bool((rat >= 0.80).all() and (dvif <= 0.5).all())
say("")
say(f"**事前固定 P1 の判定**: SE 比 = {np.round(rat,3).tolist()}（全て ≥0.80 か: {bool((rat>=0.80).all())}）／"
    f"VIF 差 = {np.round(dvif,3).tolist()}（全て ≤0.5 か: {bool((dvif<=0.5).all())}）")
say(f"⇒ **{'四半期 κ は H123-A を解かない（rf122 の処方箋 (a) を棄却）' if p1_pass else '処方箋 (a) は有効＝私の負け'}**")
OUT["P1_pass"] = p1_pass
say("")

# ============================================================
say("## P2. 四半期 κ の分散分解（細かくして増えるのは情報か雑音か）")
say("")
say("| 資産 | mean κ_q | W̄_q | 床_q = κ√(2/(W−1))·r_dep | Var(κ_q) 総 | 標本誤差分散 | **f_samp（登記値・総分散比）** | f_samp（残差比・参考） | 年内分散の標本比（参考） |")
say("|---|---|---|---|---|---|---|---|---|")
P2 = {}
for s in ASSETS:
    tq, kq, wq = Q[s]
    rd = R_DEP[s]
    floor_pt = kq * np.sqrt(2.0 / (wq - 1)) * rd           # 点ごとの床
    v_samp = float(np.mean(floor_pt ** 2))
    v_tot = float(np.var(kq, ddof=1))
    # 残差（トレンド＋段差を抜いた後）
    tr = tq - tq.mean(); st = (tq >= STEP_AT).astype(float)
    b, se, rss, dof = ols(np.column_stack([np.ones(len(kq)), tr, st]), kq)
    v_res = rss / (len(kq) - 1)
    # 年内分散（同一年の四半期間のばらつき）
    yrs = np.floor(tq).astype(int); wi = []
    for y in np.unique(yrs):
        m = yrs == y
        if m.sum() >= 3:
            wi.append(np.var(kq[m], ddof=1))
    v_within = float(np.mean(wi))
    floor_q = float(np.median(kq) * np.sqrt(2.0 / (np.mean(wq) - 1)) * rd)
    P2[s] = dict(mean_kq=float(kq.mean()), wbar=float(np.mean(wq)), floor_q=floor_q,
                 v_tot=v_tot, v_samp=v_samp, f_samp=v_samp / v_tot,
                 f_samp_resid=v_samp / v_res, f_samp_within=v_samp / v_within)
    say(f"| {s} | {kq.mean():.4f} | {np.mean(wq):.0f} | **{floor_q:.4f}** | {v_tot:.5f} | {v_samp:.5f} | "
        f"**{v_samp/v_tot:.2f}** | {v_samp/v_res:.2f} | {v_samp/v_within:.2f} |")
OUT["P2"] = P2
fs = np.array([P2[s]["f_samp"] for s in ASSETS])
fr = np.array([P2[s]["f_samp_resid"] for s in ASSETS])
say("")
say(f"**事前固定 P2 の判定**: f_samp（登記値・総分散比）= {np.round(fs,3).tolist()} ／ "
    f"合格ライン 0.50 を全資産で超えるか: **{bool((fs>=0.50).all())}**")
say(f"参考（残差比）= {np.round(fr,3).tolist()}。**登記した統計量の選び方の疵は §反証で自己申告する。**")
OUT["P2_pass_registered"] = bool((fs >= 0.50).all())
say("")

# ============================================================
say("## P3. 在（≤2022Q4）での形状選択（AIC・情報のみ・OOS の勝者と混同しない）")
say("")
say("| 資産 | IS n / OOS n | AIC A(トレンド) | AIC B(段差) | AIC C(定数) | IS の勝者 |")
say("|---|---|---|---|---|---|")
FIT = {}
for s in ASSETS:
    tq, kq, wq = Q[s]
    mi = tq < IS_END; mo = tq >= IS_END
    r = fit_forecast(tq, kq, mi, mo); FIT[s] = r
    w = min("ABC", key=lambda x: r[x]["aic_is"])
    say(f"| {s} | {int(mi.sum())} / {int(mo.sum())} | {r['A']['aic_is']:.1f} | {r['B']['aic_is']:.1f} | "
        f"{r['C']['aic_is']:.1f} | **{w}** |")
OUT["P3"] = {s: {k: FIT[s][k] for k in "ABC"} for s in ASSETS}
say("")

# ============================================================
say("## P4 ★主判定. 外（2023Q1〜2026Q2）の予測 RMSE")
say("")
say("| 資産 | 実測 OOS 平均 κ | A 予測平均 | B 予測平均 | C 予測平均 | RMSE_A | RMSE_B | RMSE_C | **ΔRMSE=B−A** | 床_q | **判定** |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
P4 = {}
for s in ASSETS:
    r = FIT[s]; fl = P2[s]["floor_q"]
    v = verdict(r["d_rmse"], fl)
    P4[s] = dict(d_rmse=r["d_rmse"], floor_q=fl, verdict=v,
                 rmse_A=r["A"]["rmse_oos"], rmse_B=r["B"]["rmse_oos"], rmse_C=r["C"]["rmse_oos"],
                 obs=r["obs_oos_mean"], predA=r["A"]["pred_oos_mean"], predB=r["B"]["pred_oos_mean"],
                 predC=r["C"]["pred_oos_mean"])
    say(f"| {s} | {r['obs_oos_mean']:.4f} | {r['A']['pred_oos_mean']:.4f} | {r['B']['pred_oos_mean']:.4f} | "
        f"{r['C']['pred_oos_mean']:.4f} | {r['A']['rmse_oos']:.4f} | {r['B']['rmse_oos']:.4f} | "
        f"{r['C']['rmse_oos']:.4f} | **{r['d_rmse']:+.4f}** | {fl:.4f} | **{v}** |")
OUT["P4"] = P4
vs = [P4[s]["verdict"] for s in ASSETS]
maj = max(set(vs), key=vs.count)
maj_n = vs.count(maj)
say("")
say(f"**事前固定 P4**: 判定語 = {vs} ⇒ 多数派 **{maj}**（{maj_n}/3）。"
    f"{'2 本以上一致 ⇒ 看板の書き換え候補' if maj_n >= 2 and maj != 'NULL' else '看板は書き換えない'}")
OUT["P4_majority"] = [maj, maj_n]
say("")

# ============================================================
say("## P6. 感度 N=64")
say("")
say("| 資産 | n_q | 床_q(64) | ΔRMSE=B−A | 判定 | N=128 と一致 |")
say("|---|---|---|---|---|---|")
P6 = {}
for s in ASSETS:
    tq, kq, wq = Q64[s]
    mi = tq < IS_END; mo = tq >= IS_END
    r = fit_forecast(tq, kq, mi, mo)
    fl = float(np.median(kq) * np.sqrt(2.0 / (np.mean(wq) - 1)) * R_DEP[s])
    v = verdict(r["d_rmse"], fl)
    P6[s] = dict(n_q=len(kq), floor_q=fl, d_rmse=r["d_rmse"], verdict=v, same=bool(v == P4[s]["verdict"]))
    say(f"| {s} | {len(kq)} | {fl:.4f} | {r['d_rmse']:+.4f} | **{v}** | {'はい' if v == P4[s]['verdict'] else '**いいえ**'} |")
OUT["P6"] = P6
p6_ok = all(P6[s]["same"] for s in ASSETS)
say("")
say(f"**事前固定 P6**: 全資産で判定語一致か = **{p6_ok}**{'' if p6_ok else ' ⇒ P4 の結論は頑健でない（NULL へ降格）'}")
OUT["P6_pass"] = p6_ok
say("")

# ============================================================
say("## P7. 帰無較正（循環ブロック・ブート / ブロック長 4 四半期 / 2000 反復）")
say("")
NB = 2000; BL = 4
say("| 資産 | 実測 ΔRMSE | 帰無 中央 | 帰無 5-95pct | **両側 p** | p<0.05 |")
say("|---|---|---|---|---|---|")
P7 = {}
for s in ASSETS:
    tq, kq, wq = Q[s]
    mi = tq < IS_END; mo = tq >= IS_END
    obs = FIT[s]["d_rmse"]
    n = len(kq); nbl = int(np.ceil(n / BL))
    null = np.empty(NB)
    for i in range(NB):
        starts = rng.integers(0, n, size=nbl)
        idx = (starts[:, None] + np.arange(BL)[None, :]).ravel()[:n] % n
        ks = kq[idx]
        null[i] = fit_forecast(tq, ks, mi, mo)["d_rmse"]
    p = float((np.abs(null) >= abs(obs)).mean())
    P7[s] = dict(obs=obs, med=float(np.median(null)),
                 lo=float(np.percentile(null, 5)), hi=float(np.percentile(null, 95)), p=p)
    say(f"| {s} | {obs:+.4f} | {np.median(null):+.4f} | [{np.percentile(null,5):+.4f}, {np.percentile(null,95):+.4f}] | "
        f"**{p:.4f}** | {'はい' if p < 0.05 else 'いいえ'} |")
OUT["P7"] = P7
say("")
final = {}
for s in ASSETS:
    v = P4[s]["verdict"]
    if v != "NULL" and (P7[s]["p"] >= 0.05 or not P6[s]["same"]):
        v = "NULL(降格)"
    final[s] = v
say(f"**P4 → P6/P7 適用後の最終判定**: {final}")
OUT["final_verdict"] = final
say("")

# ============================================================
say("## P8. 最小検出可能効果（方法論 398・この検定が見える最小の形状差）")
say("")
NP = 300
grid_step = [0.025, 0.05, 0.10, 0.15, 0.20, 0.30, 0.45]
say("| 資産 | 段差 δ: 正答率（正答=「段差」と判定） | 80% 到達の最小 δ | トレンド総上昇 g: 正答率 | 80% 到達の最小 g |")
say("|---|---|---|---|---|")
P8 = {}
for s in ASSETS:
    tq, kq, wq = Q[s]
    mi = tq < IS_END; mo = tq >= IS_END
    fl = P2[s]["floor_q"]
    tr = tq - tq.mean(); st0 = (tq >= STEP_AT).astype(float)
    b, se, rss, dof = ols(np.column_stack([np.ones(len(kq)), tr, st0]), kq)
    resid = kq - np.column_stack([np.ones(len(kq)), tr, st0]) @ b
    n = len(kq); nbl = int(np.ceil(n / BL))
    span = tq.max() - tq.min()
    hit_s, hit_t = [], []
    for d in grid_step:
        cs = ct = 0
        for i in range(NP):
            starts = rng.integers(0, n, size=nbl)
            idx = (starts[:, None] + np.arange(BL)[None, :]).ravel()[:n] % n
            e = resid[idx]
            if verdict(fit_forecast(tq, b[0] + d * st0 + e, mi, mo)["d_rmse"], fl) == "段差":
                cs += 1
            if verdict(fit_forecast(tq, b[0] + (d / span) * (tq - tq.min()) + e, mi, mo)["d_rmse"], fl) == "トレンド":
                ct += 1
        hit_s.append(cs / NP); hit_t.append(ct / NP)
    mds = next((g for g, h in zip(grid_step, hit_s) if h >= 0.80), None)
    mdt = next((g for g, h in zip(grid_step, hit_t) if h >= 0.80), None)
    P8[s] = dict(grid=grid_step, pow_step=hit_s, pow_trend=hit_t, mde_step=mds, mde_trend=mdt)
    say(f"| {s} | {['%.2f' % h for h in hit_s]} | **{mds if mds else '>0.45'}** | "
        f"{['%.2f' % h for h in hit_t]} | **{mdt if mdt else '>0.45'}** |")
OUT["P8"] = P8
say("")
say(f"（グリッド δ = {grid_step}・各 {NP} 反復・残差は循環ブロック・ブート）")
say("")

# ============================================================
say("## 観測: 四半期 κ の実データ（断点の形を目で見る）")
say("")
for s in ASSETS:
    tq, kq, wq = Q[s]
    yrs = np.floor(tq).astype(int)
    row = []
    for y in np.unique(yrs):
        m = yrs == y
        row.append(f"{y}:{kq[m].mean():.3f}")
    say(f"- **{s}** 年平均(四半期から) " + " ".join(row))
say("")
for s in ASSETS:
    tq, kq, wq = Q[s]
    m = (tq >= 2018.0) & (tq < 2022.0)
    say(f"- **{s}** 2018Q1-2021Q4 の四半期 κ: " + " ".join(f"{v:.3f}" for v in kq[m]))
say("")

say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "c123_step_vs_trend_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "c123_step_vs_trend.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/c123_step_vs_trend_result.md")
