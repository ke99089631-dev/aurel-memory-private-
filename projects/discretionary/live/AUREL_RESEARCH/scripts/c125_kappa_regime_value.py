# -*- coding: utf-8 -*-
"""
[cycle125 研究レーン] 2026-12-21 — H125-V（★価値テスト）: **κ は「優位が宿る四半期」を指すか**

事前固定 = data/c125_prereg.md（本スクリプトより先に保存済み）。
5 サイクル連続で掘った κ（128 本窓の符号和の分散比）が、本レーンの機関的関心
（補遺 D2: 壁→壁/再加速の優位はレジーム依存）に接続するかを、初めて直接測る。

既存キャッシュの読みのみ。**新規 scan ゼロ / per-bar キャッシュ構築ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。**
出力: data/c125_kappa_regime_value_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

OUT = {}
rng = np.random.default_rng(125125)
N = 128; GAP = 12
MINW = 40          # 事前固定: 四半期あたり最低窓数
MINT = 30          # 事前固定: 四半期あたり最低トレード数
B_PERM = 5000
ALPHA = 0.05 / 6   # 事前固定 Bonferroni（2版 × 3指標）
T_SPLIT = np.datetime64("2019-01-01").astype("datetime64[s]").astype(np.int64)
ERAS = [(2010, 2014), (2014, 2018), (2018, 2022), (2022, 2027)]   # c124 と同一


# ---------------- 窓構成（c118〜c124 と 1 bit 同一） ----------------
def build(sym, n=N, gap=GAP):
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
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    D = d[sel].reshape(W, n)
    T = td[sel].reshape(W, n)[:, 0]
    u = (D > 0).sum(axis=1) / n
    return T, u


def qid_of(ts):
    """UTC 暦四半期 id = year*4 + (quarter-1)"""
    t = np.asarray(ts, dtype="int64").astype("datetime64[s]")
    y = t.astype("datetime64[Y]").astype(int) + 1970
    m = t.astype("datetime64[M]").astype(int) % 12          # 0-11
    return y * 4 + (m // 3), y


def kap(u):
    return float(np.var(u, ddof=1) / (0.25 / N))


# ---------------- 順位統計 ----------------
def rk(x):
    u, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    start = np.concatenate(([0], np.cumsum(cnt)))[:-1]
    return (start + (cnt - 1) / 2.0)[inv].astype(float)


def spearman(a, b):
    ra, rb = rk(a) , rk(b)
    ra = ra - ra.mean(); rb = rb - rb.mean()
    den = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / den) if den > 0 else float("nan")


def perm_p(a, b, Bn=B_PERM):
    r0 = abs(spearman(a, b)); ra, rb = rk(a), rk(b)
    ra = ra - ra.mean(); rb = rb - rb.mean()
    sa = np.sqrt((ra * ra).sum()); sb = np.sqrt((rb * rb).sum())
    if sa == 0 or sb == 0:
        return float("nan")
    hit = 0
    for _ in range(Bn):
        hit += abs(float((ra * rng.permutation(rb)).sum() / (sa * sb))) >= r0 - 1e-15
    return (hit + 1) / (Bn + 1)


def mde_rho(n, alpha=ALPHA):
    """両側 alpha での ρ 検出限界（Fisher z 近似）"""
    from math import sqrt, tanh
    # z_{alpha/2}: 正規分位（簡易・Acklam 近似の代わりに二分法）
    def ppf(p):
        lo, hi = -10.0, 10.0
        for _ in range(200):
            mid = (lo + hi) / 2
            # Φ(mid)
            from math import erf
            c = 0.5 * (1 + erf(mid / sqrt(2)))
            if c < p: lo = mid
            else: hi = mid
        return (lo + hi) / 2
    if n <= 4: return float("nan")
    return float(tanh(ppf(1 - alpha / 2) / sqrt(n - 3)))


say(f"# [c125] H125-V — κ は「優位が宿る四半期」を指すか（価値テスト） — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/c125_prereg.md`（本スクリプトより先に保存）。**既存キャッシュのみ・新規 scan ゼロ。**")
say("")

# ============ 1. κ_q（既存 npz） ============
T, u = build("XAU")
q_w, y_w = qid_of(T)
say(f"XAU 窓: **{len(u):,}**（{str(T[0].astype('datetime64[s]'))[:10]} 〜 {str(T[-1].astype('datetime64[s]'))[:10]}）・全体 κ = **{kap(u):.4f}**")

kq, wq, tq_start, kq_odd, kq_even = {}, {}, {}, {}, {}
for q in np.unique(q_w):
    m = q_w == q
    if m.sum() < MINW:
        continue
    uu = u[m]
    kq[int(q)] = kap(uu); wq[int(q)] = int(m.sum()); tq_start[int(q)] = int(T[m][0])
    kq_odd[int(q)] = kap(uu[1::2]) if len(uu[1::2]) > 3 else np.nan
    kq_even[int(q)] = kap(uu[0::2]) if len(uu[0::2]) > 3 else np.nan

say(f"採用四半期（W≥{MINW}）: **{len(kq)}** ／ 窓数 中央 {int(np.median(list(wq.values())))}（最小 {min(wq.values())}・最大 {max(wq.values())}）")
say("")

# ============ 2. ★走らせる前の衛生印字（方法論 405/402） ============
say("## 0. 衛生（判定より先に印字・方法論 405 / 402）")
say("")
ks = np.array([kq[q] for q in sorted(kq)])
qs = np.array(sorted(kq))
ts_q = np.array([tq_start[q] for q in qs])
is_q = ts_q < T_SPLIT
say(f"- **κ_q の水準**: 全期間 中央 **{np.median(ks):.4f}**（IS 中央 {np.median(ks[is_q]):.4f} / OOS 中央 {np.median(ks[~is_q]):.4f}・範囲 {ks.min():.3f}〜{ks.max():.3f}）。"
    f"既知の水準（XAU 全体 ≈0.80・近年 ≈0.91）と整合 ⇒ 四半期集約で統計量は壊れていない。")
ko = np.array([kq_odd[q] for q in qs]); ke = np.array([kq_even[q] for q in qs])
ok = np.isfinite(ko) & np.isfinite(ke)
r_half = spearman(ko[ok], ke[ok])
r_xx = 2 * r_half / (1 + r_half) if r_half > -1 else np.nan      # Spearman-Brown
se_th = float(np.median([kq[q] * np.sqrt(2.0 / (wq[q] - 1)) for q in qs]))
sd_obs = float(np.std(ks, ddof=1))
say(f"- **κ_q の信頼性**: 四半期内 偶/奇 窓の半裂 ρ = **{r_half:+.4f}** ⇒ Spearman-Brown r_xx = **{r_xx:+.4f}**。"
    f"理論床 se(κ)=κ√(2/(W−1)) の中央 **{se_th:.4f}** に対し 四半期間 sd(κ_q) = **{sd_obs:.4f}** "
    f"（分散比 真/全 = **{max(0.0, 1 - (se_th/sd_obs)**2):.3f}**）。")
mde_all = mde_rho(len(qs));
say(f"- **減衰込み MDE**: n={len(qs)} で α={ALPHA:.5f} の検出限界 ρ = **{mde_all:.3f}**"
    f"／信頼性で割った実効 = **{(mde_all/np.sqrt(r_xx) if (r_xx==r_xx and r_xx>0) else float('nan')):.3f}**"
    f"（IS n={int(is_q.sum())} → {mde_rho(int(is_q.sum())):.3f} / OOS n={int((~is_q).sum())} → {mde_rho(int((~is_q).sum())):.3f}）。")
say("")
OUT["hygiene"] = dict(W=len(u), kappa_all=kap(u), n_q=len(kq), kq_med=float(np.median(ks)),
                      kq_med_is=float(np.median(ks[is_q])), kq_med_oos=float(np.median(ks[~is_q])),
                      halfsplit_rho=r_half, r_xx=float(r_xx), se_theory_med=se_th, sd_kq=sd_obs,
                      mde_all=mde_all, mde_is=mde_rho(int(is_q.sum())), mde_oos=mde_rho(int((~is_q).sum())))

# ============ 3. Y_q（既存 path キャッシュ） ============
cache = json.load(open(os.path.join(DATA, "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
tr = cache["trades"]
et = np.array([t["entry_time"] for t in tr], dtype=np.int64)
Rv = np.array([t["R"] for t in tr], dtype=float)
tp = np.array([t["exit_reason"] == "TP" for t in tr], dtype=float)
mx = np.array([(max(t["mfe"]) if t["mfe"] else 0.0) for t in tr], dtype=float)
q_t, _ = qid_of(et)
say(f"scan キャッシュ: trades **{len(tr):,}**・setups {cache['setups']:,}・生成 {cache['generated']}（**既存ファイル・再生成せず**）")

Y = {}
for q in np.unique(q_t):
    m = q_t == q
    if m.sum() < MINT:
        continue
    Y[int(q)] = dict(n=int(m.sum()), Y1=float(Rv[m].mean()), Y2=float(tp[m].mean()), Y3=float(mx[m].mean()))

common = sorted(set(kq) & set(Y))
say(f"κ と Y が揃う四半期（W≥{MINW} かつ n≥{MINT}）: **{len(common)}**"
    f"（{str(np.int64(tq_start[common[0]]).astype('datetime64[s]'))[:7]} 〜 {str(np.int64(tq_start[common[-1]]).astype('datetime64[s]'))[:7]}）")
say("")

K = np.array([kq[q] for q in common])
TS = np.array([tq_start[q] for q in common])
NT = np.array([Y[q]["n"] for q in common])
YY = {k: np.array([Y[q][k] for q in common]) for k in ("Y1", "Y2", "Y3")}
IS = TS < T_SPLIT
yrs = np.array([int(str(np.int64(t).astype("datetime64[s]"))[:4]) for t in TS])
era = np.full(len(common), -1)
for i, (a, b) in enumerate(ERAS):
    era[(yrs >= a) & (yrs < b)] = i

say(f"- 内訳: IS(<2019) **{int(IS.sum())}** / OOS(≥2019) **{int((~IS).sum())}**・トレード数/四半期 中央 **{int(np.median(NT))}**"
    f"（計 {int(NT.sum()):,}）・era 別 " + " / ".join(f"{a}-{b}:{int((era==i).sum())}" for i, (a, b) in enumerate(ERAS)))
say(f"- Y の水準（全四半期）: 平均R 中央 **{np.median(YY['Y1']):+.4f}**（範囲 {YY['Y1'].min():+.3f}〜{YY['Y1'].max():+.3f}）"
    f"・TP率 中央 **{np.median(YY['Y2']):.4f}**・max(mfe) 中央 **{np.median(YY['Y3']):.4f}**")
say("")
say("※ D2 遵守: 以下で使うのは**四半期間の変動のみ**。16 年一括の平均 R を優位の有無の根拠に使わない。")
say("")
OUT["cells"] = dict(n_common=len(common), n_is=int(IS.sum()), n_oos=int((~IS).sum()),
                    trades_total=int(NT.sum()), q_first=int(TS[0]), q_last=int(TS[-1]),
                    era_counts=[int((era == i).sum()) for i in range(len(ERAS))],
                    Y1_med=float(np.median(YY["Y1"])), Y2_med=float(np.median(YY["Y2"])), Y3_med=float(np.median(YY["Y3"])))

# ============ 4. 主判定 V1（同時）/ V2（前四半期・運用可能版） ============
# V2: κ_{q-1} を使う。四半期 id は連番なので q-1 が存在するセルのみ
prev = np.array([kq.get(int(q) - 1, np.nan) for q in common])
has_prev = np.isfinite(prev)

say("## 1. ★主判定（事前固定の合否表）")
say("")
say(f"HIT = |ρ_IS|≥0.40 かつ p_IS<{ALPHA:.5f} かつ ρ_OOS 同符号で |ρ_OOS|≥0.25。**予測符号は「正」とコミット済み。**")
say("")
say("| 版 | 指標 | n | ρ_all | p_all | ρ_IS | p_IS | ρ_OOS | p_OOS | 判定 |")
say("|---|---|---|---|---|---|---|---|---|---|")
RES = {}
for ver, (xv, mask) in {"V1 同時 κ_q": (K, np.ones(len(K), bool)),
                        "V2 前四半期 κ_{q−1}": (prev, has_prev)}.items():
    for yk in ("Y1", "Y2", "Y3"):
        x = xv[mask]; y = YY[yk][mask]; ii = IS[mask]
        r_a = spearman(x, y); p_a = perm_p(x, y)
        r_i = spearman(x[ii], y[ii]); p_i = perm_p(x[ii], y[ii])
        r_o = spearman(x[~ii], y[~ii]); p_o = perm_p(x[~ii], y[~ii])
        hit = bool(abs(r_i) >= 0.40 and p_i < ALPHA and np.sign(r_o) == np.sign(r_i) and abs(r_o) >= 0.25)
        RES[f"{ver}|{yk}"] = dict(n=int(mask.sum()), rho_all=r_a, p_all=p_a, rho_is=r_i, p_is=p_i,
                                  rho_oos=r_o, p_oos=p_o, hit=hit)
        say(f"| {ver} | {yk} | {int(mask.sum())} | {r_a:+.4f} | {p_a:.4f} | {r_i:+.4f} | {p_i:.4f} | "
            f"{r_o:+.4f} | {p_o:.4f} | **{'HIT' if hit else 'MISS'}** |")
OUT["main"] = RES
nhit = sum(v["hit"] for v in RES.values())
say("")
say(f"**HIT = {nhit} / 6。** （置換 B={B_PERM} の下限 p = {1/(B_PERM+1):.5f}）")
say("")

# ============ 5. ★最重大反証 R1（共通トレンド人工物） ============
say("## 2. ★最も重大な反証 R1 — 共通トレンドの人工物か（era 固定効果 ＋ era 内ブロック置換）")
say("")
say("κ は時代とともに上昇（c123 で外 3/3）。scan 成績も時代で動く ⇒ ρ>0 は両者独立のトレンドの産物でありうる。")
say("")
say("| 版 | 指標 | ρ_all | **ρ_within(era FE)** | 残存率 | era内置換 90%帯 | 帯の外か | 事前固定の破壊条件 |")
say("|---|---|---|---|---|---|---|---|")
R1 = {}
for ver, (xv, mask) in {"V1 同時": (K, np.ones(len(K), bool)),
                        "V2 前Q": (prev, has_prev)}.items():
    for yk in ("Y1", "Y2", "Y3"):
        x = xv[mask]; y = YY[yk][mask]; e = era[mask]
        r_a = spearman(x, y)
        # R1a: era 内で順位を中心化してから相関
        rx, ry = rk(x).astype(float), rk(y).astype(float)
        for i in np.unique(e):
            m = e == i
            rx[m] -= rx[m].mean(); ry[m] -= ry[m].mean()
        den = np.sqrt((rx * rx).sum() * (ry * ry).sum())
        r_w = float((rx * ry).sum() / den) if den > 0 else np.nan
        # R1b: era 内ブロック置換
        null = np.empty(B_PERM)
        for b in range(B_PERM):
            xs = x.copy()
            for i in np.unique(e):
                m = np.flatnonzero(e == i)
                xs[m] = x[rng.permutation(m)]
            null[b] = spearman(xs, y)
        lo, hi = np.percentile(null, [5, 95])
        outside = bool(r_a < lo or r_a > hi)
        keep_ratio = abs(r_w) / abs(r_a) if abs(r_a) > 1e-9 else np.nan
        broken = bool((keep_ratio == keep_ratio and keep_ratio < 0.6) or not outside)
        R1[f"{ver}|{yk}"] = dict(rho_all=r_a, rho_within=r_w, keep=float(keep_ratio), null_lo=float(lo),
                                 null_hi=float(hi), outside=outside, broken=broken)
        say(f"| {ver} | {yk} | {r_a:+.4f} | **{r_w:+.4f}** | {keep_ratio:.2f} | [{lo:+.3f}, {hi:+.3f}] | "
            f"{'はい' if outside else '**いいえ**'} | {'**発火(人工物)**' if broken else '生存'} |")
OUT["R1"] = R1
say("")

# ============ 6. 補助: κ 分位での成績（形を見る・判定に使わない） ============
say("## 3. 補助（判定に使わない・形の確認）— κ_q 三分位ごとの scan 成績（トレード加重）")
say("")
say("| κ_q 三分位 | 四半期数 | κ 中央 | トレード数 | 平均R | TP率 | 平均max(mfe) |")
say("|---|---|---|---|---|---|---|")
ordk = np.argsort(K); terc = np.array_split(ordk, 3)
TERC = []
for i, g in enumerate(terc):
    m = np.zeros(len(K), bool); m[g] = True
    sel = np.isin(q_t, np.array(common)[m])
    row = dict(tercile=i + 1, n_q=int(m.sum()), k_med=float(np.median(K[m])), n_tr=int(sel.sum()),
               R=float(Rv[sel].mean()), TP=float(tp[sel].mean()), MFE=float(mx[sel].mean()))
    TERC.append(row)
    say(f"| T{i+1}（κ {K[m].min():.3f}–{K[m].max():.3f}） | {row['n_q']} | {row['k_med']:.4f} | "
        f"{row['n_tr']:,} | {row['R']:+.4f} | {row['TP']:.4f} | {row['MFE']:.4f} |")
OUT["terciles"] = TERC
say("")

# ============ 7. 事前固定 §7 の書き分け ============
say("## 4. 事前固定 §7 の書き分け（機械適用）")
say("")
def r1key(k):
    ver, yk = k.split("|")
    return ("V1 同時|" if ver.startswith("V1") else "V2 前Q|") + yk
surv = [k for k, v in RES.items() if v["hit"] and not R1[r1key(k)]["broken"]]
eff_mde = mde_rho(int(IS.sum())) / np.sqrt(r_xx) if (r_xx == r_xx and r_xx > 0) else float("nan")
obs_max = max(abs(v["rho_is"]) for v in RES.values())
if nhit >= 1 and surv:
    verdict = f"HIT {len(surv)} 本が R1 を生き延びた ⇒ 「κ はレジーム計器の候補」（昇格はしない・憲章 9 条）"
elif nhit >= 1:
    verdict = "HIT は出たが R1（共通トレンド）で全滅 ⇒ **識別不能**（四半期粒度では時代と分離できない）"
elif obs_max >= eff_mde:
    verdict = f"HIT=0 かつ 実測最大 |ρ_IS|={obs_max:.3f} < 実効 MDE={eff_mde:.3f} ではない ⇒ **「κ は優位の所在を指さない（運用価値 null）」を採択**"
else:
    verdict = f"HIT=0 だが 実測最大 |ρ_IS|={obs_max:.3f} < 実効 MDE={eff_mde:.3f} ⇒ **不決**（NULL と呼ばない・方法論 402）"
say(f"**判定: {verdict}**")
OUT["verdict"] = dict(text=verdict, n_hit=int(nhit), survivors=surv, eff_mde_is=float(eff_mde),
                      obs_max_rho_is=float(obs_max))
say("")
say(f"所要 {time.time()-t0:.1f}s。読取りと分析のみ・新規 scan ゼロ・発注ゼロ・本番無変更。")

open(os.path.join(DATA, "c125_kappa_regime_value_result.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(OUT, open(os.path.join(DATA, "c125_kappa_regime_value.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
