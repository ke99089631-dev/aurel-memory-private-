# 行き過ぎ戻り(mean_reversion)の「年+207%」を寸法をそろえて測り直す。読取専用・会長GO 2026-12-18。
# 直すのは3つ: (1)7銘柄を各全額で合算→等分(1/N) (2)往復コストを引く (3)選抜した7だけでなく全銘柄で測る
import json, os, math, glob

DATA = r"C:\Users\user\AssetEmpire\empire\data"
CIRC = os.path.join(DATA, "circulation")
W, Z = 20, 2.0

def bars(sym):
    p = os.path.join(DATA, f"bars_{sym}.csv")
    if not os.path.exists(p): return []
    out = []
    with open(p, encoding="utf-8") as f:
        next(f)
        for line in f:
            a = line.strip().split(",")
            if len(a) >= 5:
                try: out.append((a[0], float(a[4])))
                except ValueError: pass
    return out

def cross(a, b, op):
    da, db = dict(bars(a)), dict(bars(b))
    ks = sorted(set(da) & set(db))
    return [(k, da[k] * db[k] if op == "mul" else da[k] / db[k]) for k in ks]

def trades(ser, start, end, cost=0.0):
    """同じ規則: 前日終値の z(20日) が ±2 を超えたら逆張り、当日の実リターンで確定。cost=往復(率)"""
    dates = [d for d, _ in ser]; px = [p for _, p in ser]
    tr, td = [], []
    for i in range(W + 1, len(px)):
        d = dates[i]
        if (start and d < start) or (end and d > end): continue
        ref = px[i-1]; hist = px[i-1-W:i-1]
        m = sum(hist)/len(hist); sd = (sum((x-m)**2 for x in hist)/len(hist))**0.5
        if sd <= 0 or ref <= 0: continue
        z = (ref-m)/sd
        pos = 1.0 if z <= -Z else (-1.0 if z >= Z else 0.0)
        if pos == 0.0: continue
        tr.append(pos*(px[i]-ref)/ref - cost); td.append(d)
    return tr, td

def stats(series, years):
    n = len(series)
    if n == 0: return None
    tot = sum(series); mu = tot/n
    sd = (sum((x-mu)**2 for x in series)/(n-1))**0.5 if n > 1 else 0
    eq = peak = dd = 0.0
    for x in series:
        eq += x; peak = max(peak, eq); dd = min(dd, eq-peak)
    per_year = tot/years if years else 0
    vol = sd*math.sqrt(n/years) if years and sd else 0
    return dict(n=n, tot=tot, per_year=per_year, dd=dd, vol=vol,
                sharpe=(per_year/vol if vol else 0),
                win=sum(1 for x in series if x > 0)/n)

# コスト表(片道bps)
rows = json.load(open(os.path.join(CIRC, "cost_table.json"), encoding="utf-8"))["rows"]
def oneway(sym):
    r = rows.get(sym) or {}
    for k in ("cost_bps", "one_way_bps", "chosen_bps"):
        if isinstance(r.get(k), (int, float)): return r[k]
    est = r.get("estimate") or {}
    return est.get("one_way_bps", 3.0)

book = json.load(open(os.path.join(CIRC, "mean_reversion_book.json"), encoding="utf-8"))
cw = book.get("_common_window") or {}
start, end = cw.get("start"), cw.get("end")
print(f"共通の窓: {start} 〜 {end}")

SEL = {"XLK.mr": ("XLK", None), "QQQ.mr": ("QQQ", None), "EWA.mr": ("EWA", None),
       "XLP.mr": ("XLP", None), "EWU.mr": ("EWU", None),
       "EURCHF.mr": (("EURUSD", "USDCHF", "mul"), None),
       "EURGBP.mr": (("EURUSD", "GBPUSD", "div"), None)}

def series_for(spec):
    if isinstance(spec, tuple): return cross(*spec)
    return bars(spec)

def cost_for(spec):
    if isinstance(spec, tuple): return (oneway(spec[0]) + oneway(spec[1]))/10000.0*2
    return oneway(spec)/10000.0*2

# 年数
import datetime
def years_between(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days/365.25

YRS = years_between(start, end)
print(f"年数: {YRS:.2f}年\n")

# ---- (A) 選ばれた7銘柄 ----
print("=== A. 選ばれた7銘柄 ===")
per_sym = {}
for mid, (spec, _) in SEL.items():
    ser = series_for(spec); c = cost_for(spec)
    raw, td = trades(ser, start, end, 0.0)
    net, _ = trades(ser, start, end, c)
    per_sym[mid] = (raw, net)
    s_raw, s_net = stats(raw, YRS), stats(net, YRS)
    print(f"  {mid:10} 回数{s_raw['n']:5}  コスト前 年{s_raw['per_year']*100:+7.1f}%  "
          f"コスト後 年{s_net['per_year']*100:+7.1f}%  往復{c*10000:.1f}bp  勝率{s_raw['win']:.3f}")

def portfolio(d, idx):
    """等分(1/N)で日付をそろえて合算"""
    byday = {}
    for mid, pair in d.items():
        ser = series_for(SEL[mid][0]) if mid in SEL else None
        tr, td = pair[idx], pair[2+idx] if len(pair) > 2 else None
        pass
    return None

# 日付つきで合算し直す
def build(idx_cost):
    byday = {}
    for mid, (spec, _) in SEL.items():
        ser = series_for(spec); c = cost_for(spec) if idx_cost else 0.0
        tr, td = trades(ser, start, end, c)
        for d, x in zip(td, tr): byday.setdefault(d, []).append(x)
    days = sorted(byday)
    N = len(SEL)
    return [sum(byday[d])/N for d in days], days

for label, withcost in (("コスト前", False), ("コスト後", True)):
    ser, days = build(withcost)
    s = stats(ser, YRS)
    print(f"  7本を等分(1/7) {label}: 年{s['per_year']*100:+.2f}%  揺れ{s['vol']*100:.1f}%  "
          f"安定度{s['sharpe']:.2f}  最大落ち幅{s['dd']*100:.1f}%  建玉日数{s['n']}")

# ---- (B) 全銘柄（選ばず全部）----
print("\n=== B. 選ばずに全銘柄 ===")
alls = sorted(os.path.basename(p)[5:-4] for p in glob.glob(os.path.join(DATA, "bars_*.csv")))
skip = {"VIX", "DXY"}
rowsout = []
byday_all = {}
for sym in alls:
    if sym in skip: continue
    ser = bars(sym)
    if len(ser) < 100: continue
    c = oneway(sym)/10000.0*2
    raw, td = trades(ser, start, end, 0.0)
    net, _ = trades(ser, start, end, c)
    if not raw: continue
    sr, sn = stats(raw, YRS), stats(net, YRS)
    rowsout.append((sym, sr['n'], sr['per_year'], sn['per_year'], c*10000))
    for d, x in zip(td, net): byday_all.setdefault(d, []).append(x)

rowsout.sort(key=lambda r: -r[3])
print(f"  対象 {len(rowsout)}銘柄（同じ窓・同じ規則）")
for sym, n, pr, pn, c in rowsout[:8]:
    print(f"   上位 {sym:9} 回数{n:5} コスト前 年{pr*100:+7.1f}%  コスト後 年{pn*100:+7.1f}%  往復{c:.1f}bp")
for sym, n, pr, pn, c in rowsout[-5:]:
    print(f"   下位 {sym:9} 回数{n:5} コスト前 年{pr*100:+7.1f}%  コスト後 年{pn*100:+7.1f}%  往復{c:.1f}bp")

import statistics as st
print(f"  全銘柄の中央値: コスト前 年{st.median([r[2] for r in rowsout])*100:+.1f}%  "
      f"コスト後 年{st.median([r[3] for r in rowsout])*100:+.1f}%")
sel7 = [r for r in rowsout if r[0] in ("XLK", "QQQ", "EWA", "XLP", "EWU")]
print(f"  うち選抜5(ETF分)の中央値: コスト前 年{st.median([r[2] for r in sel7])*100:+.1f}%  "
      f"コスト後 年{st.median([r[3] for r in sel7])*100:+.1f}%")
print(f"  コスト後が黒字の銘柄: {sum(1 for r in rowsout if r[3] > 0)}/{len(rowsout)}")

days = sorted(byday_all); N = len(rowsout)
port_all = [sum(byday_all[d])/N for d in days]
s = stats(port_all, YRS)
print(f"  全銘柄を等分({N}本) コスト後: 年{s['per_year']*100:+.2f}%  揺れ{s['vol']*100:.1f}%  "
      f"安定度{s['sharpe']:.2f}  最大落ち幅{s['dd']*100:.1f}%")
