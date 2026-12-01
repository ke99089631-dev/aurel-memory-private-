# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-01・3 走目＝**自分の反証の自己検査**]

2 走目の C1（非対称の差 t −1.77）と C2（比例帰無 g の CI）は、4 本（C2 は 8 本）の標本平均を**独立**として
se を組んだ。しかし UKO 群の対照と USO 群の対照は **89 日 共有**している。差は (C−D)−(A−B) の形なので
共有による正の共分散は分散を**下げる**＝私の se は保守的で、|t| は 1.77 より大きいはずである。
自分の反証を自分で壊す（憲章 1 条 2・補遺 C）。

やること: 4 セル（UK自窓 LON / UK相手窓 TW / US自窓 TW / US相手窓 LON）を 1 本の回帰に積み、
セル別切片＋セル別処置係数（8 パラメータ）を **日クラスタ robust（CR0・日が複数セルに現れる重なりを吸収）** で推定。
 - C1 の正しい検定 = b_US相手 − b_UK相手（クラスタ共分散つき）。
 - C2 の正しい検定 = g = b_UK相手·b_US自窓 − b_US相手·b_UK自窓 のデルタ法。
破断条件は 2 走目と同じ（C1: |t| <2 なら非対称は未検定／C2: g の 95%CI が 0 を含めば比例帰無を棄却できない）。
キャッシュのみ・scan 無し・発注なし・書き込みは AUREL_RESEARCH 配下のみ。seed 20261201。
"""
import os, time, math, datetime as dt
import numpy as np, pandas as pd
T0=time.time()
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
DATA=os.path.join(ROOT,"data"); MAC=os.path.join(DATA,"macro")
OUT_C=os.path.join(DATA,"refute_c74_venue_clock_c.md"); LC=[]
def sayc(s=""):
    print(s,flush=True); LC.append(s)
sayc(f"# [REFUTE c74 / 3 走目] 自分の C1・C2 の se を日クラスタで組み直す — {time.strftime('%Y-%m-%d %H:%M')} (scripts/refute_c74_venue_clock_c.py)")
_src=open(os.path.join(HERE,"refute_c74_venue_clock.py"),encoding="utf-8").read().split("# ================= S1")[0].split('"""')[2]
exec(_src)
OUT,L=OUT_C,LC
def say(s=""):
    print(s,flush=True); LC.append(s)

hsK,csK=groups(inset(UKO),nfLON); hsK=hsK[yr[hsK]<=2020]; csK=csK[yr[csK]<=2020]
hsU,csU=groups(inset(USO),nfTW);  hsU=hsU[yr[hsU]<=2020]; csU=csU[yr[csU]<=2020]
CELLS=[("UK_own(LON)",LONM,hsK,csK),("UK_oth(TW)",TWM,hsK,csK),
       ("US_own(TW)",TWM,hsU,csU),("US_oth(LON)",LONM,hsU,csU)]
rows=[]
for ci,(nm,M,hs,cs) in enumerate(CELLS):
    for grp_rows,tr in ((hs,1.0),(cs,0.0)):
        v=day_sums(M,grp_rows)["rv"]
        for k,i in enumerate(grp_rows):
            if np.isfinite(v[k]) and v[k]>0: rows.append((ci,tr,math.log(v[k]),i))
R=pd.DataFrame(rows,columns=["cell","treat","y","day"])
nC=len(CELLS); X=np.zeros((len(R),2*nC));
for ci in range(nC):
    X[:,ci]=(R.cell.values==ci).astype(float)
    X[:,nC+ci]=((R.cell.values==ci)&(R.treat.values==1)).astype(float)
y=R.y.values
XtX=X.T@X; beta=np.linalg.solve(XtX,X.T@y); resid=y-X@beta
XtXi=np.linalg.inv(XtX); meat=np.zeros((2*nC,2*nC))
for d,idx in R.groupby("day").indices.items():
    Xg=X[idx]; ug=resid[idx]; s=Xg.T@ug; meat+=np.outer(s,s)
V=XtXi@meat@XtXi
nd=R.day.nunique(); V*= nd/(nd-1)*(len(R)-1)/(len(R)-2*nC)
b=beta[nC:]; Vb=V[nC:,nC:]
say(f"\n_観測 {len(R)}・日クラスタ {nd}・UKO 対照と USO 対照の共有日 {len(set(csK.tolist())&set(csU.tolist()))}_")
say("\n| セル | 処置係数 Δlog RV | クラスタ se | t | 比 |")
say("|---|---|---|---|---|")
for ci,(nm,_,_,_) in enumerate(CELLS):
    say(f"| {nm} | {b[ci]:+.3f} | {math.sqrt(Vb[ci,ci]):.3f} | {b[ci]/math.sqrt(Vb[ci,ci]):+.2f} | {math.exp(b[ci]):.2f}× |")
# C1: b_US_oth - b_UK_oth  (index 3 - index 1)
c=np.zeros(nC); c[3]=1.0; c[1]=-1.0
d1=float(c@b); s1=math.sqrt(float(c@Vb@c)); t1=d1/s1
say(f"\n## C1（クラスタ版） 米休→London 朝 と 英休→米国窓 の差")
say(f"- 差 = **{d1:+.3f}**・クラスタ se **{s1:.3f}**・**t {t1:+.2f}**（2 走目の独立仮定 se 0.190・t −1.77）")
say(f"- 判定: " + ("**|t| ≥2 → 非対称は絶対値としては実在（私の C1 破断は取り下げ）**" if abs(t1)>=2 else "**|t| <2 → 非対称は依然 未検定（C1 破断は維持）**"))
# C2: g = b1*b4 - b3*b2 with b1=UK_oth(1), b2=UK_own(0), b3=US_oth(3), b4=US_own(2)
b1,b2,b3,b4=b[1],b[0],b[3],b[2]
g=b1*b4-b3*b2
gr=np.zeros(nC); gr[1]=b4; gr[0]=-b3; gr[3]=-b2; gr[2]=b1
sg=math.sqrt(float(gr@Vb@gr))
say(f"\n## C2（クラスタ版・デルタ法） 比例漏れ出しの帰無 g = 0")
say(f"- g = **{g:+.4f}**・se **{sg:.4f}**・t **{g/sg:+.2f}**・95%CI [{g-1.96*sg:+.4f}, {g+1.96*sg:+.4f}]")
say(f"- 漏れ出し率 s_UK = {b1/b2:.3f}／s_US = {b3/b4:.3f}")
say(f"- 判定: " + ("**CI が 0 を含む → 比例漏れ出しを棄却できない（C2 破断 維持）**" if abs(g/sg)<1.96 else "比例帰無を棄却＝正規化後も非対称"))
say(f"\n_実行 {time.time()-T0:.1f} s・seed {SEED}・キャッシュのみ・発注なし・書き込みは AUREL_RESEARCH 配下のみ_")
open(OUT_C,"w",encoding="utf-8").write("\n".join(LC)+"\n"); print("saved",OUT_C)
