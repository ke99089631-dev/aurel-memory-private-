# 仕分け3件目「抜け乗り」(旧自動運転の紙・11市場の日足ドンチャン)を5つの物差しで見る。読取専用。
# 検算の方針: 同じ数字を2通りで出す。①帳簿の realized ②取引明細の合計×元手。合わなければ報告しない。
import json, os, sqlite3, math, statistics as st
DATA = r"C:\Users\user\AssetEmpire\empire\data"
book = json.load(open(os.path.join(DATA, "paper_book.json"), encoding="utf-8"))
START = 10_000.0
tr = book["trades"]
n_closed = sum(len(v) for v in tr.values())
sum_frac = sum(sum(v) for v in tr.values())
print("=== 検算1: 帳簿の損益 ===")
print(f"  帳簿の realized      : {book['realized']:+,.1f}")
print(f"  明細の合計×元手1万  : {sum_frac*START:+,.1f}   （差 {book['realized']-sum_frac*START:+.2f}）")
print(f"  決済の回数 {n_closed} / 建玉の回数 {sum(book['n_entry'].values())} / 却下 {sum(book['n_reject'].values())}")

# 期間（足の最初と最後）
first = {}
for sym, f in (("BTCUSD", "bars_BTCUSDT.csv"), ("EURUSD", "bars_EURUSD.csv"), ("XAUUSD", "bars_XAUUSD.csv")):
    p = os.path.join(DATA, f)
    with open(p, encoding="utf-8") as fh:
        next(fh); d0 = next(fh).split(",")[0]
    last = None
    with open(p, encoding="utf-8") as fh:
        for ln in fh:
            if "," in ln: last = ln.split(",")[0]
    first[sym] = (d0, last)
print("\n=== 期間 ===")
for k, v in first.items(): print(f"  {k}: {v[0]} 〜 {v[1]}")

# 台帳から建玉の想定元本を集計（コストの当て直しに使う）
c = sqlite3.connect(os.path.join(DATA, "trading_cycle_ledger.sqlite"))
rows = [json.loads(r[0]) for r in c.execute("select payload from events where type='FILL'")]
notional = sum(abs(r["qty"]) * r["price"] for r in rows)
print(f"\n=== 検算2: 建玉の想定元本 ===")
print(f"  約定の件数 {len(rows)}  想定元本の合計 {notional:,.0f}（元手1万の {notional/START:.0f}倍を回した）")
print(f"  1回あたり {notional/max(1,len(rows)):,.0f}")

print("\n=== 物差し②費用: 今は片道1bpのすべり込みだけ。スプレッドも家賃もゼロ ===")
real = book["realized"]
for lab, bps in (("今（片道1bp）", 1.0), ("暗号の実測 5bp", 5.0), ("暗号現物 10bp", 10.0), ("20bp", 20.0)):
    extra = notional * (bps - 1.0)/1e4 * 2      # 往復
    print(f"  {lab:16}: 利益 {real - extra:+,.0f}（元手比 {(real-extra)/START*100:+.1f}%）")
print("  ※往復＝建てて閉じるで2回。すべり込み1bpは既に引かれている分を差し引いた上乗せ。")

print("\n=== 物差し②つづき 家賃（持ち越し費用）: 今はゼロ ===")
for days in (5, 10, 20):
    for rate in (0.02, 0.05):
        cost = notional * rate/100.0 * days
        print(f"  平均{days:>2}日持ち・1日{rate}%: 家賃 {cost:,.0f} → 利益 {real-cost:+,.0f}")

print("\n=== 物差し③後出し: つまみが「進化」で動かされていないか ===")
p = os.path.join(DATA, "evolved_configs.json")
if os.path.exists(p):
    ev = json.load(open(p, encoding="utf-8"))
    print(f"  evolved_configs.json あり: {json.dumps(ev, ensure_ascii=False)[:700]}")
else:
    print("  evolved_configs.json 無し")
print(f"\n  免疫で隔離中: {json.dumps(book.get('kill_dates'), ensure_ascii=False)}  防衛={book.get('def_level')}")
print(f"  最大落ち幅 {book['max_dd']*100:.1f}%  紙の評価額の山 {book['peak']:,.0f}")
# 銘柄別
print("\n  銘柄別（決済回数・合計損益・勝率）:")
for sym, v in sorted(tr.items(), key=lambda kv: -sum(kv[1])):
    if not v: continue
    print(f"   {sym:9} {len(v):4}回 {sum(v)*START:+9,.0f}  勝率{sum(1 for x in v if x>0)/len(v)*100:5.1f}%")
