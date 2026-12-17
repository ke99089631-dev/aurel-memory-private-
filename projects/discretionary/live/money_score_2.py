# -*- coding: utf-8 -*-
"""金額採点の第2弾: 会長の裁量台帳 と 金デモの実執行。
定義の正本 = projects/discretionary/MONEY-SCORING-PREREG.md（基準口座10,000USD・1本0.5%=50USD）。
読取のみ。出力 = projects/discretionary/live/RESULTS_money_2.md
"""
import io, json, os
import numpy as np
import pandas as pd

D = r"C:\Users\user\.aurel\memory\projects\discretionary"
LIVE = os.path.join(D, "live")
LEDGER = os.path.join(D, "ledger.jsonl")
SPREAD = os.path.join(LIVE, "spread_log.jsonl")
CLOSES = os.path.join(LIVE, "demo_closes_archive.jsonl")
T2 = os.path.join(LIVE, "touch2sb_ledger.jsonl")

ACCOUNT, RISK_PCT, CONTRACT = 10000.0, 0.005, 100.0
RISK_USD = ACCOUNT * RISK_PCT
COMM, SPFB = 0.06, 0.16
LOT_STEP, LOT_MIN = 0.01, 0.01


def jl(path):
    out = []
    for ln in io.open(path, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            out.append(json.loads(ln))
        except Exception:
            pass
    return out


def spread_by_hour():
    byh = {}
    for d in jl(SPREAD):
        byh.setdefault(int(d["jst_hour"]), []).append(float(d["spread_pt"]))
    return {h: float(np.median(v)) for h, v in byh.items()}


def lot_for(risk_price):
    lot = np.floor((RISK_USD / (risk_price * CONTRACT)) / LOT_STEP) * LOT_STEP
    return round(float(lot), 2)


# ---------- 1. 会長の裁量 ----------
def discretionary(byh):
    recs = jl(LEDGER)
    trades = {}
    for r in recs:
        if r.get("kind") == "trade":
            t = dict(r); t["hist"] = []; trades[r["id"]] = t
    for r in recs:
        if r.get("kind") == "update" and r.get("target") in trades:
            t = trades[r["target"]]
            for k in ("exit", "sl", "tp", "entry"):
                if r.get(k) is not None:
                    t[k] = r[k]
            for k in ("post", "swap", "commission", "net_usd", "gross_usd", "exclude"):
                if r.get(k) is not None:
                    t[k] = r[k]
    rows = []
    for t in sorted(trades.values(), key=lambda x: x["seq"]):
        if str(t.get("post") or "").startswith("未執行") or t.get("exclude"):
            continue
        e, s_, x = t.get("entry"), t.get("sl"), t.get("exit")
        if None in (e, s_, x):
            continue
        risk = abs(float(e) - float(s_))
        if risk <= 0:
            continue
        pnl = (float(x) - float(e)) if t.get("side") == "BUY" else (float(e) - float(x))
        priceR = pnl / risk
        hour = int(str(t.get("ts", ""))[11:13] or 9)
        sp = byh.get(hour, SPFB)
        netR = priceR - (sp + COMM) / risk          # 裁量Rは価格R＝コストが入っていないので引く
        lot = lot_for(risk)
        risk_real = lot * risk * CONTRACT
        rows.append({"id": t["id"], "ts": t.get("ts"), "side": t.get("side"),
                     "risk_price": risk, "priceR": priceR, "netR": netR,
                     "lot": lot, "risk_real": risk_real,
                     "money": netR * risk_real,
                     "swap": t.get("swap")})
    return pd.DataFrame(rows)


# ---------- 2. 金デモの実執行 ----------
def demo(byh):
    cl = jl(CLOSES)
    t2 = {}
    for d in jl(T2):
        for key in ("T2-%d" % int(d.get("confirm_time") or 0),
                    "T2-%d" % int(d.get("break_time") or 0),
                    "T2-%d" % int(d.get("entry_time") or 0)):
            t2.setdefault(key, d)
    # S-xxxx は再加速の紙台帳（デモはこの逆指値をなぞって撃つ）
    recs = {}
    for r in jl(os.path.join(LIVE, "setup_ledger.jsonl")):
        if r.get("kind") == "setup":
            recs[r["id"]] = dict(r)
        elif r.get("kind") == "update" and recs.get(r.get("target")):
            for k, v in r.items():
                if k not in ("kind", "target"):
                    recs[r["target"]][k] = v
    for sid, r in recs.items():
        ra = r.get("reaccel")
        sl = (ra or {}).get("sl") if isinstance(ra, dict) else None
        if sl is None:
            sl = r.get("sl")
        if sl is not None:
            t2.setdefault(sid, {"sl": sl})
    rows = []
    for d in cl:
        sid = d.get("sid") or ""
        e, x = d.get("entry"), d.get("exit")
        if None in (e, x):
            continue
        src = t2.get(sid)
        sl = float(src["sl"]) if src and src.get("sl") else None
        risk = abs(float(e) - sl) if sl else None
        pnl = (float(x) - float(e)) if d.get("side") == "BUY" else (float(e) - float(x))
        row = {"sid": sid, "side": d.get("side"), "profit_usd": float(d.get("profit") or 0.0),
               "reason": d.get("reason"), "risk_price": risk, "matched": src is not None}
        if risk and risk > 0:
            row["priceR"] = pnl / risk
            lot = lot_for(risk)
            row["lot_equal"] = lot
            row["risk_real"] = lot * risk * CONTRACT
            row["money_equal"] = row["priceR"] * row["risk_real"]
        rows.append(row)
    return pd.DataFrame(rows)


def dd(series):
    c = np.cumsum(np.asarray(series, float))
    if not len(c):
        return 0.0
    peak = np.maximum.accumulate(np.concatenate([[0.0], c]))[:-1]
    return float((c - peak).min())


def main():
    byh = spread_by_hour()
    dis = discretionary(byh)
    dem = demo(byh)
    out = []
    P = out.append
    P("# 採点＝金額 第2弾（会長の裁量 / 金デモ）")
    P("")
    P("定義の正本 `MONEY-SCORING-PREREG.md`（基準口座 10,000 USD・1本あたり 0.5%% = 50 USD）。生成 %s"
      % pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"))
    P("")
    P("## 1. 会長の裁量（手トレード）")
    P("")
    if len(dis):
        P("確定 **%d本**。台帳の表示Rは**価格R**（コストが入っていない）ので、ここでは時刻帯の実測スプレッド＋手数料0.06を引いて金額に直した。" % len(dis))
        P("")
        P("| 数え方 | 本数 | 1本あたり | 合計 | 最大の落ち幅 |")
        P("|---|---|---|---|---|")
        P("| 価格R（今までの表） | %d | %+.3f R | %+.2f R | %+.2f R |" %
          (len(dis), dis["priceR"].mean(), dis["priceR"].sum(), dd(dis["priceR"].values)))
        P("| 正味R（コスト後） | %d | %+.3f R | %+.2f R | %+.2f R |" %
          (len(dis), dis["netR"].mean(), dis["netR"].sum(), dd(dis["netR"].values)))
        P("| **金額（1万ドル基準・0.5%%/本）** | %d | %+.1f USD | **%+.0f USD** | **%+.0f USD** |" %
          (len(dis), dis["money"].mean(), dis["money"].sum(), dd(dis["money"].values)))
        P("")
        P("1本あたり実際に賭かる金額: 中央 %.1f USD（最小 %.1f / 最大 %.1f）／ 撃てない本 %d本" %
          (dis["risk_real"].median(), dis["risk_real"].min(), dis["risk_real"].max(),
           int((dis["lot"] < LOT_MIN).sum())))
        P("")
        P("| id | 向き | SL幅($) | 価格R | 正味R | 金額(USD) |")
        P("|---|---|---|---|---|---|")
        for _, r in dis.iterrows():
            P("| %s | %s | %.2f | %+.2f | %+.2f | %+.1f |" %
              (r["id"], r["side"], r["risk_price"], r["priceR"], r["netR"], r["money"]))
    else:
        P("確定ゼロ。")
    P("")
    P("## 2. 金デモ（実際に執行した本）")
    P("")
    if len(dem):
        m = dem[dem["matched"]]
        P("保全できている決済 **%d本**（うち損切り幅まで突き合わせできた本 %d本）。" % (len(dem), len(m)))
        P("")
        P("| 数え方 | 本数 | 合計 | 1本あたり | 最大の落ち幅 |")
        P("|---|---|---|---|---|")
        P("| **実績（デモの実ロット 0.01）** | %d | **%+.0f USD** | %+.1f USD | %+.0f USD |" %
          (len(dem), dem["profit_usd"].sum(), dem["profit_usd"].mean(), dd(dem["profit_usd"].values)))
        if len(m) and "money_equal" in m:
            mm = m.dropna(subset=["money_equal"])
            P("| **賭け金をそろえた場合（0.5%%/本）** | %d | **%+.0f USD** | %+.1f USD | %+.0f USD |" %
              (len(mm), mm["money_equal"].sum(), mm["money_equal"].mean(), dd(mm["money_equal"].values)))
            P("")
            P("※ 同じ取引でも、賭け金のそろえ方だけで結果が変わる。実ロットは全部 0.01 固定なので、"
              "損切り幅が広い本ほど実リスクが大きく、狭い本ほど小さい。")
            P("")
            P("1本あたりの実リスク（そろえた場合）: 中央 %.1f USD／ 損切り幅 最小 %.2f＄・最大 %.2f＄（%.1f倍のばらつき）" %
              (mm["risk_real"].median(), mm["risk_price"].min(), mm["risk_price"].max(),
               mm["risk_price"].max() / max(0.01, mm["risk_price"].min())))
    else:
        P("保全できている決済がゼロ。")
    P("")
    P("※ スワップ（日跨ぎの受払い）は裁量の一部の本にしか記録が無く、この表には入れていない（不足として明記）。")
    P("※ デモの決済は45日で消えるため、保全できた分だけが残っている＝**古い本ほど抜けている**（勝ちだけ残る偏りに注意）。")
    txt = "\n".join(out) + "\n"
    io.open(os.path.join(LIVE, "RESULTS_money_2.md"), "w", encoding="utf-8").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
