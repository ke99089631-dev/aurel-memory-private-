# -*- coding: utf-8 -*-
"""
壁→壁 コックピット: 動くライブチャートを Tailscale:8793 で配る独立サーバ。
  既存のチャット室サーバ(8792)・司令室(7878)には一切触れない（別プロセス・別ポート）。
  ブラウザ側で TradingView Lightweight Charts が描く＝ズーム/パン/スクロール/リアルタイム更新。
  サーバはデータ(JSON)を配るだけ:
    GET /                       → chart_live.html（対話チャート本体）
    GET /lightweight-charts.js  → 取り込んだ描画ライブラリ（ローカル・ネット非依存）
    GET /api/data?n=1500        → 直近n本のM5 + 現在tick + 壁(箱/中間/直近ブレイクのTP/SL) を JSON
  MT5接続は開いたまま保持し、リクエスト毎に読むだけ（読取専用・発注なし・金は動かない）。
  Tailscale IP のみにバインド。
"""
import os
import sys
import json
import time
import threading
import http.server
import socketserver

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chart_gen  # current_box / detect_last_break / latest_m5 を再利用

HOST = "100.73.107.61"     # Tailscale IP のみ（Wi-Fi/インターネットには出さない）
PORT = 8793
PAGE = os.path.join(HERE, "chart_live.html")
LIB = os.path.join(HERE, "lightweight-charts.js")

# C1 ダマシ確率メーター用: JST時間帯別 本物率(TP率) テーブル（compute_damashi_jst.py が生成）
_DAMASHI = None
try:
    with open(os.path.join(HERE, "damashi_hour_jst.json"), encoding="utf-8") as _f:
        _DAMASHI = json.load(_f)
except Exception:
    _DAMASHI = None

# ── MT5接続をプロセス内で保持（都度 initialize/shutdown しない）──────────
# MetaTrader5 API はスレッド安全でないため、全読取を1本のロックで直列化する。
_MT5 = None
_LOCK = threading.Lock()


def _get_mt5():
    """保持中の接続を返す。無ければ張り直す。失敗時は None を返して履歴にフォールバックさせる。"""
    global _MT5
    if _MT5 is not None:
        return _MT5
    try:
        import mt5_bridge
        _MT5 = mt5_bridge.connect()   # 口座27972608限定・発注なし・安全弁つき
    except Exception as e:
        sys.stderr.write("[MT5接続不可→履歴] %s\n" % (e,))
        _MT5 = None
    return _MT5


def _live_df_tick(n):
    """保持接続から M5(UTC index) と tick。失敗したら接続を破棄して例外。ロックで直列化。"""
    global _MT5
    import mt5_bridge
    with _LOCK:
        mt5 = _get_mt5()
        if mt5 is None:
            raise RuntimeError("no MT5")
        try:
            df = mt5_bridge.m5_bars(mt5, n)
            tick = mt5_bridge.live_tick(mt5)
        except Exception:
            try:
                mt5.shutdown()
            except Exception:
                pass
            _MT5 = None
            raise
    df = df.set_index("dt")
    return df[["open", "high", "low", "close"]], tick


def build_tick():
    """毎秒ポーリング用の軽量データ: 現在tick + 直近数本(形成中ローソクの成長を反映)。壁計算はしない。"""
    import pandas as pd
    try:
        m5, tick = _live_df_tick(3)
    except Exception:
        return {"source": "hist", "ts": int(time.time()), "tick": None, "lastbars": []}
    idx = m5.index
    lastbars = [{"time": int(pd.Timestamp(idx[k]).timestamp()),
                 "open": round(float(m5["open"].iloc[k]), 3),
                 "high": round(float(m5["high"].iloc[k]), 3),
                 "low": round(float(m5["low"].iloc[k]), 3),
                 "close": round(float(m5["close"].iloc[k]), 3)}
                for k in range(len(m5))]
    return {"source": "live", "ts": int(time.time()), "tick": tick, "lastbars": lastbars}


def latest_ai_position(tick):
    """AURELの現在の建玉（setup_ledger の status=open）を今の価格で追跡して返す。無ければ None。"""
    try:
        recs = _load_setups()
    except Exception:
        return None
    opens = [r for r in recs if r.get("status") == "open" and r.get("entry") is not None]
    if not opens:
        return None
    last = opens[-1]
    entry = last["entry"]; sl = last["sl"]; tp = last["tp"]; side = last["side"]
    risk = abs(entry - sl) or 1e-9
    price = ((tick["bid"] + tick["ask"]) / 2.0) if tick else entry
    live_r = ((entry - price) if side == "SELL" else (price - entry)) / risk
    return {
        "id": last.get("id"), "side": side, "entry": entry, "sl": sl, "tp": tp,
        "entry_time": int(last["entry_time"]), "entry_jst": last.get("entry_jst"),
        "wall": last.get("wall"), "width": last.get("pool"),
        "real_rate": (last.get("pred") or {}).get("p_real"),
        "reason": (last.get("pred") or {}).get("reason", ""),
        "open": True, "live_r": round(live_r, 2),
    }


EXEC_LEDGER_PATH = os.path.join(HERE, "demo_exec_ledger.jsonl")
T2SB_LEDGER_PATH = os.path.join(HERE, "touch2sb_ledger.jsonl")
POS_SNAPSHOT_PATH = os.path.join(HERE, "demo_positions.json")


def _jst_str_epoch(s):
    """'2026-10-23 09:45:13'(JST naive) → epoch秒。"""
    import datetime as dt
    d = dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone(dt.timedelta(hours=9)))
    return int(d.timestamp())


def build_t2(tick=None):
    """★2026-10-26 会長GO: 本命 touch2sb(2タッチ型)のデモ実射をチャート用に束ねる。
       点火=touch2sb_ledger(全発火・撃たなかった分も) / 実射=demo_exec_ledger(kind=live, ok) /
       今の建玉と決着=demo_positions.json(demo_exec が20秒毎に書く読取スナップショット・MT5Demo 802307)。
       読取のみ。発注なし。"""
    out = {"positions": [], "fires": [], "snapshot_age_s": None, "balance": None, "equity": None}
    lives = {}
    try:
        for ln in open(EXEC_LEDGER_PATH, encoding="utf-8"):
            ln = ln.strip()
            if not ln:
                continue
            try:
                r = json.loads(ln)
            except Exception:
                continue
            if r.get("kind") == "live" and str(r.get("sid", "")).startswith("T2-") and r.get("ok"):
                lives[r["sid"]] = r
    except Exception:
        pass
    try:
        for ln in open(T2SB_LEDGER_PATH, encoding="utf-8"):
            ln = ln.strip()
            if not ln:
                continue
            try:
                r = json.loads(ln)
            except Exception:
                continue
            if r.get("kind") != "touch2sb":
                continue
            sid = "T2-%d" % int(r.get("confirm_time") or 0)
            out["fires"].append({"sid": sid, "side": r.get("side"), "entry": r.get("entry"),
                                 "sl": r.get("sl"), "tp": r.get("tp"), "wall": r.get("wall"),
                                 "entry_time": int(r.get("entry_time") or r.get("confirm_time") or 0),
                                 "jst": r.get("jst"), "executed": sid in lives})
    except Exception:
        pass
    snap = None
    try:
        with open(POS_SNAPSHOT_PATH, encoding="utf-8") as f:
            snap = json.load(f)
        out["snapshot_age_s"] = int(time.time()) - int(snap.get("ts", 0))
        out["balance"] = snap.get("balance"); out["equity"] = snap.get("equity")
    except Exception:
        snap = None
    price = ((tick["bid"] + tick["ask"]) / 2.0) if tick else None
    open_by = {p.get("sid"): p for p in (snap or {}).get("open", [])}
    closed_by = {}
    for c in (snap or {}).get("closed", []):
        closed_by[c.get("sid")] = c
    for sid, r in lives.items():
        side = r.get("side")
        entry = r.get("fill_price") or r.get("entry_ref")
        sl = r.get("sl"); tp = r.get("tp")
        if entry is None or sl is None or tp is None:
            continue
        pos = {"sid": sid, "side": side, "entry": float(entry), "sl": float(sl), "tp": float(tp),
               "lot": r.get("lot"), "order": r.get("order"), "status": "unknown"}
        try:
            pos["entry_time"] = _jst_str_epoch(r.get("logged_at"))
        except Exception:
            pos["entry_time"] = None
        if sid in open_by:
            p = open_by[sid]
            pos.update({"status": "open", "entry": p["entry"], "sl": p["sl"], "tp": p["tp"],
                        "entry_time": p["time_open"], "profit": p.get("profit")})
            px = price if price is not None else p.get("price_now")
            risk = abs(pos["entry"] - pos["sl"]) or 1e-9
            if px:
                pos["live_r"] = round(((pos["entry"] - px) if side == "SELL" else (px - pos["entry"])) / risk, 2)
        elif sid in closed_by:
            c = closed_by[sid]
            risk = abs(c["entry"] - pos["sl"]) or 1e-9
            R = ((c["entry"] - c["exit"]) if side == "SELL" else (c["exit"] - c["entry"])) / risk
            pos.update({"status": "closed", "entry": c["entry"], "exit": c["exit"],
                        "entry_time": c["time_open"], "exit_time": c["time_close"],
                        "exit_reason": c.get("reason"), "profit": c.get("profit"), "R": round(R, 2)})
        out["positions"].append(pos)
    out["positions"].sort(key=lambda x: x.get("entry_time") or 0)
    return out


def fixed_box_and_break(m5):
    """効いてる固定の壁(スイング＋タッチ)で箱を決める。ローリング最安値のように価格を追わない。
       価格が壁の外に出ていれば break(メジャードムーブ目標つき)を返す。"""
    import numpy as np
    import walls
    h = m5["high"].to_numpy(); l = m5["low"].to_numpy(); c = m5["close"].to_numpy()
    n = len(c)
    if n < 40:
        return None, None
    win = 200                      # 直近~15hの構造から壁を採る
    lo0 = max(0, n - win)
    atr = float(np.mean(h[max(1, n - 14):n] - l[max(1, n - 14):n])) if n > 15 else 0.0
    ws = walls.find_walls(h[lo0:n], l[lo0:n], c[lo0:n], atr)
    res = [w for w in ws if w["kind"] == "res"]
    sup = [w for w in ws if w["kind"] == "sup"]
    if not res or not sup:
        return None, None
    R = max(res, key=lambda w: (w["touches"], w["price"]))    # 強い抵抗(タッチ優先,高い方)
    S = max(sup, key=lambda w: (w["touches"], -w["price"]))   # 強い支持(タッチ優先,低い方)
    up, dn = R["price"], S["price"]
    if up <= dn:
        return None, None
    width = up - dn
    mids = [w for w in ws if dn < w["price"] < up]
    mid = max(mids, key=lambda w: w["touches"])["price"] if mids else (up + dn) / 2.0
    box = {"up": round(up, 3), "dn": round(dn, 3), "mid": round(mid, 3),
           "width": round(width, 3), "up_touches": R["touches"], "dn_touches": S["touches"]}
    price = float(c[-1])
    brk = None
    if price < dn:
        brk = {"dir": "DOWN", "wall": round(dn, 3), "width": round(width, 3),
               "tp": round(dn - width, 3), "sl": round(dn + width * 0.33, 3)}
    elif price > up:
        brk = {"dir": "UP", "wall": round(up, 3), "width": round(width, 3),
               "tp": round(up + width, 3), "sl": round(up - width * 0.33, 3)}
    return box, brk


def build_data(n=1500):
    """チャート用データ一式（bars/tick/walls/source）。live優先→hist フォールバック。"""
    tick = None
    source = "live"
    try:
        m5, tick = _live_df_tick(n)
        if len(m5) == 0:
            raise RuntimeError("live 0本")
    except Exception:
        source = "hist"
        m5 = chart_gen.latest_m5(n)

    import pandas as pd
    o = m5["open"].to_numpy(); h = m5["high"].to_numpy()
    l = m5["low"].to_numpy();  c = m5["close"].to_numpy()
    idx = m5.index
    bars = [{"time": int(pd.Timestamp(idx[k]).timestamp()),
             "open": round(float(o[k]), 3), "high": round(float(h[k]), 3),
             "low": round(float(l[k]), 3), "close": round(float(c[k]), 3)}
            for k in range(len(m5))]
    # ① 壁の動的組み直し（トレンドでも箱が置いてけぼりにならず段階的に乗り換わる）。
    import wallbox
    box, brk = wallbox.dynamic_box(m5)
    if box is None:
        box, brk = fixed_box_and_break(m5)     # 予備1: 帯無しなら強壁固定
    if box is None:
        box = chart_gen.current_box(m5); brk = None  # 予備2: 旧ローリング
    ai_pos = latest_ai_position(tick)
    # ★2026-10-26 会長GO: 2タッチ型デモ(touch2sb・MT5Demo 802307)の建玉/決着/点火。見出し(🟣)と紫の描画は chart_live.html 側。
    t2 = None
    try:
        t2 = build_t2(tick)
    except Exception:
        t2 = None
    # 大箱＝直近24h(288本・形成中は除く)の高安。会長が黄で引く「セッションの壁」と同じ定義(旧backtest Ver.1の箱)。
    # 小箱(dynamic_box)＝今の締まった範囲＝ノイズを除いた溜まり。2層を同じ画面に置いて尺度のずれを防ぐ(2026-09-25 会長)。
    bigbox = None
    try:
        hh = h[:-1][-288:]; ll = l[:-1][-288:]
        if len(hh) >= 50:
            bu, bd = float(hh.max()), float(ll.min())
            bigbox = {"up": round(bu, 3), "dn": round(bd, 3), "width": round(bu - bd, 3), "bars": int(len(hh))}
    except Exception:
        bigbox = None

    # ★2026-11-02 会長GO(①): ピンバー票。大箱の上下壁の票＋会長の線の票＋直近ピンバーの位置(マーカー)。確定足のみ。
    pin = None
    try:
        pin = build_pin(o[:-1], h[:-1], l[:-1], c[:-1], idx[:-1], bigbox)
    except Exception as e:
        pin = {"error": str(e)}

    # C1: いまの時間帯(JST)の本物率(機械統計)
    damashi = None
    if _DAMASHI:
        try:
            jh = int(pd.Timestamp(m5.index[-1]).tz_convert("Asia/Tokyo").hour)
            hrec = _DAMASHI.get("hours", {}).get(str(jh))
            base = _DAMASHI.get("base_tp_rate")
            if hrec:
                damashi = {"jst_hour": jh, "real_rate": hrec["tp_rate"],
                           "n": hrec["n"], "base": base}
        except Exception:
            damashi = None

    return {
        "symbol": "XAUUSD (金) M5",
        "source": source,
        "ts": int(time.time()),
        "tick": tick,
        "bars": bars,
        "box": {k: round(v, 3) for k, v in box.items()},
        "bigbox": bigbox,
        "break": ({k: (round(v, 3) if isinstance(v, float) else v)
                   for k, v in brk.items()} if brk else None),
        "damashi": damashi,
        "ai_pos": ai_pos,
        "t2": t2,
        "pin": pin,
        "range_w": chart_gen.RANGE_W,
    }


def build_pin(o, h, l, c, idx, bigbox):
    """①ピンバー票(2026-11-02 会長GO『1、2、3を実行』)。定義=pinbar_live(10-31計測 pinbar_wall.py と同一・事前固定)。
       大箱(24h高安)=研究と同じ箱なので票の意味がそのまま通る。会長の線(user_lines)には同じ足の形を線=壁として当てる。
       10-31計測: 票≥1の壁のブレイクは本物率19%→11%(票1)/10%(票2+)＝「票が入った壁のブレイクは見送り」材料。読取のみ。"""
    import pandas as pd
    import pinbar_live as pl
    n = len(c)
    if n < pl.BOX + 2 or not bigbox:
        return None
    pins, hist = pl.scan_pins(o, h, l, c)
    band = float(bigbox["width"]) * pl.BAND
    up_v = pl.votes_now(hist, n, +1, float(bigbox["up"]), band)
    dn_v = pl.votes_now(hist, n, -1, float(bigbox["dn"]), band)
    t_of = lambda i: int(pd.Timestamp(idx[i]).timestamp())
    # マーカーは「票として数えた全ピンバー」(hist・dedup前)。紙レーンの入口候補(pins・6本dedup後)より多い＝票の実体を見せる
    marks = []
    for side in (+1, -1):
        hs = hist[side]
        for k, (j, wj) in enumerate(hs):
            if n - 1 - j > 600:
                continue
            prior = sum(1 for (j2, w2) in hs[:k] if j - j2 <= pl.BOX and abs(w2 - wj) <= band)
            marks.append({"time": t_of(j), "side": side, "price": round(float(h[j] if side == +1 else l[j]), 3),
                          "wall": round(float(wj), 3), "votes": int(prior)})
    lines = []
    for L in load_lines().get("lines", []):
        try:
            price = float(L["price"])
        except Exception:
            continue
        v, hits = pl.line_votes(o, h, l, c, price, band)
        lines.append({"id": L.get("id"), "price": price, "votes": int(v),
                      "marks": [{"time": t_of(i), "side": s,
                                 "price": round(float(h[i] if s == +1 else l[i]), 3)} for i, s in hits]})
    return {"band": round(band, 3),
            "up": {"price": bigbox["up"], "votes": int(up_v)},
            "dn": {"price": bigbox["dn"], "votes": int(dn_v)},
            "lines": lines, "marks": marks,
            "note": "票≥1の壁のブレイクは本物率19%→11%(10-31計測・近年)＝見送り材料"}


# ── ②ピンバー反発型 紙レーン(pinbar_lane.py が書く台帳)の集計。発注なし。関門=確定30本 ──
PINBAR_LEDGER = os.path.join(HERE, "pinbar_ledger.jsonl")
PINBAR_TARGET = 30


def _load_pinbar():
    recs, order = {}, []
    if not os.path.exists(PINBAR_LEDGER):
        return []
    for line in open(PINBAR_LEDGER, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("kind") == "pin":
            recs[r["id"]] = r; order.append(r["id"])
        elif r.get("kind") == "update":
            t = recs.get(r.get("target"))
            if t:
                for k, v in r.items():
                    if k not in ("kind", "target", "logged_at"):
                        t[k] = v
    return [recs[i] for i in order]


def build_pinbar(tick=None):
    recs = _load_pinbar()
    price = ((tick["bid"] + tick["ask"]) / 2.0) if tick else None
    for r in recs:
        if r.get("status") == "open" and price is not None and r.get("entry") is not None:
            risk = abs(r["entry"] - r["sl"]) or 1e-9
            r["live_r"] = round(((r["entry"] - price) if r["side"] == "SELL" else (price - r["entry"])) / risk, 2)
    closed = [r for r in recs if r.get("status") == "closed" and r.get("netR") is not None]

    def grp(rs):
        if not rs:
            return {"n": 0}
        rr = [r["netR"] for r in rs]
        return {"n": len(rs), "win": round(100.0 * sum(1 for x in rr if x > 0) / len(rs), 1),
                "avg": round(sum(rr) / len(rs), 3), "sum": round(sum(rr), 2),
                "tp": sum(1 for r in rs if r.get("exit_reason") == "TP")}
    status = {}
    for r in recs:
        status[r.get("status") or "?"] = status.get(r.get("status") or "?", 0) + 1
    return {"n_pins": len(recs), "status": status, "target": PINBAR_TARGET,
            "all": grp(closed),
            "by_votes": {"票0": grp([r for r in closed if r.get("votes") == 0]),
                         "票1": grp([r for r in closed if r.get("votes") == 1]),
                         "票2+": grp([r for r in closed if (r.get("votes") or 0) >= 2])},
            "by_zone": {z: grp([r for r in closed if r.get("zone") == z]) for z in ("本物帯", "中立", "ダマシ巣")},
            "open": [r for r in recs if r.get("status") == "open"],
            "recent": [r for r in recs if r.get("status") in ("open", "closed")][-6:],
            "gate": ("関門: 確定%d/%d本" % (len(closed), PINBAR_TARGET)) + ("＝報告の時期" if len(closed) >= PINBAR_TARGET else "・サンプル不足")}


LEDGER = r"C:\Users\user\.aurel\memory\projects\discretionary\ledger.jsonl"


def _jst_epoch(ts):
    """台帳の ts (JST naive '2026-09-22T21:44:00') → epoch秒(UTC)。"""
    import datetime as dt
    try:
        d = dt.datetime.fromisoformat(ts)
        return int(d.replace(tzinfo=dt.timezone(dt.timedelta(hours=9))).timestamp())
    except Exception:
        return None


def build_trades():
    """台帳(ledger.jsonl)を統合して会長の実トレード一覧を返す。
       kind=trade を基本に、kind=update(target一致)で exit/sl/tp/post を上書き。"""
    trades = {}
    order = []
    try:
        f = open(LEDGER, encoding="utf-8")
    except Exception:
        return {"trades": []}
    with f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            k = r.get("kind")
            if k == "trade":
                tid = r.get("id")
                trades[tid] = {
                    "id": tid, "side": r.get("side"),
                    "entry": r.get("entry"), "sl": r.get("sl"), "tp": r.get("tp"),
                    "exit": r.get("exit"), "entry_time": _jst_epoch(r.get("ts")),
                    "exit_time": None, "post": r.get("post") or "",
                    "wall": r.get("wall") or "",
                    # 会長の眼（カード v1 の主観タグ）＝収束ループの入力
                    "feel": r.get("feel") or "", "env": r.get("env") or "",
                    "pin": r.get("pin") or "",      # ③壁のピンバー票(票0/票1/票2+)・2026-11-02
                    "pre": bool(r.get("pre")), "tags": _card_tags(r.get("note") or ""),
                }
                order.append(tid)
            elif k == "update":
                t = trades.get(r.get("target"))
                if not t:
                    continue
                if r.get("exit") is not None:
                    t["exit"] = r.get("exit"); t["exit_time"] = _jst_epoch(r.get("ts"))
                if r.get("sl") is not None:
                    t["sl"] = r.get("sl")
                if r.get("tp") is not None:
                    t["tp"] = r.get("tp")
                if r.get("post"):
                    t["post"] = r.get("post")
                if r.get("pin"):
                    t["pin"] = r.get("pin")
                more = _card_tags(r.get("note") or "")
                if more:
                    t["tags"].update(more)
    return {"trades": [trades[t] for t in order]}


PHONE_DIR = r"C:\Users\user\.aurel\phone"


def build_stats():
    """会長の現状成績（台帳の集計）。計算は検証室(aurel_trade_room.stats)をそのまま使う＝チャットの『成績:』行と同じ数字。
       閾値(30本/100本)や除外規則(未執行)を二重に持たない。"""
    try:
        if PHONE_DIR not in sys.path:
            sys.path.insert(0, PHONE_DIR)
        import importlib
        import aurel_trade_room as tr
        importlib.reload(tr)                       # 検証室側の修正を再起動なしで拾う
        recs = tr.load_records()
        trades = tr.effective(recs)
        st = tr.stats(trades)
        # 成績に数えるカード＝stats と同じ除外（未執行は落とす）
        counted = [t for t in trades if not str(t.get("post") or "").startswith("未執行")]
        recent = []
        for t in counted:
            recent.append({"id": t["id"], "side": t.get("side"), "R": t.get("R"),
                           "post": t.get("post") or "", "pre": bool(t.get("pre")),
                           "ts": (t.get("ts") or "")[5:16].replace("T", " ")})
        st["recent"] = recent[-8:]
        st["open_ids"] = [t["id"] for t in counted if t.get("R") is None]
        st["losses"] = st["closed"] - st["wins"]
        # 会長の最初の実弾以降＝「同期間」の境目（AI側を同じ期間で切って並べる）
        first_ts = min((_jst_epoch(t.get("ts")) or 1e18) for t in counted) if counted else None
        ai = build_ai_stats(first_ts)
        try:
            progress = build_progress(counted, first_ts)
        except Exception as e:
            progress = {"error": str(e)}
        return {"ok": True, "stats": st, "ai": ai, "since": first_ts, "progress": progress,
                "ledger_mtime": os.path.getmtime(LEDGER) if os.path.exists(LEDGER) else None}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def _r_stats(rs):
    """R列の集計（会長側 aurel_trade_room.stats と同じ定義: 勝ち=R>0・最大DDは累積Rの山からの落ち幅）。"""
    n = len(rs)
    if not n:
        return {"n": 0}
    wins = sum(1 for r in rs if r["R"] > 0)
    sumR = round(sum(r["R"] for r in rs), 2)
    peak = cum = dd = 0.0
    for r in rs:
        cum += r["R"]
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    return {"n": n, "wins": wins, "losses": n - wins, "winrate": round(100.0 * wins / n, 1),
            "sumR": sumR, "avgR": round(sumR / n, 2), "maxDD_R": round(dd, 2),
            "recent": [{"id": r["id"], "R": r["R"]} for r in rs[-8:]]}


COST_FILE = os.path.join(HERE, "cost_model.json")
SPREAD_LOG = os.path.join(HERE, "spread_log.jsonl")


def _cost_model():
    """コスト前提(cost_model.json) ＋ 実測スプレッドのJST時間帯別中央値(spread_log.jsonl・n>=20の時間帯だけ)。"""
    cm = {"commission_pt": 0.06, "spread_pt_default": 0.25, "slippage_pt": 0.0}
    try:
        with open(COST_FILE, encoding="utf-8") as f:
            cm.update({k: v for k, v in json.load(f).items() if not k.startswith("_") and not k.endswith("_note")})
    except Exception:
        pass
    by_hour = {}
    try:
        for line in open(SPREAD_LOG, encoding="utf-8"):
            try:
                r = json.loads(line)
                by_hour.setdefault(int(r["jst_hour"]), []).append(float(r["spread_pt"]))
            except Exception:
                continue
    except Exception:
        pass
    med = {}
    for h, xs in by_hour.items():
        if len(xs) >= 20:
            xs = sorted(xs)
            med[h] = round(xs[len(xs) // 2], 3)
    cm["spread_by_hour"] = med
    cm["spread_samples"] = sum(len(v) for v in by_hour.values())
    return cm


def _net_R(r, cm):
    """AI記録1本の正味R。コスト(pt)=実測spread(建玉時) or 時間帯中央値 or 仮値 ＋ 手数料 ＋ 滑り。R換算=コスト/リスク幅。"""
    risk = abs(float(r["entry"]) - float(r["sl"])) if r.get("entry") is not None and r.get("sl") is not None else None
    if not risk:
        return float(r["R"]), None, "n/a"
    if r.get("spread_pt") is not None:
        sp, src = float(r["spread_pt"]), "実測"
    else:
        jh = r.get("jst_hour")
        try:
            jh = int(((int(r["entry_time"]) // 3600) + 9) % 24) if r.get("entry_time") else int(jh)
        except Exception:
            jh = None
        if jh is not None and jh in cm["spread_by_hour"]:
            sp, src = cm["spread_by_hour"][jh], "時間帯中央値"
        else:
            sp, src = float(cm["spread_pt_default"]), "仮値"
    # 滑り: 実測(slippage_sim・ティック再現・符号付き)があればそれ、無ければ cost_model の既定値
    slip = float(r["slip_pt"]) if r.get("slip_pt") is not None else float(cm.get("slippage_pt") or 0.0)
    if r.get("exit_reason") == "SL" and r.get("sl_slip_pt") is not None:
        slip += float(r["sl_slip_pt"])          # 逆指値の実発動レートとSL価格の差（不利側のみ）
    cost = sp + float(cm["commission_pt"]) + slip
    return round(float(r["R"]) - cost / risk, 3), round(cost, 3), src


def build_ai_stats(since_epoch=None):
    """AI(setup_engine・戻り目エントリー)の成績を会長と同じ物差しで。
       net=スプレッド＋手数料を控除（会長『スプレッドも合わせる』2026-09-25）／gross=控除前も併記。
       all=全期間 / same=会長の最初の実弾以降（同期間比較用）。open=建玉中の件数。"""
    recs = _load_setups()
    cm = _cost_model()
    closed = sorted([r for r in recs if r.get("status") == "closed" and r.get("R") is not None],
                    key=lambda r: int(r.get("exit_time") or r.get("break_time") or 0))
    rows_net, rows_gross, src_count, costs = [], [], {}, []
    tp_miss, slip_n = [], 0
    for r in closed:
        rows_gross.append({"id": r["id"], "R": float(r["R"]), "bt": int(r.get("break_time") or 0),
                           "kind": r.get("wall_kind")})
        if r.get("tp_fill_ok") is False:
            tp_miss.append(r["id"])            # 紙はTP到達だが実際の指値(ask/bid)は届かず＝結果不明 → net からは除外して本数を示す
            continue
        rn, cost, src = _net_R(r, cm)
        rows_net.append({"id": r["id"], "R": rn, "bt": int(r.get("break_time") or 0), "kind": r.get("wall_kind")})
        src_count[src] = src_count.get(src, 0) + 1
        if r.get("slip_pt") is not None:
            slip_n += 1
        if cost is not None:
            costs.append(cost)
    slip_sum = None
    try:
        with open(os.path.join(HERE, "slippage_report.json"), encoding="utf-8") as f:
            slip_sum = json.load(f).get("summary")
    except Exception:
        pass
    out = {"all": _r_stats(rows_net), "all_gross": _r_stats(rows_gross),
           "open": sum(1 for r in recs if r.get("status") == "open"), "n_setups": len(recs),
           "tp_miss": tp_miss,
           "cost": {"commission_pt": cm["commission_pt"], "spread_default_pt": cm["spread_pt_default"],
                    "spread_by_hour": cm["spread_by_hour"], "spread_samples": cm["spread_samples"],
                    "avg_cost_pt": round(sum(costs) / len(costs), 3) if costs else None,
                    "sources": src_count, "slip_measured": slip_n,
                    "slip_default_pt": cm.get("slippage_pt"), "slip_summary": slip_sum}}
    # ★2026-10-24 会長GO(次の一手②): 再加速×地合い(紙・reaccel_regime_forward.py)と肥料デモ成績(fert_reaccel_stats.py)を
    #   コックピットへ(会長方針: 材料はチャートに描いて見た瞬間に判断)。どちらも日次schtask AUREL_ReaccelReports が書くJSONを読むだけ。
    for key, fn in (("regime", os.path.join(HERE, "reaccel_regime_forward.json")),
                    ("fert", os.path.join(HERE, "..", "..", "fertilizer", "live", "fert_reaccel_stats.json"))):
        try:
            with open(fn, encoding="utf-8") as f:
                out[key] = json.load(f)
        except Exception:
            out[key] = {}
    # 再加速変種（会長型・第3レーン・会長GO 2026-09-29）: 同じ壁/TP・入り方だけ違う。コストは建玉時刻の時間帯中央値(or仮値)＋手数料。
    re_net, re_gross, re_status = [], [], {}
    re_net_g = []                      # ★2026-12-02 会長GO: トレンド避け(R-01)＋悪い賭け抜き(R-08) をかけた側
    _lab = _load_regime_labels()
    for r in sorted(recs, key=lambda r: int(r.get("break_time") or 0)):
        ra = r.get("reaccel") if isinstance(r.get("reaccel"), dict) else None
        if not ra:
            continue
        re_status[ra.get("status")] = re_status.get(ra.get("status"), 0) + 1
        if ra.get("status") != "closed" or ra.get("R") is None:
            continue
        bt = int(r.get("break_time") or 0)
        re_gross.append({"id": r["id"], "R": float(ra["R"]), "bt": bt, "kind": r.get("wall_kind")})
        fake = {"R": ra["R"], "entry": ra.get("entry"), "sl": ra.get("sl"), "entry_time": ra.get("entry_time"),
                "jst_hour": r.get("jst_hour"), "exit_reason": ra.get("exit_reason")}
        rn, _, _ = _net_R(fake, cm)
        re_net.append({"id": r["id"], "R": rn, "bt": bt, "kind": r.get("wall_kind")})
        # トレンド避け: ブレイク時ER>=0.12 は外す(ERが無い本は撃つ=実装どおり)。
        # ★2026-12-24 会長⭕️で「悪い賭けを抜く(R-08)」をこの表示から外した(12-20に不合格確定・無効の棚)。
        er = (_lab.get(r["id"]) or {}).get("er")
        if er is not None and float(er) >= 0.12:
            continue
        e, s_ = ra.get("entry"), ra.get("sl")
        if not (e and s_) or abs(float(e) - float(s_)) <= 0:
            continue
        re_net_g.append({"id": r["id"], "R": rn, "bt": bt, "kind": r.get("wall_kind")})
    out["reaccel"] = _r_stats(re_net); out["reaccel_gross"] = _r_stats(re_gross)
    out["reaccel_gated"] = _r_stats(re_net_g)
    out["reaccel_status"] = re_status
    if since_epoch:
        out["same"] = _r_stats([x for x in rows_net if x["bt"] >= since_epoch])
        out["same_gross"] = _r_stats([x for x in rows_gross if x["bt"] >= since_epoch])
        out["reaccel_same"] = _r_stats([x for x in re_net if x["bt"] >= since_epoch])
        out["reaccel_same_gross"] = _r_stats([x for x in re_gross if x["bt"] >= since_epoch])
        out["reaccel_gated_same"] = _r_stats([x for x in re_net_g if x["bt"] >= since_epoch])
    # ★ルールセットv1(会長GO 2026-10-06・雨の日ルール): 採用側/除外側を並走(shadow)で集計。
    #   setup_engine が新規セットアップに v1 を付ける。それ以前の記録はここで同じ関数により後付け(読取時のみ・台帳は書き換えない)。
    try:
        import importlib
        import rules_v1
        importlib.reload(rules_v1)
        closed_hist = [r for r in recs if r.get("status") == "closed"]
        for r in recs:
            if not isinstance(r.get("v1"), dict):
                r["v1"] = rules_v1.evaluate(r, closed_hist)
                r["v1"]["backfilled"] = True
        keep_ids = {r["id"] for r in recs if r["v1"].get("keep")}
        v1 = {"version": rules_v1.VERSION, "frozen_at": rules_v1.FROZEN_AT,
              "thresholds": {"rain_n": rules_v1.RAIN_N, "rain_fake_rate": rules_v1.RAIN_FAKE_RATE,
                             "p_real_min": rules_v1.P_REAL_MIN, "tight_max": rules_v1.TIGHT_MAX},
              "n_keep": len(keep_ids), "n_drop": len(recs) - len(keep_ids),
              "n_flagged_live": sum(1 for r in recs if not r["v1"].get("backfilled")),
              "keep": _r_stats([x for x in rows_net if x["id"] in keep_ids]),
              "keep_gross": _r_stats([x for x in rows_gross if x["id"] in keep_ids]),
              "drop": _r_stats([x for x in rows_net if x["id"] not in keep_ids]),
              "drop_gross": _r_stats([x for x in rows_gross if x["id"] not in keep_ids]),
              "reaccel_keep": _r_stats([x for x in re_net if x["id"] in keep_ids]),
              "reaccel_keep_gross": _r_stats([x for x in re_gross if x["id"] in keep_ids]),
              "reaccel_drop": _r_stats([x for x in re_net if x["id"] not in keep_ids]),
              "weather": rules_v1.current_weather(closed_hist, int(time.time())),
              "drop_reason_counts": {}}
        for r in recs:
            for why in r["v1"].get("drop_reasons") or []:
                key = why.split("(")[0]
                v1["drop_reason_counts"][key] = v1["drop_reason_counts"].get(key, 0) + 1
        if since_epoch:
            v1["keep_same"] = _r_stats([x for x in rows_net if x["id"] in keep_ids and x["bt"] >= since_epoch])
            v1["drop_same"] = _r_stats([x for x in rows_net if x["id"] not in keep_ids and x["bt"] >= since_epoch])
        # 凍結日以降＝真の前向き検証(out-of-sample)。ここが本番の答え合わせ。
        fz = _jst_epoch(rules_v1.FROZEN_AT + "T00:00:00") or 0
        v1["forward"] = _r_stats([x for x in rows_net if x["id"] in keep_ids and x["bt"] >= fz])
        v1["forward_drop"] = _r_stats([x for x in rows_net if x["id"] not in keep_ids and x["bt"] >= fz])
        v1["forward_reaccel"] = _r_stats([x for x in re_net if x["id"] in keep_ids and x["bt"] >= fz])
        out["v1"] = v1
    except Exception as e:
        out["v1"] = {"error": str(e)}
        keep_ids, fz = set(), 0
    # ★外壁のみ(会長GO 2026-10-08・影欄・表示のみ): 壁の種類で切る。エンジン側は外壁/中間の両方を記録したまま(台帳は変えない)。
    #   外壁=箱の外壁(黄) / 中間=中間壁(青)。「外壁×v1採用」が本命の物差し・凍結後の前向きで30本を待つ。
    def _k(rows, kind):
        return [x for x in rows if x.get("kind") == kind]
    o_net, o_gross, m_net = _k(rows_net, "outer"), _k(rows_gross, "outer"), _k(rows_net, "mid")
    o_re, m_re = _k(re_net, "outer"), _k(re_net, "mid")
    out["outer"] = {
        "go": "2026-10-08",
        "all": _r_stats(o_net), "all_gross": _r_stats(o_gross),
        "mid": _r_stats(m_net),
        "keep": _r_stats([x for x in o_net if x["id"] in keep_ids]),
        "drop": _r_stats([x for x in o_net if x["id"] not in keep_ids]),
        "mid_keep": _r_stats([x for x in m_net if x["id"] in keep_ids]),
        "forward": _r_stats([x for x in o_net if x["bt"] >= fz]) if fz else {"n": 0},
        "forward_keep": _r_stats([x for x in o_net if x["id"] in keep_ids and x["bt"] >= fz]) if fz else {"n": 0},
        "reaccel": _r_stats(o_re), "reaccel_keep": _r_stats([x for x in o_re if x["id"] in keep_ids]),
        "reaccel_mid": _r_stats(m_re),
        "same": _r_stats([x for x in o_net if x["bt"] >= since_epoch]) if since_epoch else {"n": 0},
    }
    return out


# ★検証の進み具合と到達の目安（会長依頼 2026-10-20『WEBチャートに目安として期間などを乗せてくれ』）。
#   本数の節目(事前固定): 100本=優位の有無(±0.26R) / 290本=大きさの目安(±0.15R) / 650本=複利設計に使える(±0.10R)。
#   ペースは凍結(rules_v1.FROZEN_AT)以降の営業日あたり本数。到達日=残り本数÷ペース(営業日→暦日×7/5)。目安であって約束ではない。
MILESTONES = ((100, "優位の有無"), (290, "大きさの目安"), (650, "複利設計"))


def _bdays(d0, d1):
    import datetime as _dt
    n = 0
    d = d0
    while d <= d1:
        if d.weekday() < 5:
            n += 1
        d += _dt.timedelta(days=1)
    return max(1, n)


def _eta(n_now, target, per_bday, today):
    import datetime as _dt
    if n_now >= target:
        return {"target": target, "done": True}
    if not per_bday or per_bday <= 0:
        return {"target": target, "done": False, "days": None, "date": None}
    rem = target - n_now
    bd = rem / per_bday
    cal = int(round(bd * 7 / 5))
    return {"target": target, "done": False, "remaining": rem, "months": round(bd / 21, 1),
            "date": (today + _dt.timedelta(days=cal)).strftime("%m/%d")}


def build_progress(counted, first_ts):
    """車線ごとの『今の本数・ペース・節目までの目安日付』。紙=setup_ledger(再加速・凍結後・ネット)／デモ実射=demo_exec_ledger／会長=台帳。"""
    import datetime as _dt
    import rules_v1
    today = _dt.date.today()
    fz_date = _dt.date.fromisoformat(rules_v1.FROZEN_AT)
    bd_fz = _bdays(fz_date, today)
    recs = _load_setups()
    closed_hist = [r for r in recs if r.get("status") == "closed"]
    for r in recs:
        if not isinstance(r.get("v1"), dict):
            r["v1"] = rules_v1.evaluate(r, closed_hist)
    fz = _jst_epoch(rules_v1.FROZEN_AT + "T00:00:00") or 0
    lanes = {"outer_keep": 0, "mid_all": 0, "mid_keep": 0, "rain_drop": 0}
    for r in recs:
        ra = r.get("reaccel") if isinstance(r.get("reaccel"), dict) else None
        if not ra or ra.get("status") != "closed" or ra.get("R") is None:
            continue
        if int(r.get("break_time") or 0) < fz:
            continue
        keep = bool(r["v1"].get("keep"))
        kind = r.get("wall_kind")
        if kind == "outer":
            if keep:
                lanes["outer_keep"] += 1
            elif any(str(w).startswith("雨") for w in (r["v1"].get("drop_reasons") or [])):
                lanes["rain_drop"] += 1
        elif kind == "mid":
            lanes["mid_all"] += 1
            if keep:
                lanes["mid_keep"] += 1
    # デモで実際に撃った本数（live ok=True）。wall_kind は setup 側から引く（古い記録に無いため）。
    kind_by_sid = {r["id"]: r.get("wall_kind") for r in recs}
    demo_total = demo_mid = 0
    exec_path = os.path.join(HERE, "demo_exec_ledger.jsonl")
    if os.path.exists(exec_path):
        with open(exec_path, encoding="utf-8") as f:
            for ln in f:
                try:
                    d = json.loads(ln)
                except Exception:
                    continue
                if d.get("kind") == "live" and d.get("ok"):
                    demo_total += 1
                    if (d.get("wall_kind") or kind_by_sid.get(d.get("sid"))) == "mid":
                        demo_mid += 1
    def lane(n, per_bday, targets=MILESTONES):
        return {"n": n, "per_day": round(per_bday, 2), "per_month": int(round(per_bday * 21)),
                "milestones": [dict(_eta(n, t, per_bday, today), label=lab) for t, lab in targets]}
    out = {"frozen_at": rules_v1.FROZEN_AT, "bdays_since_freeze": bd_fz, "today": today.strftime("%Y-%m-%d"),
           "demo_type": lane(lanes["outer_keep"], lanes["outer_keep"] / bd_fz),
           "mid": lane(lanes["mid_all"], lanes["mid_all"] / bd_fz),
           "demo_now": lane(lanes["outer_keep"] + lanes["mid_keep"], (lanes["outer_keep"] + lanes["mid_keep"]) / bd_fz),
           "demo_fired": {"total": demo_total, "mid": demo_mid, "mid_exit_check_at": 30},
           "rain_drop": {"n": lanes["rain_drop"], "reeval_at": 20}}
    # 会長(台帳・確定のみ)。ペース=最初の実弾からの営業日あたり。節目=30(手順固定)/100(優位の有無)。
    c_closed = [t for t in counted if t.get("R") is not None]
    if first_ts:
        d0 = _dt.datetime.fromtimestamp(first_ts).date()
        bd_c = _bdays(d0, today)
        out["chairman"] = lane(len(c_closed), len(c_closed) / bd_c, ((30, "手順固定"), (100, "優位の有無")))
    return out


def _card_tags(note):
    """note 内の固定フォーマット「質=… / 種別=… / 余地=…」を拾う（無ければ空）。"""
    import re
    tags = {}
    for key in ("質", "種別", "余地", "感触", "環境"):
        m = re.search(key + r"\s*[=＝]\s*([^/／\n]+)", note)
        if m:
            tags[key] = m.group(1).strip()
    return tags


# ── 収束ループ: AURELのセットアップ記録（setup_engine.py が書く台帳）──
SETUP_LEDGER = os.path.join(HERE, "setup_ledger.jsonl")


def _load_setups():
    """setup_ledger.jsonl を統合（setup + update）して時系列で返す。"""
    recs, order = {}, []
    if not os.path.exists(SETUP_LEDGER):
        return []
    for line in open(SETUP_LEDGER, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("kind") == "setup":
            recs[r["id"]] = r; order.append(r["id"])
        elif r.get("kind") == "update":
            t = recs.get(r.get("target"))
            if t:
                for k, v in r.items():
                    if k not in ("kind", "target", "logged_at"):
                        t[k] = v
    return [recs[i] for i in order]


def _confidence(n):
    if n < 30:
        return "低（サンプル不足・手順固定は30本）"
    if n < 100:
        return "中（優位性判定は+0.2Rなら約100本）"
    return "高"


def build_setups(tick=None):
    """AIのセットアップ一覧＋会長トレードの自動紐付け＋予測vs実測の較正。"""
    recs = _load_setups()
    trades = build_trades()["trades"]
    price = ((tick["bid"] + tick["ask"]) / 2.0) if tick else None
    # 会長の実トレードを近いセットアップに紐付け（同方向・時間差≤4h・壁の近く）
    for t in trades:
        if t.get("entry_time") is None or t.get("entry") is None:
            continue
        best, bd = None, 1e18
        for s in recs:
            if s.get("side") != t.get("side"):
                continue
            dtm = t["entry_time"] - s["break_time"]
            if dtm < -3600 or dtm > 4 * 3600:
                continue
            if abs(t["entry"] - s["wall"]) > max(1.5 * s.get("pool", 0), 10.0):
                continue
            if abs(dtm) < bd:
                best, bd = s, abs(dtm)
        if best is not None:
            best["chairman"] = {"id": t["id"], "feel": t.get("feel"), "env": t.get("env"),
                                "post": t.get("post"), "pre": t.get("pre"), "tags": t.get("tags", {}),
                                "entry": t.get("entry"), "sl": t.get("sl"), "tp": t.get("tp"),
                                "exit": t.get("exit")}
    # ライブR（建玉中）
    for s in recs:
        if s.get("status") == "open" and price is not None and s.get("entry") is not None:
            risk = abs(s["entry"] - s["sl"]) or 1e-9
            s["live_r"] = round(((s["entry"] - price) if s["side"] == "SELL" else (price - s["entry"])) / risk, 2)

    closed = [s for s in recs if s.get("status") == "closed"]
    n = len(closed)

    def grp(rs):
        if not rs:
            return {"n": 0}
        tp = sum(1 for r in rs if r.get("exit_reason") == "TP")
        preds = [r["pred"]["p_real"] for r in rs if (r.get("pred") or {}).get("p_real") is not None]
        return {"n": len(rs), "tp_rate": round(100.0 * tp / len(rs), 1),
                "avg_r": round(sum(r.get("R", 0) for r in rs) / len(rs), 3),
                "pred_rate": round(sum(preds) / len(preds), 1) if preds else None,
                "avg_mfe": round(sum(r.get("mfe_R", 0) for r in rs) / len(rs), 2)}

    chase = [r["chase"] for r in recs if (r.get("chase") or {}).get("status") == "closed"]
    reaccel = [r["reaccel"] for r in recs if (r.get("reaccel") or {}).get("status") == "closed"]
    # ★2026-12-02 会長GO「2つを避けた設定の成績を再加速の横に置きたい」
    #   トレンド避け(R-01・11-16採用): ブレイク時ER>=0.12 は撃たない。ERが無い本は撃つ(実装どおり)。
    #   数字は隣と同じ土俵(gross)。コストを入れた版は日次レポート RESULTS_combo_gate.md。
    # ★2026-12-24 会長⭕️「表示をトレンド避けだけに差し替える」:
    #   同居させていた「悪い賭けを抜く(R-08・予定の利幅÷損切り幅<1.0は撃たない)」を**表示から外した**。
    #   理由=R-08は12-20に不合格が確定してB(無効)の棚へ移したのに、画面には毎日出続けていた。
    #   前向きの窓(12-01〜159本)で測ると R-08 側は -0.097R で、2つ避けの伸びを打ち消していた
    #   (検算 avoid_compare.py / RESULTS_avoid_compare.md)。キー名 reaccel_gated は読む側を
    #   黙って壊さないため変えない。中身が「トレンド避けだけ」になった点は表示文言で示す。
    _lab = _load_regime_labels()
    _gated = []
    for r in recs:
        ra = r.get("reaccel") or {}
        if ra.get("status") != "closed" or ra.get("R") is None:
            continue
        er = (_lab.get(r.get("id")) or {}).get("er")
        if er is not None and float(er) >= 0.12:
            continue
        e, s_ = ra.get("entry"), ra.get("sl")
        if not (e and s_) or abs(float(e) - float(s_)) <= 0:
            continue
        _gated.append(ra)
    linked = [s for s in recs if s.get("chairman")]
    agree = 0
    for s in linked:
        post = (s["chairman"].get("post") or "")
        if s.get("outcome") and post:
            if (post == "ダマシ" and s["outcome"] == "ダマシ") or (post != "ダマシ" and s["outcome"] != "ダマシ"):
                agree += 1
    summary = {
        "n_setups": len(recs), "n_closed": n,
        "status": {k: sum(1 for r in recs if r.get("status") == k)
                   for k in ("open", "closed", "waiting", "no_retest", "invalid")},
        "all": grp(closed),
        "outer": grp([r for r in closed if r.get("wall_kind") == "outer"]),
        "mid": grp([r for r in closed if r.get("wall_kind") == "mid"]),
        "by_zone": {z: grp([r for r in closed if r.get("zone") == z]) for z in ("本物帯", "中立", "ダマシ巣")},
        "chase": grp(chase),
        "reaccel": grp(reaccel),
        "reaccel_gated": grp(_gated),
        "reaccel_gated_labeled": sum(1 for r in recs
                                     if (r.get("reaccel") or {}).get("status") == "closed"
                                     and (_lab.get(r.get("id")) or {}).get("er") is not None),
        "reaccel_status": {k: sum(1 for r in recs if (r.get("reaccel") or {}).get("status") == k)
                           for k in ("open", "closed", "waiting", "no_retest", "no_trigger", "invalid")},
        "linked": len(linked), "agree": agree,
        "confidence": _confidence(n),
    }
    recs.sort(key=lambda r: int(r.get("break_time") or 0))     # 表示は時系列（IDの順ではなく）
    return {"setups": recs[-120:], "summary": summary}


REGIME_LABELS = os.path.join(HERE, "reaccel_regime_labels.json")
_LAB_CACHE = {"mtime": None, "data": {}}


def _load_regime_labels():
    """ブレイク時の24h効率比(ER)ラベル。reaccel_regime_forward.py が書く。更新時だけ読み直す。"""
    try:
        m = os.path.getmtime(REGIME_LABELS)
    except OSError:
        return {}
    if _LAB_CACHE["mtime"] != m:
        try:
            with open(REGIME_LABELS, encoding="utf-8") as f:
                _LAB_CACHE["data"] = json.load(f)
            _LAB_CACHE["mtime"] = m
        except Exception:
            return _LAB_CACHE["data"]
    return _LAB_CACHE["data"]


PAPER_LEDGER = os.path.join(HERE, "paper_ledger.jsonl")


def build_paper():
    """車線3(AUREL紙トレード)の一覧＋集計。会長の実(車線1)とは別物・発注なし。"""
    rows = []
    try:
        for line in open(PAPER_LEDGER, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    except Exception:
        rows = []
    n = len(rows)
    if not n:
        return {"trades": [], "summary": {"n": 0}}
    tp = sum(1 for r in rows if r.get("exit_reason") == "TP")
    sl = sum(1 for r in rows if r.get("exit_reason") == "SL")
    tm = sum(1 for r in rows if r.get("exit_reason") == "TIME")
    avg_r = sum(r.get("R", 0) for r in rows) / n
    # 時間帯(zone)別
    zones = {}
    for r in rows:
        z = r.get("zone", "中立")
        zones.setdefault(z, {"n": 0, "tp": 0, "sumR": 0.0})
        zones[z]["n"] += 1
        zones[z]["tp"] += 1 if r.get("exit_reason") == "TP" else 0
        zones[z]["sumR"] += r.get("R", 0)
    by_zone = {z: {"n": v["n"], "tp_rate": round(100.0 * v["tp"] / v["n"], 1),
                   "avg_r": round(v["sumR"] / v["n"], 3)}
               for z, v in zones.items() if v["n"] > 0}
    # ★本物(TP) vs ダマシ(SL) で「質・文脈の特徴」の平均を比較＝どの特徴が分けるか
    FEATS = ["break_str_atr", "entry_body_ratio", "reject_wick_ratio",
             "momentum20_pct", "range_pos", "wall_touches", "tightness_pct"]
    tp_rows = [r for r in rows if r.get("exit_reason") == "TP"]
    sl_rows = [r for r in rows if r.get("exit_reason") == "SL"]

    def _mean(rs, key):
        vals = [r.get("features", {}).get(key) for r in rs]
        vals = [v for v in vals if isinstance(v, (int, float))]
        return round(sum(vals) / len(vals), 3) if vals else None

    feature_split = {}
    for k in FEATS:
        feature_split[k] = {"本物": _mean(tp_rows, k), "ダマシ": _mean(sl_rows, k)}

    summary = {"n": n, "tp": tp, "sl": sl, "time": tm,
               "tp_rate": round(100.0 * tp / n, 1), "avg_r": round(avg_r, 3),
               "by_zone": by_zone,
               "feature_split": feature_split,
               "tp_n": len(tp_rows), "sl_n": len(sl_rows)}
    return {"trades": rows[-40:], "summary": summary}


PAPER_V3 = os.path.join(HERE, "paper_ledger_v3.jsonl")


def build_paper_v3():
    """車線3 v3a(品質壁＋採点)の集計。全候補 / TAKE / SKIP を比較（採点が効くか）。"""
    rows = []
    try:
        for line in open(PAPER_V3, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    except Exception:
        rows = []
    if not rows:
        return {"summary": {"n": 0}, "trades": []}

    def grp(rs):
        if not rs:
            return {"n": 0}
        tp = sum(1 for r in rs if r.get("exit_reason") == "TP")
        return {"n": len(rs), "tp_rate": round(100.0 * tp / len(rs), 1),
                "avg_r": round(sum(r.get("R", 0) for r in rs) / len(rs), 3)}

    take = [r for r in rows if r.get("decision") == "TAKE"]
    skip = [r for r in rows if r.get("decision") == "SKIP"]
    return {"summary": {"n": len(rows), "all": grp(rows),
                        "take": grp(take), "skip": grp(skip)},
            "trades": rows[-300:]}


# ── ②足の時間軸 5分 vs 15分（2026-11-03 会長GO）: 同じ再加速レシピ(setup_engine)を5分と15分で走らせ、同じ台帳形式で記録。
#    5分=setup_ledger.jsonl(本体・実弾fertも読む) / 15分=setup_ledger_15m.jsonl(setup_engine_15m が書く・発注なし)。
#    同じ窓(15分台帳のバックフィル期間)で揃えて比較＝「15分なら？」がフェアに見える。関門=各足 確定30本。
TF15_LEDGER = os.path.join(HERE, "setup_ledger_15m.jsonl")
TF_TARGET = 30


def _fold_setups(path):
    recs, order = {}, []
    if not os.path.exists(path):
        return []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("kind") == "setup":
            recs[r["id"]] = r; order.append(r["id"])
        elif r.get("kind") == "update":
            t = recs.get(r.get("target"))
            if t:
                for k, v in r.items():
                    if k not in ("kind", "target", "logged_at"):
                        t[k] = v
    return [recs[i] for i in order]


def build_tf(tick=None):
    """5分 vs 15分（同じ再加速レシピ）。両台帳を同じ窓で揃えて、本線/再加速/外壁/中間を同じ指標で並べる。"""
    import numpy as np

    def gstat(rows):
        if not rows:
            return {"n": 0}
        rr = [r["R"] for r in rows if r.get("R") is not None]
        if not rr:
            return {"n": len(rows)}
        cum = np.cumsum(rr); dd = float((np.maximum.accumulate(cum) - cum).max())
        tp = sum(1 for r in rows if r.get("exit_reason") == "TP")
        return {"n": len(rr), "win": round(100.0 * sum(1 for x in rr if x > 0) / len(rr), 1),
                "tp_rate": round(100.0 * tp / len(rr), 1), "avg": round(sum(rr) / len(rr), 3),
                "sum": round(sum(rr), 2), "dd": round(dd, 1)}

    def lanes(recs, since):
        def within(r):
            return (since is None) or (int(r.get("break_time") or 0) >= since)
        main_cl = [r for r in recs if r.get("status") == "closed" and r.get("R") is not None and within(r)]
        rea = [dict(r["reaccel"], break_time=r.get("break_time")) for r in recs
               if (r.get("reaccel") or {}).get("status") == "closed" and r["reaccel"].get("R") is not None and within(r)]
        return {"reaccel": gstat(rea),
                "main": gstat(main_cl),
                "outer": gstat([r for r in main_cl if r.get("wall_kind") == "outer"]),
                "mid": gstat([r for r in main_cl if r.get("wall_kind") == "mid"]),
                "open": sum(1 for r in recs if r.get("status") == "open" and within(r)),
                "rea_open": sum(1 for r in recs if (r.get("reaccel") or {}).get("status") == "open" and within(r))}

    r5 = _fold_setups(SETUP_LEDGER)
    r15 = _fold_setups(TF15_LEDGER)
    bts = [int(r.get("break_time") or 0) for r in r15 if r.get("break_time")]
    since = min(bts) if bts else None                         # 比較の窓＝15分台帳が覆う期間に5分も揃える
    rea5 = sum(1 for r in r5 if (r.get("reaccel") or {}).get("status") == "closed" and (since is None or int(r.get("break_time") or 0) >= since))
    rea15 = sum(1 for r in r15 if (r.get("reaccel") or {}).get("status") == "closed")
    import datetime as _dt
    wtxt = (_dt.datetime.fromtimestamp(since, _dt.timezone(_dt.timedelta(hours=9))).strftime("%m-%d") + "〜") if since else "全期間"
    return {"target": TF_TARGET, "window": wtxt,
            "m5": lanes(r5, since), "m15": lanes(r15, None),
            "gate": "関門(再加速): 5分 %d/%d・15分 %d/%d" % (rea5, TF_TARGET, rea15, TF_TARGET)}


# ── 会長が引いた水平線（AURELが読める共有ファイル。チャットで「白線見て」に応えるための正本）──
USER_LINES = os.path.join(HERE, "user_lines.json")


def load_lines():
    try:
        with open(USER_LINES, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"lines": []}


def save_lines(lines):
    clean = []
    for L in (lines or []):
        try:
            clean.append({"id": str(L.get("id")),
                          "price": round(float(L["price"]), 3),
                          "color": str(L.get("color", "#ffffff"))[:16],
                          "width": int(L.get("width", 2)),
                          "label": str(L.get("label", ""))[:40]})
        except Exception:
            continue
    with open(USER_LINES, "w", encoding="utf-8") as f:
        json.dump({"lines": clean, "updated": time.strftime("%Y-%m-%d %H:%M:%S")},
                  f, ensure_ascii=False, indent=1)


# ── 情報レイヤー(goldinfo が毎朝06:50に書く latest.json / bias/<日付>.json)をチャート用に薄く整形 ──
#    2026-10-10 会長『WEBチャートを見ればすぐ判断がつくようにしたい』。読取のみ・ネット取得はしない(ファイルを読むだけ)。
GOLDINFO_DIR = r"C:\Users\user\.aurel\goldinfo"
_INFO_CACHE = {"mtime": None, "data": None}


def build_info():
    import datetime as dt
    path = os.path.join(GOLDINFO_DIR, "latest.json")
    try:
        mt = os.path.getmtime(path)
    except Exception:
        return {"ok": False, "note": "latest.json なし"}
    jst = dt.timezone(dt.timedelta(hours=9))
    now = dt.datetime.now(jst)
    if _INFO_CACHE["mtime"] != mt or _INFO_CACHE["data"] is None:
        try:
            with open(path, encoding="utf-8") as f:
                p = json.load(f)
        except Exception as e:
            return {"ok": False, "note": "読取失敗 %s" % e}
        out = {"ok": True, "date": p.get("date"), "generated": p.get("generated"), "strikes": [], "events": [],
               "verdict": (p.get("correlation") or {}).get("verdict") or "", "opex": p.get("opex") or {},
               "gold": p.get("gold") or {}}
        # 行使価格は GLD(ETF) のもの。先物基準の換算(xau_equiv)は CFD と20ドル前後ずれるので、
        # クライアント側で「今の CFD 価格 ÷ GLD 価格」の比で描き直せるよう gld_strike / gld_price も渡す。
        out["gld_price"] = (p.get("options") or {}).get("gld_price")
        for s in ((p.get("options") or {}).get("strikes") or [])[:6]:
            out["strikes"].append({"xau": s["xau_equiv"], "gld_strike": s.get("gld_strike"), "oi": s["oi_total"]})
        for e in (p.get("calendar") or {}).get("events") or []:
            try:
                t = dt.datetime.strptime(e["date"] + " " + e["jst"][-5:], "%Y-%m-%d %H:%M").replace(tzinfo=jst)
                out["events"].append({"t": int(t.timestamp()), "title": e["title"], "impact": e["impact"], "kind": "cal"})
            except Exception:
                continue
        out["structural"] = [{"name": n, "hhmm": t} for n, t in ((p.get("structural") or {}).get("rows") or [])]
        # 判断パネル用: 風向きの中身(ドル/金利/円/実質金利の5日変化)と FRB 予測市場の筆頭
        out["corr"] = {}
        for k, v in ((p.get("correlation") or {}).get("items") or {}).items():
            if "last" in v:
                out["corr"][k] = {"label": v.get("label"), "last": v.get("last"),
                                  "chg5d": v.get("chg5d_pct", v.get("chg5d")), "chg1d": v.get("chg1d_pct", v.get("chg1d"))}
        fed = ((p.get("prediction") or {}).get("fed") or [])
        out["fed"] = fed[0] if fed else None
        _INFO_CACHE["mtime"] = mt
        _INFO_CACHE["data"] = out
    out = dict(_INFO_CACHE["data"])
    # 構造の時刻(毎日同じ)は「今日の未来」or「明日」の epoch に展開
    ev = list(out["events"])
    for s in out.get("structural") or []:
        try:
            hh, mm = int(s["hhmm"][:2]), int(s["hhmm"][3:5])
            t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if t < now:
                t += dt.timedelta(days=1)
            ev.append({"t": int(t.timestamp()), "title": s["name"], "impact": "Structural", "kind": "struct"})
        except Exception:
            continue
    ev = [e for e in ev if e["t"] >= int(now.timestamp()) - 3600]
    ev.sort(key=lambda e: e["t"])
    out["events"] = ev[:12]
    # 今この瞬間の帯
    out["now"] = {"jst_hour": now.hour, "in_band": 7 <= now.hour < 12, "rollover": now.hour == 6,
                  "weekday": now.weekday(), "triple_swap": now.weekday() == 2}
    # 本日のバイアス宣言(あれば)
    out["bias"] = None
    try:
        with open(os.path.join(GOLDINFO_DIR, "bias", now.strftime("%Y-%m-%d") + ".json"), encoding="utf-8") as f:
            b = json.load(f)
        out["bias"] = {"dir": b.get("dir"), "conf": b.get("conf"), "why": b.get("why"), "at": b.get("declared_at")}
    except Exception:
        pass
    return out


class H(http.server.BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            p = self.path.split("?")[0]
            if p == "/" or p == "/index.html":
                with open(PAGE, "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            elif p == "/lightweight-charts.js":
                with open(LIB, "rb") as f:
                    self._send(200, f.read(), "application/javascript; charset=utf-8")
            elif p == "/api/data":
                from urllib.parse import urlparse, parse_qs
                q = parse_qs(urlparse(self.path).query)
                n = int((q.get("n") or ["1500"])[0])
                n = max(50, min(5000, n))
                data = build_data(n)
                self._send(200, json.dumps(data, ensure_ascii=False), "application/json; charset=utf-8")
            elif p == "/api/tick":
                self._send(200, json.dumps(build_tick(), ensure_ascii=False), "application/json; charset=utf-8")
            elif p == "/api/trades":
                self._send(200, json.dumps(build_trades(), ensure_ascii=False), "application/json; charset=utf-8")
            elif p == "/api/stats":
                self._send(200, json.dumps(build_stats(), ensure_ascii=False), "application/json; charset=utf-8")
            elif p == "/api/paper":
                self._send(200, json.dumps(build_paper(), ensure_ascii=False), "application/json; charset=utf-8")
            elif p == "/api/paperv3":
                self._send(200, json.dumps(build_paper_v3(), ensure_ascii=False), "application/json; charset=utf-8")
            elif p == "/api/setups":
                tick = None
                try:
                    tick = build_tick().get("tick")
                except Exception:
                    tick = None
                self._send(200, json.dumps(build_setups(tick), ensure_ascii=False), "application/json; charset=utf-8")
            elif p == "/api/lines":
                self._send(200, json.dumps(load_lines(), ensure_ascii=False), "application/json; charset=utf-8")
            elif p == "/api/pinbar":
                tick = None
                try:
                    tick = build_tick().get("tick")
                except Exception:
                    tick = None
                self._send(200, json.dumps(build_pinbar(tick), ensure_ascii=False), "application/json; charset=utf-8")
            elif p == "/api/tf":
                tick = None
                try:
                    tick = build_tick().get("tick")
                except Exception:
                    tick = None
                self._send(200, json.dumps(build_tf(tick), ensure_ascii=False), "application/json; charset=utf-8")
            elif p == "/api/info":
                self._send(200, json.dumps(build_info(), ensure_ascii=False), "application/json; charset=utf-8")
            else:
                self._send(404, "not found", "text/plain; charset=utf-8")
        except Exception as e:
            self._send(500, "err: %s" % e, "text/plain; charset=utf-8")

    def do_POST(self):
        try:
            p = self.path.split("?")[0]
            if p == "/api/lines":
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n).decode("utf-8") if n else "{}"
                data = json.loads(body)
                save_lines(data.get("lines", []))
                self._send(200, json.dumps({"ok": True}), "application/json; charset=utf-8")
            else:
                self._send(404, "not found", "text/plain; charset=utf-8")
        except Exception as e:
            self._send(500, "err: %s" % e, "text/plain; charset=utf-8")

    def log_message(self, *a):
        pass


class Threaded(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = False   # Windowsの二重バインド回避（2つ目は明確に失敗させる）


if __name__ == "__main__":
    # 毎秒ティックと重いフル取得(1500本)が並行して来ても詰まらないようスレッド化。
    # MT5読取は _LOCK で直列化しているのでAPI非スレッド安全でも安全。
    srv = Threaded((HOST, PORT), H)
    print("壁→壁 ライブチャート on http://%s:%d/ (/api/data?n=1500, /api/tick)" % (HOST, PORT))
    srv.serve_forever()
