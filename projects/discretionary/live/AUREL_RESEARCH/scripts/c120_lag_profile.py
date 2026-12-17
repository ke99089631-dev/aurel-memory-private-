# -*- coding: utf-8 -*-
"""
[c120 研究レーン] 2026-12-17 — 深化: κ の過少分散は「lag1 とその 1 次マルコフ裾」で尽きるか。
rf119 §8-4（「κ − (1+2ρ1) の残差に時代勾配がある＝多ラグ成分が実在」）の返済、かつ
その式そのものの訂正（正しい帰無は h=1 部分和ではなく ρ1 を一致させた 1 次マルコフ過程の κ）。
事前固定 = data/c120_prereg.md（本スクリプトより先に保存済み）。
既存キャッシュ data/macro/*_m5_close.npz の読みのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用。
出力: data/c120_lag_profile_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1202217)
GAP = 12; T_SPLIT = 1577836800
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])
R_ALL, R_YR = 40, 20


def build(sym, N):
    """c118/c119/c119g の build() と 1 bit も変えない衛生"""
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    return d[sel].reshape(W, N), td[sel].reshape(W, N)


def kappa(S):
    """S = (W,n) の ±1 符号行列 -> κ = Var(k+)/(1/(4n))"""
    n = S.shape[1]
    k = (S > 0).mean(axis=1)
    return float(np.var(k, ddof=1)) / (0.25 / n)


def rho_profile(S, hmax=None):
    """窓内ペアのみの符号自己相関 ρ_h（全体平均で中心化）"""
    W, n = S.shape
    hmax = (n - 1) if hmax is None else min(hmax, n - 1)
    C = S - S.mean()
    den = float((C * C).mean())
    r = np.empty(hmax + 1); r[0] = 1.0
    for h in range(1, hmax + 1):
        r[h] = float((C[:, :n - h] * C[:, h:]).mean()) / den
    return r, den


def bartlett(r, n, H=None):
    """κ_rec = Var(s)·[1+2Σ(1-h/n)ρ_h] の括弧の中（H まで）"""
    H = len(r) - 1 if H is None else H
    h = np.arange(1, H + 1)
    return 1.0 + 2.0 * float(np.sum((1.0 - h / n) * r[1:H + 1]))


def sign_markov(shape, rho, g):
    """c119g と同一コード: P(同符号)=(1+rho)/2 の 1 次マルコフ（ρ_h = rho^h）"""
    W, N = shape
    s = np.empty(shape)
    s[:, 0] = np.where(g.random(W) < 0.5, 1.0, -1.0)
    flip = g.random(shape) >= (1.0 + rho) / 2.0
    for k in range(1, N):
        s[:, k] = np.where(flip[:, k], -s[:, k - 1], s[:, k - 1])
    return s


def matched(W, n, rho1, reps, g):
    """ρ1 を一致させた 1 次マルコフの κ（平均・sd）"""
    v = np.array([kappa(sign_markov((W, n), rho1, g)) for _ in range(reps)])
    return float(v.mean()), float(v.std(ddof=1))


say(f"# [c120] κ の不足は lag1 とその 1 次マルコフ裾で尽きるか — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("帰無の訂正: rf119 §8-4 は `1+2ρ1`（Bartlett の h=1 部分和）を帰無にしたが、符号が 1 次マルコフなら ρ1 は h≥2 にも相関を産む。")
say("正しい帰無 = **ρ1 を一致させた 1 次マルコフ符号過程の κ**。`excess = κ_markov(ρ1_obs) − κ_obs > 0` なら多ラグ成分が実在。")
say("")

# ---------------- 0. 複製ゲート（XAU n=128） ----------------
X, T = build("XAU", 128); n = 128
S = np.where(X > 0, 1.0, -1.0)
oos = T[:, 0] >= T_SPLIT
yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
k_all = kappa(S); k_is = kappa(S[~oos]); k_oos = kappa(S[oos])
r_all, den_all = rho_profile(S)
r_is, den_is = rho_profile(S[~oos])
r_oos, den_oos = rho_profile(S[oos])
rec_all = den_all * bartlett(r_all, n)
rec_is = den_is * bartlett(r_is, n)
rec_oos = den_oos * bartlett(r_oos, n)
gate = max(abs(rec_all - k_all), abs(rec_is - k_is), abs(rec_oos - k_oos))
say("## 0. 複製ゲート（Bartlett 恒等式で κ を再構成）")
say("")
say("| 窓集合 | W | κ_obs | κ_rec(Bartlett 全 127 ラグ) | 差 |")
say("|---|---|---|---|---|")
say(f"| ALL | {len(S):,} | {k_all:.5f} | {rec_all:.5f} | {rec_all-k_all:+.5f} |")
say(f"| IS(<2020) | {(~oos).sum():,} | {k_is:.5f} | {rec_is:.5f} | {rec_is-k_is:+.5f} |")
say(f"| OOS(2020+) | {oos.sum():,} | {k_oos:.5f} | {rec_oos:.5f} | {rec_oos-k_oos:+.5f} |")
say("")
say(f"最大差 **{gate:.5f}** / 合否基準 < 0.002 → **{'PASS' if gate < 0.002 else 'FAIL'}**")
say("")
OUT["gate"] = dict(kappa=[k_all, k_is, k_oos], rec=[rec_all, rec_is, rec_oos], maxdiff=gate,
                   passed=bool(gate < 0.002), W=[int(len(S)), int((~oos).sum()), int(oos.sum())])
if gate >= 0.002:
    say("**ゲート落ち。以降の数字は無効。**")

# ---------------- 1. ラグ profile と幾何減衰の比較 ----------------
say("## 1. ラグ profile（XAU n=128）と「幾何減衰（1 次マルコフ）」の予測との比較")
say("")
say("| h | ρ_h ALL | ρ1^h (幾何予測, ALL) | ρ_h IS | ρ1^h IS | ρ_h OOS | ρ1^h OOS |")
say("|---|---|---|---|---|---|---|")
prof = []
for h in range(1, 11):
    g_all, g_is, g_o = r_all[1] ** h, r_is[1] ** h, r_oos[1] ** h
    prof.append(dict(h=h, all=r_all[h], geo_all=g_all, IS=r_is[h], geo_IS=g_is, OOS=r_oos[h], geo_OOS=g_o))
    say(f"| {h} | {r_all[h]:+.5f} | {g_all:+.5f} | {r_is[h]:+.5f} | {g_is:+.5f} | {r_oos[h]:+.5f} | {g_o:+.5f} |")
OUT["profile"] = prof
say("")
neg2 = r_all[2] < 0
say(f"P3 判定（観測 ρ_2 < 0 ＝ 減衰が幾何でない）: ALL ρ_2 = **{r_all[2]:+.5f}** / 幾何予測 {r_all[1]**2:+.5f} → "
    f"**{'HIT' if neg2 else 'MISS'}**")
say(f"h=2..10 の観測和 {float(r_all[2:11].sum()):+.5f} vs 幾何和 {float(sum(r_all[1]**h for h in range(2,11))):+.5f}")
say("")
say("### Bartlett 部分和 `1+2Σ_{h≤H}(1−h/n)ρ_h`（κ に向かう収束の仕方）")
say("")
say("| H | ALL | IS | OOS |")
say("|---|---|---|---|")
psum = []
for H in [1, 2, 4, 8, 16, 32, 64, 127]:
    a, b, c = (den_all * bartlett(r_all, n, H), den_is * bartlett(r_is, n, H), den_oos * bartlett(r_oos, n, H))
    psum.append(dict(H=H, all=a, IS=b, OOS=c))
    say(f"| {H} | {a:.4f} | {b:.4f} | {c:.4f} |")
OUT["partial_sums"] = psum
say("")

# ---------------- 2. 主検定: ρ1 一致マルコフとの比較（excess） ----------------
say("## 2. ★主検定 — `excess = κ_markov(ρ1_obs) − κ_obs`（XAU n=128）")
say("")
say("| 窓集合 | ρ1_obs | κ_obs | κ_markov(ρ1) [40 rep] | sd | **excess** | z | rf119 の誤った帰無 1+2ρ1 | 式の誤差 |")
say("|---|---|---|---|---|---|---|---|---|")
main = {}
for lab, Ssub, kobs, rr in [("ALL", S, k_all, r_all), ("IS", S[~oos], k_is, r_is), ("OOS", S[oos], k_oos, r_oos)]:
    m, sd = matched(Ssub.shape[0], n, rr[1], R_ALL, rng)
    ex = m - kobs; z = ex / sd if sd > 0 else float("nan")
    wrong = 1.0 + 2.0 * rr[1]
    main[lab] = dict(rho1=rr[1], kappa=kobs, markov=m, sd=sd, excess=ex, z=z, wrong_null=wrong,
                     formula_err=m - wrong, W=int(Ssub.shape[0]))
    say(f"| {lab} | {rr[1]:+.5f} | {kobs:.4f} | {m:.4f} | {sd:.4f} | **{ex:+.4f}** | {z:+.1f} | "
        f"{wrong:.4f} | {m-wrong:+.4f} |")
OUT["main"] = main
say("")
p1 = main["ALL"]["excess"] >= 0.03 and main["ALL"]["z"] >= 3 and main["IS"]["excess"] > 0 and main["OOS"]["excess"] > 0
say(f"**H120 採択条件**（ALL excess≥0.03 かつ z≥3 かつ IS/OOS 両方 >0）= **{'採択' if p1 else '不成立'}**")
rej = abs(main["ALL"]["excess"]) < 0.02 or main["ALL"]["z"] < 2
say(f"**H120 棄却条件**（|excess|<0.02 または z<2）= **{'発火（対抗仮説を採択）' if rej else '不発'}**")
say("")

# ---------------- 3. 時代勾配の 2 項分解 ----------------
dk = k_oos - k_is
dm = main["OOS"]["markov"] - main["IS"]["markov"]
dex = main["OOS"]["excess"] - main["IS"]["excess"]
say("## 3. 時代勾配 Δκ(OOS−IS) の 2 項分解")
say("")
say(f"`Δκ_obs = {dk:+.4f}` = `Δκ_markov(lag1 由来) {dm:+.4f}` + `(−Δexcess) {-dex:+.4f}`"
    f"（検算 {dm - dex:+.4f}）")
share = dm / dk if dk != 0 else float("nan")
say(f"**lag1 由来の割合 = {share*100:.1f}%** / 多ラグ（excess の消滅）由来 = {(1-share)*100:.1f}%")
say(f"P6 判定（40〜80% に入る）= **{'HIT' if 0.40 <= share <= 0.80 else 'MISS'}**")
OUT["decomp"] = dict(d_kappa=dk, d_markov=dm, d_excess=dex, lag1_share=share)
say("")

# ---------------- 4. 年別 excess と時代勾配の検定 ----------------
say("## 4. 年別（XAU n=128）: ρ1・κ・κ_markov・excess")
say("")
say("| 年 | W | ρ1 | κ_obs | κ_markov | excess | z |")
say("|---|---|---|---|---|---|---|")
yrow = []
for y in sorted(set(yr.tolist())):
    msk = yr == y
    if msk.sum() < 30: continue
    Sy = S[msk]
    ry, _ = rho_profile(Sy, hmax=8)
    ko = kappa(Sy)
    m, sd = matched(Sy.shape[0], n, ry[1], R_YR, rng)
    ex = m - ko
    yrow.append(dict(y=int(y), W=int(msk.sum()), rho1=ry[1], kappa=ko, markov=m, sd=sd,
                     excess=ex, z=ex / sd if sd > 0 else float("nan")))
    say(f"| {y} | {msk.sum():,} | {ry[1]:+.4f} | {ko:.4f} | {m:.4f} | **{ex:+.4f}** | {ex/sd if sd>0 else float('nan'):+.1f} |")
OUT["years"] = yrow
say("")

ys = np.array([a["y"] for a in yrow], float)
ex_y = np.array([a["excess"] for a in yrow], float)
r1_y = np.array([a["rho1"] for a in yrow], float)
k_y = np.array([a["kappa"] for a in yrow], float)


def spear(a, b):
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    return float((ra * rb).sum() / np.sqrt((ra * ra).sum() * (rb * rb).sum()))


sp = spear(ys, ex_y)
nperm = 20000
cnt = 0
for _ in range(nperm):
    if abs(spear(ys, rng.permutation(ex_y))) >= abs(sp) - 1e-12:
        cnt += 1
pval = cnt / nperm
say(f"**Spearman(暦年, excess_y) = {sp:+.4f}** / 置換 {nperm:,} の両側 **p = {pval:.4f}**")
say(f"参考: Spearman(暦年, ρ1_y) = {spear(ys, r1_y):+.4f} / Spearman(暦年, κ_y) = {spear(ys, k_y):+.4f} / "
    f"Spearman(ρ1_y, excess_y) = {spear(r1_y, ex_y):+.4f}")
h120b = (sp < 0) and (pval < 0.05)
say(f"**H120b 判定**（Spearman<0 かつ p<0.05）= **{'採択' if h120b else '不成立'}**")
OUT["gradient"] = dict(spearman_year_excess=sp, p=pval, spearman_year_rho1=spear(ys, r1_y),
                       spearman_year_kappa=spear(ys, k_y), spearman_rho1_excess=spear(r1_y, ex_y),
                       h120b=bool(h120b))
say("")

# ---------------- 5. プラセボ（推定器の不偏性） ----------------
say("## 5. プラセボ — 推定器そのものにバイアスは無いか")
say("")
say("| 合成 | 仕込んだ ρ | 測った ρ1 | κ_obs | κ_markov | excess |")
say("|---|---|---|---|---|---|")
plac = []
for rho_in in [0.0, -0.05, -0.10]:
    Sp = sign_markov((len(S), n), rho_in, rng)
    rp, _ = rho_profile(Sp, hmax=8)
    kp = kappa(Sp)
    m, sd = matched(len(S), n, rp[1], R_ALL, rng)
    plac.append(dict(rho_in=rho_in, rho1_meas=rp[1], kappa=kp, markov=m, excess=m - kp, sd=sd))
    say(f"| 1 次マルコフ | {rho_in:+.2f} | {rp[1]:+.5f} | {kp:.4f} | {m:.4f} | **{m-kp:+.4f}** |")
OUT["placebo"] = plac
pmax = max(abs(a["excess"]) for a in plac)
say("")
say(f"P5 判定（|excess|<0.02）: 最大 **{pmax:.4f}** → **{'HIT' if pmax < 0.02 else 'MISS'}**")
say("")

# ---------------- 6. 他資産・他 n ----------------
say("## 6. 一般性（指数 2 本・他の n）")
say("")
say("| 資産/n | W | ρ1 | κ_obs | κ_markov | excess | z | ρ_2 | ρ1² |")
say("|---|---|---|---|---|---|---|---|---|")
gen = {}
for sym, Ns in [("XAU", [32, 64, 256]), ("US500", [128]), ("US100", [128])]:
    for N in Ns:
        Xg, Tg = build(sym, N)
        Sg = np.where(Xg > 0, 1.0, -1.0)
        rg, _ = rho_profile(Sg, hmax=min(16, N - 1))
        kg = kappa(Sg)
        m, sd = matched(Sg.shape[0], N, rg[1], R_ALL, rng)
        og = Tg[:, 0] >= T_SPLIT
        ex_is = ex_os = float("nan")
        if (~og).sum() >= 50 and og.sum() >= 50:
            ri, _ = rho_profile(Sg[~og], hmax=2); ro, _ = rho_profile(Sg[og], hmax=2)
            mi, _ = matched((~og).sum(), N, ri[1], R_YR, rng)
            mo, _ = matched(int(og.sum()), N, ro[1], R_YR, rng)
            ex_is = mi - kappa(Sg[~og]); ex_os = mo - kappa(Sg[og])
        gen[f"{sym}_{N}"] = dict(W=int(Sg.shape[0]), rho1=rg[1], kappa=kg, markov=m, sd=sd,
                                 excess=m - kg, z=(m - kg) / sd if sd > 0 else float("nan"),
                                 rho2=rg[2], geo2=rg[1] ** 2, excess_IS=ex_is, excess_OOS=ex_os)
        say(f"| {sym}/{N} | {Sg.shape[0]:,} | {rg[1]:+.5f} | {kg:.4f} | {m:.4f} | **{m-kg:+.4f}** | "
            f"{(m-kg)/sd if sd>0 else float('nan'):+.1f} | {rg[2]:+.5f} | {rg[1]**2:+.5f} |")
OUT["general"] = gen
say("")
say("| 資産/n | excess IS | excess OOS | Δ(OOS−IS) |")
say("|---|---|---|---|")
for kk, v in gen.items():
    say(f"| {kk} | {v['excess_IS']:+.4f} | {v['excess_OOS']:+.4f} | {v['excess_OOS']-v['excess_IS']:+.4f} |")
say(f"| XAU/128 | {main['IS']['excess']:+.4f} | {main['OOS']['excess']:+.4f} | {dex:+.4f} |")
say("")
idx_ok = all(gen[k]["excess"] > 0.02 for k in ["US500_128", "US100_128"])
say(f"P4 判定（指数 2 本とも excess>0.02）= **{'HIT' if idx_ok else 'MISS'}**")
say("")
say(f"P1 判定（ALL excess≥0.03）= **{'HIT' if main['ALL']['excess'] >= 0.03 else 'MISS'}** "
    f"（実測 {main['ALL']['excess']:+.4f}）")
say(f"P2 判定（Spearman(年,excess)<0 かつ p<0.05）= **{'HIT' if h120b else 'MISS'}**")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用（補遺 D2）。")
open(os.path.join(DATA, "c120_lag_profile_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c120_lag_profile.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c120_lag_profile_result.md")
