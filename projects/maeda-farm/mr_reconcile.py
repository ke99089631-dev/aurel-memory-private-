# 第二研究員の攻撃への返答: BとCの不整合を突き合わせ、本数をそろえた公平な試験をやり直す。
# 等分(1/N)の年リターン = (1/N) * Σ銘柄(その年の損益合計) なので、年ごとの銘柄別合計を先に作れば速い。
import json, os, glob, math, random, statistics as st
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
    """コスト表の【確定値】(行の直下の one_way_bps)を使う。estimate の中の値は下書きで、ETFでは数倍ちがう。
    ※2026-12-18: 最初の測り直し(mr_recheck.py)は確定値、この台本の初版は下書きを読んでいて数字が食い違った。"""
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
        out.append((ds[i], pos*(px[i]-ref)/ref - c, pos))
    return out
syms = sorted(os.path.basename(p)[5:-4] for p in glob.glob(os.path.join(DATA, "bars_*.csv")))
syms = [s for s in syms if s not in ("VIX", "DXY")]
T = {}
for s in syms:
    ser = bars(s)
    if len(ser) > 100:
        t = trades(ser, cost(s))
        if t: T[s] = t
ALL = list(T)
YS = {s: {} for s in ALL}                       # 銘柄→年→その年の損益合計(コスト後)
for s, t in T.items():
    for d, x, _ in t: YS[s][d[:4]] = YS[s].get(d[:4], 0.0) + x

print("=== 1. BとCの突き合わせ（全銘柄・等分・コスト後） ===")
def path(names, lo, hi, N):
    byday = {}
    for s in names:
        for d, x, _ in T[s]:
            if lo <= d[:4] <= hi: byday.setdefault(d, []).append(x)
    ds = sorted(byday); ser = [sum(byday[d])/N for d in ds]
    eq = pk = dd = 0.0
    for v in ser:
        eq += v; pk = max(pk, eq); dd = min(dd, eq-pk)
    return sum(ser), dd, len(ds)
for lo, hi, yrs in (("2003", "2026", 23.04), ("2009", "2026", 18.0), ("2004", "2008", 5.0)):
    tot, dd, n = path(ALL, lo, hi, len(ALL))
    print(f"  {lo}-{hi}: 累計{tot*100:+.1f}%  年{tot/yrs*100:+.2f}%  日ごとの最大落ち幅{dd*100:.1f}%  日数{n}")
print("  ※Cの『-92.5%』は【年ごとの数字】で測った落ち幅、Bの『-36.3%』は【日ごと】＝物差し違い（私の表記ミス）")

print("\n=== 2. 本数を5本にそろえた公平な試験（2009-2026・コスト後） ===")
FIX = [s for s in ("XLK", "QQQ", "EWA", "XLP", "EWU") if s in T]
YEARS = [str(y) for y in range(2009, 2027)]
def yearly(names):
    N = len(names)
    return [sum(YS[s].get(y, 0.0) for s in names)/N for y in YEARS]
def score_upto(y, minn=100):
    sc = {}
    for s, t in T.items():
        past = [x for d, x, _ in t if d[:4] < y]
        if len(past) >= minn: sc[s] = sum(past)/len(past)
    return sc
SC = {y: score_upto(y) for y in YEARS}
def summ(x, lab):
    m = st.mean(x); s = st.pstdev(x); se = s/math.sqrt(len(x))
    print(f"  {lab}: 年平均{m*100:+.2f}%  95%の幅[{(m-1.96*se)*100:+.2f}%, {(m+1.96*se)*100:+.2f}%]  "
          f"黒字{sum(1 for v in x if v>0)}/{len(x)}年")
    return m
m1 = summ(yearly(FIX), "① 今の固定5（後出しあり）       ")
top08 = sorted(SC["2009"], key=lambda s: -SC["2009"][s])[:5]
m2 = summ(yearly(top08), "② 2008年末の上位5を18年固定     ")
yr3 = [sum(YS[s].get(y, 0.0) for s in sorted(SC[y], key=lambda s: -SC[y][s])[:5])/5 for y in YEARS]
m3 = summ(yr3, "③ 毎年えらび直す上位5           ")
print(f"     ②の顔ぶれ: {','.join(top08)}")
ETF = [s for s in ALL if (rows.get(s) or {}).get("class") == "etf"]
random.seed(7)
for lab, pool in (("④ ETF%d本から無作為5本" % len(ETF), ETF), ("⑤ 全%d本から無作為5本" % len(ALL), ALL)):
    ms = sorted(st.mean(yearly(random.sample(pool, 5))) for _ in range(3000))
    better = 100*sum(1 for m in ms if m >= m1)/len(ms)
    print(f"  {lab}: 中央 年{st.median(ms)*100:+.2f}%  5%点{ms[int(.05*len(ms))]*100:+.2f}%  "
          f"95%点{ms[int(.95*len(ms))]*100:+.2f}%  → 固定5({m1*100:+.2f}%)より良い籤は{better:.1f}%")

print("\n=== 3. 連続して同じ向きの日は建て直さない場合（コストの当て方を直す） ===")
for lab, names in (("今の固定5", FIX), ("全銘柄 ", ALL)):
    N = len(names); raw = csum = 0.0; ntr = turn = 0
    for s in names:
        c = cost(s); prev = 0.0
        for d, x, pos in T[s]:
            if not ("2009" <= d[:4] <= "2026"): continue
            raw += (x + c)/N; ntr += 1
            t = abs(pos - prev)/2.0; turn += t; csum += (c*t)/N; prev = pos
    print(f"  {lab}: コスト前 年{raw/18*100:+.2f}%  毎回建て直す 年{(raw-2*csum)/18*100:+.2f}%  "
          f"向きが変わる時だけ 年{(raw-csum)/18*100:+.2f}%  建玉{ntr}回→入替{turn:.0f}回")
