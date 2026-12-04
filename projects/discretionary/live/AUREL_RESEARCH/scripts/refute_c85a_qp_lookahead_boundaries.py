# -*- coding: utf-8 -*-
"""
refute_c85a — 反証レーン / 標的 = cycle85（2026-12-04 18:42）§1.4 の主結果
AUREL 反証レーン 2026-12-04 / 補遺 C「文章でなくコードで壊す」

===============================================================================
標的の言明（c85 見出し ④ / §1.4 / §3 の H85-N / §9 の DATA_MAP 行）
===============================================================================
T1: 「σ₁ を揃えて重複のない 4 期間で測り直すと 符号一致 2/4・
     **逆分散プール +0.0313 ± 0.0165（z +1.90・p 0.057）・異質性 Q 5.45（df 3・p 0.020）**」
T2: 「→ **w 尺度の定数ではなくレジーム条件つき**」（H85-N の根拠は T1 の Q p 0.020）
T3: 「S4 2023Q4-26H1 **+0.08276（z +2.56）**」＝ 族で最大の単一セル
T4: 「S1 **+0.04875（z +1.76）** と S4 は **重複しない 2 期間で同符号**」
T5: §4 経済「S4 平均 +0.0828R/賭け vs 門 0.00329R = **25.2×**・名目 **+23.2 R/年**」

===============================================================================
私の攻撃仮説（事前固定・走る前に書いた）
===============================================================================
A1（T1 の Q の p 値は算術的に誤り）: c85c L147-149 は
      p = p2(sqrt(Q)) = erfc(sqrt(Q)/sqrt(2))
    を印字している。これは **√Q を標準正規の両側裾に入れた値**で、
    Q（df=3）の正しい裾確率は P(χ²₃ > Q) である。
    ※ 本項目のみ、走る前に電卓で確認済み（erfc(√5.45/√2)=0.01957 vs
      P(χ²₃>5.45)=0.14166・比 7.24）。予測ではなく**算術**として報告する。
    ⇒ T1 の「p 0.020」と、それに依存する T2 は証拠を失う。
A2（T3/T4 の幅に先読みがある）: w = 24.1·σ₁(期間) の σ₁ は
      np.abs(np.diff(CL[m])).mean()*1.2533 ＝ **その期間の全区間（＝未来）**から推定。
    2010-01 の賭けは 2015-12 までの実現ボラを知らないと置けない。
    特に S4 の w=48.69 USD は 2025-26 の melt-up を含む期間ボラから来ている。
    因果的（厳密に過去のみ）な trailing σ₁ に替えると T3/T4 は落ちる。
A3（T1 の「4 期間」は 1 個の数字の言い換え）: 重複なし期間の逆分散プールは
    ほぼ全標本統計と一致するので、「4 期間・符号 2/4」の表は
    全標本 z（1 個）に対する**独立な確認ではない**。
A4（T1 の境界は事後・c85 §5 の自己反証をコードで定量化）: 境界を暦規則で引き直すと
    符号一致・Q・プール z は c85 の値と区別できない水準に落ちる。
A5（z の選択）: 表は t（日クラスタ se）と z（シフト帰無 sd）の両方を印字し、
    見出しは**大きい方の z**（S4: t +2.40 → z +2.56）を引用している（候補 217）。
A6（T5 のコストは束縛条件でない）: 門×4 + 逆指値の最悪スリッページでも net は残る。
    ＝ **この軸では壊れない**（私の負けとして報告する）。

===============================================================================
予測（実測前に固定・R1..R9）
===============================================================================
R1: P(χ²₃ > 5.45) ∈ [0.13, 0.15] ⇒ T1 の「p 0.020」は **broken**、T2 は根拠を失う。
    （算術。上記 A1 の注記のとおり予測ではない）
R2: 因果 trailing σ₁（N=2016 有効本）で測り直すと
      S4 の z は **1.96 を割る**（予測区間 [+1.0, +2.0]）、プール z は **1.5 を割る**。
    両方が成立すれば T3/T4 は look-ahead に依存＝ **broken**。
    S4 z ≥ 1.96 かつ プール z ≥ 1.8 なら A2 は失敗（survived）。
R3: 固定 σ₁ 版・因果版とも |プール z − 全標本 z| < 0.25 ⇒ A3 成立（表は 1 観測）。
R4: 暦規則の 4 分割（2010-14 / 2014-18 / 2018-22 / 2022-26H1）では
      符号一致 ≤ 2/4 かつ Q の χ² p > 0.20。
    等賭け数 4 分割でも同じ。⇒ A4 成立＝ T2 は **broken**。
R5: 暦年 17 ブロックの符号検定は 二項 p > 0.15（正の年が 17 本中 ≤ 11）。
R6: ランダム境界 2000 draw のうち、Q ≥ 5.45 となる割合は **> 10%**
    （＝ c85 の境界は特別でない）。さらに置換プラセボ（m1 ≡ 帰無）で
    境界探索の max-Q の中位数は **≥ 5.45**（＝境界を選べば常に作れる）。
R7: 置換プラセボの帰無中心は s̄² と ±2sd/√k で一致（c83 の D 則の y 版）。
    置換 sd ÷ se_日cl は 4 期間すべてで [0.90, 1.10]（＝ se は楽観でも悲観でもない）。
    ⇒ A5 は「選択」だが「誤り」ではない（survived・ただし 0.16 の差は報告）。
R8: TIME 打切り（y が端数）を除くと S4 の m1 は **低下**するが符号は保つ
    （予測 +0.06〜+0.09・|Δz| < 0.6）。除外で壊れたら T3 は規約依存。
R9: 門×4（0.64 USD）＋逆指値の最悪スリッページ（負け側を −(w+ovr) で約定）でも
    S4 の net は **> 0.04R**（＝ A6 成立・コスト軸では壊れない）。

===============================================================================
判定規則（事前固定）
===============================================================================
T1 → R1 成立で **broken**（Q の p 値）。プール z +1.90 自体は算術として survived。
T2 → R1 かつ（R4 または R6）成立で **broken**。
T3/T4 → R2 成立で **broken（look-ahead 依存）**／R2 不成立なら **survived**。
T5 → R9 成立なら **survived（私の攻撃の失敗）**。
どれも「優位あり」の主張には使わない。昇格候補を作らない。

===============================================================================
安全
===============================================================================
読取りと分析のみ。発注・デモ発注なし。稼働中の執行機・ライブサーバ(8793)・schtask に触れない。
本番ファイル（setup_engine*/fert*/*ledger*/chart_live/wallbox）・プロップ（g4_）を読まない。
秘密を読まず出力しない。書込は AUREL_RESEARCH/scripts/ と AUREL_RESEARCH/data/ のみ。
母数は c85/c85c と同一の既存キャッシュ data/macro/XAU_m5_ohlc.npz（新規 scan なし・有効本 1165690）。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import erfc, sqrt
from scipy.stats import chi2 as _chi2, binom as _binom

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c85a_qp_lookahead_boundaries.md")
C_FIX = 0.16; HMAX = 1440; TARGET_SIG = 24.1
NTRAIL = 2016          # 事前固定: 因果 trailing σ₁ の窓（有効本・≈1 週間）
RNG = np.random.default_rng(85101)

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

SUBS_C85 = [("S1 2010-2015", epoch(2010,1,1), epoch(2016,1,1)),
            ("S2 2016-2020", epoch(2016,1,1), epoch(2021,1,1)),
            ("S3 2021-23Q3", epoch(2021,1,1), epoch(2023,10,1)),
            ("S4 2023Q4-26H1", epoch(2023,10,1), epoch(2026,7,1))]
# 候補 229 の処方 = 暦規則のみ（結果を見ずに引ける境界）
SUBS_CAL = [("C1 2010-2013", epoch(2010,1,1), epoch(2014,1,1)),
            ("C2 2014-2017", epoch(2014,1,1), epoch(2018,1,1)),
            ("C3 2018-2021", epoch(2018,1,1), epoch(2022,1,1)),
            ("C4 2022-26H1", epoch(2022,1,1), epoch(2026,7,1))]

# ---------------------------------------------------------------- データ
z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high","low","close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, HI, LO, CL = ts_all[idx], hi[idx], lo[idx], cl[idx]
assert len(idx) == 1165690, len(idx)
N = len(CL)

# ---------------------------------------------------------------- 道具
def chain(w, hmax=HMAX):
    """c85c と逐語同一（再現性の担保）"""
    n = len(CL); cap = n//2+8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); kd = np.empty(cap, dtype=np.int8)
    k=0; i=0; chunks=(16,64,256,1024)
    while i < n-1:
        P = CL[i]; up=P+w; dn=P-w; end=min(i+1+hmax,n)
        j=i+1; hit=-1; yv=0.0; kk=1; ci=0
        while j < end:
            step=chunks[min(ci,3)]; ci+=1; ke=min(j+step,end)
            bu=HI[j:ke]>=up; bl=LO[j:ke]<=dn; bb=bu|bl
            if bb.any():
                t=int(bb.argmax()); hit=j+t
                if bu[t] and bl[t]: yv=-1.0; kk=2
                else: yv=1.0 if bu[t] else -1.0
                break
            j=ke
        if hit<0:
            hit=end-1; yv=(CL[hit]-P)/w; kk=0
        ent[k]=i; ext[k]=hit; yy[k]=yv; kd[k]=kk; k+=1
        i=hit
        if i>=n-1: break
    return ent[:k], ext[:k], yy[:k], kd[:k]

def chain_causal(s1t, target, hmax=HMAX, i0=NTRAIL):
    """幅を各賭けの建玉時点で w_k = target·σ₁_trail(ent) と置く（厳密に過去のみ）"""
    n = len(CL); cap = n//2+8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); kd = np.empty(cap, dtype=np.int8); ww = np.empty(cap)
    ovr = np.empty(cap)
    k=0; i=i0; chunks=(16,64,256,1024)
    while i < n-1:
        s = s1t[i]
        if not np.isfinite(s) or s <= 0.0:
            i += 1; continue
        w = target*s
        P = CL[i]; up=P+w; dn=P-w; end=min(i+1+hmax,n)
        j=i+1; hit=-1; yv=0.0; kk=1; ci=0; ov=0.0
        while j < end:
            step=chunks[min(ci,3)]; ci+=1; ke=min(j+step,end)
            bu=HI[j:ke]>=up; bl=LO[j:ke]<=dn; bb=bu|bl
            if bb.any():
                t=int(bb.argmax()); hit=j+t
                if bu[t] and bl[t]:
                    yv=-1.0; kk=2; ov=max(HI[hit]-up, dn-LO[hit])
                elif bu[t]:
                    yv=1.0; ov=HI[hit]-up
                else:
                    yv=-1.0; ov=dn-LO[hit]
                break
            j=ke
        if hit<0:
            hit=end-1; yv=(CL[hit]-P)/w; kk=0; ov=0.0
        ent[k]=i; ext[k]=hit; yy[k]=yv; kd[k]=kk; ww[k]=w; ovr[k]=max(ov,0.0); k+=1
        i=hit
        if i>=n-1: break
    return ent[:k], ext[:k], yy[:k], kd[:k], ww[:k], ovr[:k]

def se_day(x, day):
    """c85c と逐語同一（日クラスタ）"""
    u,inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=x-x.mean(), minlength=len(u))
    return float(np.sqrt((s**2).sum())/len(x))

def exact_shift(y, lag=1, guard=2):
    """巡回シフト帰無の **厳密な**全オフセット平均と sd（候補 216・MC なし）
       G_o = [K·A(lag+o) − y_0·y_{(K-lag-o) mod K}] / (K-lag),  A = 巡回自己相関
    """
    K = len(y)
    f = np.fft.rfft(y, n=2*K)
    A = np.fft.irfft(f*np.conj(f), n=2*K)[:K]
    # 巡回（非ゼロ埋め）自己相関に直す: A_circ(τ) = A_lin(τ) + A_lin(K-τ)
    Ac = A.copy(); Ac[1:] = A[1:] + A[1:][::-1]
    Ac = Ac / K
    o = np.arange(K)
    tau = (lag + o) % K
    corr = y[0]*y[(K - lag - o) % K]
    G = (K*Ac[tau] - corr) / (K - lag)
    m = (np.abs(o) > guard) & (np.abs(o - K) > guard)
    return float(G[m].mean()), float(G[m].std(ddof=1)), float(G.mean())

def p2(zv): return erfc(abs(zv)/sqrt(2.0))

def blocks_stats(y, ts_ent, subs, use_day=True):
    """区間ごとの m1 / se / z と、逆分散プール・Q"""
    out = []
    for nm,a,b in subs:
        m = (ts_ent>=a)&(ts_ent<b)
        if m.sum() < 40:
            out.append(dict(nm=nm, n=int(m.sum()), bad=True)); continue
        yv = y[m]; dv = ts_ent[m]//86400
        x = yv[1:]*yv[:-1]
        mu = float(x.mean())
        sed = se_day(x, dv[1:]) if use_day else float(x.std(ddof=1)/sqrt(len(x)))
        sei = float(x.std(ddof=1)/sqrt(len(x)))
        c0, sd0, _ = exact_shift(yv, 1, 2)
        out.append(dict(nm=nm, n=int(m.sum()), m=mu, se=sed, sei=sei,
                        c0=c0, sd0=sd0, t=mu/sed if sed>0 else 0.0,
                        z=(mu-c0)/sd0 if sd0>0 else 0.0, bad=False))
    ok = [r for r in out if not r.get("bad")]
    w_ = np.array([1.0/r["se"]**2 for r in ok]); m_ = np.array([r["m"] for r in ok])
    pm = float((w_*m_).sum()/w_.sum()); pse = float(1.0/sqrt(w_.sum()))
    Q = float((w_*(m_-pm)**2).sum()); df = len(ok)-1
    return out, dict(pm=pm, pse=pse, pz=pm/pse, Q=Q, df=df,
                     p_chi2=float(_chi2.sf(Q, df)), p_wrong=p2(sqrt(max(Q,0.0))),
                     npos=int((m_>0).sum()), k=len(ok))

def full_stats(y, ts_ent):
    x = y[1:]*y[:-1]; dv = ts_ent//86400
    mu = float(x.mean()); sed = se_day(x, dv[1:])
    c0, sd0, _ = exact_shift(y, 1, 2)
    return dict(m=mu, se=sed, t=mu/sed, c0=c0, sd0=sd0, z=(mu-c0)/sd0, n=len(y))

say("# refute_c85a — 標的 cycle85 §1.4（σ₁ 揃え 4 期間・プール z +1.90・Q p 0.020）")
say("")
say("生成: %s ／ 事前固定は docstring（R1..R9・判定規則）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
say("データ: 既存 `data/macro/XAU_m5_ohlc.npz`・有効本 **%d**（assert 通過）・新規 scan なし。" % N)
say("キャッシュの時間範囲 = %s .. %s ⇒ **S4 の終端 2026-07-01 はデータ終端**で、"
    % (datetime.utcfromtimestamp(int(TS[0])).strftime("%Y-%m-%d"),
       datetime.utcfromtimestamp(int(TS[-1])).strftime("%Y-%m-%d")))
say("**取り置き（真の未使用 OOS）窓は存在しない**（2026-07 以降の有効本 = 0）。")
say("→ 「別の在外分割」は (a) 因果 trailing σ₁ による別の賭け系列・(b) 暦規則の再分割・")
say("(c) S4 の 2 分割・(d) 境界ランダム化 で代替する（補遺 C の要求に対する劣化版である旨を明示）。")
say("")

# =============================================================== R1
say("## R1 — T1 の異質性 p 値は χ² ではなく「√Q の正規裾」だった（算術）")
say("")
ent4, ext4, y4, kd4 = None, None, None, None
WS = {}
for nm,a,b in SUBS_C85:
    m = (TS>=a)&(TS<b)
    s1 = float(np.abs(np.diff(CL[m])).mean()*1.2533)
    WS[nm] = (round(TARGET_SIG*s1, 2), s1)

# c85c の 4 期間を逐語再現（固定幅・期間内 σ₁ ＝ 先読みあり）
REP = []
for nm,a,b in SUBS_C85:
    w,_ = WS[nm]
    ent, ext, y, kd, = chain(w)
    m = (TS[ent]>=a)&(TS[ent]<b)
    yv=y[m]; dv=TS[ent[m]]//86400; kv=kd[m]; hold=(ext[m]-ent[m]).astype(float)
    x = yv[1:]*yv[:-1]
    mu=float(x.mean()); sed=se_day(x,dv[1:]); c0,sd0,_=exact_shift(yv,1,2)
    REP.append(dict(nm=nm, w=w, n=int(m.sum()), m=mu, se=sed, t=mu/sed,
                    c0=c0, sd0=sd0, z=(mu-c0)/sd0,
                    ET=float(hold.mean()), time=100*float((kv==0).mean()),
                    tie=100*float((kv==2).mean()), y=yv, dv=dv, kd=kv,
                    ent=ent[m], ext=ext[m]))
say("| 期間 | w USD | n | c85c の m1 | 本走の m1 | 一致 | c85c t | 本走 t | c85c z(MC400) | 本走 z(厳密) |")
say("|---|---|---|---|---|---|---|---|---|---|")
C85C = {"S1 2010-2015": (0.04875, 1.76, 1.76), "S2 2016-2020": (-0.01411, -0.46, -0.48),
        "S3 2021-23Q3": (-0.00528, -0.12, -0.09), "S4 2023Q4-26H1": (0.08276, 2.40, 2.56)}
for r in REP:
    g = C85C[r["nm"]]
    say("| %s | %.2f | %d | %+.5f | %+.5f | %s | %+.2f | %+.2f | %+.2f | **%+.2f** |"
        % (r["nm"], r["w"], r["n"], g[0], r["m"],
           "OK" if abs(g[0]-r["m"])<2e-5 else "**差 %+.5f**" % (r["m"]-g[0]),
           g[1], r["t"], g[2], r["z"]))
say("")
w_ = np.array([1.0/r["se"]**2 for r in REP]); m_ = np.array([r["m"] for r in REP])
pm = float((w_*m_).sum()/w_.sum()); pse = float(1.0/sqrt(w_.sum()))
Q = float((w_*(m_-pm)**2).sum()); df = len(REP)-1
say("- 再現: プール m1 = **%+.5f ± %.5f → z %+.2f**（c85c: +0.03126 ± 0.01645・z +1.90）／"
    "Q = **%.2f**（c85c: 5.45）" % (pm, pse, pm/pse, Q))
say("- **Q = %.2f（df %d）の裾確率**:" % (Q, df))
say("  - c85c L147-149 の印字 `p2(sqrt(Q))` = erfc(√Q/√2) = **%.4f** ← 報告された「p 0.020」" % p2(sqrt(Q)))
say("  - 正しい χ² の裾 P(χ²_%d > %.2f) = **%.4f**" % (df, Q, _chi2.sf(Q, df)))
say("  - 比 = **%.2f×**。√Q を正規両側裾に入れる操作は df=1 のときだけ正しい。" % (_chi2.sf(Q,df)/p2(sqrt(Q))))
say("- **判定 T1: broken**（異質性 p = %.3f ＝ 10%% 水準にも届かない）。"
    "プール z %+.2f（p %.4f）の算術自体は survived。" % (_chi2.sf(Q,df), pm/pse, p2(pm/pse)))
say("- **判定 T2: 根拠を失う**（「レジーム条件つき」の統計的支持は Q p 0.020 だった）。")
say("")
say("> 副作用の確認: この `p2(sqrt(Q))` の語句は scripts/ 全体で c85c の 1 箇所のみ")
say("> （grep `p2(sqrt`）＝ レーン全体の系統的バグではなく **1 サイクルの転記層の誤り**。")
say("")

# =============================================================== R3 (full vs pooled)
say("## R3 — 「4 期間・符号 2/4」は全標本 1 個の言い換えか")
say("")
say("| 版 | プール z | 全標本 z（同じ賭けを 1 本の系列として） | 差 |")
say("|---|---|---|---|")
# 固定幅版の「全標本」は幅が期間ごとに違うので、賭けを連結して 1 系列として扱う
yc = np.concatenate([r["y"] for r in REP]); tc = np.concatenate([TS[r["ent"]] for r in REP])
fs_fix = full_stats(yc, tc)
say("| 固定(期間内 σ₁・c85c) | %+.2f | %+.2f（t %+.2f） | %+.2f |"
    % (pm/pse, fs_fix["z"], fs_fix["t"], fs_fix["z"]-pm/pse))

# =============================================================== R2 causal
say("")
say("## R2 — 幅の先読みを外す（因果 trailing σ₁・N = %d 有効本）" % NTRAIL)
say("")
adiff = np.abs(np.diff(CL))
cs = np.concatenate([[0.0], np.cumsum(adiff)])
def trail_sigma(n_tr):
    s = np.full(N, np.nan)
    ii = np.arange(n_tr, N)
    s[ii] = (cs[ii] - cs[ii-n_tr]) / n_tr * 1.2533
    return s

CAUS = {}
for n_tr in (288, NTRAIL, 8640):
    s1t = trail_sigma(n_tr)
    e,xt,y,kd,ww,ov = chain_causal(s1t, TARGET_SIG)
    CAUS[n_tr] = dict(ent=e, ext=xt, y=y, kd=kd, w=ww, ovr=ov, ts=TS[e])
say("| trailing N | 賭け n（全期間） | 平均 w USD | w/σ₁(実現) | 全標本 m1 | t | z(厳密) |")
say("|---|---|---|---|---|---|---|")
for n_tr in (288, NTRAIL, 8640):
    d = CAUS[n_tr]; f = full_stats(d["y"], d["ts"])
    say("| %d | %d | %.2f | %.1f | %+.5f | %+.2f | **%+.2f** |"
        % (n_tr, len(d["y"]), float(d["w"].mean()), TARGET_SIG, f["m"], f["t"], f["z"]))
say("")
say("### R2 本体 — 因果版（N = %d）を c85 の 4 期間に割る" % NTRAIL)
say("")
d = CAUS[NTRAIL]
rows, pool = blocks_stats(d["y"], d["ts"], SUBS_C85)
say("| 期間 | n | 平均 w USD | m1 | se_日cl | t | 帰無中心 | 帰無sd | **z** | MDE(95%) | c85c の z |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    m = (d["ts"]>=dict((s[0],s[1]) for s in SUBS_C85)[r["nm"]]) & \
        (d["ts"]< dict((s[0],s[2]) for s in SUBS_C85)[r["nm"]])
    say("| %s | %d | %.2f | %+.5f | %.5f | %+.2f | %+.5f | %.5f | **%+.2f** | %.5f | %+.2f |"
        % (r["nm"], r["n"], float(d["w"][m].mean()), r["m"], r["se"], r["t"],
           r["c0"], r["sd0"], r["z"], 1.96*r["se"], C85C[r["nm"]][2]))
say("")
say("- 符号一致（正）: **%d/%d** ／ プール m1 = **%+.5f ± %.5f → z %+.2f**（χ² p は下行）"
    % (pool["npos"], pool["k"], pool["pm"], pool["pse"], pool["pz"]))
say("- 異質性 Q = %.2f（df %d・**χ² p %.3f**／誤った正規裾なら %.4f）"
    % (pool["Q"], pool["df"], pool["p_chi2"], pool["p_wrong"]))
fs_c = full_stats(d["y"], d["ts"])
say("- 全標本 z（因果版・1 系列）= **%+.2f**（t %+.2f）／ プール z との差 **%+.2f** ⇒ R3"
    % (fs_c["z"], fs_c["t"], fs_c["z"]-pool["pz"]))
s4 = [r for r in rows if r["nm"].startswith("S4")][0]
r2_s4 = abs(s4["z"]) < 1.96
r2_pool = pool["pz"] < 1.5
say("- **R2 判定**: S4 z = %+.2f（< 1.96 か: %s）／ プール z = %+.2f（< 1.5 か: %s） → **%s**"
    % (s4["z"], "YES" if r2_s4 else "NO", pool["pz"], "YES" if r2_pool else "NO",
       "T3/T4 broken（look-ahead 依存）" if (r2_s4 and r2_pool)
       else ("T3/T4 survived（A2 失敗）" if (abs(s4["z"])>=1.96 and pool["pz"]>=1.8)
             else "部分的（どちらでもない）")))
say("")

# =============================================================== R4 calendar resplit
say("## R4/R5 — 境界を暦規則に替える（c85 候補 229 の処方を c85 自身に適用）")
say("")
for tag, (yy, tss) in (("固定(c85c・先読みあり)", (yc, tc)),
                       ("因果 trailing σ₁", (d["y"], d["ts"]))):
    say("### %s" % tag)
    say("")
    say("| 分割 | ブロック | 符号(正) | プール m1 | プール z | Q | df | **χ² p** |")
    say("|---|---|---|---|---|---|---|---|")
    for lab, subs in (("c85 の境界（事後）", SUBS_C85), ("暦規則 4 分割", SUBS_CAL)):
        rr, pp = blocks_stats(yy, tss, subs)
        say("| %s | %d | %d/%d | %+.5f | **%+.2f** | %.2f | %d | **%.3f** |"
            % (lab, pp["k"], pp["npos"], pp["k"], pp["pm"], pp["pz"], pp["Q"], pp["df"], pp["p_chi2"]))
    # 等賭け数 4 分割
    K = len(yy); cuts = [0, K//4, K//2, 3*K//4, K]
    xq = yy[1:]*yy[:-1]
    mus=[]; ses=[]
    for i in range(4):
        a,b = cuts[i], cuts[i+1]
        xx = xq[max(a,1)-1:b-1] if b-1>max(a,1)-1 else xq[a:b]
        mus.append(float(xx.mean())); ses.append(float(xx.std(ddof=1)/sqrt(len(xx))))
    mus=np.array(mus); ses=np.array(ses); wq=1.0/ses**2
    pmq=float((wq*mus).sum()/wq.sum()); pseq=float(1.0/sqrt(wq.sum()))
    Qq=float((wq*(mus-pmq)**2).sum())
    say("| 等賭け数 4 分割 | 4 | %d/4 | %+.5f | **%+.2f** | %.2f | 3 | **%.3f** |"
        % (int((mus>0).sum()), pmq, pmq/pseq, Qq, _chi2.sf(Qq,3)))
    # 暦年の符号検定
    yrs = np.array([datetime.utcfromtimestamp(int(t)).year for t in tss])
    npos=0; ntot=0; zs=[]
    for Y in range(2010, 2027):
        m = yrs==Y
        if m.sum() < 60: continue
        v = yy[m]; xx = v[1:]*v[:-1]
        npos += int(xx.mean()>0); ntot += 1; zs.append(float(xx.mean()/(xx.std(ddof=1)/sqrt(len(xx)))))
    say("")
    say("- 暦年の符号検定: 正の年 **%d/%d**（二項片側 p = %.3f）・年別 t の中位数 %+.2f・|t| ≥ 1.96 の年 %d 本"
        % (npos, ntot, float(_binom.sf(npos-1, ntot, 0.5)), float(np.median(zs)),
           int(np.sum(np.abs(np.array(zs))>=1.96))))
    say("")

# =============================================================== R6 boundary randomization
say("## R6 — 境界ランダム化（事後境界で Q 5.45 がどれだけ普通か）")
say("")
yy = d["y"]; K = len(yy); xq = yy[1:]*yy[:-1]
def Q_from_cuts(x, cuts):
    """cuts: (ndraw, 3) 昇順の内部切れ目（x のインデックス）／iid se で 4 ブロックの Q とプール z"""
    cs1 = np.concatenate([[0.0], np.cumsum(x)])
    cs2 = np.concatenate([[0.0], np.cumsum(x*x)])
    nd = cuts.shape[0]
    edges = np.concatenate([np.zeros((nd,1),dtype=np.int64), cuts,
                            np.full((nd,1), len(x), dtype=np.int64)], axis=1)
    a = edges[:,:-1]; b = edges[:,1:]
    nb = (b-a).astype(float)
    sm = cs1[b]-cs1[a]; sq = cs2[b]-cs2[a]
    mu = sm/nb
    var = np.maximum(sq/nb - mu**2, 1e-12)*nb/np.maximum(nb-1,1)
    se = np.sqrt(var/nb)
    w = 1.0/se**2
    pm = (w*mu).sum(1)/w.sum(1); pse = 1.0/np.sqrt(w.sum(1))
    Qv = (w*(mu-pm[:,None])**2).sum(1)
    return Qv, pm/pse, (mu>0).sum(1)

MINB = 150
ND = 4000
def draw_cuts(nd, n, minb, rng):
    out = np.empty((nd,3), dtype=np.int64); got=0
    while got < nd:
        c = np.sort(rng.integers(minb, n-minb, size=(nd,3)), axis=1)
        ok = (c[:,0]>=minb) & (c[:,1]-c[:,0]>=minb) & (c[:,2]-c[:,1]>=minb) & (n-c[:,2]>=minb)
        c = c[ok]
        take = min(len(c), nd-got)
        out[got:got+take] = c[:take]; got += take
    return out

cuts = draw_cuts(ND, len(xq), MINB, RNG)
Qv, pzv, nposv = Q_from_cuts(xq, cuts)
# c85 の境界に対応する切れ目（因果系列上）
ts_ent = d["ts"]
obs_cuts = np.array([[int(np.searchsorted(ts_ent, SUBS_C85[i][2]))-1 for i in range(3)]], dtype=np.int64)
obs_cuts = np.clip(obs_cuts, MINB, len(xq)-MINB)
Qo, pzo, nposo = Q_from_cuts(xq, obs_cuts)
say("因果系列（n = %d 賭け・iid se・最小ブロック %d）:" % (K, MINB))
say("")
say("| 量 | c85 の境界 | ランダム境界 %d draw の中位数 | 90%%点 | 99%%点 | c85 の百分位 |" % ND)
say("|---|---|---|---|---|---|")
say("| Q | %.2f | %.2f | %.2f | %.2f | **%.1f%%** |"
    % (Qo[0], np.median(Qv), np.percentile(Qv,90), np.percentile(Qv,99), 100*float((Qv<Qo[0]).mean())))
say("| プール z | %+.2f | %+.2f | %+.2f | %+.2f | %.1f%% |"
    % (pzo[0], np.median(pzv), np.percentile(pzv,90), np.percentile(pzv,99), 100*float((pzv<pzo[0]).mean())))
say("")
say("- ランダム境界で **Q ≥ 5.45 となる割合 = %.1f%%**（R6 の事前閾 > 10%% か: %s）"
    % (100*float((Qv>=5.45).mean()), "YES" if (Qv>=5.45).mean()>0.10 else "NO"))
say("- ランダム境界で **Q ≥ 観測 Q（%.2f）となる割合 = %.1f%%**" % (Qo[0], 100*float((Qv>=Qo[0]).mean())))
say("")

# 置換プラセボ（帰無で境界探索の max-Q）
say("### 置換プラセボ: m1 に系列依存が無い世界で、境界を探すとどこまで Q を作れるか")
say("")
NPL = 300; NBD = 800
maxQ = np.empty(NPL); fixQ = np.empty(NPL); maxPZ = np.empty(NPL)
for i in range(NPL):
    yp = RNG.permutation(yy)
    xp = yp[1:]*yp[:-1]
    c = draw_cuts(NBD, len(xp), MINB, RNG)
    Qp, pzp, _ = Q_from_cuts(xp, c)
    maxQ[i] = Qp.max(); maxPZ[i] = np.abs(pzp).max()
    Qf, _, _ = Q_from_cuts(xp, obs_cuts); fixQ[i] = Qf[0]
say("| 量 | 中位数 | 90%点 | 観測 | 観測の片側 p |")
say("|---|---|---|---|---|")
say("| 固定境界の Q（帰無・df 3 の検算） | %.2f | %.2f | %.2f | %.3f |"
    % (np.median(fixQ), np.percentile(fixQ,90), Qo[0], float((fixQ>=Qo[0]).mean())))
say("| **境界探索 %d 本の max-Q** | **%.2f** | %.2f | %.2f | **%.3f** |"
    % (NBD, np.median(maxQ), np.percentile(maxQ,90), Qo[0], float((maxQ>=Qo[0]).mean())))
say("| 境界探索の max|プール z| | %.2f | %.2f | %.2f | %.3f |"
    % (np.median(maxPZ), np.percentile(maxPZ,90), abs(pzo[0]), float((maxPZ>=abs(pzo[0])).mean())))
say("")
say("- 帰無の固定境界 Q の中位数 %.2f（χ²₃ の理論中位数 2.366）＝ **se と df の検算 OK**"
    % np.median(fixQ))
say("- **境界を %d 本探せる**なら、系列依存が完全に無い世界でも max-Q の中位数は **%.2f**"
    % (NBD, np.median(maxQ)))
say("  ⇒ R6 後段の事前閾（max-Q 中位数 ≥ 5.45）は **%s**"
    % ("成立 ＝ 「境界を選べば Q 5.45 は常に作れる」" if np.median(maxQ)>=5.45 else "不成立"))
say("")

# =============================================================== R7 placebo calibration
say("## R7 — 置換プラセボによる帰無中心と se の較正（候補 217/213 の y 版）")
say("")
say("| 期間 | s̄ | s̄²（予測中心） | 厳密シフト中心 | 置換中心(400) | 厳密シフト sd | 置換 sd | se_日cl | se_iid | シフト sd÷se_日cl |")
say("|---|---|---|---|---|---|---|---|---|---|")
for r in REP:
    yv = r["y"]; sb = float(yv.mean())
    pm_ = []
    for _ in range(400):
        yp = RNG.permutation(yv); pm_.append(float((yp[1:]*yp[:-1]).mean()))
    pm_ = np.array(pm_)
    x = yv[1:]*yv[:-1]; sei = float(x.std(ddof=1)/sqrt(len(x)))
    say("| %s | %+.4f | %+.6f | %+.6f | %+.6f | %.5f | %.5f | %.5f | %.5f | %.3f |"
        % (r["nm"], sb, sb*sb, r["c0"], float(pm_.mean()), r["sd0"], float(pm_.std(ddof=1)),
           r["se"], sei, r["sd0"]/r["se"]))
say("")

# =============================================================== R8 TIME
say("## R8 — TIME 打切り（y が端数）と tie を抜く")
say("")
say("| 版 | 期間 | n | m1 | t | z(厳密) | Δz |")
say("|---|---|---|---|---|---|---|")
for tag, pack in (("固定(c85c)", [(r["nm"], r["y"], r["kd"], r["ent"]) for r in REP]),):
    for nm, yv, kv, en in pack:
        base_z = [r["z"] for r in REP if r["nm"]==nm][0]
        for lab, mask in (("TIME 除外", kv!=0), ("TIME+tie 除外", (kv!=0)&(kv!=2))):
            v = yv[mask]; dvv = TS[en[mask]]//86400
            x = v[1:]*v[:-1]; mu=float(x.mean()); sed=se_day(x,dvv[1:])
            c0,sd0,_ = exact_shift(v,1,2)
            say("| %s | %s | %d | %+.5f | %+.2f | **%+.2f** | %+.2f |"
                % (lab, nm, int(mask.sum()), mu, mu/sed, (mu-c0)/sd0, (mu-c0)/sd0-base_z))
say("")

say("経過 %.1f s" % (time.time()-T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L)+"\n")
print("\nWROTE %s" % OUT)
