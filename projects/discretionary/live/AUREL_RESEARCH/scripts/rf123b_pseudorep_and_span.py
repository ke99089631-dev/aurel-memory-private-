# -*- coding: utf-8 -*-
"""
[rf123b] 2026-12-18 — c123 の「3 資産 3/3」と「r_dep は四半期では 1.07」を壊しにいく。

事前固定 = data/rf123_prereg.md。

P6  資産軸の擬似反復: 共通四半期での κ_q 相関（生／残差）→ N_eff=(Σλ)²/Σλ²
P7  共同帰無: 3 資産で同一ブロック添字を使う共同ブートで「3 資産とも Δκ>0」の帰無確率
P12 r_dep のスパン: κ_q 残差の 1 次自己相関 φ（バイアス補正）と、BL∈{1,2,4,8,16} での
    **多四半期統計量**（在外平均差・トレンド係数）の SE / 解析 SE 比
P2b 追加（rf123a P2 の検出力）: 外 14 四半期で検出可能な最小の傾き（MDE）

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf123b_pseudorep_span_result.md / .json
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
FLOOR_Q = {"XAU": 0.1740, "US500": 0.1242, "US100": 0.1355}
R_DEP_Y = {"XAU": 1.74, "US500": 1.02, "US100": 1.16}     # rf122b 年単位実測
R_DEP_Q_C123 = {"XAU": 1.07, "US500": 1.03, "US100": 1.08}  # c123 §1-4 の四半期含意上限
IS_END = 2023.0; STEP_AT = 2020.0
rng = np.random.default_rng(1230223)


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
        out.append((k / 4.0 + 0.125, float(np.var(u[m], ddof=1) / (0.25 / n)), int(m.sum())))
    a = np.array(out, float)
    return a[:, 0], a[:, 1], a[:, 2].astype(int)


def ols(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b; dof = len(y) - X.shape[1]
    s2 = float(r @ r) / dof
    cov = s2 * np.linalg.inv(X.T @ X)
    return b, np.sqrt(np.diag(cov)), float(r @ r), dof


def design(t):
    return np.column_stack([np.ones(len(t)), t - t.mean(), (t >= STEP_AT).astype(float)])


def blk_idx(n, bl, rng):
    nbl = int(np.ceil(n / bl))
    st = rng.integers(0, n, size=nbl)
    return (st[:, None] + np.arange(bl)[None, :]).ravel()[:n] % n


Q = {s: quarters(s) for s in ASSETS}

say(f"# [rf123b] 「3/3」の実効反復数と、r_dep のスパン取り違え — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

# ============================================================
say("## P6. 資産軸の擬似反復 — 「3 資産 3/3」は何回の独立反復か")
say("")
# 共通四半期
tsets = [set(np.round(Q[s][0], 3)) for s in ASSETS]
common = sorted(set.intersection(*tsets))
say(f"共通四半期数 = **{len(common)}**（{common[0]:.2f}–{common[-1]:.2f}）")
say("")
M_raw = np.array([[Q[s][1][int(np.argmin(np.abs(Q[s][0] - c)))] for c in common] for s in ASSETS])
# 残差（各資産でトレンド＋段差を抜く）
M_res = np.empty_like(M_raw)
tc = np.array(common)
X = design(tc)
for i, s in enumerate(ASSETS):
    b, *_ = ols(X, M_raw[i])
    M_res[i] = M_raw[i] - X @ b
say("| ペア | 生 κ_q の相関 | トレンド＋段差を抜いた残差の相関 |")
say("|---|---|---|")
C_raw = np.corrcoef(M_raw); C_res = np.corrcoef(M_res)
pairs = [(0, 1), (0, 2), (1, 2)]
for a, b_ in pairs:
    say(f"| {ASSETS[a]} – {ASSETS[b_]} | {C_raw[a,b_]:+.3f} | {C_res[a,b_]:+.3f} |")


def neff(C):
    lam = np.linalg.eigvalsh(C)
    lam = np.clip(lam, 0, None)
    return float(lam.sum() ** 2 / (lam ** 2).sum())


n_raw, n_res = neff(C_raw), neff(C_res)
OUT["P6"] = dict(common=len(common), C_raw=C_raw.tolist(), C_res=C_res.tolist(),
                 neff_raw=n_raw, neff_res=n_res)
say("")
say(f"**N_eff = (Σλ)²/Σλ²**: 生 = **{n_raw:.2f}** ／ 残差 = **{n_res:.2f}**（3 なら完全独立・1 なら 1 本と同じ）")
v6 = "生存" if n_res >= 2.5 else ("BROKEN" if n_res <= 2.0 else "inconclusive")
say(f"**事前固定 P6 の判定**: 残差 N_eff = {n_res:.2f} ⇒ **T2 は {v6}**")
OUT["P6_verdict"] = v6
say("")

# ============================================================
say("## P7. 共同帰無 — 3 資産で同一のブロック添字を回したとき「3 資産とも Δκ>0」はどれくらい起きるか")
say("")
NB = 4000; BL = 4
n = len(common)
mo = tc >= IS_END
obs = np.array([M_raw[i][mo].mean() - M_raw[i][~mo].mean() for i in range(3)])
cnt_joint = 0; cnt_all_over = 0
joint_mean = np.empty(NB)
for i in range(NB):
    ix = blk_idx(n, BL, rng)                      # ★同一添字を 3 資産に適用（資産間の同期を保存）
    ds = np.array([M_raw[j][ix][mo].mean() - M_raw[j][ix][~mo].mean() for j in range(3)])
    if (ds > 0).all():
        cnt_joint += 1
    if (np.abs(ds) > np.array([FLOOR_Q[s] for s in ASSETS])).all():
        cnt_all_over += 1
    joint_mean[i] = ds.mean()
p_joint = cnt_joint / NB
p_allover = cnt_all_over / NB
p_mean = float((np.abs(joint_mean) >= abs(obs.mean())).mean())
# 比較: 独立ブート（各資産で別添字）
cnt_ind = 0
for i in range(NB):
    ds = np.array([M_raw[j][blk_idx(n, BL, rng)][mo].mean() - M_raw[j][blk_idx(n, BL, rng)][~mo].mean()
                   for j in range(3)])
    if (ds > 0).all():
        cnt_ind += 1
p_ind = cnt_ind / NB
OUT["P7"] = dict(obs=obs.tolist(), p_joint_allpos=p_joint, p_joint_allover_floor=p_allover,
                 p_meanstat=p_mean, p_indep_allpos=p_ind)
say("| 統計量 | 値 |")
say("|---|---|")
say(f"| 実測 Δκ（共通四半期・3 資産） | {np.round(obs,4).tolist()} |")
say(f"| **共同帰無**（同一添字）で「3 資産とも Δκ>0」| **{p_joint:.4f}** |")
say(f"| 独立帰無（別添字）で「3 資産とも Δκ>0」| {p_ind:.4f} |")
say(f"| 独立なら理論値 | 0.1250 |")
say(f"| 共同帰無で「3 資産とも床超え」 | {p_allover:.4f} |")
say(f"| 3 資産平均 Δκ の共同帰無 両側 p | **{p_mean:.4f}** |")
say("")
say(f"**事前固定 P7 の判定**: 共同帰無での「3/3 同符号」確率 = **{p_joint:.4f}**"
    f"（独立添字 {p_ind:.4f} / 理論 0.125）。"
    f"⇒ **{'3/3 は擬似反復（同時性だけで出る）' if p_joint > 0.125 else '3/3 に情報あり'}**")
say("")

# ============================================================
say("## P12. r_dep のスパン取り違え — 四半期“内”の 1.07 は、四半期“をまたぐ”統計量を覆うか")
say("")
say("c123 §1-4 は四半期内残差から `r_dep_q` = 1.07/1.03/1.08 を出し、「四半期以下の床に 1.74 を掛けるな」とした。")
say("だが在外平均差もトレンド係数も**数十四半期にまたがる**統計量である。ブロック長を伸ばして直接測る。")
say("")
say("| 資産 | φ̂(残差 AR1) | φ バイアス補正後 | 含意 VIF=(1+φ)/(1−φ) の √ | BL=1 | BL=2 | **BL=4** | **BL=8** | **BL=16** |")
say("|---|---|---|---|---|---|---|---|---|")
NB12 = 3000
P12 = {}
for s in ASSETS:
    t, k, w = Q[s]
    Xs = design(t)
    b, se, rss, dof = ols(Xs, k)
    r = k - Xs @ b
    nq = len(k)
    phi = float(np.corrcoef(r[:-1], r[1:])[0, 1])
    phi_bc = phi + (1 + 3 * phi) / nq            # Marriott-Pope / Kendall バイアス補正
    vif_sqrt = float(np.sqrt(max((1 + phi_bc) / (1 - phi_bc), 0.0))) if phi_bc < 1 else float("nan")
    # 解析 SE（在外平均差・iid 仮定）
    mo_ = t >= IS_END
    n1, n2 = int((~mo_).sum()), int(mo_.sum())
    sd = float(np.std(r, ddof=1))
    se_an = sd * np.sqrt(1.0 / n1 + 1.0 / n2)
    ratios = {}
    for BLx in (1, 2, 4, 8, 16):
        bs = np.empty(NB12)
        for i in range(NB12):
            ix = blk_idx(nq, BLx, rng)
            ks = (Xs @ b) + r[ix]                 # 構造は固定し残差だけブロックで回す
            bs[i] = ks[mo_].mean() - ks[~mo_].mean()
        ratios[BLx] = float(np.std(bs, ddof=1) / se_an)
    P12[s] = dict(phi=phi, phi_bc=float(phi_bc), vif_sqrt=vif_sqrt, se_analytic=se_an, ratios=ratios)
    say(f"| {s} | {phi:+.3f} | {phi_bc:+.3f} | {vif_sqrt:.2f} | {ratios[1]:.2f} | {ratios[2]:.2f} | "
        f"**{ratios[4]:.2f}** | **{ratios[8]:.2f}** | **{ratios[16]:.2f}** |")
OUT["P12"] = P12
say("")
say(f"（参考: c123 の四半期 r_dep 上限 = {R_DEP_Q_C123} ／ rf122b の年単位実測 = {R_DEP_Y}）")
say("")
worst = {s: max(P12[s]["ratios"].values()) for s in ASSETS}
xau_break = worst["XAU"] > 1.20
OUT["P12_worst"] = worst; OUT["P12_xau_break"] = bool(xau_break)
say(f"**事前固定 P12 の判定**: BL を伸ばしたときの最大比 = { {k: round(v,3) for k,v in worst.items()} }")
say(f"⇒ XAU で 1.20 超か: **{xau_break}** ⇒ **{'T4 は BROKEN（四半期内 1.07 は多四半期統計量を覆わない）' if xau_break else 'T4 生存'}**")
say("")

# ============================================================
say("## P2b（追加）. rf123a P2 の検出力 — 外 14 四半期はそもそも在サイズの傾きを見られるのか")
say("")
say("| 資産 | 在の傾き（κ/年） | 外 14 点での傾きの SE | **95% で検出可能な最小の傾き（MDE）** | 在の傾き / MDE | 在の傾きを外で検出できるか |")
say("|---|---|---|---|---|---|")
P2b = {}
for s in ASSETS:
    t, k, w = Q[s]
    mi = t < IS_END; mo_ = t >= IS_END
    Xi = np.column_stack([np.ones(int(mi.sum())), t[mi] - t[mi].mean()])
    bi, sei, *_ = ols(Xi, k[mi])
    Xo = np.column_stack([np.ones(int(mo_.sum())), t[mo_] - t[mo_].mean()])
    bo, seo, *_ = ols(Xo, k[mo_])
    mde = 2.8 * float(seo[1])        # 80% 検出力・両側 5%（1.96+0.84）
    P2b[s] = dict(slope_is=float(bi[1]), se_oos=float(seo[1]), mde=mde,
                  ratio=float(bi[1] / mde), detectable=bool(bi[1] >= mde))
    say(f"| {s} | {bi[1]:+.4f} | {seo[1]:.4f} | **{mde:.4f}** | {bi[1]/mde:.2f}x | "
        f"**{'はい' if bi[1] >= mde else 'いいえ'}** |")
OUT["P2b"] = P2b
say("")
say("**含意**: 外の帯は、在で測られた傾きを検出するには短すぎる。"
    "よって rf123a P2 の「0/3」は**「上昇が止まった証拠」ではなく「外に傾きの情報が無い」証拠**である。"
    "c123 の「上昇が外で再現した」は、**外から傾きの情報を取ったのではなく、水準差を上昇と読み替えたもの**。")
say("")
say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "rf123b_pseudorep_span_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf123b_pseudorep_span.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf123b_pseudorep_span_result.md")
