# -*- coding: utf-8 -*-
"""cycle129e - price the strongest counter-argument (supp.C): leverage-matched, what does the
   3.7% variance cut COST in mean? And is the shift null contaminated near s=0 (rf128 sec.8)?"""
import json,os,numpy as np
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
    w=np.ones(n); ok=(~np.isnan(s))&(~np.isnan(b))&(s>0); w[ok]=np.clip(b[ok]/s[ok],CLIP_LO,CLIP_HI)
    w[:BURNIN]=1.0; return w
out={}
for K in (50,250):
    m_=(np.arange(n)>=BURNIN)&(year>=2018); r=R[m_]; w=weights(K)[m_]; M=len(r)
    wn=w/w.mean()
    mu_f=float(r.mean()); mu_a=float(np.mean(wn*r))
    nullmu=np.array([float(np.mean((np.roll(w,k)/w.mean())*r)) for k in range(1,M)])
    nullv=np.array([float(np.var((np.roll(w,k)/w.mean())*r,ddof=1)) for k in range(1,M)])
    v_a=float(np.var(wn*r,ddof=1))
    far=np.array([k for k in range(1,M) if min(k,M-k)>500])-1   # drop shifts near s=0/M (rf128 sec.8)
    # top/bottom decile of |R|: where does the weight go?
    q=np.quantile(np.abs(r),[0.9,0.99])
    out[f"K{K}"]={
      "mean_flat":mu_f,"mean_aligned_levmatched":mu_a,
      "mean_cost_abs":mu_a-mu_f,"mean_cost_pct_of_|mean|":100*(mu_a-mu_f)/abs(mu_f),
      "mean_null_mean":float(nullmu.mean()),
      "p_mean_vs_null":float((np.sum(nullmu<=mu_a)+1)/M),
      "var_aligned":v_a,"var_null_mean_ALL":float(nullv.mean()),
      "p_var_ALL":float((np.sum(nullv<=v_a)+1)/M),
      "var_null_mean_FAR":float(nullv[far].mean()),
      "p_var_FAR_only":float((np.sum(nullv[far]<=v_a)+1)/(len(far)+1)),
      "mean_w_on_top1pct_absR":float(wn[np.abs(r)>=q[1]].mean()),
      "mean_w_on_top10pct_absR":float(wn[np.abs(r)>=q[0]].mean()),
      "mean_w_on_rest":float(wn[np.abs(r)<q[0]].mean()),
      "sum_wR_top10pct_vs_flat":float((wn*r)[np.abs(r)>=q[0]].sum()/r[np.abs(r)>=q[0]].sum())}
    o=out[f"K{K}"]
    print(f"[E] K{K}: mean {mu_f:+.5f} -> {mu_a:+.5f} (cost {o['mean_cost_abs']:+.5f} = "
          f"{o['mean_cost_pct_of_|mean|']:+.2f}% of |mean|, p_vs_null={o['p_mean_vs_null']:.4f})")
    print(f"      var p ALL shifts={o['p_var_ALL']:.4f} | FAR shifts only (|s|>500) ={o['p_var_FAR_only']:.4f} "
          f"(contamination check, rf128 sec.8)")
    print(f"      lev-matched w: top1%|R|={o['mean_w_on_top1pct_absR']:.3f} top10%={o['mean_w_on_top10pct_absR']:.3f} "
          f"rest={o['mean_w_on_rest']:.3f} -> top-decile R sum retained {100*o['sum_wR_top10pct_vs_flat']:.1f}%")
json.dump(out,open(os.path.join(ROOT,"data","c129e_counterprice.json"),"w",encoding="utf-8"),indent=1)
