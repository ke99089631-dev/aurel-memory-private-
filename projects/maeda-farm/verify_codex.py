# Codexの反論を自分で検算する。読取専用。1) 弁を1本遅らせる 2) 直近を暦年で切る 3) 家賃を建玉で加重 4) 尻尾試験を13本版で
import io, os, json, math, bisect, datetime, statistics as st, random
DATA = r"C:\Users\user\AssetEmpire\empire\data"
CIRC = os.path.join(DATA, "circulation")

# ---------- 足が「その日の始まり」の値段であることの確認 ----------
def ohlc(s):
    out=[]
    with io.open(os.path.join(DATA,f"bars_{s}.csv"),encoding="utf-8") as f:
        f.readline()
        for l in f:
            a=l.strip().split(",")
            if len(a)>=5:
                try: out.append((a[0],)+tuple(float(x) for x in a[1:5]))
                except ValueError: pass
    return sorted(out)
u=dict((r[0],r) for r in ohlc("USDCHF"))
print("[足の時刻] USDCHF スイス中銀ショック(2015-01-15 09:30 CET)")
for d in ("2015-01-14","2015-01-15","2015-01-16"):
    r=u[d]; print(f"  {d}  始値{r[1]:.5f} 高{r[2]:.5f} 安{r[3]:.5f} 終値{r[4]:.5f}")
print("  → 終値≒始値。安値は15日に出ているが、終値が動くのは16日の行")
print("  ∴ 『終値』の列は、その日の“始まり”の値段。close[t]/close[t-1] は t-1 日の値動き\n")

# ---------- 金利どりを弁の遅れつきで回す ----------
def two(p):
    out=[]
    with io.open(p,encoding="utf-8") as f:
        f.readline()
        for l in f:
            a=l.strip().split(",")
            if len(a)>=2:
                try: out.append((a[0],float(a[1])))
                except ValueError: pass
    return sorted(out)
CCY={"AUD":("AUDUSD",False),"NZD":("NZDUSD",False),"CAD":("USDCAD",True),"CHF":("USDCHF",True),"JPY":("USDJPY",True)}
RANK=list(CCY)+["USD"]; TD=252
rows=json.load(io.open(os.path.join(CIRC,"cost_table.json"),encoding="utf-8"))["rows"]
RATES={c:two(os.path.join(DATA,f"policy_rates_{c}.csv")) for c in RANK}
VIX=two(os.path.join(DATA,"blood","fred_VIXCLS.csv")); VIXD=[d for d,_ in VIX]
PX={}
for c,(sym,inv) in CCY.items():
    d={r[0]:r[4] for r in ohlc(sym) if r[4]>0}
    PX[c]={k:(1.0/v if inv else v) for k,v in d.items()}
common=None
for c in PX:
    s=set(PX[c]); common=s if common is None else (common&s)
DATES=sorted(common)
RET={c:[0.0] for c in PX}
for i in range(1,len(DATES)):
    for c in PX: RET[c].append(PX[c][DATES[i]]/PX[c][DATES[i-1]]-1.0)
def pm(d,k=1):
    y,m=int(d[:4]),int(d[5:7])-k
    while m<=0: m+=12; y-=1
    return f"{y:04d}-{m:02d}"
def rk(c,d):
    ym=pm(d); v=None
    for m,r in RATES[c]:
        if m<=ym: v=r
        else: break
    return v
def vb(d):
    i=bisect.bisect_left(VIXD,d); return VIX[i-1][1] if i>0 else None
def sd_():
    f=[RATES[c][0][0]+"-01" for c in RANK]+[VIX[0][0]]
    s=max(f); y,m=int(s[:4]),int(s[5:7])+1
    if m>12: m-=12; y+=1
    s=f"{y:04d}-{m:02d}-01"
    for d in DATES:
        if d>=s: return d
COST={c:float(rows[CCY[c][0]]["one_way_bps"]) for c in CCY}

def carry(vix_cap=25.0, lag=0, haircut=0.0, end=None):
    start=sd_(); w={c:0.0 for c in CCY}; port=[]; used=[]; gro=[]; lv=None; closed=0
    sp=[]; cy=[]
    for i,d in enumerate(DATES):
        if d<start or (end and d>end): continue
        ct={c:0.0 for c in CCY}
        if i==0 or DATES[i][:7]!=DATES[i-1][:7]:
            rr={c:rk(c,d) for c in RANK}
            if all(v is not None for v in rr.values()):
                o=sorted(RANK,key=lambda c:(-rr[c],c)); lg,sh=o[:2],o[-2:]
                raw={}
                for c in CCY:
                    if c in lg or c in sh:
                        h=RET[c][max(1,i-63):i]
                        if len(h)<20: continue
                        mu=sum(h)/len(h); v=math.sqrt(sum((x-mu)**2 for x in h)/(len(h)-1))
                        if v<=0: continue
                        raw[c]=(1.0 if c in lg else -1.0)/v
                g=sum(abs(x) for x in raw.values())
                nw={c:(raw.get(c,0.0)/g if g>0 else 0.0) for c in CCY}
                if sum(abs(nw[c]-w[c]) for c in CCY)>1e-12:
                    for c in CCY: ct[c]=abs(nw[c]-w[c])*COST[c]/1e4
                w=nw
        ref = DATES[max(0,i-lag)]            # lag=1 なら1本前の日付で弁を判定
        v = vb(ref)
        op = True if v is None else (v<=vix_cap)
        if lv is not None and lv!=op:
            for c in CCY: ct[c]+=abs(w[c])*COST[c]/1e4
        if not op: closed+=1
        lv=op
        ru=rk("USD",d); p=0.0; s_=0.0; cc=0.0
        gg=sum(abs(x) for x in w.values()) if op else 0.0
        for c in CCY:
            if op and w[c]!=0.0:
                rc=rk(c,d); cd=((rc-ru)/100.0/TD) if (rc is not None and ru is not None) else 0.0
                s_+=w[c]*RET[c][i]; cc+=w[c]*cd
            p-=ct[c]
        p+=s_+cc-haircut/TD*gg
        port.append(p); used.append(d); gro.append(gg); sp.append(s_); cy.append(cc)
    y=(datetime.date.fromisoformat(used[-1])-datetime.date.fromisoformat(used[0])).days/365.25
    n=len(port); tot=sum(port); mu=tot/n
    sd=math.sqrt(sum((x-mu)**2 for x in port)/(n-1)); vol=sd*math.sqrt(n/y)
    return dict(py=tot/y, vol=vol, sh=(tot/y)/vol if vol else 0, spot=sum(sp)/y, cry=sum(cy)/y,
                dates=used, port=port, closed=closed, y=y)

print("[検算1] 弁を1本遅らせる（終値が『その日の始まり』なら、弁はもう1日前の情報でしか決められない）")
print(f"{'弁':10} {'今のまま 年':>12} {'1本遅れ 年':>12} {'今の安定度':>10} {'遅れの安定度':>12}")
for v in (15,20,25,30,40,1e9):
    a=carry(vix_cap=float(v)); b=carry(vix_cap=float(v),lag=1)
    lbl="弁なし" if v>1e8 else f"VIX>{int(v)}"
    print(f"{lbl:10} {a['py']*100:+11.2f}% {b['py']*100:+11.2f}% {a['sh']:10.2f} {b['sh']:12.2f}")
a=carry(); b=carry(lag=1)
print(f"\n  25の内訳  今: 金利差{a['cry']*100:+.3f}% 値動き{a['spot']*100:+.3f}% 合計{a['py']*100:+.3f}%")
print(f"            遅れ: 金利差{b['cry']*100:+.3f}% 値動き{b['spot']*100:+.3f}% 合計{b['py']*100:+.3f}%")
for h in (0.0068,0.010):
    c1=carry(haircut=h); c2=carry(lag=1,haircut=h)
    print(f"  上乗せ{h*100:.2f}%/年 → 今 年{c1['py']*100:+.2f}%(安定度{c1['sh']:.2f}) / 遅れ 年{c2['py']*100:+.2f}%(安定度{c2['sh']:.2f})")
print("\n  金利が全通貨そろう期間だけ(〜2025-01末)")
for lbl,kw in (("今のまま",{}),("1本遅れ",{"lag":1}),("1本遅れ+上乗せ1%",{"lag":1,"haircut":0.010})):
    r=carry(end="2025-01-31",**kw)
    print(f"   {lbl:18} 年{r['py']*100:+.3f}%  安定度{r['sh']:.3f}  ({r['dates'][0]}〜{r['dates'][-1]})")
