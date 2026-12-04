# -*- coding: utf-8 -*-
"""
cycle85d (2026-12-04) — 本サイクルの「最も重大な反証」を文章でなくコードで（補遺 C）
----------------------------------------------------------------------------
反証の主張: c85b Q2 は「ドリフトでは説明されない（機械項 share 0.69%）」と書いたが、
**それは窓全体のプールした p̂ で (2p̂−1)² を計算したからで、Jensen の不等式で過小評価**。
ドリフトが時間変動するなら機械項は E[(2p_t−1)²] ≥ (2E[p_t]−1)² で、**窓を 1 本の p に
潰すと項が消える**。しかも c85c の σ₁ 揃えで正になった 2 期間（S1 2010-2015・S4 2023Q4-26H1）
は、どちらも金が強くトレンドした期間である。
→ **m1 > 0 は「バリア尺度の系列依存」ではなく、単に下地のゆっくりしたドリフトの帰結**で、
   それなら新規性はない（c65 TSMOM 済 null・c81 の長地平は分解能不足で閉鎖不能）。

代数（事前固定）: ドリフト μ USD/本・分散 σ₁² の算術 BM が ±w で先着するとき
   P(up) = sigmoid(2μw/σ₁²) ⟹ **E[y] = tanh(μ·w/σ₁²) ≡ g(μ)**
（driftless で 1/2・w→0 で 0 ＝ 既知の二重バリア公式）。
各賭け k について **厳密に過去**の 288 有効本（1 営業日相当）から
   μ_k = (CL[e_k] − CL[e_k−288]) / 288
を取り g_k = tanh(μ_k·w/σ₁²) とすると、ドリフト以外に構造が無ければ
   **m1 ≈ E[g_k·g_(k−1)]**（賭けはドリフトを与えれば独立）。
合否（事前固定）:
  R1 機械項 E[g·g'] が実測 m1 の **50% 以上**を占める期間が S1/S4 の 2/2 → 反証成立
     （= 新規性なし・TSMOM の別名）
  R2 25% 未満が 2/2 → 反証失敗（ドリフトでは説明されない・バリア尺度に固有）
  R3 中間 → inconclusive（機構未同定と書く）
併せて: g_k と y_k の相関（符号予測力）・x_k = y_k·y_(k−1) を g_k·g_(k−1) に回帰した残差 m1。
陽性対照: μ を人工的に +0.01 USD/本 加えた系列で g と実測 E[y] が一致するか（公式の検算）。
データ: 既存 npz のみ・新規 scan なし。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import erfc, sqrt

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "c85d_local_drift_result.md")
C_FIX = 0.16; HMAX = 1440; TARGET_SIG = 24.1; TRAIL = 288
RNG = np.random.default_rng(8504)

def epoch(y,m,d): return int(datetime(y,m,d,tzinfo=timezone.utc).timestamp())
SUBS = [("S1 2010-2015", epoch(2010,1,1), epoch(2016,1,1)),
        ("S2 2016-2020", epoch(2016,1,1), epoch(2021,1,1)),
        ("S3 2021-23Q3", epoch(2021,1,1), epoch(2023,10,1)),
        ("S4 2023Q4-26H1", epoch(2023,10,1), epoch(2026,7,1))]
L=[]
def say(s=""):
    print(s,flush=True); L.append(s)

z=np.load(NPZ); ts_all=z["ts"].astype(np.int64)
hi,lo,cl=(z[k].astype(np.float64) for k in ("high","low","close"))
keep=np.zeros(len(ts_all),dtype=bool)
keep[1:]=(np.diff(ts_all)==300)&(np.diff(cl)!=0.0)
idx=np.flatnonzero(keep); TS,HI,LO,CL=ts_all[idx],hi[idx],lo[idx],cl[idx]
assert len(idx)==1165690

def chain(w,hmax=HMAX,extra=None):
    C = CL if extra is None else extra[2]
    H = HI if extra is None else extra[0]
    Lo = LO if extra is None else extra[1]
    n=len(C); cap=n//2+8
    ent=np.empty(cap,dtype=np.int64); ext=np.empty(cap,dtype=np.int64); yy=np.empty(cap)
    k=0;i=0;chunks=(16,64,256,1024)
    while i<n-1:
        P=C[i];up=P+w;dn=P-w;end=min(i+1+hmax,n);j=i+1;hit=-1;yv=0.0;ci=0
        while j<end:
            step=chunks[min(ci,3)];ci+=1;ke=min(j+step,end)
            bu=H[j:ke]>=up; bl=Lo[j:ke]<=dn; bb=bu|bl
            if bb.any():
                t=int(bb.argmax()); hit=j+t
                yv=-1.0 if (bu[t] and bl[t]) else (1.0 if bu[t] else -1.0); break
            j=ke
        if hit<0: hit=end-1; yv=(C[hit]-P)/w
        ent[k]=i;ext[k]=hit;yy[k]=yv;k+=1;i=hit
        if i>=n-1: break
    return ent[:k],ext[:k],yy[:k]

def se_day(x,day):
    u,inv=np.unique(day,return_inverse=True)
    s=np.bincount(inv,weights=x-x.mean(),minlength=len(u))
    return float(np.sqrt((s**2).sum())/len(x))
def p2(zv): return erfc(abs(zv)/sqrt(2.0))

say("# cycle85d — 最も重大な反証をコードで: m1 はローカルなドリフトの機械項か")
say("")
say("生成: %s ／ 事前固定は docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# 陽性対照（公式の検算）: 人工ドリフトを足した系列で E[y] = tanh(μw/σ₁²) か
say("## 0. 陽性対照 — 二重バリア公式 E[y] = tanh(μ·w/σ₁²) の検算（人工ドリフト注入）")
say("")
say("| 注入 μ USD/本 | w USD | σ₁ | 予測 E[y]=tanh(μw/σ₁²) | 実測 mean(y) | 比 |")
say("|---|---|---|---|---|---|")
a0,b0 = SUBS[0][1], SUBS[0][2]
mw=(TS>=a0)&(TS<b0)
s1g=float(np.abs(np.diff(CL[mw])).mean()*1.2533); wg=round(TARGET_SIG*s1g,2)
for inj in (0.0, 0.004, 0.010):
    ramp = inj*np.arange(len(CL), dtype=np.float64)
    e2,x2,y2 = chain(wg, extra=(HI+ramp, LO+ramp, CL+ramp))
    m=(TS[e2]>=a0)&(TS[e2]<b0)
    pred=np.tanh(inj*wg/s1g**2)
    obs=float(y2[m].mean())
    say("| %+.3f | %.2f | %.4f | %+.4f | %+.4f | %s |"
        % (inj,wg,s1g,pred,obs,("%.2f" % (obs/pred)) if abs(pred)>1e-6 else "— (0)"))
say("")

say("## 1. ローカル ドリフトの機械項（σ₁ 揃えの幅・trail %d 有効本は厳密に過去）" % TRAIL)
say("")
say("> 合否 R1: 機械項 E[g·g'] / 実測 m1 ≥ 50%% が S1/S4 の 2/2 → **反証成立（TSMOM の別名）**")
say("> 合否 R2: < 25%% が 2/2 → 反証失敗（バリア尺度に固有）")
say("")
say("| 期間 | w | n | 実測 m1 | **機械項 E[g·g']** | share | corr(g,y) | sign 一致率 | 残差 m1 | 残差 t |")
say("|---|---|---|---|---|---|---|---|---|---|")
SH={}
for nm,a,b in SUBS:
    mw=(TS>=a)&(TS<b)
    s1=float(np.abs(np.diff(CL[mw])).mean()*1.2533); w=round(TARGET_SIG*s1,2)
    ent,ext,y=chain(w)
    m=(TS[ent]>=a)&(TS[ent]<b)
    e=ent[m]; yv=y[m]; dv=TS[e]//86400
    ok=e>=TRAIL
    mu_loc=np.where(ok,(CL[e]-CL[np.maximum(e-TRAIL,0)])/TRAIL,0.0)
    g=np.tanh(mu_loc*w/s1**2)
    x=yv[1:]*yv[:-1]; gg=g[1:]*g[:-1]
    mech=float(gg.mean()); obs=float(x.mean())
    cg=float(np.corrcoef(g,yv)[0,1]); sa=float((np.sign(g)==np.sign(yv)).mean())
    # 残差: x を gg に回帰して切片を見る
    A=np.vstack([np.ones(len(gg)),gg]).T
    beta,*_=np.linalg.lstsq(A,x,rcond=None)
    resid=x-A@beta+beta[0]
    se_r=se_day(resid,dv[1:])
    SH[nm]=(obs,mech,mech/obs if obs!=0 else float("nan"))
    say("| %s | %.2f | %d | %+.5f | %+.6f | **%.2f%%** | %+.4f | %.3f | %+.5f | %+.2f |"
        % (nm,w,int(m.sum()),obs,mech,100*mech/obs if obs!=0 else float("nan"),
           cg,sa,float(beta[0]),float(beta[0])/se_r if se_r>0 else 0.0))
say("")
sh1=SH["S1 2010-2015"][2]*100; sh4=SH["S4 2023Q4-26H1"][2]*100
r1=(sh1>=50) and (sh4>=50); r2=(sh1<25) and (sh4<25)
say("- **判定**: S1 share %.2f%% ／ S4 share %.2f%% → R1 %s ／ R2 %s → **%s**"
    % (sh1,sh4,"PASS" if r1 else "FAIL","PASS" if r2 else "FAIL",
       "反証成立（ドリフトの別名）" if r1 else ("反証失敗（ドリフトでは説明されない）" if r2 else "inconclusive")))
say("")
say("## 2. では何がドリフト以外に残るのか（trail ドリフト三分位別の m1）")
say("")
say("| 期間 | trail |μ| 低位 m1 | 中位 m1 | 高位 m1 | 高−低 | se | t |")
say("|---|---|---|---|---|---|---|---|")
for nm,a,b in SUBS:
    mw=(TS>=a)&(TS<b)
    s1=float(np.abs(np.diff(CL[mw])).mean()*1.2533); w=round(TARGET_SIG*s1,2)
    ent,ext,y=chain(w); m=(TS[ent]>=a)&(TS[ent]<b)
    e=ent[m]; yv=y[m]; dv=TS[e]//86400
    mu_loc=np.where(e>=TRAIL,(CL[e]-CL[np.maximum(e-TRAIL,0)])/TRAIL,0.0)
    am=np.abs(mu_loc)[:-1]; x=yv[1:]*yv[:-1]; d1=dv[1:]
    q=np.quantile(am,[1/3,2/3]); bins=[am<=q[0],(am>q[0])&(am<=q[1]),am>q[1]]
    vals=[float(x[bb].mean()) for bb in bins]
    dd=vals[2]-vals[0]
    sel=bins[2]|bins[0]
    sgn=np.where(bins[2][sel],1.0,-1.0)
    se=se_day(x[sel]*sgn*2.0,d1[sel])/2.0*2.0
    se2=np.sqrt(se_day(x[bins[2]],d1[bins[2]])**2+se_day(x[bins[0]],d1[bins[0]])**2)
    say("| %s | %+.5f | %+.5f | %+.5f | %+.5f | %.5f | %+.2f |"
        % (nm,vals[0],vals[1],vals[2],dd,se2,dd/se2 if se2>0 else 0.0))
say("")
say("経過 %.1f s" % (time.time()-T0))
with open(OUT,"w",encoding="utf-8") as f: f.write("\n".join(L)+"\n")
print("\nWROTE %s" % OUT)
