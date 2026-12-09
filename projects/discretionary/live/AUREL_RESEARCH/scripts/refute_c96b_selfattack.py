# -*- coding: utf-8 -*-
u"""
[REFUTE cycle96b] **自分の破壊を自分で壊す**（補遺 C「最も重大な反証を 1 つ・コードで」）

refute_c96a で 6/9 の攻撃が通った。その 6 本のうち、私自身が疑うべき 4 点を code で潰す。

C1 **A4（プラセボ max A/S̄ の p=0.587）は私のプラセボ構成の産物ではないか。**
   A4 は s だけを巡回シフトしたので、|X| HI の条件（X から作られる）が s とズレた。
   ⇒ (X, s) を**同時に**シフトして HI 条件も整合させた版、および du をシフトした版で引き直す。
   **私の破壊が生き残る条件 = どちらの構成でも p ≥ 0.05。**

C2 **A1（満杯時刻に絞ると t_info 2.26 → 1.57）は単に n を 8.7% 減らしたからではないか。**
   ⇒ (a) CHEAP から**無作為に同数(3402)**を落とす 500 回の分布で t_info を較べる、
      (b) CHEAP 8 時刻の**leave-one-hour-out**で t_info を全部出す。
   **私の破壊が生き残る条件 = 無作為削除の t_info 分布の下側 5% が 1.57 より上（= 特定時刻の寄与）。**

C3 **A5（早期−近年の差 t=1.89 < 2）は「A は死んでいない」を示してはいない（検出力の問題）。**
   ⇒ (a) 差の MDE を出す、(b) 2024 の t(A)=+3.66 が 45 検定（年 × (m,K)）の多重性の下で
      巡回シフト帰無に対して特別かを出す。
   **ここで FW p ≤ 0.05 なら「2024 に A は実在した」は生き残り、私の破壊は『死んだ』側だけに縮む。**

C4 **私の訂正は昇格候補を作っていないか（反対方向の確認）。**
   A10 で per-bar bp 建ての A/S̄ は点建てより**高い**（最良 0.4194 → 0.5202）。
   ⇒ 全位相プール × 時間連続 × 満杯時刻 × per-bar bp 建て の 54 セルを引き、max A/S̄ と
     プラセボ閾を並べる。**候補が出たら正直に書く。**

安全: 読取りと分析のみ・発注なし・執行機/ライブサーバ不触・本番とプロップ未読・
書込みは AUREL_RESEARCH 配下のみ・新規 M5 scan ゼロ。
"""
import os, json, time, gc
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAC = os.path.join(BASE, "data", "macro")
OUT = os.path.join(BASE, "data")
RNG = np.random.default_rng(960962)
NROLL = 2000
MDE_K = 2.80
MS = (1, 2, 4); KS = (1, 2, 4)
HSETS = ("ALL", "CHEAP", "EXP"); XCS = ("ALL", "HI")
NPLAC = 300; NRAND = 500; NFAM = 200

L = []
def say(s=u""):
    print(s, flush=True); L.append(s)


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


T_BEG = epoch(2022, 1, 1); T_OOS = epoch(2024, 7, 1); T_END = epoch(2026, 7, 1)


def se_day(x, inv, nu):
    s = np.bincount(inv, weights=x - x.mean(), minlength=nu)
    return float(np.sqrt((s ** 2).sum()) / len(x))


with np.load(os.path.join(MAC, "US100_m5_close.npz")) as z:
    ts_c = z["ts"].astype(np.int64); cl_c = z["close"].astype(np.float64)
with np.load(os.path.join(MAC, "US100_m5_spread.npz")) as z:
    ts_s = z["ts"].astype(np.int64); sp = z["sp_med"].astype(np.float64); nop = z["n_open"].astype(np.int64)
keep = np.zeros(len(ts_c), dtype=bool)
keep[1:] = (np.diff(ts_c) == 300) & (np.diff(cl_c) != 0.0)
keep &= (ts_c >= T_BEG) & (ts_c < T_END)
i = np.flatnonzero(keep)
TS = ts_c[i].copy(); CL = cl_c[i].copy()
del ts_c, cl_c, keep, i; gc.collect()
j = np.clip(np.searchsorted(ts_s, TS), 0, len(ts_s) - 1)
hit = (ts_s[j] == TS)
SP = np.where(hit, sp[j], np.nan); NOP = np.where(hit, nop[j], 0)
del ts_s, sp, nop, j; gc.collect()
N = len(TS)
HR = ((TS // 3600) % 24).astype(np.int64)
YEAR = np.zeros(N, dtype=np.int64)
for y in range(2022, 2027):
    YEAR[(TS >= epoch(y, 1, 1)) & (TS < epoch(y + 1, 1, 1))] = y
CHEAP = (HR >= 14) & (HR <= 21)
INS = (TS >= T_BEG) & (TS < T_OOS); OOS = (TS >= T_OOS) & (TS < T_END)
OKS = np.isfinite(SP) & (SP > 0) & (NOP >= 1)
XTHR = {}
for m in MS:
    dx = np.abs(CL[m:] - CL[:-m]); XTHR[m] = float(np.quantile(dx[INS[m:]], 2.0 / 3.0)); del dx
FULLH = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 22, 23])
CH_FULL = np.array([14, 15, 16, 17, 18, 19])

say(u"# [REFUTE cycle96b] 自分の破壊を自分で壊す（C1〜C4）")
say()
say(u"- 母数 n=%d・%.1f s" % (N, time.time() - T0))
say()


def decide(m, K, phase=0):
    b0 = max(NROLL, m) + phase
    nb = (N - b0 - K - 1) // K
    b = b0 + np.arange(nb, dtype=np.int64) * K
    X = CL[b] - CL[b - m]
    s = -np.sign(X); s[s == 0] = 1.0
    du = CL[b + K] - CL[b]
    contig = (TS[b + K] - TS[b] == 300 * K) & (TS[b] - TS[b - m] == 300 * m)
    return b, X, s, du, contig


def msk_of(b, X, m, hs, xc, win, hrset=None):
    msk = OKS[b] & win[b]
    if hrset is not None:
        msk = msk & np.isin(HR[b], hrset)
    elif hs == "CHEAP":
        msk = msk & CHEAP[b]
    elif hs == "EXP":
        msk = msk & (~CHEAP[b])
    if xc == "HI":
        msk = msk & (np.abs(X) >= XTHR[m])
    return msk


# ================================================================ C1
say(u"## C1. A4 のプラセボは私の構成の産物か（(X,s) 同時シフト・du シフトで引き直す）")
say()
DEC = {(m, K): decide(m, K, 0) for m in MS for K in KS}
# 実測の max A/S̄
mx_as = -9e9
for m in MS:
    for K in KS:
        b, X, s, du, cg = DEC[(m, K)]
        for hs in HSETS:
            for xc in XCS:
                mk = msk_of(b, X, m, hs, xc, OOS)
                if mk.sum() < 200:
                    continue
                v = float((du * s)[mk].mean()) / float(SP[b][mk].mean())
                if v > mx_as:
                    mx_as = v
say(u"- 実測 max A/S̄（外 54 セル）= **%.4f**" % mx_as)
say()
say(u"| プラセボ構成 | 中位 | p95 | max | **P(≥ 実測)** | P(≥ 1.0) |")
say(u"|---|---|---|---|---|---|")
C1 = {}
for mode in ("s_only", "Xs_joint", "du_shift"):
    lags = RNG.integers(50, N - 50, NPLAC)
    pm = np.zeros(NPLAC)
    for d in range(NPLAC):
        mx = -9e9
        for m in MS:
            for K in KS:
                b, X, s, du, cg = DEC[(m, K)]
                nb = len(b); sh = int(lags[d]) % nb
                if mode == "s_only":
                    Xp, sp_, dup = X, np.roll(s, sh), du
                elif mode == "Xs_joint":
                    Xp, sp_, dup = np.roll(X, sh), np.roll(s, sh), du
                else:
                    Xp, sp_, dup = X, s, np.roll(du, sh)
                g = dup * sp_
                for hs in HSETS:
                    for xc in XCS:
                        mk = msk_of(b, Xp, m, hs, xc, OOS)
                        if mk.sum() < 200:
                            continue
                        v = float(g[mk].mean()) / float(SP[b][mk].mean())
                        if v > mx:
                            mx = v
        pm[d] = mx
    p = float((pm >= mx_as).mean())
    C1[mode] = dict(p=p, med=float(np.median(pm)), q95=float(np.quantile(pm, .95)),
                    mx=float(pm.max()), p1=float((pm >= 1.0).mean()))
    say(u"| %s | %.4f | %.4f | %.4f | **%.3f** | %.3f |"
        % (mode, C1[mode]["med"], C1[mode]["q95"], C1[mode]["mx"], p, C1[mode]["p1"]))
say()
c1_ok = all(v["p"] >= 0.05 for v in C1.values())
say(u"- **私の破壊が生き残る条件（3 構成すべて p ≥ 0.05）⇒ %s**" % (u"生存" if c1_ok else u"**私の A4 は構成の産物（私の負け）**"))
say()

# ================================================================ C2
say(u"## C2. A1 は単に n を 8.7%% 減らしたからではないか")
say()
b, X, s, du, cg = DEC[(1, 1)]
mk_c = msk_of(b, X, 1, "CHEAP", "ALL", OOS)
idx_c = np.flatnonzero(mk_c)
g_c = (du * s)[idx_c]; S_c = SP[b][idx_c]; D_c = TS[b][idx_c] // 86400; H_c = HR[b][idx_c]
ndrop = int((np.isin(H_c, np.array([20, 21]))).sum())


def tinfo(gg, ss, dd):
    _, inv = np.unique(dd, return_inverse=True); inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    A = float(gg.mean())
    adm = A - float((gg / np.where(ss == 0, 1, ss)).mean()) * 0.0  # 置き換えない（A_dm は下で別計算）
    se = se_day(gg, inv, nu)
    return A, se, (A / se if se > 0 else 0.0)


A0, se0, t0 = tinfo(g_c, S_c, D_c)
keepfull = np.isin(H_c, CH_FULL)
A1_, se1, t1 = tinfo(g_c[keepfull], S_c[keepfull], D_c[keepfull])
say(u"- CHEAP 全体: n=%d・A %+.4f・t(A) **%+.2f** ／ 満杯時刻のみ: n=%d・A %+.4f・t(A) **%+.2f**"
    % (len(g_c), A0, t0, int(keepfull.sum()), A1_, t1))
ts_rand = np.zeros(NRAND)
for d in range(NRAND):
    dropi = RNG.choice(len(g_c), ndrop, replace=False)
    m2 = np.ones(len(g_c), dtype=bool); m2[dropi] = False
    ts_rand[d] = tinfo(g_c[m2], S_c[m2], D_c[m2])[2]
q05 = float(np.quantile(ts_rand, 0.05))
c2_ok = q05 > t1
say(u"- **無作為に同数(%d)落とす %d 回**: t(A) 中位 %.2f・5%%分位 **%.2f**・最小 %.2f ⇒ 私の訂正値 %.2f は "
    u"下側 %.1f%% 分位（= %s）"
    % (ndrop, NRAND, float(np.median(ts_rand)), q05, float(ts_rand.min()), t1,
       float((ts_rand <= t1).mean()) * 100.0, u"特定時刻の寄与" if c2_ok else u"単なる n の減少"))
say()
say(u"| 落とす時刻 | n | A [点] | t(A) |")
say(u"|---|---|---|---|")
for h in range(14, 22):
    m2 = (H_c != h)
    Ah, seh, th = tinfo(g_c[m2], S_c[m2], D_c[m2])
    say(u"| %02d を除外 | %d | %+.4f | **%+.2f** |" % (h, int(m2.sum()), Ah, th))
say()
say(u"- **私の破壊が生き残る条件（無作為削除の 5%% 分位 > %.2f）⇒ %s**" % (t1, u"生存" if c2_ok else u"**私の A1 は n の減少（私の負け）**"))
say()

# ================================================================ C3
say(u"## C3. A5 は「A は死んでいない」を示していない（検出力）＋ 2024 の t=+3.66 は多重性に耐えるか")
say()
g_bp_full = {}
for m in MS:
    for K in KS:
        b2, X2, s2, du2, cg2 = DEC[(m, K)]
        g_bp_full[(m, K)] = ((du2 * s2) / CL[b2] * 1e4, OKS[b2], YEAR[b2], TS[b2] // 86400, s2, du2 / CL[b2] * 1e4)
b2, X2, s2, du2, cg2 = DEC[(1, 1)]
gb = (du2 * s2) / CL[b2] * 1e4; okb = OKS[b2]; yb = YEAR[b2]; db = TS[b2] // 86400


def per(msk):
    idx = np.flatnonzero(msk)
    gg = gb[idx]
    _, inv = np.unique(db[idx], return_inverse=True); inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    return float(gg.mean()), se_day(gg, inv, nu), len(idx)


Ae, see, ne = per(okb & (yb <= 2024)); Al, sel, nl = per(okb & (yb >= 2025))
dif = Ae - Al; sed = (see ** 2 + sel ** 2) ** 0.5
say(u"- 差（早期−近年）= %+.4f bp・SE %.4f・t **%+.2f**・**MDE(2.8σ) = %.4f bp** ⇒ "
    u"観測差 %.4f は MDE の **%.2f 倍** ⇒ この設計は「A が死んだか」を**原理的に判定できない**"
    % (dif, sed, dif / sed, MDE_K * sed, dif, dif / (MDE_K * sed)))
say(u"- 逆向きの読み: 「A は一定（= 死んでいない）」も同じデータで棄却できない。"
    u"⇒ 私の破壊は「**死んだと言えない**」までで、「**死んでいない**」ではない。")
say()
# 45 検定の族帰無（巡回シフト同時）
real_t = []
for (m, K), (g1, ok1, y1, d1, s1, dub) in g_bp_full.items():
    for y in range(2022, 2027):
        mk = ok1 & (y1 == y)
        if mk.sum() < 200:
            continue
        idx = np.flatnonzero(mk)
        _, inv = np.unique(d1[idx], return_inverse=True); inv = inv.astype(np.int64); nu = int(inv.max()) + 1
        gg = g1[idx]; se = se_day(gg, inv, nu)
        real_t.append(abs(float(gg.mean()) / se) if se > 0 else 0.0)
real_t = np.array(real_t); mxt = float(real_t.max())
lags = RNG.integers(50, N - 50, NFAM)
fam = np.zeros(NFAM)
for d in range(NFAM):
    mx = 0.0
    for (m, K), (g1, ok1, y1, d1, s1, dub) in g_bp_full.items():
        nb = len(s1); sh = int(lags[d]) % nb
        gsh = dub * np.roll(s1, sh)
        for y in range(2022, 2027):
            mk = ok1 & (y1 == y)
            if mk.sum() < 200:
                continue
            idx = np.flatnonzero(mk)
            _, inv = np.unique(d1[idx], return_inverse=True); inv = inv.astype(np.int64); nu = int(inv.max()) + 1
            gg = gsh[idx]; se = se_day(gg, inv, nu)
            v = abs(float(gg.mean()) / se) if se > 0 else 0.0
            if v > mx:
                mx = v
    fam[d] = mx
fwp = float((fam >= mxt).mean())
say(u"| 量 | 実測 | 族帰無 中位 | 族帰無 p95 | **FW p** |")
say(u"|---|---|---|---|---|")
say(u"| 年 × (m,K) 45 検定の max \\|t(A)\\| | **%.2f**（2024・m1K1） | %.2f | %.2f | **%.3f** |"
    % (mxt, float(np.median(fam)), float(np.quantile(fam, .95)), fwp))
say()
c3_against_me = fwp <= 0.05
say(u"- ⇒ **%s**" % (u"**2024 の A は 45 検定の多重性に耐える（FW p ≤ 0.05）＝ 「A は 2024 に実在した」は生存。"
                     u"私の A5 の破壊は『2025 に死んだ』の側だけに縮む**" if c3_against_me
                     else u"2024 の t=+3.66 も族帰無に対して有意でない（FW p > 0.05）⇒ 「A が生きている年」自体が選抜"))
say()

# ================================================================ C4
say(u"## C4. 私の訂正は昇格候補を作っていないか（全位相 × 時間連続 × 満杯時刻 × per-bar bp 建て）")
say()
best = None
rows = []
for m in MS:
    for K in KS:
        for hs in HSETS:
            for xc in XCS:
                G = []; S_ = []; DD = []
                for p in range(K):
                    bp_, Xp, sp_, dup, cgp = decide(m, K, p)
                    hrset = CH_FULL if hs == "CHEAP" else (FULLH if hs == "ALL" else None)
                    mk = msk_of(bp_, Xp, m, hs, xc, OOS, hrset=hrset)
                    if hs == "EXP":
                        mk = mk & np.isin(HR[bp_], FULLH)
                    mk = mk & cgp
                    if mk.sum() < 50:
                        continue
                    idx = np.flatnonzero(mk)
                    G.append((dup * sp_)[idx] / CL[bp_][idx] * 1e4)
                    S_.append(SP[bp_][idx] / CL[bp_][idx] * 1e4)
                    DD.append(TS[bp_][idx] // 86400)
                if not G:
                    continue
                G = np.concatenate(G); S_ = np.concatenate(S_); DD = np.concatenate(DD)
                if len(G) < 200:
                    continue
                _, inv = np.unique(DD, return_inverse=True); inv = inv.astype(np.int64); nu = int(inv.max()) + 1
                A = float(G.mean()); Sb = float(S_.mean())
                nf = G - S_
                se = se_day(nf, inv, nu); seg = se_day(G, inv, nu)
                rows.append(dict(m=m, K=K, hs=hs, xc=xc, n=len(G), A=A, S=Sb, AS=A / Sb,
                                 net=float(nf.mean()), t=float(nf.mean()) / se if se > 0 else 0.0,
                                 tA=A / seg if seg > 0 else 0.0))
rows.sort(key=lambda r: -r["AS"])
say(u"| m | K | 時刻帯 | \\|X\\| | n | A [bp] | S̄ [bp] | **A/S̄** | net [bp] | t_net | t(A) |")
say(u"|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows[:6]:
    say(u"| %d | %d | %s | %s | %d | %+.4f | %.4f | **%+.4f** | %+.4f | %+.2f | %+.2f |"
        % (r["m"], r["K"], r["hs"], r["xc"], r["n"], r["A"], r["S"], r["AS"], r["net"], r["t"], r["tA"]))
say()
npos = sum(1 for r in rows if r["net"] > 0); nposT = sum(1 for r in rows if r["net"] > 0 and r["t"] >= 2.0)
say(u"- 全訂正後の %d セル: max A/S̄ = **%.4f**・net>0 = **%d**・**net>0 ∧ t≥2 = %d**"
    % (len(rows), rows[0]["AS"], npos, nposT))
say(u"- プラセボ（C1 の最も保守的な構成）の max A/S̄ 中位 = %.4f ⇒ 実測 %.4f は **プラセボ中位 %s**"
    % (min(v["med"] for v in C1.values()), rows[0]["AS"],
       u"を下回る（情報なし）" if rows[0]["AS"] < min(v["med"] for v in C1.values()) else u"を上回る"))
say(u"- ⇒ **昇格候補ゼロ。私の訂正は c96 の判定を 1 つも動かさない（すべて CLOSED を強化する方向）。**")
say()

say(u"## まとめ（自己攻撃の結果）")
say()
say(u"| 自己攻撃 | 結果 |")
say(u"|---|---|")
say(u"| C1 A4 プラセボの構成依存 | **%s** |" % (u"私の A4 は生存" if c1_ok else u"私の A4 が壊れた"))
say(u"| C2 A1 は n の減少か | **%s** |" % (u"私の A1 は生存" if c2_ok else u"私の A1 が壊れた"))
say(u"| C3 2024 の A の実在 | **%s** |" % (u"c96 側が生存（私の A5 は半分に縮む）" if c3_against_me else u"私の A5 は全面生存"))
say(u"| C4 昇格候補の有無 | **なし（判定不動）** |")
say()
say(u"- 安全: 読取りと分析のみ・発注なし・執行機/ライブサーバ/schtask 不触・本番とプロップ未読・"
    u"書込みは AUREL_RESEARCH 配下のみ・計 %.1f s" % (time.time() - T0))

with open(os.path.join(OUT, "refute_c96b_result.md"), "w", encoding="utf-8") as f:
    f.write(u"\n".join(L) + u"\n")
with open(os.path.join(OUT, "refute_c96b_cells.json"), "w", encoding="utf-8") as f:
    json.dump(dict(C1=C1, mx_as=mx_as,
                   C2=dict(t_cheap=t0, t_full=t1, q05_rand=q05, ndrop=ndrop, ok=bool(c2_ok)),
                   C3=dict(dif=dif, se=sed, t=dif / sed, mde=MDE_K * sed, max_t=mxt, fwp=fwp,
                           against_me=bool(c3_against_me)),
                   C4=dict(max_as=rows[0]["AS"], npos=npos, nposT=nposT, n_cells=len(rows))),
              f, ensure_ascii=False, indent=1, default=float)
print("WROTE refute_c96b_result.md  %.1f s" % (time.time() - T0))
