# -*- coding: utf-8 -*-
"""cycle129d - IS/OOS reproducibility of the ONLY surviving claim (2nd moment),
   + the f-crossover table, + the growth-rate translation that respects supp.D2."""
import json, os, time
import numpy as np
T0=time.time()
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIP_LO,CLIP_HI,BURNIN=0.25,4.00,1000
d=json.load(open(os.path.join(ROOT,"data","c1_reaccel_paths_2010_2026.json"),encoding="utf-8"))
tr=sorted(d["trades"],key=lambda t:t["entry_time"])
R=np.array([t["R"] for t in tr],float); year=np.array([t["year"] for t in tr],int)
n=len(R); a=np.abs(R); cum=np.concatenate([[0.0],np.cumsum(a)])
def weights(K):
    s=np.full(n,np.nan); idx=np.arange(K,n); s[idx]=(cum[idx]-cum[idx-K])/K
    sv=np.nan_to_num(s); vl=(~np.isnan(s)).astype(float)
    cs=np.concatenate([[0.0],np.cumsum(sv)]); cc=np.concatenate([[0.0],np.cumsum(vl)])
    b=np.full(n,np.nan); i=np.arange(1,n); b[i]=np.where(cc[i]>0,cs[i]/np.maximum(cc[i],1),np.nan)
    w=np.ones(n); ok=(~np.isnan(s))&(~np.isnan(b))&(s>0)
    w[ok]=np.clip(b[ok]/s[ok],CLIP_LO,CLIP_HI); w[:BURNIN]=1.0; return w
W={K:weights(K) for K in (25,50,250)}
ev=np.arange(n)>=BURNIN
WIN={"IS_2010_17":ev&(year<=2017),"OOS_2018_26":ev&(year>=2018),
     "recent_2022_26":ev&(year>=2022),"OOS_2018_21":ev&(year>=2018)&(year<=2021)}
res={"D1_second_moment_reproducibility":{}}
for wn_,mask in WIN.items():
    r=R[mask]; m=len(r); row={}
    for K,w_ in W.items():
        w=w_[mask]; wb=float(w.mean()); wnorm=w/wb
        v_flat=float(np.var(r,ddof=1)); v_al=float(np.var(wnorm*r,ddof=1))
        null=np.empty(m-1)
        for k in range(1,m): null[k-1]=np.var((np.roll(w,k)/wb)*r,ddof=1)
        row[f"K{K}"]={"n":m,"var_flat":v_flat,"var_aligned":v_al,"var_null_mean":float(null.mean()),
            "align_pct":100*(1-v_al/float(null.mean())),
            "p":float((np.sum(null<=v_al)+1)/m),"z":float((v_al-null.mean())/null.std(ddof=1)),
            "mean_R":float(r.mean())}
    res["D1_second_moment_reproducibility"][wn_]=row
    s=" | ".join(f"K{K}: {row[f'K{K}']['align_pct']:+.2f}% p={row[f'K{K}']['p']:.4f} z={row[f'K{K}']['z']:+.2f}" for K in (25,50,250))
    print(f"[D1] {wn_:14s} n={row['K25']['n']:5d} meanR={row['K25']['mean_R']:+.4f}  {s}")
# D2: f-crossover on OOS, leverage matched, K=50
mask=WIN["OOS_2018_26"]; r=R[mask]; m=len(r); w=W[50][mask]; wb=float(w.mean()); wnorm=w/wb
rng=np.random.default_rng(20261222); sh=rng.integers(1,m,size=2000)
tab={}
for f in (0.01,0.02,0.05,0.10,0.15,0.20):
    base=float(np.mean(np.log1p(f*r))); g=float(np.mean(np.log1p(f*wnorm*r)))-base
    gn=np.array([float(np.mean(np.log1p(f*(np.roll(w,int(s))/wb)*r)))-base for s in sh])
    tab[str(f)]={"dG_vs_flat":g,"null_mean":float(gn.mean()),
                 "dG_vs_misaligned":g-float(gn.mean()),
                 "p":float((np.sum(gn>=g)+1)/2001),
                 "z":float((g-gn.mean())/gn.std(ddof=1))}
    print(f"[D2] f={f:<5} dG_vs_misaligned={tab[str(f)]['dG_vs_misaligned']:+.3e} z={tab[str(f)]['z']:+.2f} p={tab[str(f)]['p']:.4f}")
res["D2_f_crossover_K50_levmatched_OOS"]=tab
# D3: supp.D2-compliant translation -> relative growth, not absolute R
ap=res["D1_second_moment_reproducibility"]["OOS_2018_26"]["K50"]["align_pct"]/100.0
res["D3_translation"]={"alignment_var_reduction_OOS":ap,
 "max_log_growth_is_mu2_over_2sigma2":"a (1-c) variance cut raises max growth by 1/(1-c)",
 "relative_growth_uplift_pct":100*(1/(1-ap)-1),
 "caveat":"16y/OOS mean R is negative so there is no positive growth to amplify here; "
          "the number is a RELATIVE multiplier on whatever growth the live regime has (supp.D2)."}
print(f"[D3] alignment var cut {100*ap:.2f}% -> max-log-growth uplift {res['D3_translation']['relative_growth_uplift_pct']:+.2f}% RELATIVE")
res["meta"]={"runtime_sec":round(time.time()-T0,1)}
json.dump(res,open(os.path.join(ROOT,"data","c129d_reproduce.json"),"w",encoding="utf-8"),indent=1,ensure_ascii=False)
print(f"[done] {res['meta']['runtime_sec']}s")
