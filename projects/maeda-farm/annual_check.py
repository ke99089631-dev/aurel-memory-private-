# 年率の出し方を3通りで出す（単純合計/暦年の平均/複利）。12-18の取り違えの再発防止。
import json, io, os, math, datetime, statistics as st
CIRC = r"C:\Users\user\AssetEmpire\empire\data\circulation"
def port(f):
    b = json.load(io.open(os.path.join(CIRC, f), encoding="utf-8")); tr = b["trades"]
    L = max(len(v) for v in tr.values())
    return [sum(v[i] for v in tr.values() if i < len(v)) for i in range(L)], b
for name, f, wk in (("流れ乗り","trend_follow_book.json","_common_window"), ("金利どり","carry_book.json","_window")):
    p, b = port(f); w = b[wk]
    y = (datetime.date.fromisoformat(w["end"]) - datetime.date.fromisoformat(w["start"])).days/365.25
    tot = sum(p); n = len(p)
    eq = 1.0
    for x in p: eq *= (1.0 + x)
    geo = eq**(1.0/y) - 1.0
    mu = tot/n; sd = math.sqrt(sum((x-mu)**2 for x in p)/(n-1)); vol = sd*math.sqrt(n/y)
    print(f"== {name}  窓{w['start']}〜{w['end']}  {n}日 / 暦{y:.2f}年 = 年{n/y:.1f}日")
    print(f"   A 単純合計÷暦年    年{tot/y*100:+.2f}%")
    print(f"   B 252日で割った版  年{tot/(n/252)*100:+.2f}%   ←12-18に私が出した数字の出所")
    print(f"   C 複利(日々かけ算)  年{geo*100:+.2f}%   最終倍率{eq:.3f}倍")
    print(f"   D 理論の目安 A-vol^2/2 = 年{(tot/y - vol*vol/2)*100:+.2f}%")
    print(f"   揺れ{vol*100:.2f}%  安定度(A基準){tot/y/vol:.2f}  安定度(C基準){geo/vol:.2f}")
