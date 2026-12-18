# -*- coding: utf-8 -*-
"""
土台C: (a)業者の日足はどこまで遡れるか (b)1行ずらすと本当に一致するか (c)カレンダーのずれ
読取専用・発注なし。サーバ時刻のずれは「週末の最終足ラベル」から確定させる。
"""
import sys, io, csv, os, datetime, statistics as st
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import MetaTrader5 as mt5

PATH = r"C:/Users/user/MT5Demo/terminal64.exe"
DATA = r"C:/Users/user/AssetEmpire/empire/data"
FX = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD"]
EXTRA = ["XAUUSD", "XAGUSD", "BTCUSD", "ETHUSD", "USOUSD", "NAS100", "SP500"]
OURS = {"BTCUSD": "BTC", "ETHUSD": "ETH", "USOUSD": "WTI"}


def load_ours(sym):
    name = OURS.get(sym, sym)
    p = os.path.join(DATA, f"bars_{name}.csv")
    if not os.path.exists(p):
        return None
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


def main():
    if not mt5.initialize(path=PATH):
        print("init失敗", mt5.last_error()); return

    print("=== (a) 業者の日足の在庫（何年ぶん遡れるか）===")
    depth = {}
    for s in FX + EXTRA:
        r = None
        for cnt in (65000, 20000, 10000, 5000, 2000):
            r = mt5.copy_rates_from_pos(s, mt5.TIMEFRAME_D1, 0, cnt)
            if r is not None and len(r) > 0:
                break
        if r is None or len(r) == 0:
            r = mt5.copy_rates_range(s, mt5.TIMEFRAME_D1,
                                     datetime.datetime(1990, 1, 1), datetime.datetime(2026, 12, 20))
        if r is None or len(r) == 0:
            print(f"  {s:9s} 取得不可 {mt5.last_error()}")
            continue
        f = datetime.datetime.utcfromtimestamp(int(r[0]["time"])).date()
        l = datetime.datetime.utcfromtimestamp(int(r[-1]["time"])).date()
        yrs = (l - f).days / 365.25
        print(f"  {s:9s} {len(r):6d}本  {f} 〜 {l}  ({yrs:.1f}年)")
        depth[s] = r

    print("\n=== (b) 1行ずらすと一致するか（我々の終値[t+1] vs 業者の終値[t]・中央値%）===")
    print(f"{'銘柄':9s} {'n':>5s} {'ずらさない':>11s} {'1行ずらす':>11s} {'業者の値幅':>10s} {'判定':>6s}")
    for s in FX + EXTRA:
        if s not in depth:
            continue
        ours = load_ours(s)
        if not ours:
            print(f"  {s:9s} 我々のファイル無し")
            continue
        bro = {}
        for x in depth[s]:
            d = str(datetime.datetime.utcfromtimestamp(int(x["time"])).date())
            bro[d] = (float(x["open"]), float(x["high"]), float(x["low"]), float(x["close"]))
        raw, shifted, rng = [], [], []
        for i in range(len(ours) - 1):
            d, o, h, l, c = ours[i]
            nd, no, nh, nl, nc = ours[i + 1]
            if d not in bro:
                continue
            bo, bh, bl, bc = bro[d]
            if bc <= 0:
                continue
            raw.append(abs(c - bc) / bc * 100)
            shifted.append(abs(nc - bc) / bc * 100)
            rng.append((bh - bl) / bc * 100)
        if not raw:
            continue
        verdict = "ずれ有" if med(shifted) < med(raw) * 0.5 else "-"
        print(f"{s:9s} {len(raw):5d} {med(raw):10.4f}% {med(shifted):10.4f}% {med(rng):9.4f}% {verdict:>6s}")

    print("\n=== (c) カレンダー: 我々のFX日足の曜日と、業者の日足との過不足 ===")
    for s in FX[:3]:
        ours = load_ours(s)
        bro_days = set()
        for x in depth[s]:
            bro_days.add(str(datetime.datetime.utcfromtimestamp(int(x["time"])).date()))
        first_bro = min(bro_days)
        od = [d for d, *_ in ours if d >= first_bro]
        dow = Counter(datetime.date.fromisoformat(d).strftime("%a") for d in od)
        only_ours = [d for d in od if d not in bro_days]
        only_bro = [d for d in sorted(bro_days) if d not in set(od)]
        print(f"  {s}: 我々{len(od)}本 / 業者{len(bro_days)}本（重なる窓 {first_bro}〜）")
        print(f"     曜日: {dict(dow)}")
        print(f"     我々だけにある日 {len(only_ours)}本 例{only_ours[:4]} / 業者だけ {len(only_bro)}本 例{only_bro[:4]}")

    mt5.shutdown()


if __name__ == "__main__":
    main()
