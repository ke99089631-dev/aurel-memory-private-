# Codexの指摘2-4を検算: 直近を暦年で切る / 家賃を建玉で加重 / 尻尾試験を13本版+全暦日で
import io, os, json, math, bisect, datetime, statistics as st
DATA = r"C:\Users\user\AssetEmpire\empire\data"; CIRC = os.path.join(DATA,"circulation")
rows=json.load(io.open(os.path.join(CIRC,"cost_table.json"),encoding="utf-8"))["rows"]
LB=(20,60,250); VL=63

def closes(s):
    out=[]
    with io.open(os.path.join(DATA,f"bars_{s}.csv"),encoding="utf-8") as f:
        h=f.readline().strip().split(","); ci=h.index("close")
        for l in f:
            a=l.strip().split(",")
            if len(a)>ci:
                try: v=float(a[ci])
                except ValueError: continue
                if v>0: out.append((a[0],v))
    return sorted(out)

MK={"AUDUSD":0.00375,"EURUSD":0.00675,"GBPUSD":0.0104,"NZDUSD":0.00755,"USDCAD":0.0100,
    "USDCHF":0.0149,"USDJPY":0.0149,"XAUUSD":0.0164,"XAGUSD":0.0161,
    "WTI":0.1023,"NATGAS":0.1202,"BTC":0.125,"ETH":0.175}
RF=0.040
G13=list(MK)
GROUPS={"通貨7本":G13[:7],"通貨+金銀9本":G13[:9],"+原油ガス11本":G13[:11],"13本全部":G13}

def sim(syms, weighted_drag=True):
    SER={s:closes(s) for s in syms}
    DL={s:[d for d,_ in v] for s,v in SER.items()}; PXs={s:[p for _,p in v] for s,v in SER.items()}
    IDX={s:{d:k for k,(d,_) in enumerate(v)} for s,v in SER.items()}
    ALL=sorted({d for v in SER.values() for d,_ in v})
    w={s:0.0 for s in syms}; pm=None; started=None
    port,dates,drag=[],[],[]
    for d in ALL:
        ct=0.0
        if d[:7]!=pm:
            pm=d[:7]; raw={}
            for s in syms:
                k=bisect.bisect_left(DL[s],d)-1
                if k<0 or k-max(LB)<0: continue
                ref=PXs[s][k]; sg=0.0
                for L in LB:
                    r=ref/PXs[s][k-L]-1.0; sg+=(1.0 if r>0 else -1.0 if r<0 else 0.0)
                sg/=len(LB)
                if sg==0.0: continue
                rr=[PXs[s][j]/PXs[s][j-1]-1.0 for j in range(k-VL+1,k+1) if j>=1]
                if len(rr)<20: continue
                mu=sum(rr)/len(rr); vv=math.sqrt(sum((x-mu)**2 for x in rr)/(len(rr)-1))
                if vv<=0: continue
                raw[s]=sg/vv
            need=min(8,max(3,len(syms)-2))
            if started is None and len(raw)>=need: started=d
            if started is not None and d>=started:
                g=sum(abs(v) for v in raw.values())
                nw={s:(raw.get(s,0.0)/g if g>0 else 0.0) for s in syms}
                ct=sum(abs(nw[s]-w[s])*float(rows[s]["one_way_bps"])/1e4 for s in syms)
                w=nw
        if started is None or d<started: continue
        p=-ct
        for s in syms:
            k=IDX[s].get(d)
            if k is not None and k>=1 and w[s]!=0.0: p+=w[s]*(PXs[s][k]/PXs[s][k-1]-1.0)
        port.append(p); dates.append(d)
        drag.append(sum(abs(w[s])*MK[s] for s in syms)+RF*sum(w.values()))
    return port,dates,drag

def ann(port,dates):
    y=(datetime.date.fromisoformat(dates[-1])-datetime.date.fromisoformat(dates[0])).days/365.25
    n=len(port); tot=sum(port); mu=tot/n
    sd=math.sqrt(sum((x-mu)**2 for x in port)/(n-1))
    return tot/y, sd*math.sqrt(n/y), y

print("[検算2] 家賃を『実際の建玉』で加重し直す（私は13銘柄の単純平均だった＝小さくしか持たないBTC等の家賃を満額かけていた）")
print(f"{'組み合わせ':16} {'窓':>7} {'家賃前 年':>10} {'私の家賃':>9} {'加重後の家賃':>12} {'加重後 年':>10}")
for name,syms in GROUPS.items():
    p,d,dr=sim(syms)
    py,vol,y=ann(p,d)
    mine=sum(MK[s] for s in syms)/len(syms)*1.0+RF*0.0
    # 私の版: 単純平均markup × 平均gross + rf × 平均net（元コードと同じ）
    import statistics as _st
    print(f"{name:16} {y:6.2f}年 {py*100:+9.2f}% {'-':>9} {_st.mean(dr)*100:11.2f}% {(py-_st.mean(dr))*100:+9.2f}%")

print("\n[検算3] 直近を『行数』でなく『暦年』で切り直す（私は252行=1年と数えていた＝暗号で年304日なので約0.83年）")
bk=json.load(io.open(os.path.join(CIRC,"trend_follow_book.json"),encoding="utf-8"))
tr=bk["trades"]; L=max(len(v) for v in tr.values())
tfp=[sum(v[i] for v in tr.values() if i<len(v)) for i in range(L)]
# 日付を再現
import glob
def tf_dates():
    ds=set(); DED={"BTCUSDT":"BTC","ETHUSDT":"ETH","SOLUSDT":"SOL"}
    for fn in sorted(os.listdir(DATA)):
        if not(fn.startswith("bars_") and fn.endswith(".csv")): continue
        s=fn[5:-4]; r=rows.get(s)
        if not isinstance(r,dict) or r.get("class")=="non_tradable": continue
        if s in DED and os.path.exists(os.path.join(DATA,f"bars_{DED[s]}.csv")): continue
        if r.get("one_way_bps") is None: continue
        c=[x[0] for x in closes(s)]
        if len(c)>max(LB)+VL+5: ds|=set(c)
    w=bk["_common_window"]
    return sorted(x for x in ds if w["start"]<=x<=w["end"])
dtf=tf_dates(); assert len(dtf)==L
end=dtf[-1]
for yrs_,lbl in ((1,"直近1年"),(3,"直近3年"),(5,"直近5年")):
    cut=(datetime.date.fromisoformat(end)-datetime.timedelta(days=int(365.25*yrs_))).isoformat()
    ii=[i for i,d in enumerate(dtf) if d>cut]
    p=[tfp[i] for i in ii]
    py,vol,y=ann(p,[dtf[i] for i in ii])
    # 行数で切った版
    k={1:252,3:756,5:1260}[yrs_]
    p2=tfp[-k:]; d2=dtf[-k:]; py2,_,y2=ann(p2,d2)
    print(f"  流れ乗り {lbl}: 暦で切ると 年{py*100:+6.2f}% ({cut}〜) / 私の行数版 年{py2*100:+6.2f}% ({d2[0]}〜・実{y2:.2f}年)")
