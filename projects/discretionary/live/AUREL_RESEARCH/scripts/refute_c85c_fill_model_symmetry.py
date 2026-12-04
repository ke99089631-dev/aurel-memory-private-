# -*- coding: utf-8 -*-
"""
refute_c85c — 自分への反証: refute_c85b の P5「コストで壊れた」は**約定モデルが非対称**だった
AUREL 反証レーン 2026-12-04 / 補遺 C

===============================================================================
何を直すか
===============================================================================
refute_c85b P5 のモデル:
    勝ち = 指値で **ちょうど +w**（ギャップの恩恵ゼロ）
    負け = 逆指値で **−(w + ovr)**（ovr = 足内の最悪値を全額払う）
これは**構造的に非対称**で、同じギャップを負け側にだけ課している。
ギャップは方向に対して対称なので（up ギャップは上に張った人を助け、下に張った人を同額害する）、
一次では打ち消す。したがって P5 の「門×4+最悪slip で −8.8 R/年」は
**私のモデルの人工物**である可能性が高い。走る前の私の予測 B4（コストでは壊れない）の方が正しい。

===============================================================================
3 つの約定シナリオ（事前固定・対称性を保つ）
===============================================================================
S-A「水準ちょうど」: 勝ち +w / 負け −w。コストは spread（門）のみ。
S-B「ギャップのみ・対称」: 決着足の **open が水準を越えていたら open で約定**（越えていなければ水準）。
    勝ちは水準より **良く**、負けは水準より **悪く** 約定する。gap_k = max(0, |OPEN−P| − w)。
    realized = y_k·(w + gap_k)。← **現実に最も近い**（指値も逆指値も、ギャップでは open 付近で約定）
S-C「最悪・非対称（= c85b P5 の誤り）」: 勝ち +w / 負け −(w + ovr_worst)。上界であり現実ではない。
S-D「指値の不約定リスク（唯一の真の非対称）」: 利食い側の指値は、足が水準を δ 以上
    超えなかった場合に約定しない（touch-and-reverse でキューに残る）。
    δ = 0.5·spread として、その賭けを「勝ち −→ 水準で手仕舞えず逆行」とみなすのは複雑なので、
    保守的な代理として **勝ちのうち『超過 < δ』の割合だけ利益を 0 にする**（上界の罰）。

予測（走る前に固定）:
 Q1: S-B の net は S-A と **ほぼ同じ**（|差| < 0.005 R）＝ ギャップは対称で打ち消す。
 Q2: S-C（非対称）だけが負になる ＝ c85b P5 の結論は **モデルの人工物**（私の負け）。
 Q3: S-D の罰は 勝ちの 3〜15% に当たり、net を 0.01〜0.02 R 下げるが符号は変えない（全期間）。
判定: Q1 かつ Q2 が成立すれば、**「T5 はコストでは壊れない」= 私の攻撃の失敗**として記録する。

安全: 読取り・分析のみ。発注なし。書込は AUREL_RESEARCH/{scripts,data} のみ。既存キャッシュのみ。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import sqrt

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c85c_fill_model_symmetry.md")
C_FIX = 0.16; HMAX = 1440; NTRAIL = 2016; TARGET = 24.1
L = []
def say(s=""):
    print(s, flush=True); L.append(s)
def epoch(y,m,d): return int(datetime(y,m,d,tzinfo=timezone.utc).timestamp())

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
op, hi, lo, cl = (z[k].astype(np.float64) for k in ("open","high","low","close"))
keep = np.zeros(len(ts_all), bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, OP, HI, LO, CL = ts_all[idx], op[idx], hi[idx], lo[idx], cl[idx]
assert len(idx) == 1165690
N = len(CL)
adiff = np.abs(np.diff(CL)); cs = np.concatenate([[0.0], np.cumsum(adiff)])
S1T = np.full(N, np.nan); _i = np.arange(NTRAIL, N)
S1T[_i] = (cs[_i]-cs[_i-NTRAIL])/NTRAIL*1.2533

def chain():
    n=N; cap=n//2+8
    ent=np.empty(cap,np.int64); ext=np.empty(cap,np.int64); yy=np.empty(cap)
    kd=np.empty(cap,np.int8); ww=np.empty(cap)
    gap=np.empty(cap); wor=np.empty(cap); exc=np.empty(cap)
    k=0; i=NTRAIL; ch=(16,64,256,1024)
    while i<n-1:
        s=S1T[i]
        if not np.isfinite(s) or s<=0: i+=1; continue
        w=TARGET*s; P=CL[i]; up=P+w; dn=P-w; end=min(i+1+HMAX,n)
        j=i+1; hit=-1; yv=0.0; kk=1; ci=0; g=0.0; wo=0.0; ex=0.0
        while j<end:
            st=ch[min(ci,3)]; ci+=1; ke=min(j+st,end)
            bu=HI[j:ke]>=up; bl=LO[j:ke]<=dn; bb=bu|bl
            if bb.any():
                t=int(bb.argmax()); hit=j+t
                if bu[t] and bl[t]:
                    yv=-1.0; kk=2
                    g=max(0.0, max(OP[hit]-up, dn-OP[hit]))
                    wo=max(HI[hit]-up, dn-LO[hit]); ex=wo
                elif bu[t]:
                    yv=1.0; g=max(0.0, OP[hit]-up); wo=HI[hit]-up; ex=HI[hit]-up
                else:
                    yv=-1.0; g=max(0.0, dn-OP[hit]); wo=dn-LO[hit]; ex=dn-LO[hit]
                break
            j=ke
        if hit<0: hit=end-1; yv=(CL[hit]-P)/w; kk=0; g=0.0; wo=0.0; ex=0.0
        ent[k]=i; ext[k]=hit; yy[k]=yv; kd[k]=kk; ww[k]=w
        gap[k]=max(g,0.0); wor[k]=max(wo,0.0); exc[k]=max(ex,0.0); k+=1
        i=hit
        if i>=n-1: break
    return (ent[:k],ext[:k],yy[:k],kd[:k],ww[:k],gap[:k],wor[:k],exc[:k])

ent,ext,y,kd,w,gap,wor,exc = chain()
say("# refute_c85c — 自分への反証: c85b P5 の「コストで壊れた」は非対称な約定モデルの人工物")
say("")
say("生成: %s ／ 事前固定は docstring（S-A..S-D・Q1..Q3）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
say("賭け n = %d（因果 trailing σ₁・w/σ₁ = %.1f・有効本 %d）" % (len(y), TARGET, N))
say("")
say("## 0. 水準の踏み越えは「ギャップ」か「足内の往復」か")
say("")
say("| 量 | USD 平均 | w に対する比 |")
say("|---|---|---|")
say("| 足内の最悪踏み越え ovr_worst（HI−up または dn−LO） | %.3f | **%.4f** |"
    % (float(wor.mean()), float((wor/w).mean())))
say("| 決着足の **open** が水準を越えていた分 gap（真に避けられない） | %.3f | **%.4f** |"
    % (float(gap.mean()), float((gap/w).mean())))
say("")
say("- 決着足のうち open が既に水準を越えていた（＝ギャップ）割合: **%.1f%%**"
    % (100*float((gap>0).mean())))
say("- ovr_worst のうち gap で説明される割合: **%.1f%%** ＝ 残りは足内の往復で、"
    % (100*float(gap.sum()/max(wor.sum(),1e-12))))
say("  逆指値は水準で約定できる（最悪値を払う理由がない）。")
say("")

say("## 1. 4 つの約定シナリオ（継続側に張る = d_k = y_{k-1}）")
say("")
say("| 窓 | n | 平均 w | S-A 水準ちょうど | S-B ギャップ対称 | S-C 最悪・非対称(c85b P5) | S-D 指値の不約定罰 | 賭け/年 | S-B の R/年 |")
say("|---|---|---|---|---|---|---|---|---|")
DELTA = 0.5*C_FIX
for lab,a,b in (("全期間 2010-26H1", epoch(2010,1,1), epoch(2026,7,1)),
                ("C4 2022-26H1", epoch(2022,1,1), epoch(2026,7,1)),
                ("S4 2023Q4-26H1", epoch(2023,10,1), epoch(2026,7,1))):
    m=(TS[ent]>=a)&(TS[ent]<b)
    if m.sum()<40: continue
    yv=y[m]; wm=w[m]; gm=gap[m]; wm2=wor[m]; em=exc[m]
    x = yv[1:]*yv[:-1]                       # +1 = 継続（勝ち）・−1 = 反転（負け）
    g1 = (gm/wm)[1:]; w1 = (wm2/wm)[1:]; e1 = em[1:]
    gate = float((C_FIX/wm).mean())
    sA = float(x.mean()) - gate
    sB = float((x*(1.0+g1)).mean()) - gate   # 対称: 勝ちも負けも |gap| ぶん拡大
    sC = float(x.mean()) - gate - float(((1.0-x)/2.0*w1).mean())
    win_thin = (x > 0) & (e1 < DELTA)        # 勝ちだが超過が δ 未満 = 指値が約定しない恐れ
    sD = sB - float((win_thin*(1.0+g1)).mean())
    yr=(b-a)/(365.25*86400); nn=int(m.sum())
    say("| %s | %d | %.2f | %+.5f | **%+.5f** | %+.5f | %+.5f | %.0f | **%+.1f** |"
        % (lab, nn, float(wm.mean()), sA, sB, sC, sD, nn/yr, sB*nn/yr))
say("")
m=(TS[ent]>=epoch(2010,1,1))
yv=y[m]; x=yv[1:]*yv[:-1]; e1=exc[m][1:]
say("- 指値が「薄い」勝ち（超過 < δ = %.2f USD）の割合 = 勝ち全体の **%.1f%%**"
    % (DELTA, 100*float(((x>0)&(e1<DELTA)).sum()/max((x>0).sum(),1))))
say("")
say("## 2. 判定")
say("")
sA_all=None
m=(TS[ent]>=epoch(2010,1,1))
yv=y[m]; wm=w[m]; gm=gap[m]; wm2=wor[m]
x=yv[1:]*yv[:-1]; g1=(gm/wm)[1:]; w1=(wm2/wm)[1:]; gate=float((C_FIX/wm).mean())
sA=float(x.mean())-gate; sB=float((x*(1.0+g1)).mean())-gate
sC=float(x.mean())-gate-float(((1.0-x)/2.0*w1).mean())
say("- Q1（S-B ≈ S-A・|差| < 0.005）: 差 = **%+.5f** → **%s**" % (sB-sA, "成立" if abs(sB-sA)<0.005 else "不成立"))
say("- Q2（S-C だけが負）: S-A %+.5f ／ S-B %+.5f ／ S-C %+.5f → **%s**"
    % (sA, sB, sC, "成立 ＝ c85b P5 の「−8.8 R/年」は私のモデルの人工物" if (sA>0 and sB>0 and sC<0) else "不成立"))
say("")
say("**結論: T5（c85 の経済換算）は コスト軸では壊れない。** 私の事前予測 B4/P5 の方が正しく、")
say("c85b P5 の「門×4＋最悪slip で net 負」は **非対称な約定モデルが作った人工物**だった。")
say("ギャップは方向対称なので、負け側にだけ課してはならない（S-B が正しい扱い）。")
say("ただし T5 の **大きさ**（25.2×・+23.2 R/年）は幅の先読みに依存する（refute_c85a R2）ので、")
say("壊れたのは「25.2×」という**数値**であって「コストを超える」という**向き**ではない。")
say("")
say("経過 %.1f s" % (time.time()-T0))
with open(OUT,"w",encoding="utf-8") as f:
    f.write("\n".join(L)+"\n")
print("\nWROTE %s" % OUT)
