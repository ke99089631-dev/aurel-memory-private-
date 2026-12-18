# -*- coding: utf-8 -*-
"""
土台B-0: 業者端末(デモ)の接続確認と銘柄名・サーバ時刻の把握(読取専用・発注なし)
"""
import sys, io, datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import MetaTrader5 as mt5

PATH = r"C:/Users/user/MT5Demo/terminal64.exe"

if not mt5.initialize(path=PATH):
    print("init失敗", mt5.last_error()); sys.exit(1)

ti = mt5.terminal_info()
ai = mt5.account_info()
print("端末:", ti.name, "| company:", ti.company, "| connected:", ti.connected)
print("口座:", ai.login, "| server:", ai.server, "| trade_mode:", ai.trade_mode, "(0=DEMO)")

want = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "XAUUSD", "BTCUSD"]
syms = mt5.symbols_get()
names = [s.name for s in syms]
print("銘柄総数:", len(names))
for w in want:
    cands = [n for n in names if n.upper().startswith(w)]
    print(f"  {w:8s} -> {cands[:6]}")

# サーバ時刻のずれ(直近のH1足の最終時刻 vs UTC)
r = mt5.copy_rates_from_pos("EURUSD", mt5.TIMEFRAME_H1, 0, 3)
if r is not None:
    for x in r:
        print("  H1最終足(サーバ時刻):", datetime.datetime.utcfromtimestamp(int(x['time'])), "close", x['close'])
print("  いまのUTC:", datetime.datetime.utcnow())

mt5.shutdown()
