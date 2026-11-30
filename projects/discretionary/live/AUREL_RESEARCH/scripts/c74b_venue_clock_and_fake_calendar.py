# -*- coding: utf-8 -*-
"""
[cycle74b 同サイクル内の自己反証（補遺 C）] c74 の 3 つの穴をコードで突く。

R1（c74 の事前固定した最重大反証の片方＝窓の誤指定）: 私は「ロンドンの機関時間」を LON = ET 03:00→08:00
  （London 08–13）と固定したが、**LBMA の AM フィックス 10:30 / PM フィックス 15:00 London は ET 05:30 /
  10:00** で、PM と「London 午後＝両センター重複（金の出来高の山・c16 は London 13–16 時が建玉最多）」は
  私がプラセボに割り当てた USW の中にある。会場仮説が正しければ UK 休の効果はむしろ重複帯に出るはずで、
  私の 2×2 は会場の分割になっていない可能性がある。→ **ET 1 時間刻みの薄さ（log RV 比）プロファイル**を
  UKO／USO の両方で印字し、「各会場の休場は時計のどこを薄くするか」をデータに言わせる。
  さらに RV 比が最小になる 5 時間窓（**事後・データが選んだ窓**と明記）で D_ρ1 を測り直す。
R2（c74 で最も驚いた所見の追認）: 偽 UK 暦（±7 日・薄さ 1.00×）が D_ρ1 在 −0.086 (z −1.80) を出した。
  「同曜日 ±7/14/21/28 の対照」設計そのものに負のバイアスがあるなら、**c69 の THIN −0.082 (z −3.62) も
  同じバイアスの中にある**。→ c69 と同一の暦・同一の窓（TW 08:00→13:00）で **偽 THIN 暦（±7 日ずらし）**を
  走らせ、薄さゼロで D_ρ1 がいくら出るかを測る（c69 の遡及検査）。
R3（多重性）: UKO の種別 3 本（Easter Monday / Early May / Summer BH）と窓 2 本で族は 6 セル。族の帰無幅を
  **暦日クラスタ内の処置ラベル置換（B=1000）**で直接測る（候補 145: 族 sd ではなく置換で測る）。
既存キャッシュのみ・scan 無し・外部通信なし。seed 20261201。
"""
import os, time, math, datetime as dt
import numpy as np, pandas as pd
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c74b_venue_clock_fake_calendar.md"); L = []
NY = "America/New_York"; SEED = 20261201; rng = np.random.default_rng(SEED); NB = 2000
def say(s=""): print(s, flush=True); L.append(s)
say(f"# [cycle74b] 自己反証: 会場の時計プロファイル（窓の誤指定）＋偽暦プラセボの c69 への遡及 — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c74b_venue_clock_and_fake_calendar.py)")

# ---- 暦（c74 と同一・逐語）----
def easter(y):
    a=y%19; b=y//100; c=y%100; d=b//4; e=b%4; f=(b+8)//25; g=(b-f+1)//3
    h=(19*a+b-d-g+15)%30; i=c//4; k=c%4; l=(32+2*e+2*i-h-k)%7
    m=(a+11*h+22*l)//451; mo=(h+l-7*m+114)//31; da=((h+l-7*m+114)%31)+1
    return dt.date(y,mo,da)
def nth_weekday(y,m,wd,n):
    d=dt.date(y,m,1); return d+dt.timedelta(days=(wd-d.weekday())%7+7*(n-1))
def last_weekday(y,m,wd):
    d=dt.date(y,12,31) if m==12 else dt.date(y,m+1,1)-dt.timedelta(days=1)
    return d-dt.timedelta(days=(d.weekday()-wd)%7)
def observed(d,sat_to_fri=True):
    if d.weekday()==5: return d-dt.timedelta(days=1) if sat_to_fri else None
    if d.weekday()==6: return d+dt.timedelta(days=1)
    return d
def uk_obs(d):
    while d.weekday()>=5: d=d+dt.timedelta(days=1)
    return d
US_THIN,US_FULL,US_BOND,US_HALF={},set(),set(),set(); UK={}
UK_MS={2012:dt.date(2012,6,4),2022:dt.date(2022,6,2)}; UK_MM={2020:dt.date(2020,5,8)}
UK_ONE={dt.date(2011,4,29):"RoyalWedding",dt.date(2012,6,5):"DiamondJubilee",dt.date(2022,6,3):"PlatinumJubilee",dt.date(2022,9,19):"QueenFuneral",dt.date(2023,5,8):"Coronation"}
for y in range(2010,2027):
    US_THIN[nth_weekday(y,1,0,3)]="MLK"; US_THIN[nth_weekday(y,2,0,3)]="大統領"; US_THIN[last_weekday(y,5,0)]="戦没者"
    if y>=2022: US_THIN[observed(dt.date(y,6,19))]="Juneteenth"
    US_THIN[observed(dt.date(y,7,4))]="独立"; US_THIN[nth_weekday(y,9,0,1)]="労働者"; US_THIN[nth_weekday(y,11,3,4)]="感謝祭"
    for h in (observed(dt.date(y,1,1),sat_to_fri=False), easter(y)-dt.timedelta(days=2), observed(dt.date(y,12,25))):
        if h is not None: US_FULL.add(h)
    US_BOND.add(nth_weekday(y,10,0,2)); US_BOND.add(observed(dt.date(y,11,11))); US_HALF.add(nth_weekday(y,11,3,4)+dt.timedelta(days=1))
    for d in (dt.date(y,7,3),dt.date(y,12,24)):
        if d.weekday()<5 and d not in US_FULL and d not in US_THIN: US_HALF.add(d)
    UK[uk_obs(dt.date(y,1,1))]="NewYear"; UK[easter(y)-dt.timedelta(days=2)]="GoodFriday"
    UK[easter(y)+dt.timedelta(days=1)]="EasterMonday"; UK[UK_MM.get(y,nth_weekday(y,5,0,1))]="EarlyMayBH"
    UK[UK_MS.get(y,last_weekday(y,5,0))]="SpringBH"; UK[last_weekday(y,8,0)]="SummerBH"
    UK[uk_obs(dt.date(y,12,25))]="Christmas"; UK[uk_obs(dt.date(y,12,26))]="BoxingDay"
UK.update(UK_ONE)
US_ALL=set(US_THIN)|US_FULL|US_BOND|US_HALF; HOL_ALL=US_ALL|set(UK)
XMASW=lambda d:(d.month==12 and d.day>=20) or (d.month==1 and d.day<=2)
UKO={d:k for d,k in UK.items() if d not in US_ALL and d.weekday()<5 and not XMASW(d) and k!="BoxingDay"}
USO={d:k for d,k in US_THIN.items() if d not in UK}
def nfp_v2(y0=2009,y1=2026):
    out=[]
    for y in range(y0,y1+1):
        for m in range(1,13):
            d12=pd.Timestamp(year=y,month=m,day=12); sat=d12+pd.Timedelta(days=(5-d12.weekday())%7); rel=sat+pd.Timedelta(days=20)
            if rel.month==1 and rel.day==1: rel+=pd.Timedelta(days=7)
            if rel.month==7 and rel.day==4: rel-=pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)
EV=set(d.date() for d in nfp_v2())|set(pd.to_datetime(pd.read_csv(os.path.join(MAC,"FOMC_dates.csv")).date).dt.date)|set(pd.to_datetime(pd.read_csv(os.path.join(MAC,"CPI_dates.csv")).date).dt.date)

# ---- データ ----
zz=np.load(os.path.join(MAC,"XAU_m5_close.npz")); ts=zz["ts"].astype(np.int64); cl=zz["close"].astype(float)
r=np.zeros(len(cl)); r[1:]=np.diff(np.log(cl))*1e4
dates=pd.date_range("2010-01-04","2026-06-30",freq="D"); dates=dates[dates.weekday<=4]; N=len(dates)
ddate=np.array([d.date() for d in dates]); yr=dates.year.to_numpy()
def epoch_et(h,m):
    naive=pd.DatetimeIndex(dates)+pd.Timedelta(hours=h,minutes=m)
    loc=naive.tz_localize(NY,nonexistent="NaT",ambiguous="NaT")
    utc=loc.tz_convert("UTC").tz_localize(None)
    return np.asarray((utc-pd.Timestamp("1970-01-01"))/pd.Timedelta(seconds=1),dtype=float)
def win_matrix(h0,m0,h1,m1):
    T0_=epoch_et(h0,m0); T1_=epoch_et(h1,m1); nb=int(round(np.nanmedian((T1_-T0_)/300)))
    M=np.full((N,nb),np.nan); ok=np.isfinite(T0_)&np.isfinite(T1_)&((T1_-T0_)==nb*300)
    i0=np.clip(np.searchsorted(ts,T0_[ok].astype(np.int64)),0,len(ts)-nb)
    good=(ts[i0]==T0_[ok].astype(np.int64))&(ts[np.minimum(i0+nb-1,len(ts)-1)]==T0_[ok].astype(np.int64)+(nb-1)*300)
    M[np.where(ok)[0][good]]=r[i0[good][:,None]+np.arange(nb)[None,:]]
    return M,nb
inset=lambda D: np.array([d in D for d in ddate])
is_hol,is_ev=inset(HOL_ALL),inset(EV)
nfa=lambda M: np.where(np.isfinite(M).all(1),np.mean(M!=0,axis=1),np.nan)
def controls_for(i,e):
    out=[]
    for k in (7,14,21,28):
        for s in (-1,1):
            j=i+s*(k//7)*5
            if 0<=j<N and ddate[j]==ddate[i]+dt.timedelta(days=s*k) and not is_hol[j] and not is_ev[j] and e[j]: out.append(j)
    return out
def groups(mask,nfw):
    e=np.isfinite(nfw)&(nfw>=0.5); hs=np.where(mask&e&~is_ev)[0]
    return hs,np.array(sorted(set(j for i in hs for j in controls_for(i,e))),int)
def day_sums(M,rows):
    X=M[rows]; a=np.nansum(X[:,1:]*X[:,:-1],axis=1); b=np.nansum(X[:,1:]**2,axis=1)
    nb=X.shape[1]; k=nb//3; X3=X[:,:3*k].reshape(len(rows),k,3).sum(2)
    a15=np.sum(X3[:,1:]*X3[:,:-1],axis=1); b15=np.sum(X3[:,1:]**2,axis=1)
    return dict(a=a,b=b,a15=a15,b15=b15,rv=np.sum(X**2,axis=1),n=len(rows))
rho=lambda S,idx=None:(S["a"] if idx is None else S["a"][idx]).sum()/(S["b"] if idx is None else S["b"][idx]).sum()
def welch(a,b):
    a,b=a[np.isfinite(a)],b[np.isfinite(b)]
    d=a.mean()-b.mean(); se=math.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)); return d,d/se
def D_rho(M,hs,cs):
    SH,SC=day_sums(M,hs),day_sums(M,cs); D=rho(SH)-rho(SC)
    ih=rng.integers(0,SH["n"],size=(NB,SH["n"])); ic=rng.integers(0,SC["n"],size=(NB,SC["n"]))
    se=float(np.std(np.array([rho(SH,ih[k]) for k in range(NB)])-np.array([rho(SC,ic[k]) for k in range(NB)]),ddof=1))
    return D,se,rho(SH),rho(SC)

# ================= R1: 会場の休場は時計のどこを薄くするか =================
say("\n## R1 ET 1 時間刻みの薄さプロファイル（log RV 差 = 処置 − 同曜日対照・Welch t・在 2010-20／外 2021-26H1）")
say("（窓の誤指定の検査。LBMA AM フィックス 10:30 London = ET 05:30／PM 15:00 London = ET 10:00・London 午後 13–17 = ET 08–12 は両センター重複）")
HRS=list(range(0,17))
full,_=win_matrix(3,0,8,0); nffull=nfa(full)
rows_out=[]
for nm,mask in (("UKO（英休・米開）",inset(UKO)),("USO（米休・英開）",inset(USO))):
    hs_all,cs_all=groups(mask,nffull)
    line_i,line_o=[],[]
    for h in HRS:
        M,nb=win_matrix(h,0,h+1,0)
        for lab,lo,hi,acc in (("in",2010,2020,line_i),("out",2021,2026,line_o)):
            hs=hs_all[(yr[hs_all]>=lo)&(yr[hs_all]<=hi)]; cs=cs_all[(yr[cs_all]>=lo)&(yr[cs_all]<=hi)]
            SH,SC=day_sums(M,hs),day_sums(M,cs)
            d,t=welch(np.log(np.maximum(SH["rv"],1e-9)),np.log(np.maximum(SC["rv"],1e-9)))
            acc.append((h,math.exp(d),t))
    rows_out.append((nm,line_i,line_o))
say("\n| 処置 | 窓 | " + " | ".join(f"{h:02d}" for h in HRS) + " |")
say("|---|---|" + "---|"*len(HRS))
for nm,li,lo in rows_out:
    say(f"| {nm} | 在 RV 比 | " + " | ".join(f"{v:.2f}" for _,v,_ in li) + " |")
    say(f"| | 在 t | " + " | ".join(f"{t:+.1f}" for _,_,t in li) + " |")
    say(f"| | 外 RV 比 | " + " | ".join(f"{v:.2f}" for _,v,_ in lo) + " |")
for nm,li,lo in rows_out:
    bi=min(li,key=lambda x:x[1]); bo=min(lo,key=lambda x:x[1])
    say(f"- {nm}: 最も薄い ET 時 在 **{bi[0]:02d} 時 {bi[1]:.2f}× (t {bi[2]:+.1f})**／外 {bo[0]:02d} 時 {bo[1]:.2f}×")

say("\n### R1b データが選んだ 5 時間窓（事後・明示）で D_ρ1 を測り直す")
say("| 処置 | 窓（ET・事後選択） | 期間 | n_HS/n_C | RV 比 | ρ1 HS／C | D_ρ1 (z・MDE) |")
say("|---|---|---|---|---|---|---|")
for nm,mask,h0 in (("UKO",inset(UKO),None),("USO",inset(USO),None)):
    # 事後: 在の RV 比が最小になる連続 5 時間
    best=None
    for s in range(0,13):
        M,_=win_matrix(s,0,s+5,0); nfw=nfa(M); hs_all,cs_all=groups(mask,nfw)
        hs=hs_all[(yr[hs_all]<=2020)]; cs=cs_all[(yr[cs_all]<=2020)]
        SH,SC=day_sums(M,hs),day_sums(M,cs); d,_t=welch(np.log(np.maximum(SH["rv"],1e-9)),np.log(np.maximum(SC["rv"],1e-9)))
        if best is None or d<best[0]: best=(d,s,M,nfw)
    _,s,M,nfw=best; hs_all,cs_all=groups(mask,nfw)
    for lab,lo,hi in (("在 2010-20",2010,2020),("外 2021-26H1",2021,2026)):
        hs=hs_all[(yr[hs_all]>=lo)&(yr[hs_all]<=hi)]; cs=cs_all[(yr[cs_all]>=lo)&(yr[cs_all]<=hi)]
        if len(hs)<5: say(f"| {nm} | {s:02d}:00→{s+5:02d}:00 | {lab} | {len(hs)}/{len(cs)} | n 不足 | | |"); continue
        D,se,rh,rc=D_rho(M,hs,cs); SH,SC=day_sums(M,hs),day_sums(M,cs)
        d,_t=welch(np.log(np.maximum(SH["rv"],1e-9)),np.log(np.maximum(SC["rv"],1e-9)))
        say(f"| {nm} | {s:02d}:00→{s+5:02d}:00 | {lab} | {len(hs)}/{len(cs)} | {math.exp(d):.2f}× | {rh:+.3f}／{rc:+.3f} | **{D:+.3f} (z {D/se:+.2f}・MDE {2*se:.3f})** |")

# ================= R2: 偽暦プラセボの c69 への遡及 =================
say("\n## R2 偽暦プラセボ（薄さ ≈1.00× で D_ρ1 がいくら出るか）— c69 の THIN −0.082 (z −3.62) の遡及検査")
TW,_=win_matrix(8,0,13,0); nfTW=nfa(TW); LONM,_=win_matrix(3,0,8,0); nfLON=nfa(LONM)
say("| 暦 | 窓 | 期間 | n_HS/n_C | RV 比（薄さ） | ρ1 HS／C | **D_ρ1 (z・MDE)** |")
say("|---|---|---|---|---|---|---|")
def fake_of(D, shifts=(-7,7)):
    out=set()
    for d in D:
        for s in shifts:
            e=d+dt.timedelta(days=s)
            if e.weekday()<5 and e not in HOL_ALL and e not in EV: out.add(e)
    return out
ARMS=[("THIN（c69 原型・戦没者込み）",set(US_THIN),TW,nfTW,"TW 08–13 ET"),
      ("偽 THIN（±7 日）",fake_of(set(US_THIN)),TW,nfTW,"TW 08–13 ET"),
      ("偽 THIN（±14 日）",fake_of(set(US_THIN),(-14,14)),TW,nfTW,"TW 08–13 ET"),
      ("UKO",set(UKO),LONM,nfLON,"LON 03–08 ET"),
      ("偽 UKO（±14 日）",fake_of(set(UKO),(-14,14)),LONM,nfLON,"LON 03–08 ET")]
R2={}
for nm,S,M,nfw,wl in ARMS:
    hs_all,cs_all=groups(inset(S),nfw)
    for lab,lo,hi in (("在 2010-20",2010,2020),("外 2021-26H1",2021,2026)):
        hs=hs_all[(yr[hs_all]>=lo)&(yr[hs_all]<=hi)]; cs=cs_all[(yr[cs_all]>=lo)&(yr[cs_all]<=hi)]
        if len(hs)<5 or len(cs)<10: continue
        D,se,rh,rc=D_rho(M,hs,cs); SH,SC=day_sums(M,hs),day_sums(M,cs)
        d,_t=welch(np.log(np.maximum(SH["rv"],1e-9)),np.log(np.maximum(SC["rv"],1e-9)))
        R2[(nm,lab)]=(D,se,math.exp(d))
        say(f"| {nm} | {wl} | {lab} | {len(hs)}/{len(cs)} | {math.exp(d):.2f}× | {rh:+.3f}／{rc:+.3f} | **{D:+.3f} (z {D/se:+.2f}・MDE {2*se:.3f})** |")
say("- 読み: 偽暦は**定義上 薄さ 1.00×**（処置なし）。そこで D_ρ1 が 0 から離れるなら、差は「薄さ」でなく **同曜日 ±k 週 対照の構成**から来ている。")

# ================= R3: 処置ラベル置換で族の帰無幅を直接測る =================
say("\n## R3 暦日クラスタ内 処置ラベル置換（B=1000・候補 145）— 族 6 セルの帰無幅")
say("| セル | 実測 D_ρ1 | 置換 帰無 平均／sd | 置換 p（片側） | 族 max\\|z\\| 95% |")
say("|---|---|---|---|---|")
BP=1000
def perm_null(M,hs,cs,B=BP):
    pool=np.concatenate([hs,cs]); k=len(hs); S=day_sums(M,pool); out=np.empty(B)
    for b in range(B):
        idx=rng.permutation(len(pool)); out[b]=rho(S,idx[:k])-rho(S,idx[k:])
    return out
cells=[("UKO×LON",inset(UKO),LONM,nfLON),("UKO×USW",inset(UKO),TW,nfTW),
       ("USO×USW",inset(USO),TW,nfTW),("USO×LON",inset(USO),LONM,nfLON),
       ("EasterMonday×LON",inset({d for d,k in UKO.items() if k=="EasterMonday"}),LONM,nfLON),
       ("SummerBH×LON",inset({d for d,k in UKO.items() if k=="SummerBH"}),LONM,nfLON)]
ZS=[]
for nm,mask,M,nfw in cells:
    hs_all,cs_all=groups(mask,nfw); hs=hs_all[yr[hs_all]<=2020]; cs=cs_all[yr[cs_all]<=2020]
    if len(hs)<4 or len(cs)<8: say(f"| {nm} | n 不足 | | | |"); continue
    D=rho(day_sums(M,hs))-rho(day_sums(M,cs)); nl=perm_null(M,hs,cs)
    p=(np.sum(nl<=D)+1)/(len(nl)+1); z=(D-nl.mean())/nl.std(ddof=1); ZS.append(abs(z))
    say(f"| {nm} | {D:+.3f} | {nl.mean():+.4f}／{nl.std(ddof=1):.4f} | {p:.3f} | z {z:+.2f} |")
say(f"- 族 6 セルの |z| 最大 = {max(ZS):.2f}（Bonferroni 6 の閾値 2.64）→ " + ("**族補正後も有意なセルあり**" if max(ZS)>2.64 else "**族補正後に生き残るセルは無い**"))
say(f"\n_実行 {time.time()-T0:.1f} s・seed {SEED}・書き込みは AUREL_RESEARCH 配下のみ_")
open(OUT,"w",encoding="utf-8").write("\n".join(L)+"\n"); print("saved",OUT)
