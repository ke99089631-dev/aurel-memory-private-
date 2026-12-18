# 流れ乗り: 業者で買える13本をさらに分けて、どの組み合わせなら家賃に負けないかを見る。読取専用。
import importlib.util, os, math, statistics as st
spec = importlib.util.spec_from_file_location("tfc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "tf_check.py"))
# tf_check は実行時に全部印字してしまうので、必要部分だけ再実装する（import しない）
import json, io, bisect, datetime

DATA = r"C:\Users\user\AssetEmpire\empire\data"
CIRC = os.path.join(DATA, "circulation")
LOOKBACKS = (20, 60, 250); VOL_LB = 63; MIN_ASSETS = 8
rows = json.load(io.open(os.path.join(CIRC, "cost_table.json"), encoding="utf-8"))["rows"]

def closes(s):
    out = []
    with io.open(os.path.join(DATA, f"bars_{s}.csv"), encoding="utf-8") as f:
        h = f.readline().strip().split(","); di = h.index("date"); ci = h.index("close")
        for line in f:
            a = line.strip().split(",")
            if len(a) > max(di, ci):
                try:
                    v = float(a[ci])
                except ValueError:
                    continue
                if v > 0: out.append((a[di], v))
    out.sort(); return out

GROUPS = {
    "通貨だけ(6本)": ["AUDUSD", "EURUSD", "GBPUSD", "NZDUSD", "USDCAD", "USDCHF", "USDJPY"],
    "通貨+金銀(9本)": ["AUDUSD", "EURUSD", "GBPUSD", "NZDUSD", "USDCAD", "USDCHF", "USDJPY", "XAUUSD", "XAGUSD"],
    "通貨+金銀+原油(11本)": ["AUDUSD", "EURUSD", "GBPUSD", "NZDUSD", "USDCAD", "USDCHF", "USDJPY", "XAUUSD", "XAGUSD", "WTI", "NATGAS"],
    "業者で買える全部(13本)": ["AUDUSD", "EURUSD", "GBPUSD", "NZDUSD", "USDCAD", "USDCHF", "USDJPY", "XAUUSD", "XAGUSD", "WTI", "NATGAS", "BTC", "ETH"],
}
# 家賃の上乗せ(markup)。業者の宣言値から m=(長持ちの支払 - 売り持ちの受取)/2 として逆算
MK = {"AUDUSD": 0.00375, "EURUSD": 0.00675, "GBPUSD": 0.0104, "NZDUSD": 0.00755, "USDCAD": 0.0100,
      "USDCHF": 0.0149, "USDJPY": 0.0149, "XAUUSD": 0.0164, "XAGUSD": 0.0161,
      "WTI": 0.1023, "NATGAS": 0.1202, "BTC": 0.125, "ETH": 0.175}
RF = 0.040
BPS = {s: float(rows[s]["one_way_bps"]) for s in MK if s in rows}
print("[片道コスト bps]", {k: round(v, 3) for k, v in BPS.items()})

def run(syms):
    SER = {s: closes(s) for s in syms}
    DL = {s: [d for d, _ in v] for s, v in SER.items()}
    PX = {s: [p for _, p in v] for s, v in SER.items()}
    IDX = {s: {d: k for k, (d, _) in enumerate(v)} for s, v in SER.items()}
    ALL = sorted({d for v in SER.values() for d, _ in v})
    w = {s: 0.0 for s in syms}; prev_m = None; started = None
    port, dates, nets, gros = [], [], [], []
    for d in ALL:
        ct = 0.0; m = d[:7]
        if m != prev_m:
            prev_m = m; raw = {}
            for s in syms:
                k = bisect.bisect_left(DL[s], d) - 1
                if k < 0 or k - max(LOOKBACKS) < 0: continue
                ref = PX[s][k]; sg = 0.0
                for L in LOOKBACKS:
                    r = ref / PX[s][k - L] - 1.0
                    sg += (1.0 if r > 0 else -1.0 if r < 0 else 0.0)
                sg /= len(LOOKBACKS)
                if sg == 0.0: continue
                rr = [PX[s][j] / PX[s][j-1] - 1.0 for j in range(k - VOL_LB + 1, k + 1) if j >= 1]
                if len(rr) < 20: continue
                mu = sum(rr)/len(rr); vol = math.sqrt(sum((x-mu)**2 for x in rr)/(len(rr)-1))
                if vol <= 0: continue
                raw[s] = sg / vol
            need = min(MIN_ASSETS, max(3, len(syms) - 2))
            if started is None and len(raw) >= need: started = d
            if started is not None and d >= started:
                g = sum(abs(v) for v in raw.values())
                nw = {s: (raw.get(s, 0.0)/g if g > 0 else 0.0) for s in syms}
                ct = sum(abs(nw[s]-w[s]) * BPS[s] / 1e4 for s in syms)
                w = nw
        if started is None or d < started: continue
        p = -ct
        for s in syms:
            k = IDX[s].get(d)
            if k is not None and k >= 1 and w[s] != 0.0:
                p += w[s] * (PX[s][k]/PX[s][k-1] - 1.0)
        port.append(p); dates.append(d); nets.append(sum(w.values())); gros.append(sum(abs(v) for v in w.values()))
    y = (datetime.date.fromisoformat(dates[-1]) - datetime.date.fromisoformat(dates[0])).days/365.25
    n = len(port); tot = sum(port); mu = tot/n
    sd = math.sqrt(sum((x-mu)**2 for x in port)/(n-1)); vol = sd*math.sqrt(n/y)
    eq = pk = dd = 0.0
    for x in port:
        eq += x; pk = max(pk, eq); dd = min(dd, eq-pk)
    mkw = sum(MK[s] for s in syms)/len(syms)
    drag = mkw*st.mean(gros) + RF*st.mean(nets)
    return dict(start=dates[0], y=y, py=tot/y, vol=vol, sh=(tot/y)/vol, dd=dd,
                net=st.mean(nets), mk=mkw, drag=drag, after=tot/y - drag, dates=dates, port=port)

print(f"\n{'組み合わせ':22} {'開始':11} {'年':>8} {'揺れ':>7} {'安定度':>6} {'落ち幅':>8} {'家賃引き':>8} {'家賃後の年':>10}")
res = {}
for name, syms in GROUPS.items():
    r = run(syms); res[name] = r
    print(f"{name:22} {r['start']:11} {r['py']*100:+7.2f}% {r['vol']*100:6.1f}% {r['sh']:6.2f} {r['dd']*100:7.1f}% "
          f"{r['drag']*100:7.2f}% {r['after']*100:+9.2f}%")

# 2010年以降だけ（トレンドフォローは金融危機後に痩せたと言われる。家でも同じか）
print("\n[2010年以降だけ]")
for name, r in res.items():
    ii = [i for i, d in enumerate(r['dates']) if d >= '2010-01-01']
    p = [r['port'][i] for i in ii]
    y = (datetime.date.fromisoformat(r['dates'][ii[-1]]) - datetime.date.fromisoformat(r['dates'][ii[0]])).days/365.25
    tot = sum(p); mu = tot/len(p)
    sd = math.sqrt(sum((x-mu)**2 for x in p)/(len(p)-1)); vol = sd*math.sqrt(len(p)/y)
    print(f"  {name:22} 年{tot/y*100:+7.2f}%  安定度{(tot/y)/vol:5.2f}  家賃後 年{(tot/y - r['drag'])*100:+7.2f}%")
