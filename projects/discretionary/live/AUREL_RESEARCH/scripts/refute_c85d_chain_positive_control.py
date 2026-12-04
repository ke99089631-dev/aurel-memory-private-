# -*- coding: utf-8 -*-
"""
refute_c85d — 連鎖そのものの陽性対照 ＋ TIME 打切りの寄与
AUREL 反証レーン 2026-12-04 / 補遺 C

===============================================================================
なぜこれが残っている最重要の検定か
===============================================================================
refute_c85a/b で c85 の 4 つの言明は壊したが、**集約（全標本 m1 > 0・z ≈ +2.0）は壊せなかった**。
しかも refute_c85b P4 で、同一地平の **naked 符号自己相関は符号が逆**（h=391 で −1.63 vs barrier +2.00）。
「barrier 幾何だけが正を出す」なら、残る可能性は 2 つしかない:
  (i) レンジ/事象時間の標本抽出が、暦時間では見えない継続性を**本当に**見せている
  (ii) **連鎖の作り方そのものが m1 > 0 を作っている**（＝ 道具の人工物）
(ii) を潰していないのに (i) を語るのは禁止。よって**陽性対照**を走らせる。

===============================================================================
サロゲート（事前固定）
===============================================================================
X0「実データ」: 基準。
X1「増分の iid ブートストラップ」: Δclose を復元抽出で並べ替え（系列依存を完全に破壊・
    周辺分布=裾は保存）。ボラのクラスタリングも壊れる。
X2「増分の符号ランダム化」: Δ'_t = ε_t·Δ_t（ε = ±1 iid）。
    **|Δ| の時系列をそのまま保存** ＝ ボラのクラスタリングは完全に保存し、方向だけ無情報にする。
    ← これが本命。もし X2 で m1 > 0 が出るなら、m1 は
      「ボラのクラスタリング × バリア幾何 × trailing 幅」の機械項であり優位ではない。
ヒゲ: 各足の (HI−CL, CL−LO) を同じ足に付け直す（ε=−1 のときは上下を入れ替え）
    ＝ 足内レンジの周辺分布を保存。

===============================================================================
予測（走る前に固定）
===============================================================================
D1: X1 の m1 は 0 と区別できない（|平均 m1| < 2·sd/√draws、|平均 z| < 1.0）。
D2: ★X2 の m1 も 0 と区別できない。**もし X2 の平均 m1 が実データの 30% 以上なら
    T6 は broken（道具の人工物）。**
D3: TIME 打切りを除くと、w/σ₁ = 32 / 48 の z は **大きく下がる**（TIME 率 12%/40%）。
    48 の z が 1.96 を割れば「格子の最大値は打切りの産物」＝ P1 の読みを訂正する。
    24.1（TIME 3%）はほぼ不変（refute_c85a R8 と整合）。

判定: D2 が成立（X2 で m1 ≥ 0.30×実データ）→ **T6 broken**。
      D1・D2 がどちらも 0 → 連鎖は無偏で、T6 は金の経路の性質として survived（優位の主張はしない）。

安全: 読取り・分析のみ。発注なし。書込は AUREL_RESEARCH/{scripts,data} のみ。既存キャッシュのみ。
"""
import os, time
import numpy as np
from datetime import datetime
from math import sqrt, erfc

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c85d_chain_positive_control.md")
HMAX = 1440; NTRAIL = 2016
RNG = np.random.default_rng(85401)
L = []
def say(s=""):
    print(s, flush=True); L.append(s)

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high","low","close"))
keep = np.zeros(len(ts_all), bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, HI, LO, CL = ts_all[idx], hi[idx], lo[idx], cl[idx]
assert len(idx) == 1165690
N = len(CL)
DEL = np.diff(CL)                      # 増分（N-1）
UP_W = HI - CL                         # 上ヒゲ
DN_W = CL - LO                         # 下ヒゲ

def run_chain(cl_, hi_, lo_, target, hmax=HMAX):
    n = len(cl_)
    ad = np.abs(np.diff(cl_)); c2 = np.concatenate([[0.0], np.cumsum(ad)])
    s1 = np.full(n, np.nan); ii = np.arange(NTRAIL, n)
    s1[ii] = (c2[ii]-c2[ii-NTRAIL])/NTRAIL*1.2533
    cap = n//2+8
    yy = np.empty(cap); kd = np.empty(cap, np.int8)
    k=0; i=NTRAIL; ch=(16,64,256,1024)
    while i < n-1:
        s = s1[i]
        if not np.isfinite(s) or s <= 0.0: i+=1; continue
        w = target*s; P=cl_[i]; up=P+w; dn=P-w; end=min(i+1+hmax,n)
        j=i+1; hit=-1; yv=0.0; kk=1; ci=0
        while j<end:
            st=ch[min(ci,3)]; ci+=1; ke=min(j+st,end)
            bu=hi_[j:ke]>=up; bl=lo_[j:ke]<=dn; bb=bu|bl
            if bb.any():
                t=int(bb.argmax()); hit=j+t
                if bu[t] and bl[t]: yv=-1.0; kk=2
                else: yv=1.0 if bu[t] else -1.0
                break
            j=ke
        if hit<0: hit=end-1; yv=(cl_[hit]-P)/w; kk=0
        yy[k]=yv; kd[k]=kk; k+=1
        i=hit
        if i>=n-1: break
    return yy[:k], kd[:k]

def exact_shift(y, lag=1, guard=2):
    K=len(y)
    f=np.fft.rfft(y,n=2*K); A=np.fft.irfft(f*np.conj(f),n=2*K)[:K]
    Ac=A.copy(); Ac[1:]=A[1:]+A[1:][::-1]; Ac=Ac/K
    o=np.arange(K); tau=(lag+o)%K
    G=(K*Ac[tau]-y[0]*y[(K-lag-o)%K])/(K-lag)
    m=(np.abs(o)>guard)&(np.abs(o-K)>guard)
    return float(G[m].mean()), float(G[m].std(ddof=1))

def stat(y):
    x=y[1:]*y[:-1]; mu=float(x.mean())
    c0,sd0=exact_shift(y,1,2)
    return mu, (mu-c0)/sd0 if sd0>0 else 0.0, len(y)

def build_surrogate(kind):
    if kind == "X1":
        d = RNG.choice(DEL, size=len(DEL), replace=True)
        eps = RNG.choice(np.array([-1.0,1.0]), size=len(DEL))
    else:                                     # X2: 符号ランダム化（|Δ| の系列を保存）
        eps = RNG.choice(np.array([-1.0,1.0]), size=len(DEL))
        d = eps*DEL
    c = np.empty(N); c[0]=CL[0]; c[1:]=CL[0]+np.cumsum(d)
    e = np.concatenate([[1.0], eps])
    u = np.where(e>0, UP_W, DN_W); v = np.where(e>0, DN_W, UP_W)
    return c, c+np.maximum(u,0.0), c-np.maximum(v,0.0)

say("# refute_c85d — 連鎖の陽性対照（サロゲート）と TIME 打切りの寄与")
say("")
say("生成: %s ／ 事前固定は docstring（X0..X2・D1..D3・判定規則）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

TARGET = 24.1
m0, z0, n0 = stat(run_chain(CL, HI, LO, TARGET)[0])
say("## 基準（実データ X0・w/σ₁ = %.1f）: m1 = **%+.5f**（厳密 z %+.2f・n %d）" % (TARGET, m0, z0, n0))
say("")
say("## D1/D2 — サロゲート上で同じ連鎖を走らせる")
say("")
NDR = 30
say("| サロゲート | draw | 平均 m1 | sd | 平均の se | 平均 z | **平均 m1 ÷ 実データ** | m1>0 の割合 |")
say("|---|---|---|---|---|---|---|---|")
RES = {}
for kind, lab in (("X1","増分 iid ブートストラップ"), ("X2","増分の符号ランダム化（ボラ保存）")):
    ms=[]; zs=[]
    for q in range(NDR):
        c,h_,l_ = build_surrogate(kind)
        y,kd = run_chain(c, h_, l_, TARGET)
        mm, zz, nn = stat(y); ms.append(mm); zs.append(zz)
    ms=np.array(ms); zs=np.array(zs); RES[kind]=ms
    say("| %s (%s) | %d | %+.5f | %.5f | %.5f | %+.2f | **%.2f** | %.0f%% |"
        % (kind, lab, NDR, ms.mean(), ms.std(ddof=1), ms.std(ddof=1)/sqrt(NDR),
           zs.mean(), ms.mean()/m0, 100*float((ms>0).mean())))
say("")
for kind, pred in (("X1","D1"), ("X2","D2")):
    ms=RES[kind]; se=ms.std(ddof=1)/sqrt(NDR); r=ms.mean()/m0
    say("- **%s（%s）**: 平均 m1 = %+.5f ± %.5f ＝ 0 から %.1f se ／ 実データ比 **%.2f**"
        % (pred, kind, ms.mean(), se, abs(ms.mean())/se if se>0 else 0, r))
say("")
r2 = RES["X2"].mean()/m0
say("- **判定**: X2（ボラのクラスタリングを完全保存・方向のみ無情報）の比 = **%.2f**" % r2)
say("  事前閾 ≥ 0.30 なら **T6 broken（道具の人工物）** ⇒ **%s**"
    % ("broken" if r2 >= 0.30 else "連鎖は無偏・T6 はこの軸では survived"))
say("")

say("## D3 — TIME 打切りを除くと格子はどう変わるか")
say("")
say("| w/σ₁ | n | TIME 率 | m1（全部） | z（全部） | m1（TIME 除外） | **z（TIME 除外）** | Δz |")
say("|---|---|---|---|---|---|---|---|")
for g in (12.0, 18.0, 24.1, 32.0, 48.0, 64.0):
    y,kd = run_chain(CL, HI, LO, g)
    ma, za, _ = stat(y)
    yv = y[kd!=0]
    mb, zb, nb = stat(yv)
    say("| %.1f | %d | %.1f%% | %+.5f | %+.2f | %+.5f | **%+.2f** | %+.2f |"
        % (g, len(y), 100*float((kd==0).mean()), ma, za, mb, zb, zb-za))
say("")
say("経過 %.1f s" % (time.time()-T0))
with open(OUT,"w",encoding="utf-8") as f:
    f.write("\n".join(L)+"\n")
print("\nWROTE %s" % OUT)
