# -*- coding: utf-8 -*-
"""
cycle85c (2026-12-04) — c85/c85b を見た後の第 3 の走り（新仮説として事前固定）
----------------------------------------------------------------------------
c85b Q3 で判明したこと: 主セル（w=34 USD）の「外」と「近年」は賭けの **85.7% が共有**で
実質 1 観測。重複なく 2 分割すると 2021-23Q3 は **賭けが 215 本しかない**（後半 1446 本）。
原因は c84 が自分で書いた衛生 ①（**幅は σ₁ 単位で宣言せよ**）を barrier 族が適用して
いなかったこと: 固定 34 USD は
    在 **52.8σ₁**（E[T] 991 本・hmax 1440 の打切りに張り付く）
    外 **24.1σ₁**（E[T] 233）
    近年 **15.9σ₁**（E[T] 123）
＝ **窓をまたいだ比較が「同じ賭け」の比較になっていない。** 在が null だったのは
「優位が無い」のか「別の賭けを測っていた（TIME 打切りで y が端数に潰れていた）」のか
区別できない。

事前固定（c85c・走る前に確定）
 母数・規約は c85 と同一（有効本 1165690・tie 保守・hmax 1440・門 0.16 USD）。
 **幅を窓ごとに w = 24.1·σ₁(窓) と置き直す**（= 主セルの無次元幾何をすべての窓で再現）。
 σ₁(窓) = mean|Δclose| × 1.2533（c85 と同じ推定子）。
 **重複のない 4 つの部分期間**で m1 を測る:
   S1 2010-01..2015-12 ／ S2 2016-01..2020-12 ／ S3 2021-01..2023-09 ／ S4 2023-10..2026-06
 H85c-1（実在・w 尺度の性質）: 符号一致が **4 期間中 3 以上** かつ プール z ≥ 2.0
 H85c-2（単一エピソード）: S4 のみ正で他は |z| < 1.5（＝ 2023Q4 以降の 1 episode）
 どちらでもない場合は inconclusive と書く（判定を作らない）。
 併せて印字: 各期間の w USD・w/σ₁・E[T]・TIME 率・賭け n（候補 200: 走る前に分解能を出す）。
 **MDE**: 各期間の 1.96·se_日cl を印字し、主セルの点推定 +0.0576 と比べる
 （検出不能な期間を「null」と書かないため＝候補 93/158）。
データ: 既存 npz のみ・新規 scan なし。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import erfc, sqrt

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "c85c_sigma_matched_result.md")
C_FIX = 0.16; HMAX = 1440; TARGET_SIG = 24.1
RNG = np.random.default_rng(8503)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())
SUBS = [("S1 2010-2015", epoch(2010,1,1), epoch(2016,1,1)),
        ("S2 2016-2020", epoch(2016,1,1), epoch(2021,1,1)),
        ("S3 2021-23Q3", epoch(2021,1,1), epoch(2023,10,1)),
        ("S4 2023Q4-26H1", epoch(2023,10,1), epoch(2026,7,1))]
L = []
def say(s=""):
    print(s, flush=True); L.append(s)

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high","low","close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, HI, LO, CL = ts_all[idx], hi[idx], lo[idx], cl[idx]
assert len(idx) == 1165690

def chain(w, hmax=HMAX):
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

def se_day(x, day):
    u,inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=x-x.mean(), minlength=len(u))
    return float(np.sqrt((s**2).sum())/len(x))

def shift_null(y, lag=1, ndraw=400):
    K=len(y); pool=np.arange(3,K-2)
    if len(pool) < 10: return 0.0, float("nan")
    o = RNG.choice(pool, size=min(ndraw,len(pool)), replace=False)
    v = np.array([float((y[lag:]*np.roll(y,int(oo))[:-lag]).mean()) for oo in o])
    return float(v.mean()), float(v.std(ddof=1))

def p2(zv): return erfc(abs(zv)/sqrt(2.0))

say("# cycle85c — σ₁ で幅を揃えた 4 つの重複なし期間での符号検定")
say("")
say("生成: %s ／ 事前固定は docstring（c85/c85b の結果を見た後なので新仮説）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
say("## 0. 各期間の σ₁ と揃えた幅（目標 w/σ₁ = %.1f ＝ 主セルの無次元幾何）" % TARGET_SIG)
say("")
say("| 期間 | 有効本 | 価格中央値 | σ₁ USD/本 | **w USD** | w/σ₁ | 門 c/w [R] |")
say("|---|---|---|---|---|---|---|")
WS = {}
for nm,a,b in SUBS:
    m = (TS>=a)&(TS<b)
    s1 = float(np.abs(np.diff(CL[m])).mean()*1.2533)
    w = round(TARGET_SIG*s1, 2); WS[nm]=(w,s1)
    say("| %s | %d | %.1f | %.4f | **%.2f** | %.1f | %.5f |"
        % (nm, int(m.sum()), float(np.median(CL[m])), s1, w, w/s1, C_FIX/w))
say("")
say("> 固定 34 USD だと同じ 4 期間で w/σ₁ = %s ＝ **別の賭け**だった"
    % " / ".join("%.1f" % (34.0/WS[nm][1]) for nm,_,_ in SUBS))
say("")

say("## 1. 主検定 — σ₁ 揃えの m1（符号一致 3/4 以上 かつ プール z ≥ 2 なら実在側）")
say("")
say("| 期間 | w USD | 賭け n | E[T] 本 | TIME 率 | tie 率 | m1 | se_日cl | t | 帰無中心 | 帰無sd | **z** | MDE(95%) | 主セル推定/MDE |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
RES = {}
for nm,a,b in SUBS:
    w,_ = WS[nm]
    ent, ext, y, kd = chain(w)
    m = (TS[ent]>=a)&(TS[ent]<b)
    if m.sum() < 40:
        say("| %s | %.2f | %d | — | — | — | 標本不足 | | | | | | | |" % (nm,w,int(m.sum()))); continue
    yv=y[m]; dv=TS[ent[m]]//86400; kv=kd[m]; hold=(ext[m]-ent[m]).astype(float)
    x = yv[1:]*yv[:-1]
    mu=float(x.mean()); se=se_day(x,dv[1:]); c0,sd0=shift_null(yv,1)
    zz=(mu-c0)/sd0 if sd0>0 else float("nan")
    mde=1.96*se
    RES[nm]=dict(m=mu,se=se,z=zz,n=int(m.sum()),mde=mde)
    say("| %s | %.2f | %d | %.1f | %.1f%% | %.2f%% | %+.5f | %.5f | %+.2f | %+.5f | %.5f | **%+.2f** | %.5f | %.2f× |"
        % (nm,w,int(m.sum()),float(hold.mean()),100*float((kv==0).mean()),100*float((kv==2).mean()),
           mu,se,mu/se if se>0 else 0,c0,sd0,zz,mde,0.05761/mde))
say("")
pos = sum(1 for nm in RES if RES[nm]["m"]>0)
# 逆分散プール（期間は重複なし＝独立）
ws_ = np.array([1.0/RES[nm]["se"]**2 for nm in RES]); ms_ = np.array([RES[nm]["m"] for nm in RES])
pm = float((ws_*ms_).sum()/ws_.sum()); pse = float(1.0/np.sqrt(ws_.sum()))
say("- 符号一致（正）: **%d/%d** ／ プール m1 = %+.5f ± %.5f → **z %+.2f**（p %.4f）"
    % (pos, len(RES), pm, pse, pm/pse, p2(pm/pse)))
say("- 期間間の異質性 Q = %.2f（df %d・p %.3f）"
    % (float((ws_*(ms_-pm)**2).sum()), len(RES)-1,
       p2(sqrt(max(float((ws_*(ms_-pm)**2).sum()),0.0)))))
h1 = (pos >= 3) and (pm/pse >= 2.0)
only4 = (RES.get("S4 2023Q4-26H1",{}).get("z",0) >= 2.0) and all(
    abs(RES[nm]["z"]) < 1.5 for nm in RES if nm != "S4 2023Q4-26H1")
say("- **判定**: H85c-1（実在）= %s ／ H85c-2（単一エピソード）= %s → **%s**"
    % ("PASS" if h1 else "FAIL", "PASS" if only4 else "FAIL",
       "実在側" if h1 and not only4 else ("単一エピソード" if only4 else "inconclusive")))
say("")

say("## 2. 固定 34 USD との対照（同じ 4 期間・c85/c85b の数字）")
say("")
say("| 期間 | 固定34: 賭け n | m1 | z | σ₁揃え: 賭け n | m1 | z |")
say("|---|---|---|---|---|---|---|")
ent34, ext34, y34, kd34 = chain(34.0)
for nm,a,b in SUBS:
    m=(TS[ent34]>=a)&(TS[ent34]<b)
    if m.sum()<40:
        say("| %s | %d | 標本不足 | — | %d | %+.5f | %+.2f |"
            % (nm,int(m.sum()),RES[nm]["n"],RES[nm]["m"],RES[nm]["z"])); continue
    yv=y34[m]; dv=TS[ent34[m]]//86400; x=yv[1:]*yv[:-1]
    mu=float(x.mean()); c0,sd0=shift_null(yv,1,200)
    say("| %s | %d | %+.5f | %+.2f | %d | %+.5f | %+.2f |"
        % (nm,int(m.sum()),mu,(mu-c0)/sd0 if sd0>0 else 0,RES[nm]["n"],RES[nm]["m"],RES[nm]["z"]))
say("")
say("## 3. 経済換算（σ₁ 揃え・継続側に張る）")
say("")
say("| 期間 | 平均R/賭け | 門 [R] | 平均R÷門 | net | 賭け/年 | 名目 R/年 |")
say("|---|---|---|---|---|---|---|")
for nm,a,b in SUBS:
    if nm not in RES: continue
    w,_=WS[nm]; g=C_FIX/w; yr=(b-a)/(365.25*86400)
    mu=RES[nm]["m"]; n=RES[nm]["n"]
    say("| %s | %+.5f | %.5f | %.1f× | %+.5f | %.0f | %+.1f |"
        % (nm,mu,g,mu/g,mu-g,n/yr,(mu-g)*n/yr))
say("")
say("経過 %.1f s" % (time.time()-T0))
with open(OUT,"w",encoding="utf-8") as f:
    f.write("\n".join(L)+"\n")
print("\nWROTE %s" % OUT)
