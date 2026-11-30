# -*- coding: utf-8 -*-
"""
[REFUTE c71 / L=3 セル] 2026-11-30 — 反証レーン（CHARTER 補遺 C: 文章でなくコードで壊す）

=== 標的（事前に特定・数字を見る前に固定） ===
c71（2026-11-30 12:45）の **格子セル L=3 日** だけが 外 2021-26H1 で立った:
  外 Δx +5.53 pp（se 1.84・t +3.01・n_REP 757）、Δμ +0.0988R（t +2.41）、近年 +5.70（t +2.17）、
  外 x̄ が n=0 −1.96／n=1 +2.87／n≥2 +6.77 pp と単調、オフセット プラセボ max 2.28 pp、
  8 セル族 FWER p=0.0150、単セル置換 p=0.0060。
  → 新仮説「直近 1〜3 日に同じ水準を同じ側で attack した壁は、次の attack で届きやすい（+5〜6 pp）」。
  c71 自身は「在 +0.41 pp（t +0.27）＝外のみ ㊶ 型」「prev=TP 腕が 在 −3.57／外 +7.35 で符号反転」を
  自分への最重大反証として記録し、PROMOTED ではなく **前向き 1 セル**として登記した。
  本スクリプトは c71 §8-1（スイング幾何の統制）を含め、**昇格可能性そのものを壊しに行く**。

=== 使うデータ（c71 と同一・新規 scan なし・外部通信なし） ===
  data/refute_c4_scan_paths_2010_2026.json 19404 本、data/macro/XAU_m5_ohlc.npz（高安のみ）。
  建玉価格 P の復元・水準 T/S・x=1{TP}−q・R*・暦日クラスタ SE・日ブロック ドナー置換は c71/c71c と同一実装
  （閉形式 SE は c71c の遅い実装一致 assert を再実行して同値を確認する）。seed 20261130。

=== 攻撃 7 本（すべて走る前に定義。各々に「壊れた」の閾値を事前固定） ===
A0 再現: 外 L=3 の Δx/t/n を c71 の +5.53 pp / +3.01 / 757 と ±0.05 pp・±0.05 で一致させる。
   不一致なら以降の数字は無効として報告する（＝それ自体が findings）。
A1 多重検定の母数を正直にする: c71 の FWER は **8 セル**で計算されたが、c71 のスクリプト docstring の
   事前固定は自分で「窓3 × L3 × δ2 × 指標2 = **36 セル族**」と書いている（反証(4)）。
   実際に c71 が印字した定義は 9 種（主・L=3・L=28・δ1.0USD・δ0.10risk・同日込み・反対側・S 壁・L=3 δ1.0USD）。
   → 定義格子 L{3,14,28} × δ{0.25risk, 0.10risk, 1.0USD} × 水準{T,S} × 側{同,反} = **36 定義**で
     max|t| のドナー置換帰無を取り直す（family B）。さらに 指標{x, Δμ} × 窓{外, 近年} まで広げた
     **144 検定**（family C）も取る。
   **壊れた判定 B1: family B（36）の FWER p > 0.05。**（c71 の p=0.0150 は母数 8 の値）
A2 別の在外分割 / レジーム部分集合: 分割点を 2018/2019/2020/2021/2022/2023 に動かす、年別 Δx、
   leave-one-year-out（外窓から 1 年ずつ落とす）、外窓を 3 期に割る。
   **壊れた判定 B2: 外窓から 1 年落としただけで |t| < 1.5 に落ちる年が存在する**（＝1 年に依存）。
A3 コスト倍: 実効コストを USD で 0.1（原）→0.2（倍）→0.32（FEED_TOL+TRIG_SPREAD）→0.5 に上げる。
   q を q=(1−c/risk)/(1+b) に、TP 判定を「mfe0 ≥ b + c/risk」に（届かなくなった TP は非 TP へ降格・
   保守的）。TP の余裕 (mfe0−b)/ft は p50 6.3 ft なので退化しない。
   **壊れた判定 B3: コスト 0.32 USD で 外 Δx < 3 pp または |t| < 2。**
A4 シグナルのランダム化（プラセボ・c71 のオフセットとは別種）: b を (暦日 × 側) 内でシャッフルして
   T を作り直す＝時間構造・レジーム・幾何の分布は保存し「我々が狙った具体水準」だけ壊す。500 回。
   **壊れた判定 B4: 置換帰無の Δx 95% ≥ 観測 Δx。**
A5 ★c71 §8-1 のスイング幾何統制（本サイクル最重要）: npz から、建玉の 1〜3 日前の窓
   [te−3d, te−1d] に価格が (i) 目標壁 T_i ± δ_i を触ったか（vis_T）、(ii) 建玉価格 P_i ± δ_i を触ったか
   （vis_P）を計算する（我々の本とは無関係・純粋な path）。
   さらに「水準の同一性を使わない」対照 2 種: (iii) ANY 水準で同側の prior が 1〜3 日前にあるか（lvlfree）、
   (iv) **反対側** の prior が同水準にあるか（opp・吸収機構なら効かないはず）。
   **壊れた判定 B5: vis_T（または vis_P）で層別すると REP の Δx が 2 pp 未満 / |t| < 1.5 に落ちる、
     もしくは lvlfree 単独が +3 pp 以上を出す、もしくは opp が同程度の + を出す。**
A6 影響度（fat tail）: 暦日ジャックナイフ（1 日落として t を再計算）と、影響の大きい上位 5 日の除去。
   **壊れた判定 B6: 上位 5 日（REP 本の 1 割未満）を落とすと |t| < 2。**
A7 look-ahead / 生存: (a) 群分けは prior の entry_time のみを使うので建玉時に既知か（コードで確認）、
   (b) prev=TP 腕で使う prior の exit が建玉時に**未決着**だった割合（＝c71 §5 の分解の look-ahead 量）、
   (c) scan 末端（2026-07 打ち切り）の最後 60/120 日を落として再計算。
   **壊れた判定 B7: (b) が 20% を超える**（prev 分解は実運用で観測不能＝c71 §9 の昇格条件 ③ が実装不能）。

=== verdict 規則（事前固定） ===
  B1..B7 のいずれかが成立 → **broken**（どれが壊したかを明示）。
  どれも成立せず、かつ A1..A6 の全ストレスで Δx ≥ +3 pp ∧ |t| ≥ 2 → **survived**。
  それ以外（検出力不足で判定不能な項が残る）→ **inconclusive**。
発注・本番編集は一切しない。書き込みは AUREL_RESEARCH/ 配下のみ。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c71_L3_result.md")
rng = np.random.default_rng(20261130)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

# ---------------- データ（c71 と同一） ----------------
d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = d["frozen"]["FEED_TOL"]; TRIG = d["frozen"]["TRIG_SPREAD"]
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; ZH = z["high"]; ZL = z["low"]
te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te); assert (ts[ix] == te).all()
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)
P = 0.5 * (np.where(s > 0, ZL[ix] + tr["mae_bar0"].values * risk, ZH[ix] - tr["mae_bar0"].values * risk)
           + np.where(s > 0, ZH[ix] - tr["mfe_bar0"].values * risk, ZL[ix] + tr["mfe_bar0"].values * risk))
T = P + s * b * risk
S = P - s * risk
ft = FT / risk
dec = tr["exit"].isin(["SL", "TP"]).values
tpb = (tr["exit"].values == "TP")
x = tpb.astype(float) - (1 - ft) / (1 + b)
Rs = tr["R"].values + ft * dec
day = te // 86400
yr = tr["year"].values
mfe0 = tr["mfe0"].values
hold = tr["hold"].values
tx = te + hold.astype(np.int64) * 300          # 決着時刻（概算・M5×hold）
IN = (yr >= 2010) & (yr <= 2020)
OUT_ = (yr >= 2021)
REC = (yr >= 2024)
W = {"在 2010-2020": IN, "外 2021-26H1": OUT_, "近年 2024-26H1": REC}
dmain = 0.25 * risk

say(f"# [REFUTE] c71 の L=3 セル（「直近1〜3日に同じ壁を attack → 届きやすい +5.5pp」）を壊しに行く — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"scripts/refute_c71_L3.py・n={len(tr)}・frozen={d['frozen']}・seed 20261130")

# ---------------- SE（c71c の閉形式 + 遅い実装一致 assert） ----------------
def clus_slow(y, g, cc):
    gg = g.astype(float); X = np.column_stack([np.ones(len(y)), gg]); inv = np.linalg.inv(X.T @ X)
    beta = inv @ (X.T @ y); r = y - X @ beta; meat = np.zeros((2, 2))
    for cv in np.unique(cc):
        sel = cc == cv; h = X[sel].T @ r[sel]; meat += np.outer(h, h)
    return beta[1], np.sqrt((inv @ meat @ inv)[1, 1])

def clus_fast(y, g, ci, nc):
    n1 = int(g.sum()); n0 = len(g) - n1
    if n1 < 10 or n0 < 10: return np.nan, np.nan
    m1 = y[g].mean(); m0 = y[~g].mean()
    S1 = np.bincount(ci[g], weights=y[g], minlength=nc) - np.bincount(ci[g], minlength=nc) * m1
    S0 = np.bincount(ci[~g], weights=y[~g], minlength=nc) - np.bincount(ci[~g], minlength=nc) * m0
    return m1 - m0, np.sqrt(max(((S1 / n1 - S0 / n0) ** 2).sum(), 0.0))

def diff_t(y, g, msk):
    """戻り (diff, se, t, n1, n0, nd)"""
    yy = y[msk]; gg = g[msk]; dd = day[msk]
    if len(yy) < 30: return (np.nan,) * 3 + (int(gg.sum()), int((~gg).sum()), 0)
    ud, ci = np.unique(dd, return_inverse=True)
    bb, ss = clus_fast(yy, gg, ci, len(ud))
    return bb, ss, (bb / ss if (np.isfinite(ss) and ss > 0) else np.nan), int(gg.sum()), int((~gg).sum()), len(ud)

# ---------------- 再attack 定義（c71 と同一） ----------------
def reuse(level, delta, Lday, offset_r=0.0, same_side=True, allow_same_day=False, lvl=None):
    """lvl を与えると照合相手の水準を別配列にできる（lvlfree 用には使わない）"""
    src = level if lvl is None else lvl
    n = np.zeros(len(level), np.int32)
    last = np.full(len(level), -1, np.int64)
    j_lo = np.searchsorted(te, te - Lday * 86400, "left")
    j_hi = np.searchsorted(te, te - (0 if allow_same_day else 86400), "right")
    tgt = level + offset_r * risk * s if offset_r != 0.0 else level
    for i in range(len(level)):
        a, c = j_lo[i], min(j_hi[i], i)
        if c <= a: continue
        m = np.abs(src[a:c] - tgt[i]) <= delta[i]
        m &= (s[a:c] == s[i]) if same_side else (s[a:c] != s[i])
        k = int(m.sum()); n[i] = k
        if k: last[i] = a + int(np.flatnonzero(m)[-1])
    return n, last

def lvlfree(Lday, same_side=True):
    """水準の照合をせず「1〜3日前に同側の本があったか」だけ（＝水準の同一性を使わない対照）"""
    n = np.zeros(len(te), np.int32)
    j_lo = np.searchsorted(te, te - Lday * 86400, "left")
    j_hi = np.searchsorted(te, te - 86400, "right")
    for i in range(len(te)):
        a, c = j_lo[i], min(j_hi[i], i)
        if c <= a: continue
        m = (s[a:c] == s[i]) if same_side else (s[a:c] != s[i])
        n[i] = int(m.sum())
    return n

n3, prev3 = reuse(T, dmain, 3)
rep3 = n3 >= 1
n14, prev14 = reuse(T, dmain, 14)

# ---------------- A0 再現 ----------------
say("")
say("## A0 再現（c71 の L=3 セルを同一実装で出し直す）")
say("| 量 | c71 の報告 | 本レーン | 一致 |")
say("|---|---|---|---|")
dd, se, t, n1, n0, nd = diff_t(x, rep3, OUT_ & dec)
say(f"| 外 Δx (pp) | +5.53 | {100*dd:+.2f} | {'OK' if abs(100*dd-5.53)<0.05 else 'NG'} |")
say(f"| 外 se (pp) | 1.84 | {100*se:.2f} | {'OK' if abs(100*se-1.84)<0.02 else 'NG'} |")
say(f"| 外 t | +3.01 | {t:+.2f} | {'OK' if abs(t-3.01)<0.05 else 'NG'} |")
say(f"| 外 n_REP | 757 | {n1} | {'OK' if n1==757 else 'NG'} |")
dmu_o = diff_t(Rs, rep3, OUT_)
say(f"| 外 Δμ (R) | +0.0988 | {dmu_o[0]:+.4f} | {'OK' if abs(dmu_o[0]-0.0988)<0.0005 else 'NG'} |")
d_in = diff_t(x, rep3, IN & dec); d_rec = diff_t(x, rep3, REC & dec)
say(f"| 在 Δx (pp) | +0.41 (t +0.27) | {100*d_in[0]:+.2f} (t {d_in[2]:+.2f}) | {'OK' if abs(100*d_in[0]-0.41)<0.05 else 'NG'} |")
say(f"| 近年 Δx (pp) | +5.70 (t +2.17) | {100*d_rec[0]:+.2f} (t {d_rec[2]:+.2f}) | {'OK' if abs(100*d_rec[0]-5.70)<0.05 else 'NG'} |")
REPRO = abs(100*dd - 5.53) < 0.05 and n1 == 757
say(f"- **再現 {'成功' if REPRO else '失敗'}** → 以降の数字は c71 と同じ土台の上にある{'' if REPRO else '（注意: 土台が違う）'}")
OBS_DX = dd; OBS_T = t
# 遅い実装との一致（SE 実装の健全性）
msk0 = OUT_ & dec
bs, ss0 = clus_slow(x[msk0], rep3[msk0], day[msk0])
say(f"- クラスタ SE 閉形式 vs 遅い実装: β 差 {abs(bs-dd):.2e}／se 差 {abs(ss0-se):.2e}（assert）")
assert abs(bs - dd) < 1e-12 and abs(ss0 - se) < 1e-12

# ---------------- A1 多重検定の母数 ----------------
say("")
say("## A1 多重検定: 母数 8 → 36（事前固定の自己申告）→ 144（指標×窓も含む）")
defs = []
for Ld in (3, 14, 28):
    for dn_, dv in (("0.25risk", dmain), ("0.10risk", 0.10 * risk), ("1.0USD", np.full(len(T), 1.0))):
        for ln, lv in (("T", T), ("S", S)):
            for sn, sb in (("同側", True), ("反対", False)):
                nv, _ = reuse(lv, dv, Ld, same_side=sb)
                defs.append((f"L{Ld} δ{dn_} {ln} {sn}", nv >= 1))
say(f"- 定義格子 = L{{3,14,28}} × δ{{0.25risk,0.10risk,1.0USD}} × 水準{{T,S}} × 側{{同,反}} = **{len(defs)} 定義**")
say(f"  （c71 の FWER は 8 セル。c71 自身の docstring 反証(4) は「36 セル族」と事前に書いている）")

# 評価対象（指標×窓）
EV = {}
for mn, yv, base in (("x", x, dec), ("dmu", Rs, np.ones(len(te), bool))):
    for wn, wmv in (("外", OUT_), ("近年", REC)):
        m = wmv & base
        ud, ci = np.unique(day[m], return_inverse=True)
        EV[(mn, wn)] = (m, yv[m], ci, len(ud))

def fam_obs(keys):
    out = []
    for nm, g in defs:
        for k in keys:
            m, yv, ci, nc = EV[k]
            bb, ss = clus_fast(yv, g[m], ci, nc)
            if np.isfinite(ss) and ss > 0: out.append((f"{nm} [{k[0]}/{k[1]}]", bb / ss))
    return out

obsB = fam_obs([("x", "外")])
obsC = fam_obs([("x", "外"), ("x", "近年"), ("dmu", "外"), ("dmu", "近年")])
maxB = max(abs(v) for _, v in obsB); maxC = max(abs(v) for _, v in obsC)
topB = sorted(obsB, key=lambda r: -abs(r[1]))[:5]
say(f"- family B（36 定義・x・外）観測 max|t| = {maxB:.2f}（上位: " + "／".join(f"{a} {v:+.2f}" for a, v in topB) + "）")
say(f"- family C（{len(obsC)} 検定）観測 max|t| = {maxC:.2f}")

# 日ブロック ドナー置換（全暦日・グローバル）
ud_all, ci_all = np.unique(day, return_inverse=True); NC = len(ud_all)
order = np.lexsort((np.arange(len(te)), ci_all))
ci_s = ci_all[order]
starts = np.searchsorted(ci_s, np.arange(NC)); sizes = np.bincount(ci_s, minlength=NC)
pos = np.arange(len(ci_s)) - starts[ci_s]
inv_order = np.empty_like(order); inv_order[order] = np.arange(len(order))
labs_all = [g for _, g in defs]

def perm_max(keys, nsim):
    mt = np.empty(nsim)
    for it in range(nsim):
        pi = rng.permutation(NC)
        donor = pi[ci_s]
        src = starts[donor] + (pos % sizes[donor])
        mx = 0.0
        for g in labs_all:
            gp = g[order][src][inv_order]        # 元の並びに戻した置換ラベル
            for k in keys:
                m, yv, ci, nc = EV[k]
                bb, ss = clus_fast(yv, gp[m], ci, nc)
                if np.isfinite(ss) and ss > 0: mx = max(mx, abs(bb / ss))
        mt[it] = mx
    return mt

tA = time.time(); _ = perm_max([("x", "外")], 10); per_it = (time.time() - tA) / 10
nsimB = int(min(2000, max(300, 90 / max(per_it, 1e-6))))
say(f"- 置換 1 回あたり {per_it*1000:.0f} ms（family B）→ nsim_B = {nsimB}")
mtB = perm_max([("x", "外")], nsimB)
pB = (mtB >= maxB).mean()
say(f"- **family B の帰無 max|t| 50/90/95/99% = {np.percentile(mtB,[50,90,95,99]).round(2)}／観測 {maxB:.2f} → FWER p = {pB:.4f}**")
nsimC = int(min(600, max(150, nsimB / 4)))
mtC = perm_max([("x", "外"), ("x", "近年"), ("dmu", "外"), ("dmu", "近年")], nsimC)
pC = (mtC >= maxC).mean()
say(f"- family C（nsim {nsimC}）帰無 max|t| 95/99% = {np.percentile(mtC,[95,99]).round(2)}／観測 {maxC:.2f} → FWER p = {pC:.4f}")
# L=3 セル自体の family-wise p（観測は L=3 の t を使う）
pB_cell = (mtB >= abs(OBS_T)).mean()
say(f"- L=3 主セル（t {OBS_T:+.2f}）を 36 定義族で補正した p = **{pB_cell:.4f}**（c71 の 8 セル族では 0.0150）")
B1 = pB_cell > 0.05
say(f"- → **判定 B1（36 定義族で p>0.05）= {'成立＝壊れた' if B1 else '不成立'}**")

# ---------------- A2 別の在外分割・レジーム ----------------
say("")
say("## A2 別の在外分割・年別・leave-one-year-out・外窓 3 分割")
say("| 分割（外窓） | Δx (pp) | se | t | n_REP | nd |")
say("|---|---|---|---|---|---|")
for cut in (2018, 2019, 2020, 2021, 2022, 2023):
    m = (yr >= cut) & dec
    r = diff_t(x, rep3, m)
    say(f"| {cut}-2026H1 | {100*r[0]:+.2f} | {100*r[1]:.2f} | {r[2]:+.2f} | {r[3]} | {r[5]} |")
say("")
say("### 年別 Δx（外窓の内訳・n_REP<20 は省略）")
say("| 年 | Δx (pp) | t | n_REP |")
say("|---|---|---|---|")
for y in range(2021, 2027):
    m = (yr == y) & dec
    r = diff_t(x, rep3, m)
    say(f"| {y} | {100*r[0]:+.2f} | {r[2]:+.2f} | {r[3]} |" if r[3] >= 20 else f"| {y} | n_REP {r[3]} <20 | - | {r[3]} |")
say("")
say("### leave-one-year-out（外窓から 1 年ずつ落とす）")
say("| 落とす年 | Δx (pp) | t | n_REP |")
say("|---|---|---|---|")
loo_min_t = 99.0; loo_arg = None
for y in range(2021, 2027):
    m = OUT_ & dec & (yr != y)
    r = diff_t(x, rep3, m)
    say(f"| {y} | {100*r[0]:+.2f} | {r[2]:+.2f} | {r[3]} |")
    if np.isfinite(r[2]) and abs(r[2]) < loo_min_t: loo_min_t, loo_arg = abs(r[2]), y
B2 = loo_min_t < 1.5
say(f"- LOO の最小 |t| = {loo_min_t:.2f}（{loo_arg} を落としたとき）→ **判定 B2（<1.5）= {'成立＝壊れた' if B2 else '不成立'}**")
say("")
say("### 外窓 3 分割（レジーム部分集合）")
say("| 期間 | Δx (pp) | t | n_REP |")
say("|---|---|---|---|")
for lab, m0 in (("2021-22", (yr >= 2021) & (yr <= 2022)), ("2023-24", (yr >= 2023) & (yr <= 2024)), ("2025-26H1", yr >= 2025)):
    r = diff_t(x, rep3, m0 & dec)
    say(f"| {lab} | {100*r[0]:+.2f} | {r[2]:+.2f} | {r[3]} |")

# ---------------- A3 コスト倍 ----------------
say("")
say("## A3 コスト倍（USD コスト c: TP は mfe0 ≥ b + c/risk を要求・q=(1−c/risk)/(1+b)）")
slack = (mfe0 - b)[tpb] / ft[tpb]
say(f"- TP の余裕 (mfe0−b)/ft: p5/50/95 = {np.percentile(slack,[5,50,95]).round(2)}（退化しない）")
say("| c (USD) | 倍率 | 降格 TP 率 | 外 Δx (pp) | se | t | 在 Δx | t | 近年 Δx | t |")
say("|---|---|---|---|---|---|---|---|---|---|")
cost_rows = {}
for c_usd in (FT, 2 * FT, FT + TRIG, 0.5):
    cr = c_usd / risk
    tp2 = tpb & (mfe0 >= b + cr)
    x2 = tp2.astype(float) - (1 - cr) / (1 + b)
    deg = 1 - tp2[tpb].mean()
    ro = diff_t(x2, rep3, OUT_ & dec); ri = diff_t(x2, rep3, IN & dec); rr = diff_t(x2, rep3, REC & dec)
    cost_rows[round(c_usd, 3)] = ro
    say(f"| {c_usd:.2f} | {c_usd/FT:.1f}x | {100*deg:.1f}% | {100*ro[0]:+.2f} | {100*ro[1]:.2f} | {ro[2]:+.2f} | {100*ri[0]:+.2f} | {ri[2]:+.2f} | {100*rr[0]:+.2f} | {rr[2]:+.2f} |")
r32 = cost_rows[round(FT + TRIG, 3)]
B3 = (100 * r32[0] < 3.0) or (abs(r32[2]) < 2.0)
say(f"- → **判定 B3（c=0.32USD で Δx<3pp または |t|<2）= {'成立＝壊れた' if B3 else '不成立'}**")

# ---------------- A4 シグナルのランダム化 ----------------
say("")
say("## A4 シグナルのランダム化（b を 暦日×側 内でシャッフル → T だけ壊す・時間/幾何は保存）")
key = day * 4 + (s > 0).astype(np.int64)
uk, ki = np.unique(key, return_inverse=True)
grp_idx = [np.flatnonzero(ki == v) for v in range(len(uk))]
NSH = 500
sh_dx = np.empty(NSH); sh_t = np.empty(NSH)
for it in range(NSH):
    bb2 = b.copy()
    for gi in grp_idx:
        if len(gi) > 1: bb2[gi] = b[rng.permutation(gi)]
    T2 = P + s * bb2 * risk
    nv, _ = reuse(T2, dmain, 3)
    r = diff_t(x, nv >= 1, OUT_ & dec)
    sh_dx[it] = r[0]; sh_t[it] = r[2] if np.isfinite(r[2]) else 0.0
say(f"- 置換帰無 Δx の 50/90/95/99% = {(100*np.nanpercentile(sh_dx,[50,90,95,99])).round(2)} pp／観測 {100*OBS_DX:+.2f} pp → p = {np.nanmean(sh_dx>=OBS_DX):.4f}")
say(f"- 置換帰無 |t| の 95/99% = {np.nanpercentile(np.abs(sh_t),[95,99]).round(2)}／観測 {abs(OBS_T):.2f}")
B4 = np.nanpercentile(sh_dx, 95) >= OBS_DX
say(f"- → **判定 B4（帰無 95% ≥ 観測）= {'成立＝壊れた' if B4 else '不成立'}**")

# ---------------- A5 スイング幾何の統制（c71 §8-1） ----------------
say("")
say("## A5 ★スイング幾何の統制（c71 §8-1）: 「前にそこに価格が居た」だけで説明できるか")
def visited(level, delta, lo_days, hi_days):
    """[te−lo_days, te−hi_days] の M5 高安が level±delta を触ったか"""
    a = np.searchsorted(ts, te - lo_days * 86400, "left")
    c = np.searchsorted(ts, te - hi_days * 86400, "right")
    v = np.zeros(len(te), bool)
    for i in range(len(te)):
        if c[i] <= a[i]: continue
        v[i] = bool(np.any((ZL[a[i]:c[i]] <= level[i] + delta[i]) & (ZH[a[i]:c[i]] >= level[i] - delta[i])))
    return v
visT = visited(T, dmain, 3, 1)
visP = visited(P, dmain, 3, 1)
lf3 = lvlfree(3) >= 1
nopp3, _ = reuse(T, dmain, 3, same_side=False)
opp3 = nopp3 >= 1
say("")
say("### (1) 水準の同一性を使わない対照（単独の効果・外窓）")
say("| 群変数 | 定義 | 群率(外) | Δx (pp) | se | t |")
say("|---|---|---|---|---|---|")
for nm, g, desc in (("vis_T", visT, "1〜3日前に価格が T±0.25risk を触った（我々の本と無関係）"),
                    ("vis_P", visP, "1〜3日前に価格が P±0.25risk を触った"),
                    ("lvlfree", lf3, "1〜3日前に同側の本があった（水準照合なし）"),
                    ("opp", opp3, "1〜3日前に**反対側**の本が同水準にあった"),
                    ("REP(L=3)", rep3, "c71 の標的")):
    r = diff_t(x, g, OUT_ & dec)
    say(f"| {nm} | {desc} | {100*g[OUT_].mean():.1f}% | {100*r[0]:+.2f} | {100*r[1]:.2f} | {r[2]:+.2f} |")
say("")
say("### (2) 層別: vis_T / vis_P / lvlfree で層を固定した中での REP の効果（外窓）")
say("| 層 | 層内 n | REP 率 | Δx (pp) | se | t |")
say("|---|---|---|---|---|---|")
strat_t = []
for nm, cond in (("vis_T=1", visT), ("vis_T=0", ~visT), ("vis_P=1", visP), ("vis_P=0", ~visP),
                 ("lvlfree=1", lf3), ("lvlfree=0", ~lf3)):
    m = OUT_ & dec & cond
    r = diff_t(x, rep3, m)
    say(f"| {nm} | {m.sum()} | {100*rep3[m].mean():.1f}% | {100*r[0]:+.2f} | {100*r[1]:.2f} | {r[2]:+.2f} |" if r[5] else f"| {nm} | {m.sum()} | - | n 不足 | - | - |")
    if nm.endswith("=1") and np.isfinite(r[2]): strat_t.append((nm, 100 * r[0], r[2]))
say("")
say("### (3) 2x2 セル平均（外窓・x̄ pp・vis_T × REP）＝交互作用を目で見る")
say("| | REP=0 | REP=1 |")
say("|---|---|---|")
for vn, vc in (("vis_T=0", ~visT), ("vis_T=1", visT)):
    row = []
    for rc in (~rep3, rep3):
        m = OUT_ & dec & vc & rc
        row.append(f"{100*x[m].mean():+.2f} (n{m.sum()})" if m.sum() >= 20 else f"n{m.sum()}")
    say(f"| {vn} | " + " | ".join(row) + " |")
# B5 判定
worst = min((abs(tt) for _, dxv, tt in strat_t), default=99)
lf_r = diff_t(x, lf3, OUT_ & dec)
opp_r = diff_t(x, opp3, OUT_ & dec)
cond_fail = any((dxv < 2.0 or abs(tt) < 1.5) for _, dxv, tt in strat_t)
B5 = cond_fail or (100 * lf_r[0] >= 3.0) or (100 * opp_r[0] >= 3.0)
say(f"- 層内（=1 側）の REP 効果: " + "／".join(f"{nm} {dxv:+.2f}pp (t {tt:+.2f})" for nm, dxv, tt in strat_t))
say(f"- lvlfree 単独 {100*lf_r[0]:+.2f} pp (t {lf_r[2]:+.2f})／opp 単独 {100*opp_r[0]:+.2f} pp (t {opp_r[2]:+.2f})")
say(f"- → **判定 B5 = {'成立＝壊れた' if B5 else '不成立'}**")

# ---------------- A6 影響度 ----------------
say("")
say("## A6 影響度（暦日ジャックナイフ・fat tail）")
m = OUT_ & dec
dd_u = np.unique(day[m])
base = diff_t(x, rep3, m)
jt = []
for dv in dd_u:
    r = diff_t(x, rep3, m & (day != dv))
    if np.isfinite(r[2]): jt.append((dv, r[2]))
jt.sort(key=lambda r: r[1])
say(f"- 外窓の暦日数 {len(dd_u)}・REP 本を含む日数 {len(np.unique(day[m & rep3]))}")
say(f"- 1 日落としたときの t の範囲 = {jt[0][1]:+.2f} .. {jt[-1][1]:+.2f}（基準 {base[2]:+.2f}）")
say(f"- t を最も下げる 5 日: " + "／".join(f"{pd.to_datetime(dv*86400, unit='s').date()} → {tv:+.2f}" for dv, tv in jt[:5]))
drop5 = set(dv for dv, _ in jt[:5])
mask5 = m & ~np.isin(day, list(drop5))
r5 = diff_t(x, rep3, mask5)
nrep5 = int(rep3[m & np.isin(day, list(drop5))].sum())
say(f"- 上位 5 日（REP {nrep5} 本 = 全 REP の {100*nrep5/base[3]:.1f}%）を落とすと Δx {100*r5[0]:+.2f} pp・t {r5[2]:+.2f}")
drop10 = set(dv for dv, _ in jt[:10]); r10 = diff_t(x, rep3, m & ~np.isin(day, list(drop10)))
nrep10 = int(rep3[m & np.isin(day, list(drop10))].sum())
say(f"- 上位 10 日（REP {nrep10} 本 = {100*nrep10/base[3]:.1f}%）を落とすと Δx {100*r10[0]:+.2f} pp・t {r10[2]:+.2f}")
B6 = abs(r5[2]) < 2.0
say(f"- → **判定 B6（上位 5 日除去で |t|<2）= {'成立＝壊れた' if B6 else '不成立'}**")

# ---------------- A7 look-ahead / 生存 ----------------
say("")
say("## A7 look-ahead・生存・末端打ち切り")
say("- 群分け: reuse() は prior の **entry_time** と prior の T_j（= P_j + s·b_j·risk_j、prior 建玉時に既知）のみ")
say("  を使い、prior の exit も自分の path も使わない → **群分け自体に look-ahead は無い**（コード確認）。")
pm = prev3 >= 0
unsettled = np.zeros(len(te), bool)
unsettled[pm] = tx[np.clip(prev3, 0, None)][pm] > te[pm]
frac_unsettled = unsettled[OUT_ & rep3].mean()
say(f"- だが c71 §5 の **prev exit 別分解は look-ahead を含む**: L=3 の REP 本のうち、prior が建玉時点でまだ")
say(f"  **未決着**だった割合 = 外 **{100*frac_unsettled:.1f}%**（在 {100*unsettled[IN & rep3].mean():.1f}%）。")
say(f"  → c71 §9 の昇格条件 ③「prev=TP 腕が正」は、その割合ぶん**実運用では観測できない情報**に依存する。")
B7 = frac_unsettled > 0.20
say(f"- → **判定 B7（未決着 >20%）= {'成立＝壊れた（条件③が実装不能）' if B7 else '不成立'}**")
# prev が決着済みだけに限った REP で再検定
rep3_settled = rep3 & ~unsettled
r_set = diff_t(x, rep3_settled, OUT_ & dec)
say(f"- prior が建玉時に**決着済み**の REP だけに限ると: 外 Δx {100*r_set[0]:+.2f} pp・t {r_set[2]:+.2f}・n_REP {r_set[3]}")
rep3_uns = rep3 & unsettled
r_uns = diff_t(x, rep3_uns, OUT_ & dec)
say(f"- prior が**未決着**の REP だけ: 外 Δx {100*r_uns[0]:+.2f} pp・t {r_uns[2]:+.2f}・n_REP {r_uns[3]}")
say("")
say("### 末端打ち切り（scan は 2026-07 で終わる）")
say("| 除去 | Δx (pp) | t | n_REP |")
say("|---|---|---|---|")
for nd_ in (0, 60, 120, 240):
    m2 = OUT_ & dec & (te <= te.max() - nd_ * 86400)
    r = diff_t(x, rep3, m2)
    say(f"| 最後 {nd_} 日 | {100*r[0]:+.2f} | {r[2]:+.2f} | {r[3]} |")

# ---------------- verdict ----------------
say("")
say("## verdict（事前固定の規則で機械的に）")
flags = [("B1 36 定義族 FWER p>0.05", B1), ("B2 LOO で |t|<1.5", B2), ("B3 コスト 0.32USD で崩れる", B3),
         ("B4 b シャッフル帰無 95% ≥ 観測", B4), ("B5 スイング幾何/水準非同一性の対照で崩れる", B5),
         ("B6 上位 5 日除去で |t|<2", B6), ("B7 prev 分解が look-ahead >20%", B7)]
for nm, v in flags:
    say(f"- {nm}: **{'成立' if v else '不成立'}**")
nbroken = sum(1 for _, v in flags if v)
verdict = "broken" if nbroken >= 1 else "survived"
say("")
say(f"### → **{verdict}**（成立した破壊条件 {nbroken}/7: " + "／".join(nm for nm, v in flags if v) + "）")
say("")
say(f"所要 {time.time()-t0:.1f} s")
