# -*- coding: utf-8 -*-
"""[cycle99e] 記述のみ（事後・検定ではない）。c99d で見えた「非 flat 足の up 本数シェア >50% なのに
分散の up シェア <50%」= 小さい上げが頻繁・大きい下げが稀 という形が、年間トレンドの符号に追随するかを
年別 Spearman で**記述**する。c41 の「年別 γ は年間トレンドに追随（ρ +0.69・14/17）」の独立な第 2 統計。
事後なので判定には使わない（backlog の前向き 1 セルへ渡す）。既存キャッシュのみ。"""
import os, time, numpy as np, pandas as pd
from scipy import stats
T0=time.time(); HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
MAC=os.path.join(ROOT,"data","macro"); OUT=os.path.join(ROOT,"data","c99e_shape_vs_trend.md")
L=[]
def say(s=""): print(s,flush=True); L.append(s)
say(f"# [cycle99e・記述/事後] 符号構成の「形」は年間トレンドに追随するか — {time.strftime('%Y-%m-%d %H:%M')}")
say("- 事後の記述であり検定ではない（憲章 5 条: 結果を見て立てた仮説は新データで再評価）。")
for sym in ("XAU","US500","US100"):
    p=os.path.join(MAC,f"{sym}_m5_close.npz")
    if not os.path.exists(p): continue
    z=np.load(p); ts=z["ts"].astype(np.int64); C=z["close"].astype(float)
    lc=np.log(C); r=np.zeros(len(C)); r[1:]=np.diff(lc)
    yr=pd.to_datetime(ts,unit="s",utc=True).year.values
    rows=[]
    for y in sorted(set(yr.tolist())):
        m=yr==y; rr=r[m]; nz=rr!=0.0
        if nz.sum()<1000: continue
        if sym!="XAU" and y<=2013: continue           # c99d の衛生（flat 80%・片側量子化）で除外
        cnt=(rr[nz]>0).mean(); var=(rr[nz][rr[nz]>0]**2).sum()/(rr[nz]**2).sum()
        ann=(lc[m][-1]-lc[m][0])*100
        rows.append((y,cnt*100,var,(cnt-var)*100,ann))
    A=np.array([[a[1],a[2],a[3],a[4]] for a in rows])
    say(""); say(f"## {sym}（n年 {len(rows)}）")
    say("| year | up本数% | 分散upシェア | 形 SH=本数−分散 (pp) | 年リターン% |")
    say("|---|---|---|---|---|")
    for y,c_,v_,sh,an in rows: say(f"| {y} | {c_:.2f} | {v_:.4f} | {sh:+.2f} | {an:+.1f} |")
    for nm,col in (("分散upシェア",1),("形 SH",2)):
        rho,pv=stats.spearmanr(A[:,col],A[:,3]); pe=stats.pearsonr(A[:,col],A[:,3])
        agree=np.mean(np.sign(A[:,col]-(0.5 if col==1 else 0.0))==np.sign(A[:,3]))
        say(f"- Spearman({nm}, 年リターン) **{rho:+.3f}**（p {pv:.4f}・Pearson {pe[0]:+.3f}）"
            f"・符号一致 {agree*100:.0f}%（{int(agree*len(rows))}/{len(rows)}）")
say(""); say(f"- 所要 {time.time()-T0:.1f} s")
open(OUT,"w",encoding="utf-8").write("\n".join(L)+"\n")
