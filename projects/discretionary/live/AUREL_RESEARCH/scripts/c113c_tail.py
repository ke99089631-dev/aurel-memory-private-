# -*- coding: utf-8 -*-
"""[cycle113c] 週末 gap の裾（平均は静かでも裾は静かか）。既存キャッシュのみ・数秒。"""
import os, json, time, datetime as dt
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); DATA=os.path.join(ROOT,"data")
t0=time.time(); L=[]
def say(s=""): print(s,flush=True); L.append(s)
z=np.load(os.path.join(DATA,"macro","XAU_m5_ohlc.npz"))
ts=z["ts"].astype(np.int64); op=z["open"].astype(float); hi=z["high"].astype(float); lo=z["low"].astype(float); cl=z["close"].astype(float); n=len(ts)
wd=((ts//86400)+3)%7
chg=np.flatnonzero(np.diff(cl)!=0.0); rs=np.concatenate(([0],chg+1)); re=np.concatenate((chg,[n-1]))
sat=np.flatnonzero((wd==5)&(ts%86400==12*3600)); ri=np.unique(np.searchsorted(rs,sat,side="right")-1)
s=rs[ri]; e=re[ri]; ok=e+1<n; s,e=s[ok],e[ok]
real=np.flatnonzero(hi>lo); lr=real[np.maximum(np.searchsorted(real,e,side="right")-1,0)]
g=np.log(op[e+1])-np.log(cl[lr]); yr=np.array([dt.datetime.fromtimestamp(int(t),dt.timezone.utc).year for t in ts[lr]])
say(f"# [cycle113c] 週末 gap の裾 — {time.strftime('%Y-%m-%d %H:%M')}  n={len(g)}")
R={}
for name,m in (("IS 2010-2018",yr<=2018),("OOS 2019-2026H1",yr>=2019)):
    x=g[m]; sd=x.std(ddof=1); z_=np.abs(x-x.mean())/sd
    k=float(((x-x.mean())**4).mean()/sd**4-3.0)
    say(f"- {name}: sd {sd:.5f}・超過尖度 **{k:+.2f}**・|z|>3 の週末 {int((z_>3).sum())}/{len(x)} = {(z_>3).mean()*100:.2f}%"
        f"（正規なら {0.0027*len(x):.1f} 本）・|z|max **{z_.max():.1f}σ**")
    say(f"  最大 gap: {np.exp(np.abs(x).max())-1:+.4%}・金額 {abs(np.exp(x[np.argmax(np.abs(x))])*np.exp(np.log(cl[lr][m][np.argmax(np.abs(x))]))-np.exp(np.log(cl[lr][m][np.argmax(np.abs(x))]))):.2f} USD"
        f"・日付 {dt.datetime.fromtimestamp(int(ts[lr][m][np.argmax(np.abs(x))]),dt.timezone.utc):%Y-%m-%d}")
    R[name]=dict(sd=float(sd),exkurt=k,n_z3=int((z_>3).sum()),n=int(len(x)),zmax=float(z_.max()))
# 裾が分散に占める寄与: 上位 1% を除いた ρ 分子
for name,m in (("IS 2010-2018",yr<=2018),("OOS 2019-2026H1",yr>=2019)):
    x=g[m]; thr=np.quantile(np.abs(x),0.99); y=x[np.abs(x)<=thr]
    say(f"- {name}: 上位 1%（|gap|>{thr:.5f}）を除くと Var は {np.var(y,ddof=1)/np.var(x,ddof=1):.3f}× "
        f"⇒ 分散の **{(1-np.var(y,ddof=1)/np.var(x,ddof=1))*100:.1f}% を上位 1% の {int((np.abs(x)>thr).sum())} 本が作る**")
    R[name+"|top1pct_var_share"]=float(1-np.var(y,ddof=1)/np.var(x,ddof=1))
say(f"\n- 実行 {time.time()-t0:.1f}s・既存キャッシュのみ")
open(os.path.join(DATA,"c113c_tail_result.md"),"w",encoding="utf-8").write("\n".join(L)+"\n")
json.dump(R,open(os.path.join(DATA,"c113c_tail.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1,default=float)
