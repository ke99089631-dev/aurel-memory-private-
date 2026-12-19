# -*- coding: utf-8 -*-
"""
土台E: 第二研究員の最大の反論「2010年8月上旬に配信仕様が変わっている」を自分の手で検算する。
  ①年ごとの |open-close|/close 中央値  ②境目の特定(前後60日移動)  ③候補A(1行ずらし)が高安から外れる率
読取専用。
"""
import csv, os, statistics as st
from collections import defaultdict

DATA = r"C:/Users/user/AssetEmpire/empire/data"
FX = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD"]


def load(sym):
    p = os.path.join(DATA, f"bars_{sym}.csv")
    rows = []
    with open(p, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                rows.append((r["date"], float(r["open"]), float(r["high"]),
                             float(r["low"]), float(r["close"])))
            except Exception:
                pass
    return rows


def med(xs):
    return st.median(xs) if xs else float("nan")


print("=== (1) 年ごとの |始値-終値|/終値 の中央値（%）===")
hdr = "年    " + "".join(f"{s:>9s}" for s in FX)
print(hdr)
per = {s: defaultdict(list) for s in FX}
for s in FX:
    for d, o, h, l, c in load(s):
        if c > 0:
            per[s][d[:4]].append(abs(o - c) / c * 100)
years = sorted({y for s in FX for y in per[s]})
for y in years:
    if y < "2004":
        continue
    print(f"{y}  " + "".join(f"{med(per[s].get(y, [])):8.4f} " for s in FX))

print("\n=== (2) 境目: 2010年の月ごと（EURUSD / USDJPY）===")
for s in ("EURUSD", "USDJPY"):
    mm = defaultdict(list)
    for d, o, h, l, c in load(s):
        if d[:4] in ("2010", "2011") and c > 0:
            mm[d[:7]].append(abs(o - c) / c * 100)
    print(f"  {s}: " + " ".join(f"{k[2:]}={med(v):.3f}" for k, v in sorted(mm.items())[:18]))

print("\n=== (3) 候補A(行t+1の終値をt日の終値とみなす)が当日の高安から外れる率 ===")
print(f"{'銘柄':9s} {'期間':20s} {'元のclose外れ':>13s} {'候補A外れ':>11s}")
for s in FX:
    rows = load(s)
    for label, lo, hi in (("2010-08-05以降", "2010-08-05", "9999"), ("2010-08-04より前", "0000", "2010-08-04")):
        out_c = out_a = n = 0
        for i in range(len(rows) - 1):
            d, o, h, l, c = rows[i]
            if not (lo <= d < hi):
                continue
            nc = rows[i + 1][4]
            n += 1
            if not (l - 1e-12 <= c <= h + 1e-12):
                out_c += 1
            if not (l - 1e-12 <= nc <= h + 1e-12):
                out_a += 1
        if n:
            print(f"{s:9s} {label:20s} {out_c/n*100:12.2f}% {out_a/n*100:10.2f}%  (n={n})")
