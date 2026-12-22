# -*- coding: utf-8 -*-
"""[c132e] 2026-12-22 — 最強の反証を数値化する:
c132c の符号乱択帰無は 2 seed で [-0.41, +0.09] に散った。生き残り D=+0.42 と同じ桁。
=> 置換 sd（標本条件つき）が、本当に必要な不確実性を過小評価しているのでは。
10 反復の符号乱択帰無で「帰無の実現分散」を測り、生き残り D を正しい尺度で測り直す。
読みのみ・発注ゼロ・R 不使用。出力: data/c132e_nulldisp.md / .json"""
import os, json, time
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
DATA=os.path.join(ROOT,"data"); MAC=os.path.join(DATA,"macro")
t0=time.time(); L=[]
def say(s=""):
    print(s,flush=True); L.append(s)
R={}; rng=np.random.default_rng(13204); GAP=12; N=128; T2020=1577836800; T2023=1672531200
def rec(X):
    S=np.cumsum(X,axis=1); A=np.maximum.accumulate(S,axis=1)
    p=np.empty_like(S); p[:,0]=0.0; p[:,1:]=A[:,:-1]; np.maximum(p,0.0,out=p)
    return (S>p).sum(axis=1)
def asym(X): return rec(X).astype(float)-rec(-X).astype(float)
def Dm(X,B=20,rg=None):
    rg=rg or rng; W,n=X.shape; acc=np.zeros(W); st=np.empty(B)
    for b in range(B):
        P=rg.random((W,n)).argsort(axis=1); a=asym(np.take_along_axis(X,P,axis=1)); acc+=a; st[b]=a.mean()
    return float((asym(X)-acc/B).mean()), float(st.std(ddof=1))
def prep(f):
    z=np.load(os.path.join(MAC,f)); ts=z["ts"].astype(np.int64); cl=z["close"].astype(float)
    d=np.diff(np.log(cl)); td=ts[1:]; zero=(d==0.0)
    a=np.concatenate(([0],zero.astype(np.int8),[0])); e=np.flatnonzero(np.diff(a)!=0)
    rs,re=e[0::2],e[1::2]; brk=rs[(re-rs)>=GAP]; grp=np.searchsorted(brk,np.arange(len(d)),side="right")
    idx=np.flatnonzero(~zero); g=grp[idx]; cnt=np.bincount(g,minlength=grp[-1]+1)
    fi=np.concatenate(([0],np.cumsum(cnt)))[g]; pos=np.arange(len(idx))-fi
    keep=pos<(cnt[g]//N)*N; sel=idx[keep]; W=len(sel)//N
    return d[sel].reshape(W,N), td[sel].reshape(W,N)[:,0], pos[keep].reshape(W,N)[:,0]//N
say(f"# [c132e] 帰無の実現分散 vs 生き残り D — {time.strftime('%Y-%m-%d %H:%M')}")
say(""); say("符号乱択帰無（`|Δ|` の並び＝ボラ・クラスタリングと裾を保存・符号だけ対称化）を **10 反復**。")
say("理論値 D=0。10 反復の sd が「この標本サイズで D がどれだけ揺れるか」の正しい尺度。"); say("")
say("| 資産・窓（位置≥1） | n | 観測 D | 置換 sd（標本条件つき） | **帰無 10 反復の sd** | 帰無の平均 | 正しい z = D/帰無sd |")
say("|---|---|---|---|---|---|---|")
for a,f,nm,fn in [("XAU","XAU_m5_close.npz","OOS 2020-2026H1",lambda t:t>=T2020),
                  ("XAU","XAU_m5_close.npz","IS 2010-2019",lambda t:t<T2020),
                  ("US500","US500_m5_close.npz","OOS' 2023-2026H1",lambda t:t>=T2023),
                  ("US100","US100_m5_close.npz","OOS' 2023-2026H1",lambda t:t>=T2023)]:
    X,T,wp=prep(f); m=fn(T)&(wp>=1); Xm=X[m]
    if len(Xm)<200: continue
    dob,sdp=Dm(Xm)
    aX=np.abs(Xm); nn=[]
    for s in range(10):
        rg=np.random.default_rng(5000+s); sg=rg.integers(0,2,aX.shape)*2-1
        nn.append(Dm(aX*sg,B=20,rg=rg)[0])
    nn=np.array(nn); sdn=float(nn.std(ddof=1))
    say(f"| {a} {nm} | {len(Xm):,} | **{dob:+.4f}** | {sdp:.4f} | **{sdn:.4f}** | {nn.mean():+.4f} | **{dob/sdn:+.2f}** |")
    R[f"{a}|{nm}"]=dict(n=int(len(Xm)),D=dob,sd_perm=sdp,sd_null=sdn,null_mean=float(nn.mean()),
                        z_correct=float(dob/sdn),nulls=nn.tolist(),ratio=float(sdn/sdp))
say("")
for k,v in R.items():
    say(f"- `{k}`: 帰無 sd / 置換 sd = **{v['ratio']:.2f}×**（置換 sd は不確実性を {1/v['ratio']:.0%} に過小評価）")
say(f"\n---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・既存 npz の読みのみ・R 不使用。")
open(os.path.join(DATA,"c132e_nulldisp.md"),"w",encoding="utf-8").write("\n".join(L))
json.dump(R,open(os.path.join(DATA,"c132e_nulldisp.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1,default=float)
