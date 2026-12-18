# -*- coding: utf-8 -*-
"""
[rf122 反証レーン・追補 2] 2026-12-18
 Q4/Q5 = rf122b の年次 κ 表が暴いたもの（「2020 の段差」ではなく「ゆるい上昇トレンド」ではないか）
 P6    = c122 の「Δκ=0.05 は**永久に**検出できない／再掘削禁止」は N=128 条件付きの主張ではないか
 P7    = c122 の C1 ゲート（「不足は重なりで説明される」）に判別力はあるか
 P8    = c122 自身の 13 ゲート採点に多重検定補正を当てる

読取りと分析のみ。既存 npz / 既存 json のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf122c_breakpoint_N_c1_result.md / .json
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
rng = np.random.default_rng(12223)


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


def year_kappa(sym, n=128, minw=200):
    t, u = build(sym, n=n)
    yr = np.array([datetime.datetime.fromtimestamp(int(x), datetime.timezone.utc).year for x in t])
    rec = []
    for y in sorted(set(yr.tolist())):
        m = yr == y
        if m.sum() >= minw:
            rec.append((int(y), int(m.sum()), kappa(u[m], n)))
    return rec


say(f"# [rf122c] 断点・N 条件性・C1 の判別力 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

YK = {s: year_kappa(s) for s in ASSETS}

# ============================================================
# Q4: 段差かトレンドか
# ============================================================
say("## Q4. 看板は「2020 の段差」か「ゆるい上昇トレンド」か")
say("")
say("rf122b の年次表で **XAU 2018/2019 = 0.874/0.871 は既に高く、OOS 初年の 2020 = 0.718 は IS の帯に落ちている**。")
say("US100 も IS 最終年 2019 = 0.676 が全期間の最小。⇒ 分割位置 2020-01-01 が段差の位置なのかを検定する。")
say("")
say("| 資産 | Spearman(年, κ) | 厳密 p(片側) | 線形トレンド除去後の 2020 ダミー係数 | その t | トレンドが説明する分散 |")
say("|---|---|---|---|---|---|")
Q4 = {}
for s in ASSETS:
    rec = YK[s]
    y = np.array([r[0] for r in rec], float); k = np.array([r[2] for r in rec])
    n = len(k)
    ry = np.argsort(np.argsort(y)).astype(float); rk = np.argsort(np.argsort(k)).astype(float)
    rho = float(np.corrcoef(ry, rk)[0, 1])
    # 厳密並べ替え（年のラベルを固定し κ を並べ替え）: n<=17 なので MC 200k
    MC = 200000
    cnt = 0
    for _ in range(MC):
        cnt += (np.corrcoef(ry, rng.permutation(rk))[0, 1] >= rho)
    p_rho = (cnt + 1) / (MC + 1)
    # 線形トレンド + 段差ダミー
    X = np.column_stack([np.ones(n), y - y.mean(), (y >= 2020).astype(float)])
    beta, *_ = np.linalg.lstsq(X, k, rcond=None)
    res = k - X @ beta
    s2 = float(res @ res) / (n - 3)
    cov = s2 * np.linalg.inv(X.T @ X)
    t_step = float(beta[2] / np.sqrt(cov[2, 2]))
    # トレンドのみのモデルの R2
    X1 = np.column_stack([np.ones(n), y - y.mean()])
    b1, *_ = np.linalg.lstsq(X1, k, rcond=None)
    r1 = k - X1 @ b1
    r2_trend = 1 - float(r1 @ r1) / float(((k - k.mean()) ** 2).sum())
    Q4[s] = dict(spearman=rho, p_spearman=float(p_rho), step_coef=float(beta[2]),
                 t_step=t_step, r2_trend_only=r2_trend)
    say(f"| {s} | **{rho:+.3f}** | **{p_rho:.5f}** | {beta[2]:+.4f} | **{t_step:+.2f}** | {r2_trend*100:.1f}% |")
say("")
say("**読み方**: トレンド項を入れた後に段差ダミーが有意でなければ、"
    "「2020 で何かが起きた」ではなく「κ は一貫して上がり続けている」が正しい記述になる。")
say("")
OUT["Q4_trend_vs_step"] = Q4

# ============================================================
# Q5: 断点探索（分割位置を探した分の代償）
# ============================================================
say("## Q5. 断点探索 — 2020-01-01 は最良の分割位置か（探索の代償込み）")
say("")
say("| 資産 | 最良分割年 | その差 | 2020 分割の差 | 2020 の順位 | sup 統計量の並べ替え p |")
say("|---|---|---|---|---|---|")
Q5 = {}
for s in ASSETS:
    rec = YK[s]
    y = np.array([r[0] for r in rec]); k = np.array([r[2] for r in rec]); n = len(k)
    cand = [int(v) for v in y[3:n - 2]]       # 両側に最低 3/2 年
    def diffs(kk):
        return np.array([kk[y >= c].mean() - kk[y < c].mean() for c in cand])
    d_obs = diffs(k)
    i_best = int(np.argmax(d_obs)); best_year = cand[i_best]
    i2020 = cand.index(2020) if 2020 in cand else -1
    sup_obs = float(d_obs.max())
    MC = 20000
    sup_null = np.empty(MC)
    for b in range(MC):
        sup_null[b] = diffs(rng.permutation(k)).max()
    p_sup = float(((sup_null >= sup_obs).sum() + 1) / (MC + 1))
    rank2020 = int((d_obs >= d_obs[i2020]).sum()) if i2020 >= 0 else -1
    Q5[s] = dict(best_year=best_year, best_diff=sup_obs,
                 diff_2020=float(d_obs[i2020]) if i2020 >= 0 else None,
                 rank_2020=rank2020, n_candidates=len(cand), p_sup=p_sup,
                 by_year={str(c): float(v) for c, v in zip(cand, d_obs)})
    say(f"| {s} | **{best_year}** | {sup_obs:+.4f} | {d_obs[i2020]:+.4f} | {rank2020}/{len(cand)} | **{p_sup:.4f}** |")
say("")
say("sup 統計量の p は「全候補分割の中の最大」を帰無分布と比べたもの ＝ **分割位置を探したことの代償を払った p**。")
say("")
OUT["Q5_breakpoint"] = Q5

# ============================================================
# P6: 「永久に不可能」は N=128 条件付きか
# ============================================================
say("## P6. ★ c122 の「Δκ=0.05 は永久に検出できない・再掘削禁止」は N=128 条件付きの主張ではないか")
say("")
say("床 ∝ κ·√(2/W)、窓産出 W ∝ 1/N ⇒ **N を下げれば同じ暦期間で床が下がる**。c122 は N=128 でしか計算していない。")
say("US100 のスプレッド史の実尺で、イベント(2025-09) 前後に取れる窓を N 別に実測する。")
say("")
PRE0 = calendar.timegm((2022, 1, 1, 0, 0, 0, 0, 0, 0))
EV = calendar.timegm((2025, 9, 1, 0, 0, 0, 0, 0, 0))
END = calendar.timegm((2026, 7, 1, 0, 0, 0, 0, 0, 0))
say("| N | W_pre(44か月) | W_post(10か月) | 窓/月 | κ_pre | κ_post | se(Δκ) | **DiD 床(90%半幅)** | ≤0.05? |")
say("|---|---|---|---|---|---|---|---|---|")
P6 = {}
for N in (16, 32, 64, 128, 256):
    t, u = build("US100", n=N)
    mp = (t >= PRE0) & (t < EV); mq = (t >= EV) & (t < END)
    wp, wq = int(mp.sum()), int(mq.sum())
    if wp < 20 or wq < 20:
        continue
    kp, kq = kappa(u[mp], N), kappa(u[mq], N)
    se_dk = float(np.hypot(kp * np.sqrt(2 / (wp - 1)), kq * np.sqrt(2 / (wq - 1))))
    se_did = float(np.sqrt(se_dk ** 2 * 1.5))     # c122 と同じ DiD 分散加法（対照 2 本）
    half = 1.645 * se_did
    P6[N] = dict(w_pre=wp, w_post=wq, per_month=wq / 10.0, k_pre=kp, k_post=kq,
                 se_dk=se_dk, se_did=se_did, half=half, meets=bool(half <= 0.05))
    say(f"| {N} | {wp} | {wq} | {wq/10.0:.1f} | {kp:.4f} | {kq:.4f} | {se_dk:.4f} | "
        f"**{half:.4f}** | {'**はい**' if half <= 0.05 else 'いいえ'} |")
say("")
say("### P6b. 床だけ下がって信号も消えるのか — 同じ N で看板の Δκ（2020 分割）を測る")
say("")
say("| N | XAU Δκ | US500 Δκ | US100 Δκ | XAU 床 | Δκ/床 (XAU) |")
say("|---|---|---|---|---|---|")
SPLIT = calendar.timegm((2020, 1, 1, 0, 0, 0, 0, 0, 0))
P6b = {}
for N in (16, 32, 64, 128, 256):
    row = {}
    for s in ASSETS:
        t, u = build(s, n=N); mi = t < SPLIT
        ki, ko = kappa(u[mi], N), kappa(u[~mi], N)
        row[s] = dict(k_is=ki, k_oos=ko, dk=ko - ki, w_is=int(mi.sum()), w_oos=int((~mi).sum()),
                      floor=1.645 * float(np.hypot(ki * np.sqrt(2 / (mi.sum() - 1)),
                                                   ko * np.sqrt(2 / ((~mi).sum() - 1)))))
    P6b[N] = row
    say(f"| {N} | {row['XAU']['dk']:+.4f} | {row['US500']['dk']:+.4f} | {row['US100']['dk']:+.4f} | "
        f"{row['XAU']['floor']:.4f} | **{row['XAU']['dk']/row['XAU']['floor']:.1f}x** |")
say("")
meets = [N for N, v in P6.items() if v["meets"]]
say(f"**P6 判定**: 床 ≤ 0.05 を満たす N = {meets if meets else 'なし（N=16 まで下げても届かない）'} ⇒ "
    f"**T3 = {'BROKEN（「永久に」は N=128 条件付き）' if meets else '生存（N を下げても届かない）'}**")
say("")
OUT["P6_N_dependence"] = dict(did_floor={str(k): v for k, v in P6.items()},
                              headline={str(k): v for k, v in P6b.items()}, meets=meets)

# ============================================================
# P7: C1 ゲートの判別力
# ============================================================
say("## P7. ★ c122 の C1 ゲート（「B1 の不足は重なりで説明される」）に判別力はあるか")
say("")
C1_LO, C1_HI, C1_MED = 0.0827, 0.1913, 0.1243
SD_NOISE = 0.1568; SD_OBS = 0.1202
say(f"C1 の受容域 = シャッフル帰無の 5〜95pct = **[{C1_LO}, {C1_HI}]**（中央 {C1_MED}）。実測プラセボ sd = **{SD_OBS}**。")
say("")
say("| 仮説 | その下でのプラセボ sd | 受容域の中か |")
say("|---|---|---|")
say(f"| H_overlap（重なりで縮む・c122 の採用説） | {C1_MED} | **{'はい' if C1_LO<=C1_MED<=C1_HI else 'いいえ'}** |")
say(f"| H_noshrink（縮まない＝純雑音・c122 が棄却したい説） | {SD_NOISE} | **{'はい' if C1_LO<=SD_NOISE<=C1_HI else 'いいえ'}** |")
say(f"| 実測 | {SD_OBS} | **{'はい' if C1_LO<=SD_OBS<=C1_HI else 'いいえ'}** |")
say("")
say("**⇒ C1 は、判別したかった 2 仮説の両方を受容する。** 受容域は分散尺度で "
    f"[{C1_LO**2:.5f}, {C1_HI**2:.5f}] ＝ **{(C1_HI/C1_LO)**2:.2f} 倍の幅**。")
v_extra = C1_HI ** 2 - C1_MED ** 2
say(f"C1 が検出できる最小の「暦構造」成分 = √({C1_HI:.4f}² − {C1_MED:.4f}²) = **{np.sqrt(v_extra):.4f}**"
    f"（DiD の sd 単位）＝ c122 が狙う効果 0.05 の **{np.sqrt(v_extra)/0.05:.1f} 倍**。")
say("")
say(f"さらに実測 {SD_OBS} は帰無中央 {C1_MED} より**下**（分散で {SD_OBS**2/C1_MED**2:.3f}x）なので、"
    "説明すべき「超過構造」はそもそも存在しない。")
say("")
p7_broken = (C1_LO <= C1_MED <= C1_HI) and (C1_LO <= SD_NOISE <= C1_HI)
say(f"**P7 判定 = {'T4 = BROKEN（C1 は判別力ゼロ。「⇒ 暦構造は何も無い」は「矛盾しない」に格下げ）' if p7_broken else 'T4 生存'}**")
say("")
OUT["P7_c1_power"] = dict(accept=[C1_LO, C1_HI], h_overlap=C1_MED, h_noshrink=SD_NOISE,
                          observed=SD_OBS, both_accepted=bool(p7_broken),
                          min_detectable_structure=float(np.sqrt(v_extra)),
                          variance_range_ratio=float((C1_HI / C1_LO) ** 2))

# ============================================================
# P8: c122 自身の採点に多重検定
# ============================================================
say("## P8. c122 の 13 ゲート採点に多重検定を当てる（情報・閾値なし）")
say("")
say("c122 の採点 = 合格 6（A1/A4/A6/B2/C1 と B0 情報）・不合格 2（A3/B1）・inconclusive 1（A2）・NG 1（A8）。")
say("うち **符号検定 3 本（A1 方向・A4 OOS・A6 N 感度）は帰無でも全一致が 1/8 = 0.125** で起き、")
say("c122 自身が実効独立数を 1〜1.5 と書いている。⇒ **実効的には 1 本の符号検定**。")
say("")
nsign = 3
say(f"| 量 | 値 |")
say(f"|---|---|")
say(f"| 符号検定 3 本の帰無一致確率 | {0.5**nsign:.3f} |")
say(f"| 実効独立 1.27 本とした場合 | {0.5**1.27:.3f} |")
say(f"| A3 の経験 p | 0.8788 |")
say(f"| A3 を主判定とした場合の結論 | **機構の支持はゼロ** |")
say("")
say("**⇒ c122 の『6/9 事前登記』という採点は、合格した 6 本の情報量が等しくないので足し算してはならない。**")
say("ただし c122 自身が §5 と 方法論 393 でこの点を**自分で書いている**ので、P8 は c122 への加点として記録する。")
say("")
OUT["P8"] = dict(sign_tests=nsign, null_all_agree=0.5 ** nsign, neff_prob=0.5 ** 1.27,
                 note="c122 self-flagged this in its own 393")

say(f"経過 {time.time()-t0:.1f}s")
say("")
say("**安全**: 読取りと分析のみ・既存 npz/json のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無変更。")

open(os.path.join(DATA, "rf122c_breakpoint_N_c1_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf122c_breakpoint_N_c1.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
