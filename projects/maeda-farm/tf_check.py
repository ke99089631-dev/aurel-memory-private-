# 流れ乗り(trend_follow)の仕分け。読取専用。会長GO 2026-12-18。
# 5つの物差し: 1寸法 2費用 3後出し 4値付け 5置き場所
# 系統2 = 本体コードを import せず、ゼロから書き直した再計算。系統1(帳簿)と1脚ずつ突合する。
import json, os, io, math, bisect, datetime, statistics as st

DATA = r"C:\Users\user\AssetEmpire\empire\data"
CIRC = os.path.join(DATA, "circulation")
LOOKBACKS = (20, 60, 250)
VOL_LB = 63
MIN_ASSETS = 8

rows = json.load(io.open(os.path.join(CIRC, "cost_table.json"), encoding="utf-8"))["rows"]
DEDUP = {"BTCUSDT": "BTC", "ETHUSDT": "ETH", "SOLUSDT": "SOL"}

def universe():
    out = {}
    for fn in sorted(os.listdir(DATA)):
        if not (fn.startswith("bars_") and fn.endswith(".csv")):
            continue
        s = fn[5:-4]
        r = rows.get(s)
        if not isinstance(r, dict):
            continue
        if r.get("class") == "non_tradable":
            continue
        if s in DEDUP and os.path.exists(os.path.join(DATA, f"bars_{DEDUP[s]}.csv")):
            continue
        b = r.get("one_way_bps")
        if b is None:
            continue
        out[s] = {"cls": r.get("class"), "bps": float(b)}
    return out

def closes(s):
    p = os.path.join(DATA, f"bars_{s}.csv")
    out = []
    with io.open(p, encoding="utf-8") as f:
        h = f.readline().strip().split(",")
        di = h.index("date") if "date" in h else 0
        ci = h.index("close") if "close" in h else 4
        for line in f:
            a = line.strip().split(",")
            if len(a) <= max(di, ci):
                continue
            try:
                v = float(a[ci])
            except ValueError:
                continue
            if v > 0:
                out.append((a[di], v))
    out.sort()
    return out

UNI = universe()
SER = {s: closes(s) for s in UNI}
SER = {s: v for s, v in SER.items() if len(v) > max(LOOKBACKS) + VOL_LB + 5}
print(f"[universe] 本数={len(SER)}  除外={[s for s in rows if s not in UNI and os.path.exists(os.path.join(DATA,'bars_'+s+'.csv'))]}")

DL = {s: [d for d, _ in v] for s, v in SER.items()}
PX = {s: [p for _, p in v] for s, v in SER.items()}
IDX = {s: {d: k for k, (d, _) in enumerate(v)} for s, v in SER.items()}
ALL = sorted({d for v in SER.values() for d, _ in v})


def sim(symbols=None, cost_mult=1.0):
    """系統2: 自分で書き直した版。月初に符号の多数決×逆ボラ、gross=1。"""
    syms = list(symbols if symbols is not None else SER.keys())
    legs = {s: [] for s in syms}
    w = {s: 0.0 for s in syms}
    dates_used, started, prev_m = [], None, None
    cost_paid, rebal = 0.0, 0
    net_expo, gross_expo, n_live = [], [], []
    for d in ALL:
        ct = {s: 0.0 for s in syms}
        m = d[:7]
        if m != prev_m:
            prev_m = m
            raw = {}
            for s in syms:
                k = bisect.bisect_left(DL[s], d) - 1
                if k < 0 or k - max(LOOKBACKS) < 0 or k >= len(PX[s]):
                    continue
                ref = PX[s][k]
                sg = 0.0
                for L in LOOKBACKS:
                    r = ref / PX[s][k - L] - 1.0
                    sg += (1.0 if r > 0 else -1.0 if r < 0 else 0.0)
                sg /= len(LOOKBACKS)
                if sg == 0.0:
                    continue
                rr = [PX[s][j] / PX[s][j - 1] - 1.0 for j in range(k - VOL_LB + 1, k + 1) if j >= 1]
                if len(rr) < 20:
                    continue
                mu = sum(rr) / len(rr)
                vol = math.sqrt(sum((x - mu) ** 2 for x in rr) / max(1, len(rr) - 1))
                if vol <= 0:
                    continue
                raw[s] = sg / vol
            if started is None and len(raw) >= MIN_ASSETS:
                started = d
            if started is not None and d >= started:
                g = sum(abs(v) for v in raw.values())
                nw = {s: (raw.get(s, 0.0) / g if g > 0 else 0.0) for s in syms}
                if sum(abs(nw[s] - w[s]) for s in syms) > 1e-12:
                    for s in syms:
                        ct[s] = abs(nw[s] - w[s]) * UNI[s]["bps"] / 1e4 * cost_mult
                        cost_paid += ct[s]
                    rebal += 1
                w = nw
        if started is None or d < started:
            continue
        dates_used.append(d)
        net_expo.append(sum(w.values()))
        gross_expo.append(sum(abs(v) for v in w.values()))
        n_live.append(sum(1 for v in w.values() if v != 0))
        for s in syms:
            k = IDX[s].get(d)
            pnl = w[s] * (PX[s][k] / PX[s][k - 1] - 1.0) if (k is not None and k >= 1 and w[s] != 0.0) else 0.0
            legs[s].append(pnl - ct[s])
    return dict(legs=legs, dates=dates_used, cost=cost_paid, rebal=rebal,
                net=net_expo, gross=gross_expo, nlive=n_live, start=started)


def yrs(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days / 365.25


def stats(port, dates):
    n = len(port)
    y = yrs(dates[0], dates[-1])
    tot = sum(port)
    mu = tot / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in port) / (n - 1))
    vol = sd * math.sqrt(n / y)
    eq = pk = dd = 0.0
    for x in port:
        eq += x
        pk = max(pk, eq)
        dd = min(dd, eq - pk)
    return dict(n=n, y=y, tot=tot, per_year=tot / y, vol=vol, sharpe=(tot / y) / vol if vol else 0, dd=dd)


S = sim()
port2 = [sum(S["legs"][s][i] for s in S["legs"]) for i in range(len(S["dates"]))]
print(f"\n[系統2 自作] 窓 {S['dates'][0]} 〜 {S['dates'][-1]}  日数{len(S['dates'])}  入替{S['rebal']}  払った費用合計{S['cost']:.6f}")
s2 = stats(port2, S["dates"])
print(f"  年{s2['per_year']*100:+.2f}%  揺れ{s2['vol']*100:.2f}%  安定度{s2['sharpe']:.2f}  最大落ち幅{s2['dd']*100:.2f}%")

book = json.load(io.open(os.path.join(CIRC, "trend_follow_book.json"), encoding="utf-8"))
bl = book["trades"]
L = max(len(v) for v in bl.values())
port1 = [sum(v[i] for v in bl.values() if i < len(v)) for i in range(L)]
s1 = stats(port1, S["dates"]) if L == len(S["dates"]) else None
print(f"\n[系統1 帳簿] 脚{len(bl)}  日数{L}")
if s1:
    print(f"  年{s1['per_year']*100:+.2f}%  揺れ{s1['vol']*100:.2f}%  安定度{s1['sharpe']:.2f}  最大落ち幅{s1['dd']*100:.2f}%")

# 1脚ずつ突合
bad = []
for s in S["legs"]:
    a = S["legs"][s]
    b = bl.get(f"{s}.tf")
    if b is None:
        bad.append((s, "脚が無い"))
        continue
    if len(a) != len(b):
        bad.append((s, f"長さ違い {len(a)} vs {len(b)}"))
        continue
    md = max(abs(x - y) for x, y in zip(a, b))
    nd = sum(1 for x, y in zip(a, b) if abs(x - y) > 1e-7)
    if nd:
        bad.append((s, f"ずれ{nd}日 最大{md:.2e}"))
print(f"[突合] 1脚ずつ: 不一致 {len(bad)}/{len(S['legs'])}   {bad[:6]}")

# 寸法: 建玉の net / gross / 本数
print(f"\n[寸法] gross 平均{st.mean(S['gross']):.4f}(最小{min(S['gross']):.3f}/最大{max(S['gross']):.3f})"
      f"  net 平均{st.mean(S['net']):+.4f}(最小{min(S['net']):+.3f}/最大{max(S['net']):+.3f})"
      f"  建玉本数 中央{int(st.median(S['nlive']))} 最小{min(S['nlive'])} 最大{max(S['nlive'])}")

# 年代別（本数が少ない昔ほど当てにならない）
print("\n[年代別] 年 / 1年あたり / 揺れ / 安定度 / 平均建玉本数")
by = {}
for i, d in enumerate(S["dates"]):
    by.setdefault(d[:4], []).append(i)
for yr_ in sorted(by):
    ii = by[yr_]
    p = [port2[i] for i in ii]
    tot = sum(p)
    sd = st.pstdev(p) * math.sqrt(252) if len(p) > 2 else 0
    print(f"  {yr_}  {tot*100:+7.2f}%  揺れ{sd*100:5.1f}%  本数{st.mean([S['nlive'][i] for i in ii]):5.1f}")

# 直近1年・直近3年
for k, lbl in ((252, "直近1年"), (756, "直近3年"), (1260, "直近5年")):
    p = port2[-k:]
    d = S["dates"][-k:]
    ss = stats(p, d)
    print(f"  {lbl}: 年{ss['per_year']*100:+.2f}%  安定度{ss['sharpe']:.2f}")

# 費用の感度（実測コストの x倍）
print("\n[費用] 片道コストを何倍にしたら年利がゼロになるか")
for mult in (1, 5, 10, 20, 50):
    s_ = sim(cost_mult=mult)
    p = [sum(s_["legs"][x][i] for x in s_["legs"]) for i in range(len(s_["dates"]))]
    ss = stats(p, s_["dates"])
    print(f"  x{mult:3}  年{ss['per_year']*100:+.2f}%  払った費用{s_['cost']:.4f}")

# 家賃（持ち越し費用）。業者の宣言値から: 長持ち = -(rf+markup) / 売り持ち = +(rf-markup)
# 引く額 = markup*gross + rf*net。クラス別 markup を当てる。
RF = 0.040
MK = {"etf": 0.026, "crypto_spot": 0.10, "crypto_perp": 0.10, "cfd_commodity": 0.016, "fx": 0.010}
print("\n[家賃] クラス別の上乗せ(markup)と無リスク金利で引いた場合")
mk_w = sum(MK.get(UNI[s]["cls"], 0.02) for s in S["legs"]) / len(S["legs"])
drag = mk_w * st.mean(S["gross"]) + RF * st.mean(S["net"])
print(f"  平均markup {mk_w*100:.2f}%  gross {st.mean(S['gross']):.3f}  net {st.mean(S['net']):+.3f}"
      f"  → 年の引き {drag*100:.2f}%   差し引き 年{(s2['per_year']-drag)*100:+.2f}%")
for lbl, m2 in (("甘め(markup半分)", 0.5), ("辛め(markup2倍)", 2.0)):
    dr = mk_w * m2 * st.mean(S["gross"]) + RF * st.mean(S["net"])
    print(f"  {lbl}: 引き {dr*100:.2f}% → 年{(s2['per_year']-dr)*100:+.2f}%")

# 置き場所: 会長の業者で解決できた顔ぶれだけに絞る
VENUE = {"EURJPY", "EURGBP", "XAUUSD", "NAS100", "DJ30", "AUDJPY", "USDCHF", "SP500", "EURUSD",
         "USDCAD", "GBPUSD", "GER40", "USDJPY", "NIKKEI", "UKOUSD", "USOUSD", "UK100", "HK50",
         "AUDUSD", "NZDUSD", "XAGUSD", "BTC", "ETH", "GAS", "GASOIL"}
ALIAS = {"GOLD": "XAUUSD", "SILVER": "XAGUSD", "WTI": "USOUSD", "BRENT": "UKOUSD",
         "NATGAS": "GAS", "SPX": "SP500", "NDX": "NAS100", "US500": "SP500"}
inter = [s for s in S["legs"] if (ALIAS.get(s, s) in VENUE)]
print(f"\n[置き場所] 53本のうち業者で買えるのは {len(inter)}本: {sorted(inter)}")
print(f"  買えない {len(S['legs'])-len(inter)}本（ETF中心）")
if len(inter) >= MIN_ASSETS:
    s3 = sim(symbols=inter)
    p3 = [sum(s3["legs"][x][i] for x in s3["legs"]) for i in range(len(s3["dates"]))]
    ss = stats(p3, s3["dates"])
    mk3 = sum(MK.get(UNI[s]["cls"], 0.02) for s in inter) / len(inter)
    dr3 = mk3 * st.mean(s3["gross"]) + RF * st.mean(s3["net"])
    print(f"  買える分だけ({len(inter)}本) 窓{s3['dates'][0]}〜  年{ss['per_year']*100:+.2f}%  "
          f"揺れ{ss['vol']*100:.1f}%  安定度{ss['sharpe']:.2f}  落ち幅{ss['dd']*100:.1f}%")
    print(f"  ＋家賃を引くと 年{(ss['per_year']-dr3)*100:+.2f}%（引き{dr3*100:.2f}%・markup平均{mk3*100:.2f}%・net{st.mean(s3['net']):+.3f}）")
else:
    print("  本数が足りず回せない")
