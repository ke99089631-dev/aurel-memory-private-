# 選抜バイアスの本試験: 毎年末に「過去の成績で上位7銘柄」を選び、翌年だけ持つ（後出しなし）。
# 比較1: その年の全銘柄・等分 / 比較2: 今の固定7銘柄
import json, os, glob, math, statistics as st, datetime
DATA = r"C:\Users\user\AssetEmpire\empire\data"; CIRC = os.path.join(DATA, "circulation")
W, Z = 20, 2.0
def bars(s):
    p = os.path.join(DATA, f"bars_{s}.csv")
    if not os.path.exists(p): return []
    out = []
    with open(p, encoding="utf-8") as f:
        next(f)
        for ln in f:
            a = ln.strip().split(",")
            if len(a) >= 5:
                try: out.append((a[0], float(a[4])))
                except ValueError: pass
    return out
rows = json.load(open(os.path.join(CIRC, "cost_table.json"), encoding="utf-8"))["rows"]
def cost(s):
    """行の直下の one_way_bps が確定値。estimate の中の値は下書き（ETFでは数倍ちがう）。2026-12-18 修正。"""
    r = rows.get(s) or {}
    for k in ("cost_bps", "one_way_bps", "chosen_bps"):
        if isinstance(r.get(k), (int, float)): return r[k]/10000.0*2
    return (r.get("estimate") or {}).get("one_way_bps", 3.0)/10000.0*2
def trades(ser, c):
    ds = [d for d, _ in ser]; px = [p for _, p in ser]; out = []
    for i in range(W+1, len(px)):
        ref = px[i-1]; h = px[i-1-W:i-1]
        m = sum(h)/len(h); sd = (sum((x-m)**2 for x in h)/len(h))**0.5
        if sd <= 0 or ref <= 0: continue
        z = (ref-m)/sd
        pos = 1.0 if z <= -Z else (-1.0 if z >= Z else 0.0)
        if pos == 0.0: continue
        out.append((ds[i], pos*(px[i]-ref)/ref - c))
    return out
syms = sorted(os.path.basename(p)[5:-4] for p in glob.glob(os.path.join(DATA, "bars_*.csv")))
syms = [s for s in syms if s not in ("VIX", "DXY")]
T = {}
for s in syms:
    ser = bars(s)
    if len(ser) > 100:
        t = trades(ser, cost(s))
        if t: T[s] = t
print(f"銘柄 {len(T)}本")
FIX = ["XLK", "QQQ", "EWA", "XLP", "EWU"]   # 今の固定7のうちETF5（為替2本は合成なので除外）
yrs = list(range(2009, 2027))
pick_series, all_series, fix_series = [], [], []
hist = []
for y in yrs:
    sc = {}
    for s, t in T.items():
        past = [x for d, x in t if d[:4] < str(y)]
        if len(past) >= 100: sc[s] = sum(past)/len(past)
    if len(sc) < 10: continue
    top = sorted(sc, key=lambda s: -sc[s])[:7]
    def year_eq(names):
        byday = {}
        for s in names:
            for d, x in T[s]:
                if d[:4] == str(y): byday.setdefault(d, []).append(x)
        return sum(sum(v)/len(names) for v in byday.values())
    p = year_eq(top); a = year_eq([s for s in T if any(d[:4] == str(y) for d, _ in T[s])])
    f = year_eq([s for s in FIX if s in T])
    hist.append((y, p, a, f, top[:3]))
    pick_series.append(p); all_series.append(a); fix_series.append(f)
print(f"{'年':>5} {'前年までの上位7':>14} {'全銘柄':>8} {'今の固定5':>9}   上位3の名前")
for y, p, a, f, top in hist:
    print(f"{y:>5} {p*100:>13.1f}% {a*100:>7.1f}% {f*100:>8.1f}%   {','.join(top)}")
def summ(x, lab):
    m = st.mean(x); s = st.pstdev(x)
    eq = pk = dd = 0.0
    for v in x:
        eq += v; pk = max(pk, eq); dd = min(dd, eq-pk)
    print(f"{lab}: 年平均{m*100:+.2f}%  年のブレ{s*100:.1f}%  安定度{m/s if s else 0:.2f}  "
          f"最大落ち幅{dd*100:.1f}%  黒字の年{sum(1 for v in x if v>0)}/{len(x)}")
print()
summ(pick_series, "毎年えらび直す上位7(後出しなし)")
summ(all_series,  "全銘柄を等分          ")
summ(fix_series,  "今の固定5(後出しあり) ")
