# -*- coding: utf-8 -*-
"""
土台A: 足の時刻 — 自前データ内部の構造を測る(読取専用)
  ①close[t] と open[t] の近さ  ②open[t] と close[t-1] の近さ
  ③close[t] と open[t+1] の近さ ④高安が close[t] を含むか/open[t] を含むか
出どころ: empire/data/bars_*.csv (yfinance 日足)
"""
import csv, os, statistics as st

DATA = r"C:/Users/user/AssetEmpire/empire/data"
FX = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD"]
OTHER = ["SPY", "QQQ", "TLT", "XAUUSD", "XAGUSD", "WTI", "BTC", "ETH", "VIX", "DXY"]


def load(sym):
    p = os.path.join(DATA, f"bars_{sym}.csv")
    rows = []
    with open(p, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                rows.append((r["date"], float(r["open"]), float(r["high"]),
                             float(r["low"]), float(r["close"])))
            except Exception:
                continue
    return rows


def med(xs):
    return st.median(xs) if xs else float("nan")


def report(sym):
    rows = load(sym)
    n = len(rows)
    # 直近2000本に限定(古い時代は配信仕様が違う可能性があるため、両方出す)
    for label, rs in (("全期間", rows), ("直近2000本", rows[-2000:])):
        co, oc1, co1, rng = [], [], [], []
        in_hl_c, in_hl_o = 0, 0
        for i, (d, o, h, l, c) in enumerate(rs):
            if c <= 0:
                continue
            co.append(abs(o - c) / c * 100)
            rng.append((h - l) / c * 100)
            if l - 1e-12 <= c <= h + 1e-12:
                in_hl_c += 1
            if l - 1e-12 <= o <= h + 1e-12:
                in_hl_o += 1
            if i > 0:
                pc = rs[i - 1][4]
                if pc > 0:
                    oc1.append(abs(o - pc) / c * 100)
            if i + 1 < len(rs):
                no = rs[i + 1][1]
                if no > 0:
                    co1.append(abs(c - no) / c * 100)
        print(f"  [{sym:7s}] {label:9s} n={len(rs):5d} "
              f"|O-C|中央={med(co):.4f}%  |O-C[t-1]|中央={med(oc1):.4f}%  "
              f"|C-O[t+1]|中央={med(co1):.4f}%  高安幅中央={med(rng):.4f}%  "
              f"C in HL={in_hl_c/max(1,len(rs))*100:.1f}%  O in HL={in_hl_o/max(1,len(rs))*100:.1f}%")


if __name__ == "__main__":
    print("=== 土台A 足の時刻・自前データの内部構造(読取専用) ===")
    print("-- FX --")
    for s in FX:
        report(s)
    print("-- FX以外 --")
    for s in OTHER:
        try:
            report(s)
        except FileNotFoundError:
            print(f"  [{s}] ファイル無し")
