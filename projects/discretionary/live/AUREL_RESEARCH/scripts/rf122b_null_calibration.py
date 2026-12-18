# -*- coding: utf-8 -*-
"""
[rf122 反証レーン・追補] 2026-12-18 — rf122a が出した「床は 1.5〜2.6x 過小」を**自分に対して**検定する

rf122a の P2/P3/P4 はどれも**推定量そのものが雑音を持つ**:
 - P2 の Newey-West(L=200) は 200 本の雑音項を足す（rho_1..5 は全部 |0.03| 未満だった）
 - P3 の 252 日ブロック ブートは実質ブロック数が 12 本
 - P4 の W=1024 の sd は**ブロック 5 本**（chi2 4 dof ⇒ sd 比の 90%CI は概ね [0.65, 1.67]）
⇒ **並べ替え（i.i.d.）帰無の下で同じ統計量を R 回つくり、実測がどこに落ちるかを見るまで、何も主張してはならない。**

さらに、床の公式を使わずに看板（時代勾配）を判定する**仮定の軽い検定**を 2 本:
 Q1 年次 κ の厳密並べ替え検定（年を単位にする ⇒ 窓の擬似反復を排除）
 Q2 年次 κ の巡回回転検定（年の交換可能性すら仮定しない＝遅いトレンドを保存）

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf122b_null_calibration_result.md / .json
"""
import os, json, time, calendar, itertools, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
ASSETS = ["XAU", "US500", "US100"]
SPLIT = calendar.timegm((2020, 1, 1, 0, 0, 0, 0, 0, 0))
rng = np.random.default_rng(1222)


def build(sym, n=128, gap=12):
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
    sel = idx[keep]; Wn = len(sel) // n
    dd = d[sel].reshape(Wn, n)
    return td[sel].reshape(Wn, n)[:, 0], (dd > 0).sum(axis=1) / n


def kappa(u, n=128):
    return float(np.var(u, ddof=1) / (0.25 / n))


U, ERA = {}, {}
for s in ASSETS:
    t, u = build(s); U[s] = (t, u)
    mi = t < SPLIT
    ERA[s] = {"IS": u[mi], "OOS": u[~mi]}

say(f"# [rf122b] rf122a の攻撃を、自分に対して検定する（並べ替え帰無）— {time.strftime('%Y-%m-%d %H:%M')}")
say("")

# ============================================================
# N1: P4（互いに素ブロックの sd 比）の帰無分布
# ============================================================
say("## N1. P4 の「比」を i.i.d. 並べ替え帰無に当てる（R=500）")
say("")
say("帰無 = 同じ u を並べ替え（分布・尖度は保存、依存と遅い変動だけ破壊）。")
say("**実測の比が帰無の 95pct を越えなければ、rf122a の P4 は『私の推定量の雑音』であって発見ではない。**")
say("")
say("| 資産 | 時代 | W | ブロック | 実測 比 | 帰無 中央 | 帰無 95pct | 経験 p | 判定 |")
say("|---|---|---|---|---|---|---|---|---|")
R = 500
N1 = {}
def block_sd_ratio(u, Wb):
    nb = len(u) // Wb
    ks = np.array([kappa(u[i * Wb:(i + 1) * Wb]) for i in range(nb)])
    sa = float(np.mean(ks) * np.sqrt(2.0 / (Wb - 1)))
    return float(ks.std(ddof=1) / sa), nb
for s in ASSETS:
    for era in ("IS", "OOS"):
        u = ERA[s][era]
        for Wb in (256, 512, 1024):
            if len(u) // Wb < 5:
                continue
            obs, nb = block_sd_ratio(u, Wb)
            null = np.array([block_sd_ratio(rng.permutation(u), Wb)[0] for _ in range(R)])
            p = float((null >= obs).mean())
            ok = p < 0.05
            N1[f"{s}_{era}_{Wb}"] = dict(nblocks=nb, obs=obs, null_med=float(np.median(null)),
                                         null_p95=float(np.percentile(null, 95)), p=p, significant=bool(ok))
            say(f"| {s} | {era} | {Wb} | {nb} | **{obs:.2f}x** | {np.median(null):.2f}x | "
                f"{np.percentile(null,95):.2f}x | **{p:.3f}** | {'**有意**' if ok else '雑音内'} |")
say("")
sig = [k for k, v in N1.items() if v["significant"]]
say(f"**有意なセル = {len(sig)}/{len(N1)}**: {', '.join(sig) if sig else '（なし）'}")
say("")
OUT["N1_P4_null"] = N1

# ============================================================
# N2: P2（Newey-West 比）の帰無分布
# ============================================================
say("## N2. P2 の Newey-West 比を帰無に当てる（R=300）")
say("")
def nw_ratio(u, Lmax):
    z = (u - u.mean()) ** 2; z = z - z.mean(); W = len(z)
    v0 = float((z * z).sum() / W); acc = 0.0
    for k in range(1, min(Lmax, W - 2) + 1):
        acc += (1 - k / (Lmax + 1)) * float((z[k:] * z[:-k]).sum() / W) / v0
    return float(np.sqrt(max(1e-9, 1 + 2 * acc)))
say("| 資産 | 時代 | L | 実測 r_dep | 帰無 中央 | 帰無 95pct | 経験 p | 判定 |")
say("|---|---|---|---|---|---|---|---|")
N2 = {}
R2 = 300
for s in ASSETS:
    for era in ("IS", "OOS"):
        u = ERA[s][era]
        for Lm in (50, 200):
            obs = nw_ratio(u, Lm)
            null = np.array([nw_ratio(rng.permutation(u), Lm) for _ in range(R2)])
            p = float((null >= obs).mean()); ok = p < 0.05
            N2[f"{s}_{era}_L{Lm}"] = dict(obs=obs, null_med=float(np.median(null)),
                                          null_p95=float(np.percentile(null, 95)), p=p, significant=bool(ok))
            say(f"| {s} | {era} | {Lm} | **{obs:.3f}** | {np.median(null):.3f} | "
                f"{np.percentile(null,95):.3f} | **{p:.3f}** | {'**有意**' if ok else '雑音内'} |")
say("")
sig2 = [k for k, v in N2.items() if v["significant"]]
say(f"**有意なセル = {len(sig2)}/{len(N2)}**: {', '.join(sig2) if sig2 else '（なし）'}")
say("")
OUT["N2_P2_null"] = N2

# ============================================================
# Q: 床の公式を使わずに看板を判定する（年次 κ）
# ============================================================
say("## Q. 床の公式を一切使わずに看板（時代勾配）を判定する — 年次 κ")
say("")
say("κ の擬似反復（窓 8,500 本）を捨て、**年を 1 標本**にする。窓 200 本未満の年は落とす。")
say("")
YK = {}
say("| 資産 | 年 | W | κ |")
say("|---|---|---|---|")
for s in ASSETS:
    t, u = U[s]
    yr = np.array([datetime.datetime.utcfromtimestamp(int(x)).year for x in t])
    rec = []
    for y in sorted(set(yr.tolist())):
        m = yr == y
        if m.sum() < 200:
            continue
        rec.append((int(y), int(m.sum()), kappa(u[m])))
    YK[s] = rec
    for y, w, k in rec:
        say(f"| {s} | {y} | {w} | {k:.4f} |")
say("")

say("### Q1. 年を単位にした厳密並べ替え検定（2020 分割・統計量 = 年次 κ の群平均差）")
say("")
say("| 資産 | n年(IS/OOS) | 年平均 κ_IS | 年平均 κ_OOS | 差 | 厳密 p(片側) | 群内 sd | t 相当 |")
say("|---|---|---|---|---|---|---|---|")
Q1 = {}
for s in ASSETS:
    rec = YK[s]
    ys = np.array([r[0] for r in rec]); ks = np.array([r[2] for r in rec])
    lab = ys >= 2020
    n, k1 = len(ks), int(lab.sum())
    obs = ks[lab].mean() - ks[~lab].mean()
    cnt = tot = 0
    for comb in itertools.combinations(range(n), k1):
        m = np.zeros(n, bool); m[list(comb)] = True
        tot += 1
        if (ks[m].mean() - ks[~m].mean()) >= obs:
            cnt += 1
    p = cnt / tot
    sp = float(np.sqrt(((ks[lab] - ks[lab].mean()) ** 2).sum() + ((ks[~lab] - ks[~lab].mean()) ** 2).sum()) /
               np.sqrt(n - 2))
    tt = obs / (sp * np.sqrt(1 / k1 + 1 / (n - k1)))
    Q1[s] = dict(n_years=n, n_oos=k1, mean_is=float(ks[~lab].mean()), mean_oos=float(ks[lab].mean()),
                 diff=float(obs), p_exact=p, n_perms=tot, pooled_sd=sp, t=float(tt))
    say(f"| {s} | {n-k1}/{k1} | {ks[~lab].mean():.4f} | {ks[lab].mean():.4f} | **{obs:+.4f}** | "
        f"**{p:.4f}** ({tot:,}通り) | {sp:.4f} | {tt:.2f} |")
say("")
OUT["Q1_year_permutation"] = Q1

say("### Q2. 巡回回転検定（年の交換可能性すら仮定しない＝遅いトレンドを保存したまま分割位置を動かす）")
say("")
say("年次 κ 系列を円環状に回転し、同じ位置で切った群平均差を並べる。**n 年しか回転が無いので最小 p = 1/n。**")
say("")
say("| 資産 | 実測差 | 回転 n | 実測の順位 | 回転 p | 到達可能な最小 p |")
say("|---|---|---|---|---|---|")
Q2 = {}
for s in ASSETS:
    rec = YK[s]
    ys = np.array([r[0] for r in rec]); ks = np.array([r[2] for r in rec])
    lab = ys >= 2020; n, k1 = len(ks), int(lab.sum())
    obs = ks[lab].mean() - ks[~lab].mean()
    rots = []
    for r_ in range(n):
        kk = np.roll(ks, r_)
        rots.append(kk[lab].mean() - kk[~lab].mean())
    rots = np.array(rots)
    rank = int((rots >= obs).sum())
    Q2[s] = dict(obs=float(obs), n_rot=n, rank=rank, p=rank / n, p_min=1.0 / n,
                 rotations=[float(x) for x in rots])
    say(f"| {s} | {obs:+.4f} | {n} | {rank} | **{rank/n:.3f}** | {1/n:.3f} |")
say("")
OUT["Q2_rotation"] = Q2

# ============================================================
# Q3: 年次 κ を使った「正直な床」と c122d の床の比較
# ============================================================
say("### Q3. 年を単位にした se（＝擬似反復を排した床）と c122d の床の比較")
say("")
say("| 資産 | c122d の se(Δκ) | 年単位の se(差) | 比（正直な床 / c122d の床） | c122d の倍率 | 年単位の倍率 |")
say("|---|---|---|---|---|---|")
C122D = {"XAU": (0.1733, 0.0267), "US500": (0.1530, 0.0337), "US100": (0.1685, 0.0323)}
Q3 = {}
for s in ASSETS:
    dk, se_c = C122D[s]
    q = Q1[s]
    se_y = q["pooled_sd"] * np.sqrt(1 / q["n_oos"] + 1 / (q["n_years"] - q["n_oos"]))
    Q3[s] = dict(se_c122=se_c, se_year=float(se_y), inflation=float(se_y / se_c),
                 mult_c122=dk / (1.645 * se_c), mult_year=dk / (1.645 * se_y))
    say(f"| {s} | {se_c:.4f} | **{se_y:.4f}** | **{se_y/se_c:.2f}x** | {dk/(1.645*se_c):.1f}x | "
        f"**{dk/(1.645*se_y):.1f}x** |")
say("")
OUT["Q3_honest_floor"] = Q3

say(f"経過 {time.time()-t0:.1f}s")
say("")
say("**安全**: 読取りと分析のみ・既存 npz のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無変更。")

open(os.path.join(DATA, "rf122b_null_calibration_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf122b_null_calibration.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
