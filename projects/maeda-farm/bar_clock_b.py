# -*- coding: utf-8 -*-
"""
土台B: 自前の日足(yfinance)を 業者(Vantage)の履歴と突き合わせ、
       「終値列は何時の値段か」を特定する。読取専用・発注なし。

やること:
  (1) 業者のD1を取り、我々の close[t] が 業者の open[t] / close[t] / close[t-1] の
      どれに一番近いかを中央値で比べる(単位=pips相当%)。
  (2) 業者のH1を取り、我々の close[t] に一番近い時刻(UTC)を1本ずつ探して分布を出す。
  (3) 高値・安値が「どの日の範囲」かも同じやり方で確かめる。
注意: Vantageのサーバ時刻は冬=UTC+2(自動判定)。日足の境目は 00:00サーバ = 22:00UTC前日。
"""
import sys, io, csv, os, datetime, statistics as st
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import MetaTrader5 as mt5

PATH = r"C:/Users/user/MT5Demo/terminal64.exe"
DATA = r"C:/Users/user/AssetEmpire/empire/data"
SYMS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "XAUUSD", "BTCUSD"]
OURS = {"BTCUSD": "BTC"}          # 我々の呼び名への読み替え
DAYS = 500


def load_ours(sym):
    name = OURS.get(sym, sym)
    p = os.path.join(DATA, f"bars_{name}.csv")
    out = {}
    with open(p, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                out[r["date"]] = (float(r["open"]), float(r["high"]),
                                  float(r["low"]), float(r["close"]))
            except Exception:
                pass
    return out


def med(xs):
    return st.median(xs) if xs else float("nan")


def main():
    if not mt5.initialize(path=PATH):
        print("init失敗", mt5.last_error()); return
    # サーバ時刻のオフセットを測る(最新ティック時刻 - 実UTC)
    t = mt5.symbol_info_tick("EURUSD")
    now_utc = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    srv = datetime.datetime.utcfromtimestamp(int(t.time))
    off_h = round((srv - now_utc).total_seconds() / 3600)
    print(f"サーバ時刻のずれ = UTC{off_h:+d}時間 (最新ティック {srv} / 実UTC {now_utc:%Y-%m-%d %H:%M})")
    print(f"→ 業者の日足は {(-off_h) % 24:02d}:00 UTC 始まり\n")

    end = now_utc + datetime.timedelta(hours=off_h + 24)
    start = end - datetime.timedelta(days=DAYS)
    start_h = end - datetime.timedelta(days=400)

    print("=== (1) 我々の終値は業者のどの値段に一番近いか（中央値・%）===")
    print(f"{'銘柄':9s} {'n':>5s} {'vs 当日始値':>12s} {'vs 当日終値':>12s} {'vs 前日終値':>12s} {'vs 翌日始値':>12s} {'当日の値幅':>10s}")
    hour_tables = {}
    for s in SYMS:
        d1 = mt5.copy_rates_range(s, mt5.TIMEFRAME_D1, start, end)
        if d1 is None or len(d1) == 0:
            print(f"{s:9s} 取得失敗 {mt5.last_error()}")
            continue
        bro = {}
        order = []
        for x in d1:
            d = datetime.datetime.utcfromtimestamp(int(x["time"])).date()
            bro[d] = (float(x["open"]), float(x["high"]), float(x["low"]), float(x["close"]))
            order.append(d)
        ours = load_ours(s)
        a, b, c, e, rng = [], [], [], [], []
        for i, d in enumerate(order):
            key = str(d)
            if key not in ours:
                continue
            oc = ours[key][3]
            bo, bh, bl, bc = bro[d]
            if bc <= 0:
                continue
            a.append(abs(oc - bo) / bc * 100)
            b.append(abs(oc - bc) / bc * 100)
            if i > 0:
                c.append(abs(oc - bro[order[i - 1]][3]) / bc * 100)
            if i + 1 < len(order):
                e.append(abs(oc - bro[order[i + 1]][0]) / bc * 100)
            rng.append((bh - bl) / bc * 100)
        print(f"{s:9s} {len(a):5d} {med(a):11.4f}% {med(b):11.4f}% {med(c):11.4f}% {med(e):11.4f}% {med(rng):9.4f}%")
        hour_tables[s] = (bro, order, ours)

    print("\n=== (2) 我々の終値に一番近い時刻（業者のH1終値・UTC）===")
    for s in SYMS:
        if s not in hour_tables:
            continue
        h1 = mt5.copy_rates_range(s, mt5.TIMEFRAME_H1, start_h, end)
        if h1 is None or len(h1) == 0:
            print(f"  {s}: H1取得失敗")
            continue
        series = []
        for x in h1:
            tt = datetime.datetime.utcfromtimestamp(int(x["time"])) - datetime.timedelta(hours=off_h)
            series.append((tt, float(x["close"])))
        series.sort()
        _, _, ours = hour_tables[s]
        from collections import Counter
        cnt = Counter(); errs = []
        for key, (_o, _h, _l, oc) in ours.items():
            try:
                d = datetime.date.fromisoformat(key)
            except Exception:
                continue
            lo = datetime.datetime.combine(d - datetime.timedelta(days=1), datetime.time(0))
            hi = datetime.datetime.combine(d, datetime.time(23, 59))
            win = [(tt, p) for tt, p in series if lo <= tt <= hi]
            if len(win) < 24:
                continue
            best = min(win, key=lambda z: abs(z[1] - oc))
            lab = ("前日" if best[0].date() < d else "当日") + f" {best[0].hour:02d}:00"
            cnt[lab] += 1
            errs.append(abs(best[1] - oc) / oc * 100)
        tot = sum(cnt.values())
        top = ", ".join(f"{k}={v}({v/tot*100:.0f}%)" for k, v in cnt.most_common(5)) if tot else "n/a"
        print(f"  {s:9s} n={tot:4d}  ぴったり度(中央)={med(errs):.4f}%  最頻: {top}")

    print("\n=== (3) 高値・安値はどの日の範囲か（中央値・%）===")
    print(f"{'銘柄':9s} {'高値vs当日':>11s} {'高値vs前日':>11s} {'安値vs当日':>11s} {'安値vs前日':>11s}")
    for s in SYMS:
        if s not in hour_tables:
            continue
        bro, order, ours = hour_tables[s]
        hh, hp, ll, lp = [], [], [], []
        for i, d in enumerate(order):
            key = str(d)
            if key not in ours or i == 0:
                continue
            _o, oh, ol, oc = ours[key]
            bo, bh, bl, bc = bro[d]
            po, ph, pl, pc = bro[order[i - 1]]
            if bc <= 0:
                continue
            hh.append(abs(oh - bh) / bc * 100); hp.append(abs(oh - ph) / bc * 100)
            ll.append(abs(ol - bl) / bc * 100); lp.append(abs(ol - pl) / bc * 100)
        print(f"{s:9s} {med(hh):10.4f}% {med(hp):10.4f}% {med(ll):10.4f}% {med(lp):10.4f}%")

    mt5.shutdown()


if __name__ == "__main__":
    main()
