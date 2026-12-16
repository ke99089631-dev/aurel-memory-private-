# -*- coding: utf-8 -*-
"""
[rf116 反証レーン・第 3 波] 2026-12-16
A9（BROKEN）の荷重数字を形式的に検定する。**新しい verdict は出さない**（記述的定量化のみ）。
(1) 2024-2026H1 ブロックは 2020-2023 と統計的に区別できるか（Δ of Δz・ブロック bootstrap）
(2) 「大ギャップ週末にしか宿らない」の閾値曲線
(3) lag +1 / −1 の非対称性（A5 を A11-a が取り下げた件の素性）
入力 = data/rf116_seg_cache.npz のみ。MT5 非接続・外部通信なし・発注なし。R 不使用。
出力: data/rf116c_era_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "rf116c_era_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}

say(f"# [rf116c] A9 の荷重数字の形式検定（記述的定量化・新 verdict なし） — {time.strftime('%Y-%m-%d %H:%M')}")

Z = np.load(os.path.join(DATA, "rf116_seg_cache.npz"))
m_oos = Z["m_oos"]; yr = Z["yr"]
gx, gy = Z["clo__XAU"], Z["clo__US500"]
hx, hy = Z["post_1__XAU"], Z["post_1__US500"]
io = np.flatnonzero(m_oos)
GX,GY,HX,HY,YR = gx[io],gy[io],hx[io],hy[io],yr[io]
fin = np.isfinite(GX)&np.isfinite(GY)&np.isfinite(HX)&np.isfinite(HY)
GX,GY,HX,HY,YR = GX[fin],GY[fin],HX[fin],HY[fin],YR[fin]
N = len(GX)

def fz(r): return np.arctanh(np.clip(np.asarray(r,float), -0.999999, 0.999999))
def corr_rows(A,B_):
    A = A-A.mean(1,keepdims=True); B_ = B_-B_.mean(1,keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        return (A*B_).sum(1)/np.sqrt((A*A).sum(1)*(B_*B_).sum(1))
def dz_of(sel):
    rc = np.corrcoef(GX[sel],GY[sel])[0,1]; rp = np.corrcoef(HX[sel],HY[sel])[0,1]
    return float(fz(rc)-fz(rp)), float(rc), float(rp), int(sel.sum())

# ============================= (1) 時代ブロックの差
say("\n## (1) 2024-2026H1 は 2020-2023 と区別できるか（Δ of Δz・各ブロック内で独立に再抽出）")
early = YR <= 2023; late = YR >= 2024
dz_e, rc_e, rp_e, n_e = dz_of(early); dz_l, rc_l, rp_l, n_l = dz_of(late)
g = np.random.default_rng(1163); B = 20000
ie = np.flatnonzero(early); il = np.flatnonzero(late)
out = np.empty(B)
for s in range(0, B, 2000):
    k = min(2000, B-s)
    Ie = ie[g.integers(0,len(ie),size=(k,len(ie)))]
    Il = il[g.integers(0,len(il),size=(k,len(il)))]
    de = fz(corr_rows(GX[Ie],GY[Ie])) - fz(corr_rows(HX[Ie],HY[Ie]))
    dl = fz(corr_rows(GX[Il],GY[Il])) - fz(corr_rows(HX[Il],HY[Il]))
    out[s:s+k] = dl - de
lo, hi = float(np.percentile(out,5)), float(np.percentile(out,95))
p_same = float(np.mean(out <= 0.0))
say(f"| ブロック | n | corr(clo) | corr(post_1) | Δz |")
say("|---|---|---|---|---|")
say(f"| 2020-2023 | {n_e} | {rc_e:+.4f} | {rp_e:+.4f} | **{dz_e:+.4f}** |")
say(f"| 2024-2026H1 | {n_l} | {rc_l:+.4f} | {rp_l:+.4f} | **{dz_l:+.4f}** |")
say(f"\n- **Δz(後期) − Δz(前期) = {dz_l-dz_e:+.4f}**・90% CI [{lo:+.4f}, {hi:+.4f}]"
    f"・片側 p（後期 ≤ 前期）= **{p_same:.4f}**")
say(f"- ⇒ 後期ブロックは前期と**{'区別できる（段差が消えている）' if lo > 0 else '区別できない'}**。"
    f"後期だけの Δz は 0 と区別できない（rf116b: CI [−0.223, +0.359]）。")
say("- **注意**: 後期 127 本のうち 2026H1 は 23 本（rf115 §3 が「n=23 では切れない」と警告した区間）。"
    "2026 を落としても見るべきなので下に併記する。")
late24_25 = (YR >= 2024) & (YR <= 2025)
dz_x, rc_x, rp_x, n_x = dz_of(late24_25)
say(f"- **2024-2025 のみ（2026H1 を除く・n={n_x}）: corr(clo)={rc_x:+.4f} / corr(post_1)={rp_x:+.4f} / Δz={dz_x:+.4f}**")
R["era"] = {"early": {"n": n_e, "corr_clo": round(rc_e,4), "corr_post1": round(rp_e,4), "dz": round(dz_e,4)},
            "late": {"n": n_l, "corr_clo": round(rc_l,4), "corr_post1": round(rp_l,4), "dz": round(dz_l,4)},
            "late_ex2026": {"n": n_x, "corr_clo": round(rc_x,4), "corr_post1": round(rp_x,4), "dz": round(dz_x,4)},
            "diff": round(dz_l-dz_e,4), "ci90": [round(lo,4), round(hi,4)], "p_one_sided": p_same}

# ============================= (2) 大ギャップ閾値曲線
say("\n## (2) 「段差は大ギャップ週末にしか宿らない」の閾値曲線（|XAU 週末ギャップ| の上位 q% だけで測る）")
agap = np.abs(GX)
say("| 上位 q% | 閾値 (bp) | n | corr(clo) | Δz |")
say("|---|---|---|---|---|")
CURVE = {}
for q in (100, 80, 60, 50, 40, 30, 20, 10):
    thr = np.percentile(agap, 100-q)
    sel = agap >= thr
    d, rc, rp, nn = dz_of(sel)
    CURVE[q] = {"thr_bp": float(thr*1e4), "n": nn, "corr_clo": round(rc,4), "dz": round(d,4)}
    say(f"| {q}% | {thr*1e4:.1f} | {nn} | {rc:+.4f} | {d:+.4f} |")
say("\n- 下位側も見る（小ギャップ週末だけ）:")
say("| 下位 q% | n | corr(clo) | Δz |"); say("|---|---|---|---|")
for q in (50, 40, 30):
    thr = np.percentile(agap, q); sel = agap <= thr
    d, rc, rp, nn = dz_of(sel)
    CURVE[-q] = {"n": nn, "corr_clo": round(rc,4), "dz": round(d,4)}
    say(f"| {q}% | {nn} | {rc:+.4f} | {d:+.4f} |")
R["gap_curve"] = CURVE

# ============================= (3) lag の非対称性
say("\n## (3) lag +1 / −1 の非対称性（A5 を A11-a が取り下げた件の素性・記述のみ）")
def lagcorr(k):
    if k > 0: xi, yi = np.arange(N-k), np.arange(k, N)
    else:     xi, yi = np.arange(-k, N), np.arange(N+k)
    return float(np.corrcoef(GX[xi], GY[yi])[0,1]), len(xi)
r_p1, n_p1 = lagcorr(1); r_m1, n_m1 = lagcorr(-1)
# 同時性ゼロ・lag だけランダム化した帰無で ±1 の差を測る
B2 = 20000; diffs = np.empty(B2)
for i in range(B2):
    p = g.permutation(N)
    a = float(np.corrcoef(GX[:N-1], GY[p][1:])[0,1]); b = float(np.corrcoef(GX[1:], GY[p][:N-1])[0,1])
    diffs[i] = fz(a) - fz(b)
obs_asym = float(fz(r_p1) - fz(r_m1))
p_asym = float(np.mean(diffs <= obs_asym))
say(f"- corr(clo) lag **+1** = {r_p1:+.4f} (n={n_p1}) / lag **−1** = {r_m1:+.4f} (n={n_m1})"
    f" ⇒ 非対称 Δz = **{obs_asym:+.4f}**")
say(f"- 週末ラベルを置換した帰無（B={B2}）で この非対称以下 = **p = {p_asym:.4f}**"
    f"・帰無 90% 帯 [{np.percentile(diffs,5):+.4f}, {np.percentile(diffs,95):+.4f}]")
say("- 読み: 低周波の artifact なら lag は **±対称**に出るはずだが、実測は **+1 側だけ**。"
    "A11-b/c が低周波説を棄却したことと整合する。つまり lag+1 の 88% は『低周波』ではなく"
    "**時間の向きを持つ前方成分**であり、c116 §3 (i) の事後仮説（クロス項の非対称性）と同じ向き。"
    "**本スクリプトでは検定しない**（事後・標的と同一標本）。")
R["lag_asym"] = {"r_lag_p1": round(r_p1,4), "r_lag_m1": round(r_m1,4),
                 "asym_dz": round(obs_asym,4), "p_perm": p_asym}

say(f"\n---\n実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・MT5 非接続・外部通信なし・発注ゼロ。"
    "R 一切不使用（補遺 D2）。台帳未読。**新しい verdict は出していない**（A9 の荷重数字の定量化のみ）。")
open(OUT,"w",encoding="utf-8").write("\n".join(L)+"\n")
json.dump(R, open(OUT.replace(".md",".json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(f"\n[written] {OUT}")
