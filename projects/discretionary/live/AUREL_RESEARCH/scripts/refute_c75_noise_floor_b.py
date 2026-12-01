# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-01 / B] 標的 = c75 事実 7 ＝ 道具 (b)「プラセボ族 sd の雑音の床」と
  **候補 157（c26/c57/c71/c72/c73/c74 への一括遡及）／ c73 主セルの「正しい t は −1.84」**

c75d の式: 床 = sqrt(mean_i se_i²)、σ_design² = max(0, var_i(d_i) − 床²)、帰無 sd = sqrt(se_real² + σ_design²)
  → 在 族 sd 0.68・床 0.54・r 1.25・σ_design 0.41 → **床補正 t = −1.84**（名目 −2.86・族 sd 読み −1.44 を共に誤りと断定）

== 走る前に書いた私の核心仮説 ==
C1: **床の式に項が足りない。** 族の 9 腕は**対照群（~g）をほぼ共有**（各腕の treated は全体の 1 割、control は残り 9 割）。
    腕 i, j の推定量は正の共分散を持つので
      E[var_i(d_i)] = σ_design² + mean(se²) − mean_{i≠j}(cov_ij)
    ＝ **正しい床² = mean(se²) − mean_offdiag(cov)**（c75d の 床² = mean(se²) は cov 項を落としている）。
    → 影響関数から 9×9 のクラスタ共分散 Σ を直接組み、正しい床で σ_design と t を測り直す。
C2: **9 腕の var は df=8 ＝ 相対 sd 50%。** σ_design² = max(0, var − 床²) は正部分推定量で**上方バイアス**、
    かつ「床補正 t = −1.84」の 95% CI は名目 −2.86 を含むはず（＝「正しい t は −1.84」は点推定の過信）。
C3: **床補正 t は較正されていない。** 設計保存帰無（日クラスタ内で x を置換・群定義は全部固定）で
    パイプライン全体を B 回通し、名目 t と床補正 t の sd を実測する。
    予測: 名目 t の sd ≈ 1（＝日クラスタ se は既に較正済み・A 走の無作為群 |t| 0.79 と整合）、
    床補正 t の sd < 1（＝ 雑音から σ_design を捏造して過剰に保守化している）。
C4: **族の腕は実測 near 群と重なる**（候補 144）。重なり率 >10% の腕は帰無に使えない。

== 事前固定（破断条件） ==
S1: **破断 = |正しい床（cov 込み）/ c75d の床 − 1| ≥ 0.10**（＝式が落としている項が 10% 以上）。
S2: **破断 = 床補正 t の 95% CI（var の χ²_8 由来）が 名目 t −2.86 を含む**
    → 「正しい t は −1.84」は引用不能・候補 157 の一括遡及は中止すべき。
S3: **破断 = 設計保存帰無での 名目 t の sd が 0.90〜1.10 に入る**（＝補正は不要だった）
    **かつ 床補正 t の sd < 0.90**（＝補正は過剰）。
S4: 記述 = 各腕の near 群との重なり率・腕の se / 実測 se。
較正: 設計保存帰無で「族 sd 基準 t」（候補 142 の元の形）の sd も併記し、3 つの分母を同じ帰無で比べる。

データ = A 走のキャッシュ data/refute_c75_twins.npz（c75/c73 と同一双子・seed 20261201）。
M5 scan なし・発注なし・本番非編集。書込は data/refute_c75_noise_floor.md のみ。
"""
import os, time
import numpy as np

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c75_noise_floor.md")
rng = np.random.default_rng(20261201)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
x_tw = z["x_tw"]; day_tw = z["day_tw"]; yr_tw = z["yr_tw"]; near = z["near"]; ok = z["ok"]
dec_tw = z["dec_tw"]; T_tw = z["T_tw"]; hx = z["hx"]; lx = z["lx"]; R6 = z["R6"]; rk_f = z["rk_f"]
BASE = dec_tw & ok
W = {"在 2010-2020": yr_tw <= 2020, "外 2021-26H1": yr_tw >= 2021, "近年 2024-26H1": yr_tw >= 2024}
MS = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)

say(f"# [REFUTE c75 / B] 道具 (b)「雑音の床」と候補 157（c26/c57/c71/c72/c73/c74 への一括遡及）を壊す — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/refute_c75_noise_floor_b.py・事前固定は docstring が正本・A 走キャッシュ・c75d と同一の族 m 0.1..0.9)")
say("")

def infl(y, g, msk):
    yy = np.asarray(y, float); g1 = np.asarray(g, bool) & msk; g0 = (~np.asarray(g, bool)) & msk
    n1 = int(g1.sum()); n0 = int(g0.sum()); h = np.zeros(len(yy))
    if n1 < 10 or n0 < 10: return np.nan, h, n1
    m1 = yy[g1].mean(); m0 = yy[g0].mean()
    h[g1] = (yy[g1] - m1) / n1; h[g0] = -(yy[g0] - m0) / n0
    return m1 - m0, h, n1

# 群定義は窓に依らず固定（c75d と同一）
GRP = {}
for mm_ in MS:
    GRP[mm_] = (np.abs(T_tw - (lx + mm_ * R6)) <= 0.25 * rk_f) & ok

# ---------------- S4: 重なり率（候補 144） ----------------
say("## S4 — 族の腕は実測 near 群とどれだけ重なるか（候補 144）・腕の精度")
say("")
say("| 窓 | 腕 m | n_treat | near との重なり % | se_arm pp | se_arm / se_real |")
say("|---|---|---|---|---|---|")
ARM = {}
for wn, wm in W.items():
    m = wm & BASE
    dr, hr, n1r = infl(x_tw, near, m)
    def se_cl(h, cl=day_tw):
        use = np.flatnonzero(h != 0)
        _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
        return float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))
    sr = se_cl(hr)
    rows = []
    for mm_ in MS:
        g = GRP[mm_]
        dp, hp, n1 = infl(x_tw, g, m)
        ov = 100 * (g & near & m).sum() / max((g & m).sum(), 1)
        sp = se_cl(hp)
        rows.append((mm_, dp, sp, hp, n1, ov))
        say(f"| {wn} | {mm_} | {n1} | {ov:.2f} | {100*sp:.2f} | {sp/sr:.2f} |")
    ARM[wn] = dict(d=dr, se=sr, h=hr, rows=rows)

# ---------------- S1: 正しい床（腕間 cov 込み） ----------------
say("")
say("## S1 — 床の式は項を落としているか（腕は対照群をほぼ共有 → cov_ij > 0）")
say("")
say("E[var_i(d_i)] = σ_design² + mean(se²) − mean_offdiag(cov)  ⇒  **正しい床² = mean(se²) − mean_offdiag(cov)**")
say("")
say("| 窓 | 族 sd pp | c75d の床 sqrt(mean se²) | mean_offdiag(cov) の相関換算 ρ̄ | **正しい床 pp** | 床の比 | c75d σ_design | **正しい σ_design** | 名目 t | c75d 床補正 t | **正しい床補正 t** |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
RES = {}
for wn in W:
    A = ARM[wn]; rows = A["rows"]
    pts = np.array([r[1] for r in rows]); ses = np.array([r[2] for r in rows])
    Hs = np.array([r[3] for r in rows])
    # 9x9 クラスタ共分散（日クラスタ）
    use = np.flatnonzero(np.abs(Hs).sum(0) != 0)
    _, inv = np.unique(day_tw[use], return_inverse=True); nc = inv.max() + 1
    AGG = np.stack([np.bincount(inv, weights=h[use], minlength=nc) for h in Hs])
    SIG = AGG @ AGG.T
    k = len(pts)
    offd = (SIG.sum() - np.trace(SIG)) / (k * (k - 1))
    mse = float((ses ** 2).mean())
    floor_c75 = np.sqrt(mse)
    fl2 = mse - offd
    floor_ok = np.sqrt(max(fl2, 0.0))
    sd_obs = float(pts.std(ddof=1))
    sig_c75 = np.sqrt(max(sd_obs ** 2 - mse, 0.0))
    sig_ok = np.sqrt(max(sd_obs ** 2 - max(fl2, 0.0), 0.0))
    dr = A["d"]; sr = A["se"]
    t_nom = dr / sr
    t_c75 = dr / np.sqrt(sr ** 2 + sig_c75 ** 2)
    t_ok = dr / np.sqrt(sr ** 2 + sig_ok ** 2)
    rho = offd / mse
    RES[wn] = dict(sd=sd_obs, mse=mse, offd=offd, dr=dr, sr=sr, t_nom=t_nom, t_c75=t_c75, t_ok=t_ok, k=k)
    say(f"| {wn} | {100*sd_obs:.2f} | {100*floor_c75:.2f} | {rho:+.3f} | **{100*floor_ok:.2f}** | {floor_ok/floor_c75:.3f} | "
        f"{100*sig_c75:.2f} | **{100*sig_ok:.2f}** | {t_nom:+.2f} | {t_c75:+.2f} | **{t_ok:+.2f}** |")
say("")
say("（ρ̄ = mean_offdiag(cov) / mean(se²) ＝ 腕どうしの平均相関。正なら c75d の床は**過大**＝σ_design 過小＝t 過大）")

# ---------------- S2: df=8 の CI ----------------
say("")
say("## S2 — 9 腕の var は df=8（相対 sd 50%）。「正しい t は −1.84」の CI")
from math import sqrt
try:
    from scipy.stats import chi2
    HAVE = True
except Exception:
    HAVE = False
say("")
say("| 窓 | 族 var pp² | df | var の 95% CI | σ_design の 95% CI pp | **床補正 t の 95% CI** | 名目 t を含むか |")
say("|---|---|---|---|---|---|---|")
for wn in W:
    R = RES[wn]; k = R["k"]; df = k - 1
    v = R["sd"] ** 2
    if HAVE:
        lo = df * v / chi2.ppf(0.975, df); hi = df * v / chi2.ppf(0.025, df)
    else:
        lo = df * v / 17.5346; hi = df * v / 2.1797
    fl2 = R["mse"] - R["offd"]
    s_lo = sqrt(max(lo - max(fl2, 0.0), 0.0)); s_hi = sqrt(max(hi - max(fl2, 0.0), 0.0))
    t_hi = R["dr"] / sqrt(R["sr"] ** 2 + s_lo ** 2)   # σ 小 → |t| 大
    t_lo = R["dr"] / sqrt(R["sr"] ** 2 + s_hi ** 2)
    inc = (min(abs(t_lo), abs(t_hi)) <= abs(R["t_nom"]) <= max(abs(t_lo), abs(t_hi)))
    say(f"| {wn} | {1e4*v:.3f} | {df} | [{1e4*lo:.3f}, {1e4*hi:.3f}] | [{100*s_lo:.2f}, {100*s_hi:.2f}] | "
        f"**[{t_lo:+.2f}, {t_hi:+.2f}]** | **{inc}**（名目 {R['t_nom']:+.2f}） |")

# ---------------- S3: 設計保存帰無でパイプライン全体を較正（候補 153） ----------------
say("")
say("## S3 — 設計保存帰無（日クラスタ内で x を置換・群定義は全部固定）で 3 つの分母を較正（候補 153 の要求）")
B = 300
say("")
say(f"B = {B}・置換 = 各日の中で x をシャッフル（near と 9 腕の定義・重なり・n は完全保存・効果のみ 0）")
say("")
say("| 窓 | 名目 t の sd | 名目 t の 中心 | **床補正 t の sd** | 族 sd 基準 t の sd（候補 142） | 正しい床補正 t の sd | 帰無 σ_design > 0 の率 % |")
say("|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    m = wm & BASE
    idx = np.flatnonzero(m)
    dkey = day_tw[idx]
    order = np.argsort(dkey, kind="mergesort")
    idx_s = idx[order]; dks = dkey[order]
    bnd = np.flatnonzero(np.diff(dks) != 0) + 1
    starts = np.concatenate(([0], bnd)); ends = np.concatenate((bnd, [len(idx_s)]))
    xi = x_tw.copy()
    _, inv_all = np.unique(day_tw[idx_s], return_inverse=True); nc = inv_all.max() + 1
    gN = near[idx_s]; gA = np.stack([GRP[mm_][idx_s] for mm_ in MS])
    n1N = int(gN.sum()); n0N = len(idx_s) - n1N
    n1A = gA.sum(1); n0A = len(idx_s) - n1A
    tn = []; tf = []; tfam = []; tok = []; pos = 0
    xs_base = x_tw[idx_s]
    for bi in range(B):
        xs = xs_base.copy()
        for a, b_ in zip(starts, ends):
            if b_ - a > 1: xs[a:b_] = xs[a:b_][rng.permutation(b_ - a)]
        def one(g, n1, n0):
            m1 = xs[g].mean(); m0 = xs[~g].mean()
            h = np.where(g, (xs - m1) / n1, -(xs - m0) / n0)
            agg = np.bincount(inv_all, weights=h, minlength=nc)
            return m1 - m0, float(np.sqrt((agg ** 2).sum())), agg
        dN, sN, _ = one(gN, n1N, n0N)
        pts = np.empty(len(MS)); ses = np.empty(len(MS)); AGG = np.empty((len(MS), nc))
        for i in range(len(MS)):
            pts[i], ses[i], AGG[i] = one(gA[i], n1A[i], n0A[i])
        v = pts.var(ddof=1); mse = (ses ** 2).mean()
        SIG = AGG @ AGG.T; offd = (SIG.sum() - np.trace(SIG)) / (len(MS) * (len(MS) - 1))
        s1 = np.sqrt(max(v - mse, 0.0)); s2 = np.sqrt(max(v - max(mse - offd, 0.0), 0.0))
        if v - mse > 0: pos += 1
        tn.append(dN / sN); tf.append(dN / np.sqrt(sN ** 2 + s1 ** 2))
        tfam.append(dN / np.sqrt(v)); tok.append(dN / np.sqrt(sN ** 2 + s2 ** 2))
    tn = np.array(tn); tf = np.array(tf); tfam = np.array(tfam); tok = np.array(tok)
    say(f"| {wn} | **{tn.std(ddof=1):.3f}** | {tn.mean():+.3f} | **{tf.std(ddof=1):.3f}** | {tfam.std(ddof=1):.3f} | {tok.std(ddof=1):.3f} | {100*pos/B:.1f} |")

say("")
say("## 判定（事前固定の破断条件）")
say(f"（所要 {time.time()-t0:.0f} s）")
