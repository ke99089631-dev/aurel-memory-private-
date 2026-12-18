# -*- coding: utf-8 -*-
"""
venue_cost_probe (2026-12-18) — 部品1「置き場所」の表を作る。
  目的: 会長の問い「通貨も考えるべきか／金でやるのか」に、好みではなく**業者の表の数字**で答える。
  中身: 稼働中の MT5 ターミナルに attach し、銘柄ごとに
        スプレッド / スワップ(買い持ち・売り持ち) / 最小ロット / 契約サイズ を読み、
        **1万ドルの建玉を1年持ったときの家賃(年率%)** と **往復コスト(%)** に直す。

  ★安全(不変): 発注系 API は import も呼び出しもしない。読むだけ。
                account_info().login が裁量口座でなければ即中断（プロップ等に繋がった場合）。
                ログイン情報は渡さない（会長がログイン済みの端末に attach するだけ）。
  出力: RESULTS_venue_cost.md（人が読む用）/ venue_cost.json（再計算用）
"""
import json
import sys
import time
from datetime import datetime

try:
    import MetaTrader5 as mt5
except Exception as e:  # pragma: no cover
    sys.stderr.write("MetaTrader5 パッケージが読めない: %s\n" % e)
    raise SystemExit(2)

ALLOWED_LOGINS = (27972608, 802307)   # 裁量口座 / 金デモ。これ以外なら中断。
OUT_MD = "RESULTS_venue_cost.md"
OUT_JSON = "venue_cost.json"

# 見たい顔ぶれ。業者の接尾辞("+"等)は実際の銘柄一覧から拾うので、ここは「芯」だけ書く。
WANT = [
    # 金属
    "XAUUSD", "XAGUSD",
    # 通貨(主要)
    "EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD",
    # 通貨(クロス・キャリーの代表)
    "EURJPY", "AUDJPY", "EURGBP",
    # 株価指数（この業者は ".r" 接尾辞）
    "NAS100.r", "SP500.r", "DJ30.r", "GER40.r", "UK100.r", "HK50.r", "Nikkei225",
    # エネルギー
    "GAS-Cr", "GASOIL-Cr", "USOUSD", "UKOUSD", "WTI", "XTIUSD", "XBRUSD",
    # 暗号
    "BTCUSD", "ETHUSD",
]

# 1年あたりの課金ロールオーバー回数。実測(rf112g)では週末の21:00は無課金・水曜3倍は標本0件で未検証。
# 保守的に「平日のみ課金・水曜3倍あり」= 52*5 + 52*2 = 364 とする。無ければ 260 との幅で出す。
ROLLS_PER_YEAR_LOW = 52 * 5          # 260 (水曜3倍なし)
ROLLS_PER_YEAR_HIGH = 52 * 5 + 52 * 2  # 364 (水曜3倍あり)
NOTIONAL = 10000.0                   # 1万ドルの建玉を1年持つ、という物差し


def main():
    if not mt5.initialize():
        sys.stderr.write("attach 失敗: %s\n" % (mt5.last_error(),))
        raise SystemExit(3)
    try:
        acc = mt5.account_info()
        if acc is None:
            raise SystemExit("account_info が取れない")
        if acc.login not in ALLOWED_LOGINS:
            raise SystemExit("許可外の口座に繋がった(login不一致) -> 中断")
        server = acc.server
        all_syms = mt5.symbols_get()
        if all_syms is None:
            raise SystemExit("銘柄一覧が取れない")
        names = [s.name for s in all_syms]

        # 芯 -> 実際の銘柄名(接尾辞つき)を解決。完全一致 > 前方一致 の順。
        resolved = []
        for core in WANT:
            hit = None
            for n in names:
                if n == core:
                    hit = n
                    break
            if hit is None:
                cands = [n for n in names if n.upper().startswith(core.upper())]
                cands.sort(key=len)
                hit = cands[0] if cands else None
            if hit and hit not in [r[1] for r in resolved]:
                resolved.append((core, hit))

        rows = []
        for core, name in resolved:
            if not mt5.symbol_select(name, True):
                continue
            si = mt5.symbol_info(name)
            tick = mt5.symbol_info_tick(name)
            if si is None or tick is None or not tick.ask:
                continue
            point = si.point or 0.0
            spread_pts = si.spread  # 整数(ポイント)
            price = float(tick.ask)
            bidask = float(tick.ask) - float(tick.bid)
            # 往復コスト(%) = スプレッド / 値段 ※手数料は別(この業者の金は手数料0と実測済み)
            roundtrip_pct = (bidask / price * 100.0) if price else None

            # 1ロットの建玉(通貨額)。外貨建てはおおよそ: 契約サイズ×値段(ドル建て銘柄の場合)
            contract = float(si.trade_contract_size or 0.0)
            notional_per_lot = contract * price

            # スワップの単位はモードで違う。生の値とモードを両方残す。
            mode = int(getattr(si, "swap_mode", -1))
            sl = float(getattr(si, "swap_long", 0.0) or 0.0)
            ss = float(getattr(si, "swap_short", 0.0) or 0.0)

            # 年率(%)に直せるものだけ直す。直せないものは None(推定で埋めない)。
            def to_pct_per_year(swap_val):
                if mode == 0:   # DISABLED
                    return 0.0, 0.0
                if mode == 1:   # POINTS: 1ロットあたり swap_val ポイント/泊
                    per_roll_ccy = swap_val * point * contract
                elif mode in (2, 3):  # SYMBOL_CURRENCY / MARGIN_CURRENCY: 金額/泊/ロット
                    per_roll_ccy = swap_val
                elif mode in (5, 6):  # INTEREST_CURRENT / INTEREST_OPEN: 年率%として解釈
                    return swap_val, swap_val
                else:
                    return None, None
                if not notional_per_lot:
                    return None, None
                pct_per_roll = per_roll_ccy / notional_per_lot * 100.0
                return pct_per_roll * ROLLS_PER_YEAR_LOW, pct_per_roll * ROLLS_PER_YEAR_HIGH

            long_lo, long_hi = to_pct_per_year(sl)
            short_lo, short_hi = to_pct_per_year(ss)

            # 建玉のドル換算。FX は contract が「基準通貨の数量」なので、
            #   XXXUSD(ドルが右) → 数量×値段 がドル額 / USDXXX(ドルが左) → 数量そのものがドル額。
            core_name = name.replace("+", "").split(".")[0].upper()
            if len(core_name) == 6 and core_name.startswith("USD"):
                notional_usd_per_lot = contract          # 例 USDJPY: 10万ドル
            elif len(core_name) == 6 and not core_name.endswith("USD"):
                notional_usd_per_lot = 0.0               # 例 EURJPY: ドル換算に別レートが要る→出さない
            else:
                notional_usd_per_lot = notional_per_lot  # 例 EURUSD / XAUUSD / 指数(ドル建て)
            min_lot = float(si.volume_min or 0.0)
            min_notional = min_lot * notional_usd_per_lot

            rows.append(dict(
                core=core, name=name, price=price,
                spread_points=spread_pts, bidask=bidask, roundtrip_pct=roundtrip_pct,
                contract_size=contract, notional_per_lot=notional_per_lot,
                swap_mode=mode, swap_long_raw=sl, swap_short_raw=ss,
                swap_long_pct_yr_low=long_lo, swap_long_pct_yr_high=long_hi,
                swap_short_pct_yr_low=short_lo, swap_short_pct_yr_high=short_hi,
                min_lot=min_lot, min_notional=min_notional,
                min_notional_pct_of_10k=(min_notional / NOTIONAL * 100.0) if min_notional else None,
                digits=si.digits, trade_mode=int(si.trade_mode),
            ))
        meta = dict(server=server, when=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    symbols_total=len(names), resolved=len(rows),
                    rolls_low=ROLLS_PER_YEAR_LOW, rolls_high=ROLLS_PER_YEAR_HIGH,
                    notional=NOTIONAL)
    finally:
        mt5.shutdown()

    json.dump(dict(meta=meta, rows=rows), open(OUT_JSON, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    L = []
    def P(s=""):
        L.append(s)
    P("# 置き場所の表（業者の銘柄表を読んだだけ・注文は出していない）")
    P()
    P("取得 %s ／ サーバ %s ／ 銘柄総数 %d ／ 解決できた顔ぶれ %d"
      % (meta["when"], meta["server"], meta["symbols_total"], meta["resolved"]))
    P()
    P("- **家賃(年率%)** = 1万ドルぶんの建玉を1年持ち続けた時に引かれる割合。**マイナス=取られる／プラス=もらえる**。")
    P("- 幅があるのは水曜3倍の有無が未検証のため（低い方=3倍なし260回／高い方=3倍あり364回）。実測(rf112g・金・n6)では週末は無課金。")
    P("- **往復コスト(%)** = 今この瞬間の売値買値の差 ÷ 値段。手数料は含まない（この業者の金は手数料0と実測済み）。")
    P("- **最小の建玉** = 最小ロットで入ったときの建玉が1万ドルの何%か。**ここが大きい銘柄は小口座で刻めない**。")
    P()
    P("| 銘柄 | 往復コスト% | 家賃 買い持ち(年率%) | 家賃 売り持ち(年率%) | 最小の建玉(1万ドルの%) |")
    P("|---|---|---|---|---|")
    def fmt(lo, hi):
        if lo is None:
            return "読めない"
        if abs(lo - hi) < 1e-9:
            return "%+.2f" % lo
        return "%+.2f〜%+.2f" % (hi, lo) if lo > hi else "%+.2f〜%+.2f" % (lo, hi)
    for r in sorted(rows, key=lambda z: (z["roundtrip_pct"] if z["roundtrip_pct"] is not None else 9e9)):
        P("| %s | %.4f | %s | %s | %s |" % (
            r["name"],
            r["roundtrip_pct"] if r["roundtrip_pct"] is not None else float("nan"),
            fmt(r["swap_long_pct_yr_low"], r["swap_long_pct_yr_high"]),
            fmt(r["swap_short_pct_yr_low"], r["swap_short_pct_yr_high"]),
            ("%.1f%%" % r["min_notional_pct_of_10k"]) if r["min_notional_pct_of_10k"] else "読めない",
        ))
    P()
    P("※ この表は業者が**宣言している**数字。実際に引かれた額と一致するかは、2週間のデモ保有で検算する（金では実測済み: 買い -0.665 / 売り +0.310 USD・0.01ロット・1回あたり・n=6）。")
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    t0 = time.time()
    main()
    sys.stderr.write("[venue_cost_probe] %.2fs\n" % (time.time() - t0))
