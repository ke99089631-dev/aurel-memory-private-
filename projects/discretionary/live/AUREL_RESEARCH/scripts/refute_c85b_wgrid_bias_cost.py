# -*- coding: utf-8 -*-
"""
refute_c85b — 反証レーン / 標的 = refute_c85a で**生き残った集約統計**
AUREL 反証レーン 2026-12-04 / 補遺 C

===============================================================================
前走（refute_c85a）で確定したこと
===============================================================================
- T1「異質性 Q 5.45 p 0.020」= **broken**（正しい χ²₃ 裾 = 0.141・比 7.24×）。
- T2「レジーム条件つき」= **broken**（異質性は有意でない。さらに因果幅では
  暦 4 分割の Q p 0.750・符号 4/4 ＝ むしろ **均質**）。
- T3「S4 z +2.56」/ T4「S1・S4 の 2 期間で同符号」= **broken（幅の先読み依存）**。
  因果 trailing σ₁ に替えると S1 +0.0488→**−0.0068**、S2 −0.0141→**+0.0745**、
  S4 +0.0828→**+0.0723（z +1.37）** ＝ c85 のレジーム対応（melt-up で正・レンジで 0）が**反転**。
- しかし **集約は壊れなかった**: 因果版の全標本 m1 = +0.0355（t +1.95・厳密 z **+2.00**）。
  プール z +1.95 と全標本 z +2.00 の差 0.05 ⇒ 「4 期間の表」は 1 個の数字の言い換え（A3 成立）。

⇒ 本走の標的は c85 の文言ではなく、**私が壊せなかった残骸**:
T6: 「金 M5・w = 24.1σ₁ の barrier 系列には全標本 z ≈ +2.0 の 1 次系列依存がある」

===============================================================================
私の攻撃仮説（事前固定・走る前に書いた）
===============================================================================
B1（格子の最大値）: w/σ₁ = 24.1 は「固定 34 USD の外窓」から来た**選ばれた 1 点**。
    無次元格子 {6,9,12,18,24.1,32,48,64} で測れば、24.1 が孤立した最大値なら選択。
B2（★本命・slow bias）: m1 = E[y_k·y_{k-1}] は、賭けが条件つき独立でも
    **方向バイアス s_t が時間変動するだけで機械的に正になる**（m1 → E[s_t²] = Var(s_t) + s̄²）。
    シフト帰無は s̄²（定数部分）しか引かない（＝ c83 の D 則は定数バイアス版）。
    自己汚染のない推定量 ŝ_past(k)·ŝ_future(k)（k, k-1 を両窓から除外）で E[s_t²] を測り、
    さらに y_k を [ŝ_past(k), y_{k-1}] に回帰して **y_{k-1} の係数が残るか**を見る。
B3（既知の冗長）: barrier 幾何は何も足していない。同一地平（h = E[T] 本）の
    **naked な符号自己相関**が同じ z を出すなら、これは c78-c83 で較正後 SIGNAL 0/32 だった
    naked 族の再発見であり、新しい現象ではない。
B4（コスト）: 門×4 ＋ 逆指値の最悪スリッページでも net は残る＝ **この軸では壊れない**（私の負け）。
B5（多重検定）: barrier 族のレーン全体の勘定（c84 の 63 セル + c85 の 50 + c85c の 4 + 本走の格子）
    に BH q=0.10 を当てると、最良の名目 p でも棄却されない。

===============================================================================
予測（実測前に固定・P1..P6）
===============================================================================
P1: 全標本 z は w/σ₁ について**滑らかで片側**（w/σ₁ ≥ 12 で正）。
    24.1 の z は格子最大値の **0.5 以内**。孤立した最大値（隣接 2 点が |z| < 1.0）なら B1 成立。
P2: ★ブロック尺度 B = 25 賭け（≈1〜2 か月）の E[s_t²] は m1_obs の **≥ 50%** を占める。
    ⇒ B2 成立 ＝「1 次系列依存」ではなく「ゆっくりした方向バイアスの分散」。
    ≤ 20% なら B2 失敗（隣接固有の情報・survived）。
P3: y_k を [ŝ_past, y_{k-1}] に回帰すると y_{k-1} の t は **1.0 を割る**（ŝ_past が吸収）。
P4: naked 符号自己相関（h = E[T]・非重複）の z は barrier の z の **±0.7 以内**。
P5: 門×4 ＋ 最悪スリッページでも S4 相当（近年）の net > **0.04R** ⇒ B4 成立（コストは束縛でない）。
P6: BH q=0.10・族サイズ ≥ 100 で棄却 **0 本**。

===============================================================================
判定規則（事前固定）
===============================================================================
T6 → P2 かつ P3 成立で **broken（＝ slow bias の分散を系列依存と読んでいた）**。
     P2 失敗かつ P4 失敗（naked と違う）なら **survived（barrier 固有の隣接情報）**。
     その間は inconclusive。
いずれの場合も昇格候補を作らない。優位の主張ゼロ。

===============================================================================
安全
===============================================================================
読取りと分析のみ。発注なし。執行機/ライブサーバ(8793)/schtask に触れない。
本番ファイルとプロップを読まない。秘密を読まず出力しない。
書込は AUREL_RESEARCH/{scripts,data} のみ。既存キャッシュのみ・新規 scan なし。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import erfc, sqrt
from scipy.stats import chi2 as _chi2

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c85b_wgrid_bias_cost.md")
C_FIX = 0.16; HMAX = 1440; NTRAIL = 2016
GRID = [6.0, 9.0, 12.0, 18.0, 24.1, 32.0, 48.0, 64.0]
RNG = np.random.default_rng(85201)

L = []
def say(s=""):
    print(s, flush=True); L.append(s)
def epoch(y,m,d): return int(datetime(y,m,d,tzinfo=timezone.utc).timestamp())
SUBS_CAL = [("C1 2010-2013", epoch(2010,1,1), epoch(2014,1,1)),
            ("C2 2014-2017", epoch(2014,1,1), epoch(2018,1,1)),
            ("C3 2018-2021", epoch(2018,1,1), epoch(2022,1,1)),
            ("C4 2022-26H1", epoch(2022,1,1), epoch(2026,7,1))]

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high","low","close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, HI, LO, CL = ts_all[idx], hi[idx], lo[idx], cl[idx]
assert len(idx) == 1165690
N = len(CL)
adiff = np.abs(np.diff(CL)); cs = np.concatenate([[0.0], np.cumsum(adiff)])
S1T = np.full(N, np.nan)
_ii = np.arange(NTRAIL, N); S1T[_ii] = (cs[_ii]-cs[_ii-NTRAIL])/NTRAIL*1.2533

def chain_causal(target, hmax=HMAX, i0=NTRAIL):
    n=N; cap=n//2+8
    ent=np.empty(cap,dtype=np.int64); ext=np.empty(cap,dtype=np.int64)
    yy=np.empty(cap); kd=np.empty(cap,dtype=np.int8); ww=np.empty(cap); ov=np.empty(cap)
    k=0; i=i0; chunks=(16,64,256,1024)
    while i < n-1:
        s=S1T[i]
        if not np.isfinite(s) or s<=0.0: i+=1; continue
        w=target*s; P=CL[i]; up=P+w; dn=P-w; end=min(i+1+hmax,n)
        j=i+1; hit=-1; yv=0.0; kk=1; ci=0; o=0.0
        while j<end:
            step=chunks[min(ci,3)]; ci+=1; ke=min(j+step,end)
            bu=HI[j:ke]>=up; bl=LO[j:ke]<=dn; bb=bu|bl
            if bb.any():
                t=int(bb.argmax()); hit=j+t
                if bu[t] and bl[t]: yv=-1.0; kk=2; o=max(HI[hit]-up, dn-LO[hit])
                elif bu[t]: yv=1.0; o=HI[hit]-up
                else: yv=-1.0; o=dn-LO[hit]
                break
            j=ke
        if hit<0: hit=end-1; yv=(CL[hit]-P)/w; kk=0; o=0.0
        ent[k]=i; ext[k]=hit; yy[k]=yv; kd[k]=kk; ww[k]=w; ov[k]=max(o,0.0); k+=1
        i=hit
        if i>=n-1: break
    return ent[:k], ext[:k], yy[:k], kd[:k], ww[:k], ov[:k]

def se_day(x, day):
    u,inv=np.unique(day,return_inverse=True)
    s=np.bincount(inv,weights=x-x.mean(),minlength=len(u))
    return float(np.sqrt((s**2).sum())/len(x))

def exact_shift(y, lag=1, guard=2):
    K=len(y)
    f=np.fft.rfft(y,n=2*K); A=np.fft.irfft(f*np.conj(f),n=2*K)[:K]
    Ac=A.copy(); Ac[1:]=A[1:]+A[1:][::-1]; Ac=Ac/K
    o=np.arange(K); tau=(lag+o)%K
    G=(K*Ac[tau]-y[0]*y[(K-lag-o)%K])/(K-lag)
    m=(np.abs(o)>guard)&(np.abs(o-K)>guard)
    return float(G[m].mean()), float(G[m].std(ddof=1))
def p2(v): return erfc(abs(v)/sqrt(2.0))

say("# refute_c85b — 標的 = refute_c85a で壊せなかった集約統計（T6: 全標本 z ≈ +2.0）")
say("")
say("生成: %s ／ 事前固定は docstring（B1..B5・P1..P6・判定規則）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# =============================================================== P1 w grid
say("## P1 — 無次元幅の格子（因果 trailing σ₁・w/σ₁ を 8 点）")
say("")
say("| w/σ₁ | 賭け n | 平均 w USD | E[T] 本 | TIME 率 | tie 率 | m1 | se_日cl | t | 厳密 z | 名目 p(両側) | 暦4分割 符号 | Q の χ² p |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
GR = {}
for g in GRID:
    e,xt,y,kd,ww,ov = chain_causal(g)
    dv=TS[e]//86400; x=y[1:]*y[:-1]
    mu=float(x.mean()); sed=se_day(x,dv[1:]); c0,sd0=exact_shift(y,1,2)
    zz=(mu-c0)/sd0; hold=(xt-e).astype(float)
    # 暦 4 分割
    mus=[]; ses=[]
    for nm,a,b in SUBS_CAL:
        m=(TS[e]>=a)&(TS[e]<b)
        if m.sum()<40: continue
        v=y[m]; xx=v[1:]*v[:-1]
        mus.append(float(xx.mean())); ses.append(float(xx.std(ddof=1)/sqrt(len(xx))))
    mus=np.array(mus); ses=np.array(ses); wq=1.0/ses**2
    pmq=float((wq*mus).sum()/wq.sum()); Qq=float((wq*(mus-pmq)**2).sum())
    GR[g]=dict(n=len(y),m=mu,se=sed,t=mu/sed,z=zz,p=p2(zz),y=y,ent=e,ext=xt,
               kd=kd,w=ww,ovr=ov,npos=int((mus>0).sum()),k=len(mus),
               Qp=float(_chi2.sf(Qq,len(mus)-1)),ET=float(hold.mean()))
    say("| %.1f | %d | %.2f | %.1f | %.1f%% | %.2f%% | %+.5f | %.5f | %+.2f | **%+.2f** | %.4f | %d/%d | %.3f |"
        % (g, len(y), float(ww.mean()), float(hold.mean()), 100*float((kd==0).mean()),
           100*float((kd==2).mean()), mu, sed, mu/sed, zz, p2(zz),
           int((mus>0).sum()), len(mus), float(_chi2.sf(Qq,len(mus)-1))))
say("")
zs = np.array([GR[g]["z"] for g in GRID])
imax = int(np.argmax(zs)); i241 = GRID.index(24.1)
nb = [GRID[i] for i in (i241-1, i241+1) if 0 <= i < len(GRID)]
nbz = [GR[GRID[i]]["z"] for i in (i241-1, i241+1) if 0 <= i < len(GRID)]
say("- 最大 z は w/σ₁ = **%.1f**（z %+.2f）／24.1 の z %+.2f ＝ 最大値との差 **%.2f**"
    % (GRID[imax], zs[imax], GR[24.1]["z"], zs[imax]-GR[24.1]["z"]))
say("- 24.1 の隣接 2 点（%s）の z = %s ⇒ 孤立した最大値か: **%s**"
    % (nb, ["%+.2f" % v for v in nbz],
       "YES（B1 成立）" if all(abs(v)<1.0 for v in nbz) else "NO（滑らか・B1 失敗）"))
say("- **P1 判定**: %s"
    % ("24.1 は格子最大値の 0.5 以内＝選択ではない" if zs[imax]-GR[24.1]["z"] <= 0.5
       else "24.1 は最大値から %.2f 離れている" % (zs[imax]-GR[24.1]["z"])))
say("")

# =============================================================== P2 slow bias
say("## P2 ★本命 — m1 は「隣接の情報」か「ゆっくりした方向バイアス s_t の分散」か")
say("")
say("推定量（自己汚染なし）: 各 k について ŝ_past(k) = mean(y[k-1-B : k-1])、")
say("ŝ_fut(k) = mean(y[k+1 : k+1+B]) ＝ **y_k と y_{k-1} を両窓から除外**。")
say("2 窓の推定誤差は独立なので E[ŝ_past·ŝ_fut] = E[s_t²] の**不偏**推定（1/B バイアスなし）。")
say("帰無（定数バイアス）は s̄²。差 E[s_t²] − s̄² = **Var(s_t)** ＝ バイアスの時間変動ぶん。")
say("")
def bias_component(y, B):
    K=len(y); cum=np.concatenate([[0.0], np.cumsum(y)])
    ks=np.arange(1, K)                       # ペア (k-1, k)
    a0=ks-1-B; a1=ks-1                       # past 窓 [k-1-B, k-1)
    b0=ks+1; b1=ks+1+B                       # fut 窓 [k+1, k+1+B)
    ok=(a0>=0)&(b1<=K)
    ks=ks[ok]; a0=a0[ok]; a1=a1[ok]; b0=b0[ok]; b1=b1[ok]
    sp=(cum[a1]-cum[a0])/B; sf=(cum[b1]-cum[b0])/B
    prod=sp*sf
    return float(prod.mean()), float(prod.std(ddof=1)/sqrt(len(prod))), len(prod), sp, sf, ks
say("| 対象 | B（賭け） | B の時間尺度 | E[s_t²] 推定 | ±se | m1_obs | s̄² | Var(s_t) | **E[s²]/m1_obs** |")
say("|---|---|---|---|---|---|---|---|---|")
MAIN = GR[24.1]
y24 = MAIN["y"]; sb24 = float(y24.mean()); m1o = MAIN["m"]
ETd = MAIN["ET"]*5.0/60.0/24.0
BIAS = {}
for B in (5, 10, 25, 50, 100, 250, 500):
    v, se_, nn, sp, sf, ks = bias_component(y24, B)
    BIAS[B] = (v, se_, sp, sf, ks)
    say("| w/σ₁=24.1 | %d | %.0f 日 | %+.5f | %.5f | %+.5f | %+.6f | %+.5f | **%.2f** |"
        % (B, B*ETd, v, se_, m1o, sb24**2, v-sb24**2, v/m1o if m1o != 0 else float('nan')))
say("")
r25 = BIAS[25][0]/m1o
say("- **P2 判定**: B=25（≈%.0f 日）の E[s²]/m1_obs = **%.2f** → 事前閾 ≥0.50 なら B2 成立・≤0.20 なら失敗 ⇒ **%s**"
    % (25*ETd, r25, "B2 成立（slow bias）" if r25>=0.50 else ("B2 失敗（隣接固有）" if r25<=0.20 else "inconclusive")))
say("")

# =============================================================== P3 regression
say("### P3 — y_k を [ŝ_past(k), y_{k-1}] に回帰（隣接項は trailing バイアスに吸収されるか）")
say("")
say("| B | n | β(ŝ_past) | t | β(y_{k-1}) | **t** | 単回帰 β(y_{k-1}) の t |")
say("|---|---|---|---|---|---|---|")
for B in (10, 25, 50, 100, 250):
    cum=np.concatenate([[0.0], np.cumsum(y24)])
    K=len(y24); ks=np.arange(1,K)
    a0=ks-1-B; a1=ks-1
    ok=a0>=0
    ks=ks[ok]; a0=a0[ok]; a1=a1[ok]
    sp=(cum[a1]-cum[a0])/B                  # 厳密に過去（k-1 を含まない）＝実装可能
    yk=y24[ks]; ykm=y24[ks-1]
    X=np.column_stack([np.ones(len(ks)), sp, ykm])
    beta,*_=np.linalg.lstsq(X,yk,rcond=None)
    res=yk-X@beta
    XtXi=np.linalg.inv(X.T@X)
    # HC0
    S=(X*res[:,None]).T@(X*res[:,None])
    cov=XtXi@S@XtXi; sd=np.sqrt(np.diag(cov))
    X1=np.column_stack([np.ones(len(ks)), ykm])
    b1,*_=np.linalg.lstsq(X1,yk,rcond=None)
    r1=yk-X1@b1; X1i=np.linalg.inv(X1.T@X1)
    S1_=(X1*r1[:,None]).T@(X1*r1[:,None]); c1=X1i@S1_@X1i
    say("| %d | %d | %+.4f | %+.2f | %+.5f | **%+.2f** | %+.2f |"
        % (B, len(ks), beta[1], beta[1]/sd[1], beta[2], beta[2]/sd[2],
           b1[1]/sqrt(c1[1,1])))
say("")

# =============================================================== P4 naked
say("## P4 — barrier 幾何は何か足しているか（同一地平の naked 符号自己相関）")
say("")
say("| 対象 | h 本 | ブロック n | m1 | t | 厳密 z | barrier の z（同地平） |")
say("|---|---|---|---|---|---|---|")
for g in (12.0, 24.1, 48.0):
    h = int(round(GR[g]["ET"]))
    nb_ = (N-1)//h
    r = CL[h::h][:nb_] - CL[0:h*nb_:h][:nb_]
    yn = np.sign(r); yn[yn==0.0] = -1.0
    xx = yn[1:]*yn[:-1]
    ts_b = TS[0:h*nb_:h][:nb_]
    mu=float(xx.mean()); sed=se_day(xx, (ts_b//86400)[1:])
    c0,sd0=exact_shift(yn,1,2)
    say("| naked h=E[T](w/σ₁=%.1f) | %d | %d | %+.5f | %+.2f | **%+.2f** | %+.2f |"
        % (g, h, nb_, mu, mu/sed, (mu-c0)/sd0, GR[g]["z"]))
say("")
say("naked の方も **E[s_t²] 分解**にかける（barrier だけの性質かを見る）:")
say("")
h = int(round(MAIN["ET"])); nb_=(N-1)//h
r = CL[h::h][:nb_] - CL[0:h*nb_:h][:nb_]
yn = np.sign(r); yn[yn==0.0]=-1.0
m1n = float((yn[1:]*yn[:-1]).mean())
say("| 対象 | B | E[s²] | m1_obs | E[s²]/m1_obs |")
say("|---|---|---|---|---|")
for B in (10, 25, 50, 100):
    v,se_,nn,_,_,_ = bias_component(yn, B)
    say("| naked h=%d | %d | %+.5f | %+.5f | %.2f |" % (h, B, v, m1n, v/m1n if m1n!=0 else float('nan')))
say("")

# =============================================================== P5 cost
say("## P5 — コスト（門×1/2/4 ＋ 逆指値の最悪スリッページ）")
say("")
say("モデル: 勝ち = 指値で +w に約定（スリッページ 0）／負け = 逆指値で **−(w + ovr)** に約定。")
say("ovr = 決着足で水準を踏み越えた最大幅（HI−up または dn−LO）＝ 足内の最悪値。")
say("")
say("| 窓 | n | 平均 w USD | 平均 ovr USD | ovr/w | m1 | 門×1 net | 門×2 net | 門×4 net | 門×4+最悪slip net | 賭け/年 | R/年 |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
e=MAIN["ent"]; ww=MAIN["w"]; ov=MAIN["ovr"]; yv=MAIN["y"]; kdv=MAIN["kd"]
for lab,a,b in (("全期間 2010-26H1", epoch(2010,1,1), epoch(2026,7,1)),
                ("C4 2022-26H1", epoch(2022,1,1), epoch(2026,7,1)),
                ("S4 2023Q4-26H1", epoch(2023,10,1), epoch(2026,7,1))):
    m=(TS[e]>=a)&(TS[e]<b)
    if m.sum()<40: continue
    v=yv[m]; wm=ww[m]; om=ov[m]
    x=v[1:]*v[:-1]; mu=float(x.mean())
    gate=float((C_FIX/wm).mean())
    pl=float(((1.0-x)/2.0*(om/wm)[1:]).mean())   # 負け側だけ ovr/w を払う
    yr=(b-a)/(365.25*86400); nn=int(m.sum())
    say("| %s | %d | %.2f | %.3f | %.4f | %+.5f | %+.5f | %+.5f | %+.5f | **%+.5f** | %.0f | %+.1f |"
        % (lab, nn, float(wm.mean()), float(om.mean()), float((om/wm).mean()), mu,
           mu-gate, mu-2*gate, mu-4*gate, mu-4*gate-pl, nn/yr, (mu-4*gate-pl)*nn/yr))
say("")

# =============================================================== P6 BH
say("## P6 — 族の勘定と BH（barrier 族・レーン全体）")
say("")
ps = sorted([GR[g]["p"] for g in GRID])
say("本走の格子 8 セルの名目 p（両側・昇順）: %s" % ", ".join("%.4f" % p for p in ps))
for M in (8, 50, 120, 200):
    rej=0
    for i,p in enumerate(ps,1):
        if p <= 0.10*i/M: rej=i
    say("- 族サイズ M = %d（%s）→ BH q=0.10 の棄却 **%d 本**（最小 p %.4f vs 閾 %.5f）"
        % (M, {8:"本走のみ",50:"c85 の 50 セル",120:"c84 63 + c85 50 + c85c 4",
               200:"barrier 族 + naked 族の既報"}[M], rej, ps[0], 0.10*1/M))
say("")

# =============================================================== P7 HAC / block bootstrap
say("## P7（追加・走行後に設計／探索的と明示）— 誤差棒: x_k は y_k を隣と共有する")
say("")
say("x_k = y_k·y_{k-1} は x_{k+1} と y_k を**共有**するので、")
say("帰無では cov(x_k,x_{k+1}) = γ_y(2) − m1²。lag2 以降に構造があれば se_日cl は楽観。")
say("（c83 A4 の区別に従い、**検定**にはシフト帰無 sd を、**区間/確証可能性**には HAC/ブロックを使う）")
say("")
for g in (18.0, 24.1, 32.0, 48.0):
    y_ = GR[g]["y"]; x_ = y_[1:]*y_[:-1]; n_ = len(x_)
    mu = float(x_.mean()); xc = x_-mu
    gam = [float((xc[:n_-l]*xc[l:]).mean()) for l in range(0, 13)]
    lagac = [float((y_[:len(y_)-l]*y_[l:]).mean()) for l in range(1, 6)]
    say("- **w/σ₁ = %.1f**: m1 %+.5f ／ y の自己相関 γ(1..5) = %s"
        % (g, mu, ", ".join("%+.4f" % v for v in lagac)))
    row = []
    for Bw in (1, 5, 10, 25, 50):
        if Bw == 1:
            v = gam[0]/n_
        else:
            v = gam[0]/n_ + 2.0/n_*sum((1.0-l/Bw)*gam[l] for l in range(1, min(Bw, 13)))
        se_ = sqrt(max(v, 1e-18))
        row.append("NW(%d) se %.5f → t %+.2f" % (Bw, se_, mu/se_))
    say("  - %s" % " ／ ".join(row))
    # ブロック bootstrap（賭け単位・移動ブロック）
    for Bb in (10, 50):
        nb2 = int(np.ceil(n_/Bb)); draws = 1000
        st = RNG.integers(0, n_-Bb, size=(draws, nb2))
        off = np.arange(Bb)
        bs = np.empty(draws)
        for q in range(draws):
            ii = (st[q][:,None]+off[None,:]).ravel()[:n_]
            bs[q] = x_[ii].mean()
        say("  - ブロック bootstrap(B=%d・1000 draw) se %.5f → t %+.2f"
            % (Bb, float(bs.std(ddof=1)), mu/float(bs.std(ddof=1))))
say("")

# =============================================================== P8 confirmability
say("## P8（追加）— 確証可能性: この効果を z=3 まで持っていくのに何年必要か")
say("")
say("| w/σ₁ | n | 年数(データ) | m1 | 厳密 z | 同一レートで z=3 に必要な年数 | p_same = (1+m1)/2 | 二項 ±1se |")
say("|---|---|---|---|---|---|---|---|")
YRS = (TS[-1]-TS[0])/(365.25*86400)
for g in GRID:
    d_=GR[g]; zz=d_["z"]
    if zz<=0:
        say("| %.1f | %d | %.1f | %+.5f | %+.2f | — (符号が負) | %.4f | %.4f |"
            % (g,d_["n"],YRS,d_["m"],zz,(1+d_["m"])/2, 0.5/sqrt(d_["n"]))); continue
    need = YRS*(3.0/zz)**2
    say("| %.1f | %d | %.1f | %+.5f | %+.2f | **%.0f 年** | %.4f | %.4f |"
        % (g,d_["n"],YRS,d_["m"],zz,need,(1+d_["m"])/2, 0.5/sqrt(d_["n"])))
say("")
say("経過 %.1f s" % (time.time()-T0))
with open(OUT,"w",encoding="utf-8") as f:
    f.write("\n".join(L)+"\n")
print("\nWROTE %s" % OUT)
