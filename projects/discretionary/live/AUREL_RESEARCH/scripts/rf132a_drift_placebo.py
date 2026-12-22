# -*- coding: utf-8 -*-
"""[rf132a] 2026-12-22 反証レーン — 事前固定 data/rf132_prereg.md の A0/A1/A2/A3/A4。
A0 再現ゲート / A1 窓内デミーン（ドリフト除去）/ A2 ドリフト条件づけ / A3 非対称ゼロのプラセボ / A4 正直な帰無。
読取りのみ・発注ゼロ・MT5 非接続・外部通信ゼロ・R 不使用。出力: data/rf132a_drift_placebo.md / .json
"""
import os, json, time
import numpy as np
from rf132_common import (DATA, Dvec, demean, asym, load, windows, years, TARGETS, T2020, T2023)

t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
rng = np.random.default_rng(1320132)
N = 128
B_IN = 20            # 内側置換（c132 と同じ）
B_OUT = 100          # 外側＝符号乱択帰無の反復（c132e は 10 だった）

say(f"# [rf132a] c132 の D に対する ドリフト/プラセボ/帰無較正 攻撃 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定: `data/rf132_prereg.md`（コードを書く前に保存）。標的 = c132 §6/§12 の「2020+ 位置≥1 の D」。")
say("")

# ------------------------------------------------------------------ 窓を作る
WIN = {}
for a in ["XAU", "US500", "US100"]:
    WIN[a] = windows(load(a, gap=12), N)
    say(f"- `{a}`: 窓 {WIN[a]['W']:,} / セッション跨ぎ窓 `bad_span` = **{WIN[a]['bad_span']}**")
say("")

def cell(a, fn):
    w = WIN[a]
    m = fn(w["t0"]) & (w["wpos"] >= 1)
    return w["X"][m], w["t0"][m], w["mv0"][m], w["el0"][m]

# ------------------------------------------------------------------ A0 再現ゲート
say("## A0. 再現ゲート（事前固定 §3・合格条件 max|差| ≤ 0.02）")
say("")
say("| セル | n(窓) | c132 の D | rf132 の D | \\|差\\| |")
say("|---|---|---|---|---|")
rep = {}
maxdiff = 0.0
for a, nm, fn, d132 in TARGETS:
    X, _, _, _ = cell(a, fn)
    d, sdp = Dvec(X, B_IN, np.random.default_rng(991), parts=False)
    dif = abs(d.mean() - d132)
    maxdiff = max(maxdiff, dif)
    rep[f"{a}|{nm}"] = dict(n=int(len(X)), D=float(d.mean()), D_c132=d132, diff=float(dif), sd_perm=sdp)
    say(f"| {a} {nm} | {len(X):,} | {d132:+.4f} | **{d.mean():+.4f}** | {dif:.4f} |")
say("")
GATE = maxdiff <= 0.02
say(f"**再現ゲート = {'PASS' if GATE else 'FAIL'}（max\\|差\\| = {maxdiff:.4f}）**"
    + ("" if GATE else " ⇒ 実装差。以下の攻撃は主張しない。"))
R["A0"] = dict(cells=rep, max_diff=float(maxdiff), gate=bool(GATE))
say("")

# ------------------------------------------------------------------ A4 の道具: 正直な帰無
def honest_null(X, B_out, seed, post=None):
    """符号乱択（|Δ| の並び＝ボラ形状を保存・符号だけ対称化）で D の帰無分布を実測。
    post = 観測統計量に施したのと同じ後処理（例: 窓内デミーン）。"""
    aX = np.abs(X)
    out = np.empty(B_out)
    for b in range(B_out):
        rg = np.random.default_rng(seed + b)
        Y = aX * (rg.integers(0, 2, aX.shape) * 2 - 1)
        if post is not None:
            Y = post(Y)
        out[b] = Dvec(Y, B_IN, rg)[0].mean()
    return out

# ------------------------------------------------------------------ A1 + A4
say("## A1 + A4. ★ 窓内デミーン（ドリフト除去）と 正直な帰無（100 反復）")
say("")
say("デミーン `X' = X − mean_k(X)` は **置換と可換**（窓平均は置換不変）⇒ 置換検定は X' に対しても厳密に妥当。")
say("c132 の「ドリフト免疫」が真なら `D(X') ≈ D(X)`。帰無は**同じ後処理を通した**符号乱択 100 反復。")
say("")
say("| セル | n | D(素) | **正直 z(素)** | **D(デミーン)** | 残存率 | **正直 z(デミーン)** | 帰無平均(素/デミーン) |")
say("|---|---|---|---|---|---|---|---|")
A1 = {}
for a, nm, fn, d132 in TARGETS:
    X, _, _, _ = cell(a, fn)
    Xd = demean(X)
    d_raw = Dvec(X, B_IN, np.random.default_rng(7001))[0].mean()
    d_dm = Dvec(Xd, B_IN, np.random.default_rng(7001))[0].mean()
    n_raw = honest_null(X, B_OUT, 20000)
    n_dm = honest_null(X, B_OUT, 20000, post=demean)
    z_raw = (d_raw - n_raw.mean()) / n_raw.std(ddof=1)
    z_dm = (d_dm - n_dm.mean()) / n_dm.std(ddof=1)
    keep = d_dm / d_raw if d_raw != 0 else 0.0
    A1[f"{a}|{nm}"] = dict(n=int(len(X)), D_raw=float(d_raw), D_dm=float(d_dm), keep=float(keep),
                           z_raw=float(z_raw), z_dm=float(z_dm),
                           null_mean_raw=float(n_raw.mean()), null_sd_raw=float(n_raw.std(ddof=1)),
                           null_mean_dm=float(n_dm.mean()), null_sd_dm=float(n_dm.std(ddof=1)),
                           z_c132=None)
    say(f"| {a} {nm} | {len(X):,} | {d_raw:+.4f} | **{z_raw:+.2f}** | **{d_dm:+.4f}** | "
        f"**{keep:.0%}** | **{z_dm:+.2f}** | {n_raw.mean():+.3f} / {n_dm.mean():+.3f} |")
R["A1_A4"] = A1
say("")
say(f"（帰無 sd: 素 = " + " / ".join(f"{v['null_sd_raw']:.3f}" for v in A1.values())
    + " ・デミーン = " + " / ".join(f"{v['null_sd_dm']:.3f}" for v in A1.values()) + "）")
say("")

# ------------------------------------------------------------------ A2 ドリフト条件づけ
say("## A2. ドリフト条件づけ — D は窓の符号についてくるか")
say("")
say("| セル | 窓 sum>0 の D (n) | 窓 sum<0 の D (n) | 上り窓の比率 |")
say("|---|---|---|---|")
A2 = {}
for a, nm, fn, d132 in TARGETS:
    X, t, _, _ = cell(a, fn)
    s = X.sum(axis=1)
    d = Dvec(X, B_IN, np.random.default_rng(7002))[0]
    up, dn = s > 0, s < 0
    A2[f"{a}|{nm}"] = dict(D_up=float(d[up].mean()), n_up=int(up.sum()),
                           D_dn=float(d[dn].mean()), n_dn=int(dn.sum()),
                           frac_up=float(up.mean()))
    say(f"| {a} {nm} | **{d[up].mean():+.4f}** ({up.sum():,}) | **{d[dn].mean():+.4f}** ({dn.sum():,}) | {up.mean():.3f} |")
say("")

say("**年別 D（位置≥1）と年別ドリフトの関係**（全資産プール・Spearman）")
say("")
say("| 資産 | 年 | 窓 | D | 年ドリフト（平均 log 増分 ×1e5） |")
say("|---|---|---|---|---|")
rows = []
for a in ["XAU", "US500", "US100"]:
    w = WIN[a]
    lo = T2020 if a == "XAU" else T2020
    m0 = (w["t0"] >= lo) & (w["wpos"] >= 1)
    X = w["X"][m0]; yr = years(w["t0"][m0])
    d = Dvec(X, B_IN, np.random.default_rng(7003))[0]
    for y in np.unique(yr):
        k = yr == y
        if k.sum() < 60:
            continue
        drift = X[k].mean()
        rows.append((a, int(y), int(k.sum()), float(d[k].mean()), float(drift)))
        say(f"| {a} | {y} | {k.sum():,} | {d[k].mean():+.4f} | {drift*1e5:+.3f} |")
rows_d = np.array([r[3] for r in rows]); rows_mu = np.array([r[4] for r in rows])
def spearman(x, y):
    rx = np.argsort(np.argsort(x)).astype(float); ry = np.argsort(np.argsort(y)).astype(float)
    return float(np.corrcoef(rx, ry)[0, 1])
rho = spearman(rows_d, rows_mu)
say("")
say(f"**Spearman(年別 D, 年別ドリフト) = {rho:+.3f}**（n={len(rows)} 年×資産）／ Pearson = {np.corrcoef(rows_d, rows_mu)[0,1]:+.3f}")
R["A2"] = dict(by_sign=A2, year_rows=rows, spearman=rho,
               pearson=float(np.corrcoef(rows_d, rows_mu)[0, 1]))
say("")

# ------------------------------------------------------------------ A3 プラセボ
say("## A3. ★ プラセボ — **上下非対称ゼロ**の合成でどこまで D が出るか")
say("")
say("`Y_{w,k} = m_k + s_k · ε`（`m_k`,`s_k` = 窓内位置 k の経験平均/sd、ε = プールした標準化残差の \\|・\\| × 独立一様符号）。")
say("**構成上、符号の順序非対称はゼロ。** 一致しているのは「ドリフト」と「セッション内のボラ形状」だけ。")
say("事前固定 §6 の手当て: `m_k`,`s_k` は**半標本で推定しもう半分で評価**（in/out を切る）。")
say("")
say("| セル | 観測 D | プラセボ D（in-sample 推定） | プラセボ D（**半標本 out**） | 再現率(out) |")
say("|---|---|---|---|---|")
A3 = {}
def placebo(Xfit, Weval, rg, reps=12):
    m = Xfit.mean(axis=0); s = Xfit.std(axis=0)
    Z = (Xfit - m) / np.where(s > 0, s, 1.0)
    pool = np.abs(Z).ravel()
    out = np.empty(reps)
    for b in range(reps):
        e = rg.choice(pool, size=(Weval, Xfit.shape[1]), replace=True) * (rg.integers(0, 2, (Weval, Xfit.shape[1])) * 2 - 1)
        Y = m + s * e
        out[b] = Dvec(Y, B_IN, rg)[0].mean()
    return out
for a, nm, fn, d132 in TARGETS:
    X, _, _, _ = cell(a, fn)
    rg = np.random.default_rng(7004)
    d_obs = Dvec(X, B_IN, np.random.default_rng(7001))[0].mean()
    p_in = placebo(X, len(X), rg).mean()
    h = len(X) // 2
    p_o1 = placebo(X[:h], len(X) - h, rg).mean()
    p_o2 = placebo(X[h:], h, rg).mean()
    p_out = 0.5 * (p_o1 + p_o2)
    A3[f"{a}|{nm}"] = dict(D_obs=float(d_obs), placebo_in=float(p_in), placebo_out=float(p_out),
                           placebo_h1=float(p_o1), placebo_h2=float(p_o2),
                           ratio_out=float(p_out / d_obs) if d_obs else 0.0)
    say(f"| {a} {nm} | {d_obs:+.4f} | {p_in:+.4f} | **{p_out:+.4f}** | **{p_out/d_obs:.0%}** |")
R["A3"] = A3
say("")

# ------------------------------------------------------------------ CLAIM-C: D+ / D- の分解（素 vs デミーン）
say("## A1c. CLAIM-C（「抑制は下側のほうが強い」）はデミーンを生き延びるか")
say("")
say("| セル | D⁺(素) | D⁻(素) | D⁺(デミーン) | D⁻(デミーン) | 大小関係 保持? |")
say("|---|---|---|---|---|---|")
AC = {}
for a, nm, fn, d132 in TARGETS:
    X, _, _, _ = cell(a, fn)
    _, _, dp, dm_ = Dvec(X, B_IN, np.random.default_rng(7005), parts=True)
    _, _, dp2, dm2 = Dvec(demean(X), B_IN, np.random.default_rng(7005), parts=True)
    keep = (dm_.mean() < dp.mean()) == (dm2.mean() < dp2.mean())
    AC[f"{a}|{nm}"] = dict(Dp=float(dp.mean()), Dm=float(dm_.mean()),
                           Dp_dm=float(dp2.mean()), Dm_dm=float(dm2.mean()), order_kept=bool(keep))
    say(f"| {a} {nm} | {dp.mean():+.4f} | {dm_.mean():+.4f} | {dp2.mean():+.4f} | {dm2.mean():+.4f} | "
        f"{'YES' if keep else '**NO**'} |")
R["A1c"] = AC
say("")

# ------------------------------------------------------------------ 事前固定の判定（A1/A3/A4 分）
say("## 事前固定 §5 の判定（この script が担当する条項のみ）")
say("")
nb_keep = sum(1 for v in A1.values() if abs(v["D_dm"]) < 0.50 * abs(v["D_raw"]))
nb_plac = sum(1 for v in A3.values() if abs(v["placebo_out"]) >= 0.50 * abs(v["D_obs"]))
na_i = sum(1 for v in A1.values() if abs(v["z_dm"]) < 2.0)
na_ii = sum(1 for v in A3.values() if abs(v["placebo_out"]) >= 0.70 * abs(v["D_obs"]))
na_iv = sum(1 for v in A1.values() if abs(v["z_raw"]) < 2.0)
say(f"- **CLAIM-B BROKEN 条件**: デミーンで半分未満に落ちたセル = **{nb_keep}/3**（≥2 で発火）／ プラセボ ≥50% 再現 = **{nb_plac}/3**（≥2 で発火）")
say(f"- **CLAIM-A BROKEN (i)**: デミーン後の正直 \\|z\\| < 2 のセル = **{na_i}/3**（≥2 で発火）")
say(f"- **CLAIM-A BROKEN (ii)**: プラセボ ≥70% 再現 = **{na_ii}/3**（≥2 で発火）")
say(f"- **CLAIM-A BROKEN (iv)**: 素の正直 \\|z\\| < 2 のセル = **{na_iv}/3**（≥2 で発火）")
R["verdict_partial"] = dict(B_demean=nb_keep, B_placebo=nb_plac, A_i=na_i, A_ii=na_ii, A_iv=na_iv)
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz の読みのみ・R 不使用・書込は AUREL_RESEARCH 配下のみ。")
open(os.path.join(DATA, "rf132a_drift_placebo.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "rf132a_drift_placebo.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
