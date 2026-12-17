# -*- coding: utf-8 -*-
"""採点をRから金額へ。定義の正本 = projects/discretionary/MONEY-SCORING-PREREG.md
基準口座10,000USD / 1本0.5%=50USD / ロットは0.01切り捨て / 金はXAUUSD 1lot=100oz。
読取のみ。"""
import io, json, os, sys
import numpy as np
import pandas as pd

HERE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
sys.path.insert(0, HERE)
LED = os.path.join(HERE, "setup_ledger.jsonl")
SPREAD = os.path.join(HERE, "spread_log.jsonl")
LABELS = os.path.join(HERE, "reaccel_regime_labels.json")

COMM, SPFB = 0.06, 0.16
ER_TREND = 0.12
ACCOUNT, RISK_PCT = 10000.0, 0.005
RISK_USD = ACCOUNT * RISK_PCT          # 50 USD
CONTRACT = 100.0                        # 1 lot = 100 oz -> 1.00 price move = 100 USD
LOT_STEP, LOT_MIN = 0.01, 0.01


def load_spread():
    ts, sp, byh = [], [], {}
    for ln in io.open(SPREAD, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            d = json.loads(ln)
        except Exception:
            continue
        ts.append(int(d["ts"])); sp.append(float(d["spread_pt"]))
        byh.setdefault(int(d["jst_hour"]), []).append(float(d["spread_pt"]))
    o = np.argsort(np.array(ts))
    return np.array(ts)[o], np.array(sp)[o], {h: float(np.median(v)) for h, v in byh.items()}


def fold():
    recs = {}
    for ln in io.open(LED, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            r = json.loads(ln)
        except Exception:
            continue
        if r.get("kind") == "setup":
            recs[r["id"]] = dict(r)
        elif r.get("kind") == "update":
            t = recs.get(r.get("target"))
            if t:
                for k, v in r.items():
                    if k not in ("kind", "target"):
                        t[k] = v
    return recs


def lot_for(risk_price):
    """50USDを失うロット。0.01切り捨て。"""
    raw = RISK_USD / (risk_price * CONTRACT)
    lot = np.floor(raw / LOT_STEP) * LOT_STEP
    return round(lot, 2)


def build():
    sts, ssp, byh = load_spread()
    labels = json.load(io.open(LABELS, encoding="utf-8")) if os.path.exists(LABELS) else {}
    rows = []
    for sid, r in fold().items():
        ra = r.get("reaccel")
        if not isinstance(ra, dict) or ra.get("status") != "closed" or ra.get("R") is None:
            continue
        e, s_, tp = ra.get("entry"), ra.get("sl"), ra.get("tp")
        if not (e and s_ and tp):
            continue
        risk = abs(float(e) - float(s_))
        if risk <= 0:
            continue
        et = int(ra.get("entry_time") or r.get("break_time") or 0)
        ts = pd.Timestamp(et, unit="s", tz="UTC").tz_convert("Asia/Tokyo")
        i = int(np.searchsorted(sts, et))
        cand = [j for j in (i - 1, i) if 0 <= j < len(sts) and abs(int(sts[j]) - et) <= 300]
        sp = float(ssp[cand[0]]) if cand else byh.get(ts.hour, SPFB)
        er = (labels.get(sid) or {}).get("er")
        R = float(ra["R"])
        real = R - (sp + COMM) / risk
        lot = lot_for(risk)
        tradable = lot >= LOT_MIN
        risk_real = lot * risk * CONTRACT          # 実際に賭かる金額(切り捨て後)
        money = real * risk_real if tradable else 0.0
        rows.append({"id": sid, "ts": ts, "month": ts.strftime("%Y-%m"),
                     "er": None if er is None else float(er),
                     "risk_price": risk, "lot": lot, "risk_real": risk_real,
                     "tradable": tradable, "real": real, "money": money})
    return pd.DataFrame(rows).sort_values("ts").reset_index(drop=True)


def dd_money(s):
    c = np.cumsum(np.asarray(s, float))
    return float((c - np.maximum.accumulate(np.concatenate([[0.0], c]))[:-1]).min()) if len(c) else 0.0


def dd_curve(s):
    c = np.cumsum(np.asarray(s, float))
    peak = np.maximum.accumulate(np.concatenate([[0.0], c]))[:-1]
    return float((c - peak).min()) if len(c) else 0.0


def block(name, g):
    if len(g) == 0:
        return "| %s | 0 | — | — | — | — |" % name
    return "| %s | %d | %+.3f | **%+.0f USD** | %+.0f USD | %.0f USD |" % (
        name, len(g), g["real"].mean(), g["money"].sum(),
        g["money"].sum() / max(1, g["month"].nunique()), dd_curve(g["money"].values))


def main():
    df = build()
    lab = df[df["er"].notna()]
    out = []
    P = out.append
    P("# 採点 = 金額（基準口座 10,000 USD・1本あたり 0.5% = 50 USD）")
    P("")
    P("定義の正本 = `MONEY-SCORING-PREREG.md`（計算前に固定）。生成 %s" % pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"))
    P("")
    P("確定 %d本 / ERラベル %d本 / 撃てない本（最小ロット超過）**%d本**" %
      (len(df), len(lab), int((~df["tradable"]).sum())))
    P("1本あたり実際に賭かった金額: 中央 %.1f USD（切り捨てで50を下回る）／ 最小 %.1f ／ 最大 %.1f" %
      (df["risk_real"].median(), df["risk_real"].min(), df["risk_real"].max()))
    P("")
    P("| 区分 | 本数 | 1本あたりR | 合計金額 | 月あたり | 最大の落ち幅 |")
    P("|---|---|---|---|---|---|")
    P(block("全部撃つ（全期間）", df))
    P(block("全部撃つ（ERラベルのある本）", lab))
    P(block("トレンド避け（ER0.12未満だけ撃つ）", lab[lab["er"] < ER_TREND]))
    P(block("外した側（ER0.12以上）", lab[lab["er"] >= ER_TREND]))
    P("")
    P("## 月別（基準口座 10,000 USD）")
    P("")
    P("| 月 | 全部撃つ 本数 | 全部撃つ 金額 | 避けて撃つ 本数 | 避けて撃つ 金額 |")
    P("|---|---|---|---|---|")
    for m in sorted(df["month"].unique()):
        a = df[df["month"] == m]
        b = lab[(lab["month"] == m) & (lab["er"] < ER_TREND)]
        P("| %s | %d | %+.0f USD | %d | %+.0f USD |" % (m, len(a), a["money"].sum(), len(b), b["money"].sum()))
    P("")
    P("※ 月あたりは「その型が動いていた月数」で割った単純平均。")
    P("※ スワップ（日跨ぎ受払い）は紙レーンに無い＝この表に入っていない（不足として明記）。")
    txt = "\n".join(out) + "\n"
    io.open(os.path.join(HERE, "RESULTS_money.md"), "w", encoding="utf-8").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
