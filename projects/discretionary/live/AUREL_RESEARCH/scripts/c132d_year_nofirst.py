# -*- coding: utf-8 -*-
"""[c132d] 2026-12-22 — 生き残った D（位置>=1）の年別プロファイル。
目的: 「2020 年に 3 資産同時に現れた」= ベンダー/配信の変化 か、連続した市場構造の漂流か を切り分ける。
読みのみ・発注ゼロ・R 不使用。出力: data/c132d_year_nofirst.md / .json"""
import os, json, time
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
DATA=os.path.join(ROOT,"data"); MAC=os.path.join(DATA,"macro")
t0=time.time(); L=[]
def say(s=""):
    print(s,flush=True); L.append(s)
R={}; rng=np.random.default_rng(13203); GAP=12; N=128
def rec(X):
    S=np.cumsum(X,axis=1); A=np.maximum.accumulate(S,axis=1)
    p=np.empty_like(S); p[:,0]=0.0; p[:,1:]=A[:,:-1]; np.maximum(p,0.0,out=p)
    return (S>p).sum(axis=1)
def asym(X): return rec(X).astype(float)-rec(-X).astype(float)
def Dv(X,B=30):
    W,n=X.shape; acc=np.zeros(W); st=np.empty(B)
    for b in range(B):
        P=rng.random((W,n)).argsort(axis=1); a=asym(np.take_along_axis(X,P,axis=1)); acc+=a; st[b]=a.mean()
    return asym(X)-acc/B, float(st.std(ddof=1))
z=np.load(os.path.join(MAC,"XAU_m5_close.npz")); ts=z["ts"].astype(np.int64); cl=z["close"].astype(float)
d=np.diff(np.log(cl)); td=ts[1:]; zero=(d==0.0)
a=np.concatenate(([0],zero.astype(np.int8),[0])); e=np.flatnonzero(np.diff(a)!=0)
rs,re=e[0::2],e[1::2]; brk=rs[(re-rs)>=GAP]; grp=np.searchsorted(brk,np.arange(len(d)),side="right")
idx=np.flatnonzero(~zero); g=grp[idx]; cnt=np.bincount(g,minlength=grp[-1]+1)
first=np.concatenate(([0],np.cumsum(cnt)))[g]; pos=np.arange(len(idx))-first
keep=pos<(cnt[g]//N)*N; sel=idx[keep]; W=len(sel)//N
X=d[sel].reshape(W,N); T=td[sel].reshape(W,N)[:,0]; wp=pos[keep].reshape(W,N)[:,0]//N
yr=np.asarray(T,dtype="datetime64[s]").astype("datetime64[Y]").astype(int)+1970
say(f"# [c132d] 生き残った D（セッション先頭窓を除く）の年別プロファイル — {time.strftime('%Y-%m-%d %H:%M')}")
say(""); say("| 年 | n(位置≥1) | D | 置換 sd | z |"); say("|---|---|---|---|---|")
for y in np.unique(yr):
    m=(yr==y)&(wp>=1)
    if m.sum()<120: say(f"| {y} | {int(m.sum())} | n/a（<120 窓） | | |"); continue
    dd,sd=Dv(X[m]); say(f"| {y} | {int(m.sum()):,} | **{dd.mean():+.4f}** | {sd:.4f} | {dd.mean()/sd:+.2f} |")
    R[int(y)]=dict(n=int(m.sum()),D=float(dd.mean()),sd=sd,z=float(dd.mean()/sd))
v=[R[y]["D"] for y in R]; say("")
say(f"- D>0 の年 = {sum(1 for x in v if x>0)}/{len(v)}・2010-2019 平均 "
    f"{np.mean([R[y]['D'] for y in R if y<2020]):+.4f}・2020-2026 平均 {np.mean([R[y]['D'] for y in R if y>=2020]):+.4f}")
say(f"\n---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・既存 npz の読みのみ・R 不使用。")
open(os.path.join(DATA,"c132d_year_nofirst.md"),"w",encoding="utf-8").write("\n".join(L))
json.dump(R,open(os.path.join(DATA,"c132d_year_nofirst.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1,default=float)
