# -*- coding: utf-8 -*-
"""[c136d] c136c §4 の唯一の Holm 生存者 BUY·hold に、c136c §3 で正しいと分かった
`n_i` 一致帰無（＋ n_i 統制）を当てて決着させる。台帳のみ・読取のみ・発注ゼロ。
出力: data/c136d_buyhold.md / .json"""
import os, sys, json, time, datetime
import numpy as np
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
DATA=os.path.join(ROOT,"data"); LIVE=os.path.dirname(ROOT); T0=time.time(); L=[]
def say(s=""): print(s,flush=True); L.append(s)
RES={}; SEED=20261223
def icc(y,g):
    y=np.asarray(y,float); g=np.asarray(g,int); k=g.max()+1; N=len(y)
    n=np.bincount(g,minlength=k).astype(float); mi=np.bincount(g,weights=y,minlength=k)/n
    MSB=float((n*(mi-y.mean())**2).sum()/(k-1)); MSW=float(((y-mi[g])**2).sum()/(N-k))
    m0=float((N-(n**2).sum()/N)/(k-1)); den=MSB+(m0-1.0)*MSW
    return (np.nan if den==0 else (MSB-MSW)/den), m0
upd,setup={},{}
for line in open(os.path.join(LIVE,"setup_ledger.jsonl"),encoding="utf-8",errors="replace"):
    line=line.strip()
    if not line: continue
    try: d=json.loads(line)
    except Exception: continue
    if d.get("kind")=="setup" and d.get("id"): setup[d["id"]]=d
    elif d.get("kind")=="update" and d.get("R") is not None and d.get("exit_reason") and d.get("target"):
        la=d.get("logged_at") or ""
        if d["target"] not in upd or la>=upd[d["target"]][0]: upd[d["target"]]=(la,d)
rows=[]
for tid,(la,d) in upd.items():
    et=d.get("exit_time")
    if not isinstance(et,(int,float)): continue
    s=setup.get(tid,{}); ft=d.get("features") or s.get("features") or {}
    if (s.get("side") or "?")!="BUY": continue
    rows.append(dict(R=float(d["R"]),hold=float(d["hold_bars"]),
        atr=float(ft.get("atr14")) if isinstance(ft.get("atr14"),(int,float)) else np.nan,
        day=datetime.datetime.fromtimestamp(int(et),datetime.timezone.utc).strftime("%Y-%m-%d")))
rows.sort(key=lambda r:r["day"])
days=sorted({r["day"] for r in rows}); dm={d:i for i,d in enumerate(days)}
g=np.array([dm[r["day"]] for r in rows]); h=np.array([r["hold"] for r in rows],float)
A=np.array([r["atr"] for r in rows],float); k=len(days)
ni=np.bincount(g,minlength=k).astype(float); hbar=np.bincount(g,weights=h,minlength=k)/ni
say("# [c136d] BUY·hold（c136c §4 の唯一の Holm 生存者）に正しい帰無を当てる")
say("")
say(f"BUY のみ N = **{len(rows)}** / 稼働日 k = **{k}**。n_i 中央値 {np.median(ni):.0f}・範囲 {ni.min():.0f}..{ni.max():.0f}")
rp=float(np.corrcoef(ni,hbar)[0,1]); rs=float(np.corrcoef(np.argsort(np.argsort(ni)),np.argsort(np.argsort(hbar)))[0,1])
say(f"`corr(n_i, 日平均 hold)`（BUY 内） = **{rp:+.4f}**（Spearman {rs:+.4f}）／ MDE|r| ≈ {1.645/np.sqrt(max(k-3,1)):.2f}")
say("")
def R1(y,*xs):
    X=np.column_stack([np.ones_like(y)]+[np.asarray(x,float) for x in xs])
    return y-X@np.linalg.lstsq(X,y,rcond=None)[0]
def band(y,gg,b,seed):
    rng=np.random.default_rng(seed); v=np.array([icc(rng.permutation(y),gg)[0] for _ in range(b)])
    return float(np.nanpercentile(v,5)),float(np.nanpercentile(v,95))
say("| 量 | ICC | C-A 帯 5%..95% | 帯の外 |"); say("|---|---|---|---|")
O={}
for i,(nm,y) in enumerate((("`hold` 生",h),("`hold` − β·n_i",R1(h,ni[g])),
                           ("`hold` − β·(n_i, log atr14)",R1(h,ni[g],np.log(np.maximum(A,1e-9)))))):
    ic=icc(y,g)[0]; lo,hi=band(y,g,2000,SEED+1400+i)
    say(f"| {nm} | **{ic:+.4f}** | [{lo:+.4f}, {hi:+.4f}] | {'**yes**' if (ic>hi or ic<lo) else 'no'} |")
    O[nm]=dict(icc=round(float(ic),6),lo=round(lo,6),hi=round(hi,6),outside=bool(ic>hi or ic<lo))
RES["ca"]=O
ordn=np.argsort(ni,kind="stable"); ro=np.empty(k,int); ro[ordn]=np.arange(k); rk=ro[g]
o=np.argsort(rk,kind="stable"); rp_=rk[o]; N=len(h)
def matched(y,half=8,b=800,seed=0):
    rng=np.random.default_rng(seed); out=np.empty(b)
    for t in range(b):
        yy=y[o].copy()
        for _ in range(N):
            i=rng.integers(N); lo=np.searchsorted(rp_,rp_[i]-half,"left"); hi=np.searchsorted(rp_,rp_[i]+half,"right")
            if hi-lo<2: continue
            j=lo+rng.integers(hi-lo); yy[i],yy[j]=yy[j],yy[i]
        inv=np.empty(N,int); inv[o]=np.arange(N); out[t]=icc(yy[inv],g)[0]
    return out
pm=matched(h,8,800,SEED+1500)
lo,hi=float(np.nanpercentile(pm,5)),float(np.nanpercentile(pm,95)); ic=icc(h,g)[0]
p=float((1+(pm>=ic).sum())/(1+len(pm)))
say("")
say("## n_i 一致帰無（c136c §3 と同じ・BUY 内の n_i 順位で整合）")
say("")
say(f"- `ICC(hold|BUY)` = **{ic:+.4f}** ／ n_i 一致帰無 90% 帯 = **[{lo:+.4f}, {hi:+.4f}]** ⇒ **{'帯の外' if (ic>hi or ic<lo) else '帯の中'}**")
say(f"- 片側 p（n_i 一致帰無・上側）= **{p:.4f}** ／ c136c §4 の Holm 閾値 0.0125 ⇒ **{'生存' if p<=0.0125 else '脱落'}**")
RES["matched"]=dict(icc=round(float(ic),6),lo=round(lo,6),hi=round(hi,6),p=round(p,6),
                    survives=bool(p<=0.0125),k=int(k),N=int(len(rows)),corr_n_hold=round(rp,6))
say("")
say(f"---\n経過 {time.time()-T0:.1f}s ／ 発注ゼロ・新規 scan ゼロ・台帳読取のみ。")
open(os.path.join(DATA,"c136d_buyhold.md"),"w",encoding="utf-8").write("\n".join(L)+"\n")
json.dump(RES,open(os.path.join(DATA,"c136d_buyhold.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("\n[written] data/c136d_buyhold.md / .json",flush=True)
