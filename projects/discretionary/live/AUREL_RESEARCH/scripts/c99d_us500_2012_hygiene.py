# -*- coding: utf-8 -*-
"""[cycle99d] c99 が偶然見つけた衛生: US500 の E[RS+/RV] が 2012 だけ 0.644（他年 0.488-0.516）。
npz の欠陥か実体かを年別の足数・flat 率・非 flat 足の符号比・1 足あたり |r| で切り分ける。既存キャッシュのみ。"""
import os, time, datetime as dt, numpy as np, pandas as pd
T0=time.time(); HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
MAC=os.path.join(ROOT,"data","macro"); OUT=os.path.join(ROOT,"data","c99d_us500_2012_hygiene.md")
L=[]
def say(s=""): print(s,flush=True); L.append(s)
say(f"# [cycle99d] US500 npz 2012 の符号非対称は欠陥か — {time.strftime('%Y-%m-%d %H:%M')}")
for sym in ("US500","US100","XAU"):
    p=os.path.join(MAC,f"{sym}_m5_close.npz")
    if not os.path.exists(p): continue
    z=np.load(p); ts=z["ts"].astype(np.int64); C=z["close"].astype(float)
    lc=np.log(C); r=np.zeros(len(C)); r[1:]=np.diff(lc)
    yr=pd.to_datetime(ts,unit="s",utc=True).year.values
    say(""); say(f"## {sym}")
    say("| year | 足数 | flat% | 非flat足 up% | 分散の up share | 中位\|r\| bp | 価格 中位 |")
    say("|---|---|---|---|---|---|---|")
    for y in sorted(set(yr.tolist())):
        m=yr==y; rr=r[m]; nz=rr!=0.0
        if nz.sum()<100: continue
        up=(rr[nz]>0).mean(); sh=(rr[nz][rr[nz]>0]**2).sum()/ (rr[nz]**2).sum()
        say(f"| {y} | {m.sum()} | {100*(1-nz.mean()):.1f} | {100*up:.2f} | {sh:.4f} | {np.median(np.abs(rr[nz]))*1e4:.2f} | {np.median(C[m]):.1f} |")
say(""); say(f"- 所要 {time.time()-T0:.1f} s")
open(OUT,"w",encoding="utf-8").write("\n".join(L)+"\n")
