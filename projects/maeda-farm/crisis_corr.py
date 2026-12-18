# 宿題: 流れ乗りと金利どりは「荒れた時に一緒に死ぬか」。下位5%の日で見る。読取専用。
import json, io, os, math, datetime, statistics as st

CIRC = r"C:\Users\user\AssetEmpire\empire\data\circulation"

def port_from(book_file, suffix):
    b = json.load(io.open(os.path.join(CIRC, book_file), encoding="utf-8"))
    tr = b["trades"]
    L = max(len(v) for v in tr.values())
    return [sum(v[i] for v in tr.values() if i < len(v)) for i in range(L)], b

tf, bt = port_from("trend_follow_book.json", ".tf")
ca, bc = port_from("carry_book.json", ".carry")
tfw = bt["_common_window"]; caw = bc["_window"]
print(f"流れ乗り: {tfw['start']}〜{tfw['end']} {len(tf)}日   金利どり: {caw['start']}〜{caw['end']} {len(ca)}日")

# 日付列を再現する（帳簿に日付が無いので、バーの和集合/共通日から作り直す）
DATA = os.path.dirname(CIRC)
def dates_tf():
    ds = set()
    rows = json.load(io.open(os.path.join(CIRC, "cost_table.json"), encoding="utf-8"))["rows"]
    DED = {"BTCUSDT": "BTC", "ETHUSDT": "ETH", "SOLUSDT": "SOL"}
    for fn in sorted(os.listdir(DATA)):
        if not (fn.startswith("bars_") and fn.endswith(".csv")): continue
        s = fn[5:-4]; r = rows.get(s)
        if not isinstance(r, dict) or r.get("class") == "non_tradable": continue
        if s in DED and os.path.exists(os.path.join(DATA, f"bars_{DED[s]}.csv")): continue
        if r.get("one_way_bps") is None: continue
        with io.open(os.path.join(DATA, fn), encoding="utf-8") as f:
            f.readline(); n = 0
            cur = []
            for line in f:
                a = line.strip().split(",")
                if len(a) >= 5:
                    try: float(a[4])
                    except ValueError: continue
                    cur.append(a[0])
            if len(cur) > 250 + 63 + 5:
                ds |= set(cur)
    return sorted(d for d in ds if tfw["start"] <= d <= tfw["end"])

def dates_ca():
    CC = {"AUD": "AUDUSD", "NZD": "NZDUSD", "CAD": "USDCAD", "CHF": "USDCHF", "JPY": "USDJPY"}
    common = None
    for c, sym in CC.items():
        s = set()
        with io.open(os.path.join(DATA, f"bars_{sym}.csv"), encoding="utf-8") as f:
            f.readline()
            for line in f:
                a = line.strip().split(",")
                if len(a) >= 5:
                    try:
                        if float(a[4]) > 0: s.add(a[0])
                    except ValueError: pass
        common = s if common is None else (common & s)
    return sorted(d for d in common if caw["start"] <= d <= caw["end"])

dtf, dca = dates_tf(), dates_ca()
print(f"日付の本数: 流れ乗り{len(dtf)}(帳簿{len(tf)})  金利どり{len(dca)}(帳簿{len(ca)})")
assert len(dtf) == len(tf) and len(dca) == len(ca), "日付の再現に失敗"

TF = dict(zip(dtf, tf)); CA = dict(zip(dca, ca))
common = sorted(set(TF) & set(CA))
a = [TF[d] for d in common]; b = [CA[d] for d in common]
print(f"重なる日 {len(common)}日 ({common[0]}〜{common[-1]})")

def corr(x, y):
    mx, my = st.mean(x), st.mean(y)
    sx = math.sqrt(sum((v-mx)**2 for v in x)); sy = math.sqrt(sum((v-my)**2 for v in y))
    return sum((x[i]-mx)*(y[i]-my) for i in range(len(x)))/(sx*sy)

print(f"\n[日ごとの連れ添い] 全部     {corr(a,b):+.3f}")
# 週に束ねる（日足の連れ添いは時差で薄く出る）
wk = {}
for i, d in enumerate(common):
    k = datetime.date.fromisoformat(d).isocalendar()[:2]
    wk.setdefault(k, [0.0, 0.0])
    wk[k][0] += a[i]; wk[k][1] += b[i]
wa = [v[0] for v in wk.values()]; wb = [v[1] for v in wk.values()]
print(f"[週ごと]                  {corr(wa,wb):+.3f}  ({len(wa)}週)")
mo = {}
for i, d in enumerate(common):
    mo.setdefault(d[:7], [0.0, 0.0])
    mo[d[:7]][0] += a[i]; mo[d[:7]][1] += b[i]
ma = [v[0] for v in mo.values()]; mb = [v[1] for v in mo.values()]
print(f"[月ごと]                  {corr(ma,mb):+.3f}  ({len(ma)}か月)")

print("\n[荒れた時だけ] 相手が最悪だった週の、自分の成績")
k = max(1, int(len(wa)*0.05))
idx_b = sorted(range(len(wb)), key=lambda i: wb[i])[:k]      # 金利どりの最悪5%週
idx_a = sorted(range(len(wa)), key=lambda i: wa[i])[:k]      # 流れ乗りの最悪5%週
print(f"  金利どりの最悪{k}週: 金利どり 合計{sum(wb[i] for i in idx_b)*100:+.1f}%  "
      f"そのとき流れ乗り 合計{sum(wa[i] for i in idx_b)*100:+.1f}%")
print(f"  流れ乗りの最悪{k}週: 流れ乗り 合計{sum(wa[i] for i in idx_a)*100:+.1f}%  "
      f"そのとき金利どり 合計{sum(wb[i] for i in idx_a)*100:+.1f}%")
print(f"  その週だけの連れ添い(金利どり最悪): {corr([wa[i] for i in idx_b],[wb[i] for i in idx_b]):+.3f}")

print("\n[半分ずつ混ぜたら]")
def stats(p, dts):
    y = (datetime.date.fromisoformat(dts[-1]) - datetime.date.fromisoformat(dts[0])).days/365.25
    n = len(p); tot = sum(p); mu = tot/n
    sd = math.sqrt(sum((x-mu)**2 for x in p)/(n-1)); vol = sd*math.sqrt(n/y)
    eq = pk = dd = 0.0
    for x in p:
        eq += x; pk = max(pk, eq); dd = min(dd, eq-pk)
    return tot/y, vol, (tot/y)/vol, dd
for lbl, p in (("流れ乗りだけ", a), ("金利どりだけ", b), ("半分ずつ", [(a[i]+b[i])/2 for i in range(len(a))])):
    py, vol, sh, dd = stats(p, common)
    print(f"  {lbl:12} 年{py*100:+6.2f}%  揺れ{vol*100:5.2f}%  安定度{sh:5.2f}  落ち幅{dd*100:7.2f}%")
