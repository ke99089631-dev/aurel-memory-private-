# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-01] 標的 = c74 / c74b（06:40）の **null でなく「生き残った」主張**。

c74 の H1/H2 は自分で FAIL・null にしているので反証の対象ではない。昇格級（DATA_MAP の確定記述・
他サイクルへの遡及適用）になっているのは次の 5 本。これをコードで壊しにいく（補遺 C）。

標的 A（事実 4・§9 新しい確定記述・道具(b)）: 「金の日内流動性は米国暦が支配する。米休は ET08–12 を
  0.12〜0.23× に、ロンドンの朝（ET03–06）さえ 0.63〜0.65× に薄くし、英休は米国窓を 0.85〜0.93× しか
  薄くしない。非対称は一方向。米休による London 朝の薄さ 0.63 は英休の 0.67 より深い。」
標的 B（事実 6・道具(d)・候補 152・§8-1）: 「群レベル比 Σa/Σb の差は日クラスタ bootstrap が 2 倍 反保守で、
  置換帰無の中心が 0 でない（−0.026）。族 6 セルの max|z| 1.91 < 2.64 → 族補正後 全滅。」→ c26/c30/c69 に遡及予定。
標的 C（事実 7②）: 「c69 の z −3.62 は置換較正で −1.91 に縮む＝族補正後に生き残らない（記述の強さを 1 段下げる）」。
標的 D（事実 1・PC_UK PASS）: 「ロンドンの機関休場は板を薄くする（在 −0.316 t −2.13）」。
標的 E（事実 5）: 「窓の誤指定という事前反証は外れた（UKO の最薄は ET03 = LON 窓の先頭・t −2.2）」。

----- 事前固定（数字を見る前に書いた破断条件・憲章 5 条）-----
B1 [床の人工物]: c74b R1 は log(max(rv,1e-9)) を使う。rv が厳密に 0 の日（12 本すべて present で全部 flat
   ＝配信が前値を繰り返した日）は log が −20.7 に床つけされ、比 exp(Δ平均log) と Welch t の**両方**を
   定数が支配する。破断条件: 報告された ET08–12 のどれかで 処置日の rv≤1e-9 が ≥5%、または「rv>0 の日に
   限って再計算」で 比が ≥0.05 動く / |t| が ≥30% 動く なら、事実 4 の数値は記載のままでは壊れている。
B2 [処置強度の正規化]: 事実 4 は、自窓の強度が桁で違う 2 つの処置（USO 0.19× vs UKO 0.73×・c74 §5 自身が
   「桁で違う」と書いている）の**絶対値**を比べて「非対称」と言っている。事前統計量 = 漏れ出し率
   s = Δlog RV(相手窓) / Δlog RV(自窓)。破断条件: s_UKO − s_USO の日 bootstrap 95%CI が 0 を含むなら、
   「非対称は一方向」は検定されていない（＝処置強度の差）。
B3 [「0.63 < 0.67」]: 同一時刻（ET03–06 = London 朝）で USO と UKO の log RV 効果の**差**を直接検定。
   破断条件: |t| < 2 なら当該文は壊れている。
B4 [argmin の選択]: 「UKO の最薄は ET03」は 17 時間格子上の argmin。≥200 本の整合プラセボ暦（同月・同曜日）で
   (min 比・argmin 位置・max|t|) の帰無分布を測る。破断条件: 実測 max|t| 2.2 が帰無 max|t| の 95% 分位 未満なら
   事実 5 は選択の産物。
B5 [2 つの帰無の較正]: 同じプラセボ暦族で (a) 日クラスタ bootstrap z (b) 置換 z / 置換 p を測る。
   破断条件: sd(z_boot) ∈ [0.8,1.3] なら候補 152 の「2 倍 反保守」は壊れる。sd(z_perm) < 0.8 なら
   置換（c74 の推奨する置換物）のほうが過分散＝保守すぎる。さらに**事前決定の薄い日**（前営業日の同窓 RV が
   下位 10%）でも同じ較正を測り、「薄い小群では負に偏る」という c74 の機構説明を直接検定する。
B6 [族補正を誤った分位で行っている]: c74b R3 は sd 基準の z を Bonferroni 2.64 と比べたが、同表の p は
   正規でない（USO×LON は p 0.010 なのに z −1.47）。破断条件: 置換 p に Bonferroni/最大統計量 FWER を
   正しく当てて ≤0.05 のセルが残るなら「族補正後に生き残るセルは無い」は壊れている。
   併せて中心ずらしの正当性を**ジャックナイフ偏り**で検定（実セルの偏りが −0.026 と桁で違うなら過剰補正）。
B7 [c69 の対比がセル違い]: 「z −3.62 → −1.91」は THIN(n63) の bootstrap z と USO(戦没者除外・n 小) の
   置換 z の比較。破断条件: **同一セル**で bootstrap z と置換 p を取り、縮小率が 1.5 倍未満なら「2 倍」は壊れる。
B8 [交互分割・候補 147]: PC_UK と UKO の London 朝の薄さを 奇年/偶年で分ける（レーン標準）。
B9 [気配頻度 vs 値幅]: log RV = log(非flat本数) + log(平均 r²|非flat) に分解。薄さが本数側なら、事実 4 は
   「参加者」でなく「配信（我々のデータ源）のセッション暦」の話に落ちる。

キャッシュのみ・M5 scan 無し・外部通信なし・発注なし・書き込みは AUREL_RESEARCH 配下のみ。seed 20261201。
"""
import os, time, math, datetime as dt
import numpy as np, pandas as pd
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "refute_c74_venue_clock.md"); L = []
NY = "America/New_York"; SEED = 20261201; rng = np.random.default_rng(SEED)
def say(s=""):
    print(s, flush=True); L.append(s)
say(f"# [REFUTE c74] 会場の時計・2 つの帰無の較正 — {time.strftime('%Y-%m-%d %H:%M')} (scripts/refute_c74_venue_clock.py)")

# ================= 暦（c74b から逐語コピー・apples-to-apples のため） =================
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
    US_THIN[nth_weekday(y,1,0,3)]="MLK"; US_THIN[nth_weekday(y,2,0,3)]="Presidents"; US_THIN[last_weekday(y,5,0)]="Memorial"
    if y>=2022: US_THIN[observed(dt.date(y,6,19))]="Juneteenth"
    US_THIN[observed(dt.date(y,7,4))]="July4"; US_THIN[nth_weekday(y,9,0,1)]="Labor"; US_THIN[nth_weekday(y,11,3,4)]="Thanksgiving"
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

# ================= データ =================
zz=np.load(os.path.join(MAC,"XAU_m5_close.npz")); ts=zz["ts"].astype(np.int64); cl=zz["close"].astype(float)
r=np.zeros(len(cl)); r[1:]=np.diff(np.log(cl))*1e4
dates=pd.date_range("2010-01-04","2026-06-30",freq="D"); dates=dates[dates.weekday<=4]; N=len(dates)
ddate=np.array([d.date() for d in dates]); yr=dates.year.to_numpy()
mon=dates.month.to_numpy(); wdy=dates.weekday.to_numpy()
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
    return dict(a=a,b=b,rv=np.sum(X**2,axis=1),n=len(rows))
def welch(a,b):
    a,b=a[np.isfinite(a)],b[np.isfinite(b)]
    if len(a)<3 or len(b)<3: return np.nan,np.nan
    d=a.mean()-b.mean(); se=math.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    return d,(d/se if se>0 else np.nan)

# 時間別の前計算（rv・非flat本数・present）
HRS=list(range(0,17))
RVH=np.full((N,len(HRS)),np.nan); NFH=np.full((N,len(HRS)),np.nan); SQH=np.full((N,len(HRS)),np.nan)
for ih,h in enumerate(HRS):
    M,nb=win_matrix(h,0,h+1,0); fin=np.isfinite(M).all(1)
    rv=np.where(fin,np.sum(np.where(fin[:,None],M,0.0)**2,axis=1),np.nan)
    nf=np.where(fin,np.sum(M!=0,axis=1),np.nan)
    RVH[:,ih]=rv; NFH[:,ih]=nf
    with np.errstate(invalid="ignore",divide="ignore"):
        SQH[:,ih]=np.where(nf>0,rv/np.maximum(nf,1),np.nan)
LONM,_=win_matrix(3,0,8,0); nfLON=nfa(LONM)
TWM,_=win_matrix(8,0,13,0); nfTW=nfa(TWM)
say(f"\n_データ: XAU m5 close npz・日 {N}・UKO {len(UKO)} 日・USO {len(USO)} 日・ロード {time.time()-T0:.1f}s_")

# ================= S1 (B1/B9): 床の人工物と flat 分解 =================
say("\n## S1 [B1] c74b R1 の「比」と「t」はどこまで log(max(rv,1e-9)) の床定数か")
say("rv が厳密に 0 の日 = 12 本すべて配信ありで**全部 flat**（前値の繰り返し）。c74b は log を −20.72 に床つけして平均に入れている。")
say("\n| 処置 | ET | 報告 比 / t (c74b) | 処置日 rv=0 の数/全体 | rv>0 の日だけで 比 / t | 比の差 | t の変化率 |")
say("|---|---|---|---|---|---|---|")
S1ROWS={}
for nm,mask in (("USO",inset(USO)),("UKO",inset(UKO))):
    hs_all,cs_all=groups(mask,nfLON)
    hs=hs_all[yr[hs_all]<=2020]; cs=cs_all[yr[cs_all]<=2020]
    for ih,h in enumerate(HRS):
        a=RVH[hs,ih]; b=RVH[cs,ih]
        la=np.log(np.maximum(a,1e-9)); lb=np.log(np.maximum(b,1e-9))
        d0,t0=welch(la,lb)
        nz=int(np.sum(np.isfinite(a)&(a<=1e-9))); nfin=int(np.sum(np.isfinite(a)))
        a2=a[np.isfinite(a)&(a>0)]; b2=b[np.isfinite(b)&(b>0)]
        d1,t1=welch(np.log(a2),np.log(b2))
        S1ROWS[(nm,h)]=(math.exp(d0) if np.isfinite(d0) else np.nan,t0,nz,nfin,math.exp(d1) if np.isfinite(d1) else np.nan,t1)
        if (nm=="USO" and h in (3,4,6,8,10,12,13,15)) or (nm=="UKO" and h in (3,4,5,6,10,15)):
            dd=(math.exp(d1)-math.exp(d0)) if (np.isfinite(d0) and np.isfinite(d1)) else np.nan
            ch=(abs(t1/t0)-1)*100 if (np.isfinite(t0) and np.isfinite(t1) and t0!=0) else np.nan
            say(f"| {nm} | {h:02d} | {math.exp(d0):.2f}× / {t0:+.1f} | **{nz}/{nfin}** | {math.exp(d1):.2f}× / {t1:+.1f} | {dd:+.2f} | {ch:+.0f}% |")
zc_uso=[(h,S1ROWS[("USO",h)][2],S1ROWS[("USO",h)][3]) for h in HRS]
say("- USO の rv=0 日数（ET0..16）: " + " ".join(f"{h:02d}:{z}/{n}" for h,z,n in zc_uso))
zc_uko=[(h,S1ROWS[("UKO",h)][2]) for h in HRS]
say("- UKO の rv=0 日数: " + " ".join(f"{h:02d}:{z}" for h,z in zc_uko))

say("\n### S1b [B9] log RV = log(非flat本数) + log(平均 r²|非flat) の分解（在 2010-20・rv>0 の日のみ）")
say("| 処置 | ET | Δlog RV | うち 本数（気配頻度） | うち 値幅（平均 r²） | 本数の寄与率 |")
say("|---|---|---|---|---|---|")
for nm,mask in (("USO",inset(USO)),("UKO",inset(UKO))):
    hs_all,cs_all=groups(mask,nfLON); hs=hs_all[yr[hs_all]<=2020]; cs=cs_all[yr[cs_all]<=2020]
    for h in (3,4,5,6,8,10,12):
        ih=HRS.index(h)
        ok_h=np.isfinite(RVH[hs,ih])&(RVH[hs,ih]>0); ok_c=np.isfinite(RVH[cs,ih])&(RVH[cs,ih]>0)
        H=hs[ok_h]; C=cs[ok_c]
        drv,_=welch(np.log(RVH[H,ih]),np.log(RVH[C,ih]))
        dnf,_=welch(np.log(np.maximum(NFH[H,ih],1)),np.log(np.maximum(NFH[C,ih],1)))
        dsq,_=welch(np.log(SQH[H,ih]),np.log(SQH[C,ih]))
        say(f"| {nm} | {h:02d} | {drv:+.3f} | {dnf:+.3f} | {dsq:+.3f} | {100*dnf/drv if drv!=0 else float('nan'):.0f}% |")

# ================= S2 (B2/B3): 正規化した非対称・直接の差 =================
say("\n## S2 [B2] 漏れ出し率 s = Δlog RV(相手窓) / Δlog RV(自窓) — 処置強度で正規化すると非対称は残るか")
def win_eff(rows_h,rows_c,M):
    SH=day_sums(M,rows_h); SC=day_sums(M,rows_c)
    return welch(np.log(np.maximum(SH["rv"],1e-9)),np.log(np.maximum(SC["rv"],1e-9)))
def eff_pair(mask,nfw_own,Mown,Moth,lo=2010,hi=2020):
    hs_all,cs_all=groups(mask,nfw_own); hs=hs_all[(yr[hs_all]>=lo)&(yr[hs_all]<=hi)]; cs=cs_all[(yr[cs_all]>=lo)&(yr[cs_all]<=hi)]
    own,_=win_eff(hs,cs,Mown); oth,_=win_eff(hs,cs,Moth)
    return own,oth,hs,cs
own_uk,oth_uk,hs_uk,cs_uk = eff_pair(inset(UKO),nfLON,LONM,TWM)
own_us,oth_us,hs_us,cs_us = eff_pair(inset(USO),nfTW,TWM,LONM)
s_uk=oth_uk/own_uk; s_us=oth_us/own_us
say(f"- UKO: 自窓(LON) Δlog RV **{own_uk:+.3f}**（{math.exp(own_uk):.2f}×）・相手窓(USW) **{oth_uk:+.3f}**（{math.exp(oth_uk):.2f}×）→ **s_UKO = {s_uk:.3f}**  n {len(hs_uk)}/{len(cs_uk)}")
say(f"- USO: 自窓(USW) Δlog RV **{own_us:+.3f}**（{math.exp(own_us):.2f}×）・相手窓(LON) **{oth_us:+.3f}**（{math.exp(oth_us):.2f}×）→ **s_USO = {s_us:.3f}**  n {len(hs_us)}/{len(cs_us)}")
NB2=2000
def boot_s(hs,cs,Mown,Moth,B=NB2):
    out=np.empty(B)
    rvH_o=day_sums(Mown,hs)["rv"]; rvC_o=day_sums(Mown,cs)["rv"]
    rvH_t=day_sums(Moth,hs)["rv"]; rvC_t=day_sums(Moth,cs)["rv"]
    mH=np.isfinite(rvH_o)&np.isfinite(rvH_t)&(rvH_o>0)&(rvH_t>0)
    mC=np.isfinite(rvC_o)&np.isfinite(rvC_t)&(rvC_o>0)&(rvC_t>0)
    lHo,lHt=np.log(rvH_o[mH]),np.log(rvH_t[mH]); lCo,lCt=np.log(rvC_o[mC]),np.log(rvC_t[mC])
    ih=rng.integers(0,len(lHo),size=(B,len(lHo))); ic=rng.integers(0,len(lCo),size=(B,len(lCo)))
    o=lHo[ih].mean(1)-lCo[ic].mean(1); t=lHt[ih].mean(1)-lCt[ic].mean(1)
    out=t/o
    return out
bs_uk=boot_s(hs_uk,cs_uk,LONM,TWM); bs_us=boot_s(hs_us,cs_us,TWM,LONM)
dif=bs_uk-bs_us
lo95,hi95=np.percentile(dif,[2.5,97.5])
say(f"- **s_UKO − s_USO = {s_uk-s_us:+.3f}・日 bootstrap 95%CI [{lo95:+.3f}, {hi95:+.3f}]**（B={NB2}・CI が 0 を含めば B2 の破断条件成立）")
say(f"  - s_UKO 95%CI [{np.percentile(bs_uk,2.5):+.3f},{np.percentile(bs_uk,97.5):+.3f}]／s_USO 95%CI [{np.percentile(bs_us,2.5):+.3f},{np.percentile(bs_us,97.5):+.3f}]")

say("\n### S2b [B3] 「米休の London 朝 0.63 は英休の 0.67 より深い」を直接検定（ET03–06・在 2010-20）")
say("| 時刻 | USO Δlog RV (t) | UKO Δlog RV (t) | 差 USO−UKO | 差の t | 判定 |")
say("|---|---|---|---|---|---|")
for h in (3,4,5,6):
    ih=HRS.index(h)
    hsU=hs_us; csU=cs_us; hsK=hs_uk; csK=cs_uk
    lu=np.log(np.maximum(RVH[hsU,ih],1e-9)); lcu=np.log(np.maximum(RVH[csU,ih],1e-9))
    lk=np.log(np.maximum(RVH[hsK,ih],1e-9)); lck=np.log(np.maximum(RVH[csK,ih],1e-9))
    lu,lcu,lk,lck=[x[np.isfinite(x)] for x in (lu,lcu,lk,lck)]
    du,tu=welch(lu,lcu); dk,tk=welch(lk,lck)
    sed=math.sqrt(lu.var(ddof=1)/len(lu)+lcu.var(ddof=1)/len(lcu)+lk.var(ddof=1)/len(lk)+lck.var(ddof=1)/len(lck))
    td=(du-dk)/sed
    say(f"| ET{h:02d} | {du:+.3f} ({tu:+.1f}) | {dk:+.3f} ({tk:+.1f}) | {du-dk:+.3f} | **{td:+.2f}** | {'差あり' if abs(td)>=2 else '**区別不能**'} |")

# ================= S3 (B4): プラセボ暦族で argmin / max|t| の帰無分布 =================
say("\n## S3 [B4] 「UKO の最薄は ET03（私の窓の先頭）t −2.2」は 17 時間格子の argmin — 整合プラセボ暦で帰無を測る")
elig=np.where((~is_hol)&(~is_ev))[0]
bykey={}
for i in elig: bykey.setdefault((mon[i],wdy[i]),[]).append(i)
def pseudo_mask(real_idx,rng):
    sel=[]
    used=set()
    for i in real_idx:
        pool=bykey.get((mon[i],wdy[i]),[])
        pool=[j for j in pool if j not in used and yr[j]>=2010]
        if not pool: continue
        j=pool[rng.integers(0,len(pool))]; used.add(j); sel.append(j)
    m=np.zeros(N,bool); m[sel]=True; return m
NP=300
real_uko_idx=np.where(inset(UKO))[0]
mint_real=[];
hs_all,cs_all=groups(inset(UKO),nfLON); hsR=hs_all[yr[hs_all]<=2020]; csR=cs_all[yr[cs_all]<=2020]
prof_r=[]
for ih,h in enumerate(HRS):
    d,t=welch(np.log(np.maximum(RVH[hsR,ih],1e-9)),np.log(np.maximum(RVH[csR,ih],1e-9)))
    prof_r.append((h,math.exp(d),t))
amin_r=min(prof_r,key=lambda x:x[1]); maxt_r=max(abs(t) for _,_,t in prof_r)
say(f"- 実測 UKO: argmin ET**{amin_r[0]:02d}** 比 {amin_r[1]:.2f}× (t {amin_r[2]:+.1f})・**格子上の max|t| = {maxt_r:.2f}**")
MT=[]; MR=[]; AM=[]
for p in range(NP):
    m=pseudo_mask(real_uko_idx,rng)
    ha,ca=groups(m,nfLON); hp=ha[yr[ha]<=2020]; cp=ca[yr[ca]<=2020]
    if len(hp)<10 or len(cp)<30: continue
    pr=[]
    for ih,h in enumerate(HRS):
        d,t=welch(np.log(np.maximum(RVH[hp,ih],1e-9)),np.log(np.maximum(RVH[cp,ih],1e-9)))
        pr.append((h,math.exp(d) if np.isfinite(d) else np.nan,t))
    tt=[abs(t) for _,_,t in pr if np.isfinite(t)]
    if not tt: continue
    MT.append(max(tt)); b=min([x for x in pr if np.isfinite(x[1])],key=lambda x:x[1]); MR.append(b[1]); AM.append(b[0])
MT=np.array(MT); MR=np.array(MR)
say(f"- プラセボ暦 {len(MT)} 本（同月・同曜日・非祝日・非イベント）: **格子 max|t| の帰無 中央値 {np.median(MT):.2f}・95% 分位 {np.percentile(MT,95):.2f}**・最薄比の帰無 中央値 {np.median(MR):.2f}×・5% 分位 {np.percentile(MR,5):.2f}×")
say(f"- 実測 max|t| {maxt_r:.2f} の帰無内 分位 = **{100*np.mean(MT<=maxt_r):.0f} パーセンタイル**（p = {np.mean(MT>=maxt_r):.3f}）→ " + ("**選択の産物（B4 破断成立）**" if maxt_r < np.percentile(MT,95) else "選択では説明できない"))
say(f"- 実測 最薄比 {amin_r[1]:.2f}× の帰無内 分位 = {100*np.mean(MR<=amin_r[1]):.0f} パーセンタイル（p = {np.mean(MR<=amin_r[1]):.3f}）")
amc=pd.Series(AM).value_counts().sort_index()
say(f"- 帰無の argmin 位置の分布: " + " ".join(f"ET{int(k):02d}:{int(v)}" for k,v in amc.items()) + "（一様なら「ET03 に落ちたこと」自体に情報はない）")

# ================= S4 (B5): 2 つの帰無の較正 =================
say("\n## S4 [B5] bootstrap se と 置換 — どちらが較正されているか（同じプラセボ暦族で測る）")
rho=lambda a,b: a.sum()/b.sum()
def dboot_z(M,hs,cs,B=800):
    SH=day_sums(M,hs); SC=day_sums(M,cs)
    D=rho(SH["a"],SH["b"])-rho(SC["a"],SC["b"])
    ih=rng.integers(0,SH["n"],size=(B,SH["n"])); ic=rng.integers(0,SC["n"],size=(B,SC["n"]))
    bh=SH["a"][ih].sum(1)/SH["b"][ih].sum(1); bc=SC["a"][ic].sum(1)/SC["b"][ic].sum(1)
    se=float(np.std(bh-bc,ddof=1))
    return D,se,(D/se if se>0 else np.nan)
def dperm(M,hs,cs,B=600):
    pool=np.concatenate([hs,cs]); k=len(hs); S=day_sums(M,pool)
    a,b=S["a"],S["b"]; out=np.empty(B)
    for j in range(B):
        idx=rng.permutation(len(pool))
        out[j]=rho(a[idx[:k]],b[idx[:k]])-rho(a[idx[k:]],b[idx[k:]])
    return out
ZB=[]; ZP=[]; PP=[]
for p in range(NP):
    m=pseudo_mask(real_uko_idx,rng)
    ha,ca=groups(m,nfLON); hp=ha[yr[ha]<=2020]; cp=ca[yr[ca]<=2020]
    if len(hp)<10 or len(cp)<30: continue
    D,se,z=dboot_z(LONM,hp,cp,B=600)
    nl=dperm(LONM,hp,cp,B=400)
    ZB.append(z); ZP.append((D-nl.mean())/nl.std(ddof=1)); PP.append((np.sum(nl<=D)+1)/(len(nl)+1))
ZB=np.array(ZB); ZP=np.array(ZP); PP=np.array(PP)
say(f"- プラセボ暦 {len(ZB)} 本（処置ゼロ＝帰無が真）での D_ρ1 の検定統計量:")
say(f"  - **日クラスタ bootstrap z: 平均 {ZB.mean():+.3f}・sd {ZB.std(ddof=1):.3f}**・|z|>1.96 の割合 {100*np.mean(np.abs(ZB)>1.96):.1f}%（較正されていれば sd≈1・5%）")
say(f"  - **置換 z（(D−平均)/sd）: 平均 {ZP.mean():+.3f}・sd {ZP.std(ddof=1):.3f}**・|z|>1.96 の割合 {100*np.mean(np.abs(ZP)>1.96):.1f}%")
say(f"  - 置換 p（片側）: 平均 {PP.mean():.3f}（一様なら 0.50）・p≤0.05 の割合 {100*np.mean(PP<=0.05):.1f}%・p≤0.10 の割合 {100*np.mean(PP<=0.10):.1f}%")
verdict152 = "**候補 152 の「2 倍 反保守」は壊れた**" if 0.8<=ZB.std(ddof=1)<=1.3 else ("候補 152 は生き残り（bootstrap は実際に過小 se）" if ZB.std(ddof=1)>1.3 else "bootstrap は逆に保守的")
say(f"- 判定（事前固定 B5）: sd(z_boot) = {ZB.std(ddof=1):.3f} → {verdict152}。sd(z_perm) = {ZP.std(ddof=1):.3f} → " + ("**置換は過分散＝保守すぎ（推奨する置換物の方が悪い）**" if ZP.std(ddof=1)<0.8 else "置換も概ね較正"))

say("\n### S4b 事前決定の「薄い日」でも較正を測る（c74 の機構説明『薄い小群では負に偏る』の直接検定）")
prev=np.full(N,-1,int); prev[1:]=np.arange(N-1)
rvLON=day_sums(LONM,np.arange(N))["rv"]
pr_rv=np.where(prev>=0,rvLON[prev],np.nan)
okp=np.isfinite(pr_rv)&(~is_hol)&(~is_ev)&np.isfinite(nfLON)&(nfLON>=0.5)
thr=np.nanpercentile(pr_rv[okp],15)
thin_pool=np.where(okp&(pr_rv<=thr))[0]
say(f"- 事前決定の薄い日プール（前営業日の LON 窓 RV が下位 15%・当窓のリターンは一切使わない）: {len(thin_pool)} 日")
ZB2=[];ZP2=[];TH2=[]
for p in range(150):
    k=min(len(hsR),len(thin_pool))
    sel=rng.choice(thin_pool,size=k,replace=False)
    m=np.zeros(N,bool); m[sel]=True
    ha,ca=groups(m,nfLON); hp=ha[yr[ha]<=2020]; cp=ca[yr[ca]<=2020]
    if len(hp)<10 or len(cp)<30: continue
    d,_t=welch(np.log(np.maximum(RVH[hp,:].sum(1),1e-9)),np.log(np.maximum(RVH[cp,:].sum(1),1e-9)))
    SH=day_sums(LONM,hp); SC=day_sums(LONM,cp)
    dd,_tt=welch(np.log(np.maximum(SH["rv"],1e-9)),np.log(np.maximum(SC["rv"],1e-9)))
    TH2.append(math.exp(dd))
    D,se,z=dboot_z(LONM,hp,cp,B=600); nl=dperm(LONM,hp,cp,B=400)
    ZB2.append(z); ZP2.append((D-nl.mean())/nl.std(ddof=1))
ZB2=np.array(ZB2);ZP2=np.array(ZP2);TH2=np.array(TH2)
say(f"- 達成した薄さ 中央値 **{np.median(TH2):.2f}×**（UKO の実測 0.73× に近い regime）・{len(ZB2)} 本")
say(f"  - bootstrap z: 平均 **{ZB2.mean():+.3f}**・sd **{ZB2.std(ddof=1):.3f}**／置換 z: 平均 **{ZP2.mean():+.3f}**・sd **{ZP2.std(ddof=1):.3f}**")
say(f"  - 読み: 「薄い小群なら統計量が負に偏る」が正しければ bootstrap z の平均が負に出るはず。")

# ================= S5 (B6/B7): 置換 p と sd-z の食い違い・ジャックナイフ偏り・c69 同一セル =================
say("\n## S5 [B6] c74b R3 は**非正規な帰無を sd で標準化**して Bonferroni と比べている（p と z が矛盾）")
cells=[("UKO×LON",inset(UKO),LONM,nfLON),("UKO×USW",inset(UKO),TWM,nfTW),
       ("USO×USW",inset(USO),TWM,nfTW),("USO×LON",inset(USO),LONM,nfLON),
       ("EasterMonday×LON",inset({d for d,k in UKO.items() if k=="EasterMonday"}),LONM,nfLON),
       ("SummerBH×LON",inset({d for d,k in UKO.items() if k=="SummerBH"}),LONM,nfLON)]
from math import erf, sqrt as _sq
def z_of_p(p): # 片側 p → 等価 z
    lo,hi=-8.0,8.0
    for _ in range(200):
        mid=(lo+hi)/2
        if 0.5*(1+erf(mid/_sq(2)))<p: lo=mid
        else: hi=mid
    return (lo+hi)/2
def jack_bias(a_h,b_h,a_c,b_c):
    nh,nc=len(a_h),len(a_c); full=a_h.sum()/b_h.sum()-a_c.sum()/b_c.sum()
    jk=[]
    sa_h,sb_h,sa_c,sb_c=a_h.sum(),b_h.sum(),a_c.sum(),b_c.sum()
    for i in range(nh): jk.append((sa_h-a_h[i])/(sb_h-b_h[i])-sa_c/sb_c)
    for i in range(nc): jk.append(sa_h/sb_h-(sa_c-a_c[i])/(sb_c-b_c[i]))
    jk=np.array(jk); n=nh+nc
    return (n-1)*(jk.mean()-full)
say("\n| セル | 実測 D | 置換 平均／sd／歪度 | 置換 p（B=20000） | p の等価 z | c74b の sd-z | ジャックナイフ偏り | 中心ずらしの正当性 |")
say("|---|---|---|---|---|---|---|---|")
BIG=20000; PS={}
for nm,mask,M,nfw in cells:
    ha,ca=groups(mask,nfw); hs=ha[yr[ha]<=2020]; cs=ca[yr[ca]<=2020]
    if len(hs)<4 or len(cs)<8: continue
    SH=day_sums(M,hs); SC=day_sums(M,cs)
    D=rho(SH["a"],SH["b"])-rho(SC["a"],SC["b"])
    nl=dperm(M,hs,cs,B=BIG)
    p=(np.sum(nl<=D)+1)/(len(nl)+1); zsd=(D-nl.mean())/nl.std(ddof=1)
    sk=float(pd.Series(nl).skew())
    jb=jack_bias(SH["a"],SH["b"],SC["a"],SC["b"])
    PS[nm]=(D,p,zsd,nl.mean(),nl.std(ddof=1),jb)
    ok = "過剰補正" if abs(nl.mean())>3*abs(jb) else "妥当"
    say(f"| {nm} | {D:+.4f} | {nl.mean():+.4f}／{nl.std(ddof=1):.4f}／{sk:+.2f} | **{p:.4f}** | **{z_of_p(p):+.2f}** | {zsd:+.2f} | {jb:+.4f} | {ok} |")
pmin=min(v[1] for v in PS.values()); nm_min=[k for k,v in PS.items() if v[1]==pmin][0]
say(f"- **Bonferroni（族 6・p 基準）: 最小 p = {pmin:.4f}（{nm_min}）→ 補正後 p = {min(1,6*pmin):.4f}** → " + ("**「族補正後に生き残るセルは無い」は壊れた**" if 6*pmin<=0.05 else "族補正後も有意ではない（c74 の結論自体は維持）"))
say(f"- ただし c74b が使った **sd 基準の z は p と系統的に食い違う**（置換帰無は歪度を持つ）。「max|z| 1.91 < 2.64 ＝ 遠く及ばない」という読みは統計量の取り違えで、p 基準では {min(1,6*pmin):.3f}。")

say("\n### S5b [B7] 「c69 の z −3.62 → 置換 −1.91」は**セル違いの対比**。同一セルで縮小率を測る")
say("| セル | n_HS/n_C | bootstrap D (se・z) | 置換 p | 置換 p の等価 z | 縮小率 z_boot/z_perm |")
say("|---|---|---|---|---|---|")
for nm,S,M,nfw in (("THIN（c69 原型・戦没者込み）",set(US_THIN),TWM,nfTW),
                   ("USO（c74 清浄版）",set(USO),TWM,nfTW),
                   ("UKO×LON",set(UKO),LONM,nfLON)):
    ha,ca=groups(inset(S),nfw); hs=ha[yr[ha]<=2020]; cs=ca[yr[ca]<=2020]
    D,se,z=dboot_z(M,hs,cs,B=4000); nl=dperm(M,hs,cs,B=BIG)
    p=(np.sum(nl<=D)+1)/(len(nl)+1); ze=z_of_p(p)
    say(f"| {nm} | {len(hs)}/{len(cs)} | {D:+.4f} ({se:.4f}・z {z:+.2f}) | **{p:.4f}** | {ze:+.2f} | **{abs(z/ze) if ze!=0 else float('nan'):.2f}×** |")

# ================= S6 (B8): 交互分割 =================
say("\n## S6 [B8] 交互分割（奇年/偶年・候補 147）— PC_UK と UKO の London 朝の薄さ")
say("| セル | 分割 | n_HS/n_C | Δlog RV (t) | 比 |")
say("|---|---|---|---|---|")
for nm,mask,M,nfw in (("PC_UK（UKO×LON）",inset(UKO),LONM,nfLON),("USO×LON",inset(USO),LONM,nfLON)):
    ha,ca=groups(mask,nfw)
    for lab,sel in (("奇年",lambda v: v%2==1),("偶年",lambda v: v%2==0),("在 2010-20",lambda v:(v>=2010)&(v<=2020)),("外 2021-26",lambda v:v>=2021)):
        hs=ha[sel(yr[ha])]; cs=ca[sel(yr[ca])]
        if len(hs)<5: continue
        d,t=win_eff(hs,cs,M)
        say(f"| {nm} | {lab} | {len(hs)}/{len(cs)} | {d:+.3f} ({t:+.2f}) | {math.exp(d):.2f}× |")

say(f"\n_実行 {time.time()-T0:.1f} s・seed {SEED}・キャッシュのみ・scan 無し・発注なし・書き込みは AUREL_RESEARCH 配下のみ_")
open(OUT,"w",encoding="utf-8").write("\n".join(L)+"\n"); print("saved",OUT)
