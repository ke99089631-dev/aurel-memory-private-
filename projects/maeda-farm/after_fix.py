# 修理の前後を並べる。読取専用。
import json, io, os, math, datetime
CIRC = r"C:\Users\user\AssetEmpire\empire\data\circulation"
def load(f):
    b=json.load(io.open(os.path.join(CIRC,f),encoding="utf-8")); tr=b["trades"]
    L=max(len(v) for v in tr.values())
    return [sum(v[i] for v in tr.values() if i<len(v)) for i in range(L)], b
for lbl,f in (("修理前","carry_book.json.bak_20261218_pre_vixfix"),("修理後","carry_book.json")):
    p,b=load(f); w=b["_window"]; tb=b["_textbook"]
    y=(datetime.date.fromisoformat(w["end"])-datetime.date.fromisoformat(w["start"])).days/365.25
    n=len(p); tot=sum(p); mu=tot/n
    sd=math.sqrt(sum((x-mu)**2 for x in p)/(n-1)); vol=sd*math.sqrt(n/y)
    eq=1.0
    for x in p: eq*=(1+x)
    geo=eq**(1/y)-1
    pk=dd=e2=0.0
    for x in p:
        e2+=x; pk=max(pk,e2); dd=min(dd,e2-pk)
    print(f"[{lbl}] {w['start']}〜{w['end']} {n}日/{y:.2f}年  弁が閉じた日{tb['valve_closed_days']}"
          f"{'（うち古い金利'+str(tb.get('stale_rate_days'))+'日）' if tb.get('stale_rate_days') is not None else ''}")
    print(f"    単純合計÷暦年 年{tot/y*100:+.2f}%  複利 年{geo*100:+.2f}%  揺れ{vol*100:.2f}%  安定度{tot/y/vol:.2f}  落ち幅{dd*100:.2f}%")
