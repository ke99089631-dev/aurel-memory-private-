# -*- coding: utf-8 -*-
"""
[REFUTE c86e / 2026-12-07 反証レーン] 機構の決着 3 本目（c86d の自己批判から）
c86d で分かったこと: **平滑化（部分調整）は観測リターンに 正 の自己相関を作る**（ランダムウォークの EMA の増分は
正に相関する・ヘッジファンド NAV の平滑化と同型）。実測は 負 なので、stale/平滑化の族は符号から間違っている。
負の自己相関を作る微細構造は **一時的な気配ノイズ（transient quote noise）**: 観測 log 価格 = 効率的 + u（iid）。
このとき Cov_lag1(r) = −var(u) < 0 で、各脚の var(u) が同じなら **比の方が ρ1 が大きく見える**（分母が小さいから）。

=== 事前固定（seed 20261207R5・比の量は一切当てはめない） ===
校正: var(u_a) := −Cov_lag1(a)・var(u_b) := −Cov_lag1(b)（**各脚の自己共分散だけ**から）。
予測（自由度ゼロ）: ノイズが脚間で独立なら Cov_lag1(dy) = −(var(u_a)+var(u_b))、ρ1(dy) = それ/Var(dy)、
  さらに 1 本飛ばしは **厳密に 0**（iid ノイズは lag 1 にしか効かない）。
判定: 予測 Cov_lag1(dy) が実測の 50〜200% の範囲なら **機構は一時的気配ノイズで説明できる**
  ＝ c86 §9 の「保留（機構未識別）」を**識別済みに更新**し、かつ「経済的な相対価値の戻り」の読みを**棄却**。
執行可能性の帰結（ここが本命）: ノイズが**気配そのものの揺れ**なら、観測される戻りは**自分が約定する価格の中**にあり、
  スプレッドを払う側には原理的に取れない。ノイズ振幅 sd(u) を**半スプレッド**と並べて印字する。
出力: data/refute_c86e_result.md。読取専用・発注なし・本番編集なし・外部通信なし。
"""
import os, time, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro"); OUT = os.path.join(ROOT, "data", "refute_c86e_result.md")
L = []; NY = "America/New_York"; KBIN = 5
def say(s=""):
    print(s, flush=True); L.append(s)
def el(): return f"{time.time()-T0:.1f}s"
say(f"# [REFUTE c86e] 一時的気配ノイズ（transient quote noise）で機構を閉じる  {dt.datetime.now():%Y-%m-%d %H:%M}")
say("")

def load(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    r = np.r_[np.nan, np.diff(np.log(cl))] * 1e4
    return ts, cl, r, np.isfinite(r) & (r != 0)

tsA0, clA0, rA0, nfA0 = load("US100"); tsB0, clB0, rB0, nfB0 = load("US500")
ts, iA, iB = np.intersect1d(tsA0, tsB0, assume_unique=True, return_indices=True)
clA, rA, nfA = clA0[iA], rA0[iA], nfA0[iA]; rB, nfB = rB0[iB], nfB0[iB]; N = len(ts)
tn = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
hr = tn.hour.to_numpy(); mn = tn.minute.to_numpy(); wd = tn.weekday.to_numpy(); yr = tn.year.to_numpy()
dayid = pd.DatetimeIndex(tn.tz_localize(None).normalize()).to_numpy().astype("datetime64[D]").astype(np.int64)
trading = (wd <= 4) & ~(hr == 17) & ~((hr == 18) & (mn < 10))
cash = ((hr * 60 + mn) >= 9 * 60 + 30) & ((hr * 60 + mn) < 16 * 60)
cont = np.r_[np.diff(ts) == 300, False]
dy = rA - rB
Eok = nfA & nfB & trading & (yr >= 2014) & np.isfinite(dy)
i1 = np.where(Eok & np.r_[Eok[1:], False] & cont)[0]
IS = i1[(yr[i1] >= 2014) & (yr[i1] <= 2020)]; OS = i1[yr[i1] >= 2021]
cuts = np.quantile(dy[IS], np.arange(1, KBIN) / KBIN)
sgIS = np.array([np.sign(dy[IS + 1][np.digitize(dy[IS], cuts) == k].mean()) for k in range(KBIN)])

def cluster_mean(u, g):
    u = np.asarray(u, float); n = len(u); m = u.mean()
    _, inv = np.unique(g, return_inverse=True)
    S = np.bincount(inv, weights=u - m); se = np.sqrt((S ** 2).sum()) / n
    return m, se, m / se, n
G0, SE0, T_0, n0 = cluster_mean(sgIS[np.digitize(dy[OS], cuts)] * dy[OS + 1], dayid[OS])
assert abs(G0 - 0.0446) < 1e-3

# ---------------- 1. 校正（脚の自己共分散だけ） ----------------
cov_a = float(np.cov(rA[OS], rA[OS + 1])[0, 1]); cov_b = float(np.cov(rB[OS], rB[OS + 1])[0, 1])
cov_ab = float(np.cov(rA[OS], rB[OS + 1])[0, 1]); cov_ba = float(np.cov(rB[OS], rA[OS + 1])[0, 1])
cov_dy = float(np.cov(dy[OS], dy[OS + 1])[0, 1]); var_dy = float(np.var(dy[OS]))
vua = -cov_a; vub = -cov_b
say("## 1. 校正: var(u) は**各脚の自己共分散だけ**から（比の量は使わない）")
say("")
say("| 脚 | Cov_lag1 [bp²] | 含意 var(u) [bp²] | **sd(u) [bp]** |")
say("|---|---|---|---|")
say(f"| a = US100 | {cov_a:+.4f} | {vua:.4f} | **{np.sqrt(max(vua,0)):.3f}** |")
say(f"| b = US500 | {cov_b:+.4f} | {vub:.4f} | **{np.sqrt(max(vub,0)):.3f}** |")
say("")

# ---------------- 2. 自由度ゼロの予測 ----------------
pred_cov = -(vua + vub); pred_rho = pred_cov / var_dy
obs_rho = cov_dy / var_dy
say("## 2. 比の量は**予測**（ノイズが脚間で独立なら Cov_lag1(dy) = −(var(u_a)+var(u_b))）")
say("")
say("| 量 | 予測（ノイズのみ・経済的な戻り ゼロ） | 実測 | 予測/実測 |")
say("|---|---|---|---|")
say(f"| Cov_lag1(dy) [bp²] | {pred_cov:+.4f} | {cov_dy:+.4f} | **{pred_cov/cov_dy*100:.0f}%** |")
say(f"| ρ1(dy) | {pred_rho:+.5f} | {obs_rho:+.5f} | **{pred_rho/obs_rho*100:.0f}%** |")
say("")
say(f"- 恒等式（c86b の 4 項）: Cov(dy) = C_aa + C_bb − C_ab − C_ba = "
    f"{cov_a:+.3f} {cov_b:+.3f} − ({cov_ab:+.3f}) − ({cov_ba:+.3f}) = {cov_a+cov_b-cov_ab-cov_ba:+.3f}（実測 {cov_dy:+.3f}）")
say(f"- **脚の自己項だけで {(-(cov_a+cov_b))/(-cov_dy)*100:.0f}%**。交差（先行遅行）項は "
    f"{(cov_ab+cov_ba)/(-cov_dy)*100:+.0f}% ＝ **戻りを打ち消す向き**。")
say(f"- 判定（事前基準 50〜200%）: **{'機構は一時的気配ノイズで説明できる' if 50 <= pred_cov/cov_dy*100 <= 200 else '説明できない'}**")
say("")

# ---------------- 3. シミュレーションで per-bet G まで通す ----------------
sdA = float(np.std(rA[OS])); sdB = float(np.std(rB[OS])); rho = float(np.corrcoef(rA[OS], rB[OS])[0, 1])
# 効率的増分の分散 = 観測分散 − 2var(u)（ノイズの差分は 2var(u) を足す）
veA = max(sdA ** 2 - 2 * vua, 1e-9); veB = max(sdB ** 2 - 2 * vub, 1e-9)
cov_e = rho * sdA * sdB   # 効率的部分の共分散（ノイズは独立なので観測共分散と同じ）
rho_e = float(np.clip(cov_e / np.sqrt(veA * veB), -0.999, 0.999))
say("## 3. 同じノイズ量でシミュレーションし、符号表 per-bet G まで通す")
say("")
say(f"- 効率的部分: sd(e_a) {np.sqrt(veA):.2f}・sd(e_b) {np.sqrt(veB):.2f} bp・corr(e) {rho_e:.3f}"
    f"／ノイズ sd(u_a) {np.sqrt(vua):.3f}・sd(u_b) {np.sqrt(vub):.3f} bp")
acc = []; accr = []; accs = []
for s in range(10):
    g = np.random.default_rng(20261207 + s)
    z1 = g.standard_normal(N); z2 = g.standard_normal(N)
    ea = np.sqrt(veA) * z1; eb = np.sqrt(veB) * (rho_e * z1 + np.sqrt(1 - rho_e ** 2) * z2)
    ua = np.sqrt(vua) * g.standard_normal(N + 1); ub = np.sqrt(vub) * g.standard_normal(N + 1)
    a = ea + np.diff(ua); b = eb + np.diff(ub)
    d = a - b
    ii = np.where(trading & (yr >= 2014) & np.r_[(trading & (yr >= 2014))[1:], False] & cont)[0]
    I_ = ii[(yr[ii] >= 2014) & (yr[ii] <= 2020)]; O_ = ii[yr[ii] >= 2021]
    cu = np.quantile(d[I_], np.arange(1, KBIN) / KBIN)
    sg = np.array([np.sign(d[I_ + 1][np.digitize(d[I_], cu) == k].mean()) for k in range(KBIN)])
    acc.append(float(np.mean(sg[np.digitize(d[O_], cu)] * d[O_ + 1])))
    accr.append(float(np.corrcoef(d[O_], d[O_ + 1])[0, 1]))
    O2 = O_[:-1]
    accs.append(float(np.mean(sg[np.digitize(d[O2], cu)] * d[O2 + 2])))
say("")
say("| 量 | ノイズ発生器（戻り ゼロ・自由度ゼロ） | 実測 | 再現率 |")
say("|---|---|---|---|")
say(f"| ρ1(dy) | {np.mean(accr):+.5f} ± {np.std(accr,ddof=1):.5f} | {obs_rho:+.5f} | **{np.mean(accr)/obs_rho*100:.0f}%** |")
say(f"| per-bet G [bp] | {np.mean(acc):+.4f} ± {np.std(acc,ddof=1):.4f} | {G0:+.4f} | **{np.mean(acc)/G0*100:.0f}%** |")
say(f"| G_skip [bp] | {np.mean(accs):+.4f} ± {np.std(accs,ddof=1):.4f} | +0.0086 | — |")
say("")

# ---------------- 4. 執行可能性（本命の帰結） ----------------
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); spm = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
syr = pd.to_datetime(sts, unit="s", utc=True).year.to_numpy()
pos = np.clip(np.searchsorted(ts, sts), 0, N - 1); hitm = ts[pos] == sts
spb = spm / np.where(hitm, clA[pos], np.nan) * 1e4
gsp = np.isfinite(spb) & (nop > 0) & (spb > 0)
C_LB = float(np.median(spb[gsp & (syr >= 2021)]))
say("## 4. 帰結: ノイズが「気配の揺れ」なら、戻りは**自分が約定する価格の中**にある")
say("")
say("| 量 | 値 [bp] | c_lb 1.634 bp との比 |")
say("|---|---|---|")
for nm, v in [("sd(u_a) = US100 の気配ノイズ", np.sqrt(vua)), ("sd(u_b) = US500 の気配ノイズ", np.sqrt(vub)),
              ("sd(u_a)+sd(u_b)", np.sqrt(vua) + np.sqrt(vub)), ("**半スプレッド c_lb/2**", C_LB / 2),
              ("実測 per-bet G", G0)]:
    say(f"| {nm} | {v:.3f} | {v/C_LB*100:.1f}% |")
say("")
say(f"- 気配ノイズの振幅（{np.sqrt(vua):.2f}〜{np.sqrt(vub):.2f} bp）は**半スプレッド {C_LB/2:.3f} bp の "
    f"{np.sqrt(vub)/(C_LB/2)*100:.0f}% 以内**＝ 典型的な「スプレッドの中の揺れ」。")
say(f"- per-bet G {G0:.4f} bp は var(u)/E|dy| の桁で、**定義上ノイズ振幅より小さい**。"
    f"スプレッドを払う側がこれを取る経路は存在しない（取れるのは気配を**出す**側）。")
say("")
# 夜間 vs 現物（ノイズ仮説の対照予測）
say("### 4b. ノイズ仮説の対照予測: 薄い時間帯ほど var(u) が大きい")
say("")
say("| 時間帯 | n | Cov_lag1(a) | Cov_lag1(b) | 含意 sd(u_a) | 含意 sd(u_b) | per-bet G [bp] |")
say("|---|---|---|---|---|---|---|")
for lab, m in [("現物 09:30-16:00 ET", cash[OS]), ("現物外（夜間 CFD）", ~cash[OS])]:
    s = OS[m]
    ca = float(np.cov(rA[s], rA[s + 1])[0, 1]); cb = float(np.cov(rB[s], rB[s + 1])[0, 1])
    gg, _, _, nn = cluster_mean(sgIS[np.digitize(dy[s], cuts)] * dy[s + 1], dayid[s])
    say(f"| {lab} | {nn} | {ca:+.4f} | {cb:+.4f} | {np.sqrt(max(-ca,0)):.3f} | {np.sqrt(max(-cb,0)):.3f} | {gg:+.4f} |")
say("")
say(f"（所要 {el()}）")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
print("WROTE", OUT)
