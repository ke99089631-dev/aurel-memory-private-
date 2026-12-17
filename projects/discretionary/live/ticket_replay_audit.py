# -*- coding: utf-8 -*-
"""注文票の検算 第2版（2026-12-18）。
第二研究員の指摘2つに答える:
  ② 92%一致の検算は「約定した本」だけだった＝撃たなかった注文（選別）が未検証
  ③ 再現できなかった13本が、勝ち負けのどちらに偏っているか不明
やること: 足の窓の中にある**全候補**（約定・不約定の両方）について、
  「約定足の1本前まで」の情報だけで注文票を作り直し、台帳と突き合わせる。
読取のみ・発注なし・台帳に書かない。
"""
import io, json, os, sys
import numpy as np
import pandas as pd

HERE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
sys.path.insert(0, HERE)
import order_ticket as OT
import urllib.request

LED = os.path.join(HERE, "setup_ledger.jsonl")
SPREAD = os.path.join(HERE, "spread_log.jsonl")
API = "http://100.73.107.61:8793/api/data?n=5000"
PAD, MIN_SL, MIN_TP, TRIG_SPREAD = 0.2, 3.0, 1.0, 0.22
REACCEL_BARS = 12       # エンジンの定数（リテスト後に待つ最大本数）
COMM, SPFB = 0.06, 0.16
ACCOUNT, RISK_PCT, CONTRACT = 10000.0, 0.005, 100.0


def bars():
    with urllib.request.urlopen(API, timeout=40) as r:
        d = json.loads(r.read().decode("utf-8"))
    b = d.get("bars", [])
    df = pd.DataFrame(b)
    df["dt"] = pd.to_datetime(df["time"], unit="s", utc=True)
    df = df.set_index("dt")[["open", "high", "low", "close"]]
    return df, d.get("source")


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
        elif r.get("kind") == "update" and recs.get(r.get("target")):
            for k, v in r.items():
                if k not in ("kind", "target"):
                    recs[r["target"]][k] = v
    return recs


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


def main():
    m5, src = bars()
    h = m5["high"].to_numpy(); l = m5["low"].to_numpy(); c = m5["close"].to_numpy()
    idx = m5.index
    ts = np.array([int(t.timestamp()) for t in idx])
    t0, t1 = int(ts[0]), int(ts[-1])
    sts, ssp, byh = load_spread()
    recs = fold()

    rows = []
    for rid, r in recs.items():
        ra = r.get("reaccel")
        if not isinstance(ra, dict):
            continue
        rt = ra.get("retest_time")
        if not rt:
            continue
        rt = int(rt)
        if not (t0 <= rt <= t1):
            continue                      # 足の窓の外＝作り直せない
        st = ra.get("status")
        et = int(ra.get("entry_time") or 0)
        # 「約定足の1本前まで」に切る。不約定の本は窓の終わりまで（最後の確定足まで）で評価。
        if et:
            kk = int(np.searchsorted(ts, et))     # 約定足の位置
            cut = kk                               # kk-1 までを使う（cut は排他）
        else:
            cut = len(ts)
        # リテスト足より後ろに最低1本は要る
        j = int(np.searchsorted(ts, rt))
        if j >= cut or ts[j] != rt:
            rows.append({"id": rid, "status": st, "case": "retest足が窓に無い", "R": ra.get("R")})
            continue
        # 待ちは最大 REACCEL_BARS 本（エンジンの定数）。j から前向きに見る。
        # 速さのため j 以降だけを渡す（_standing は j..k の範囲しか使わないので結果は同じ）。
        kmax = min(j + REACCEL_BARS, cut - 1, len(ts) - 1)
        exact_bar = None
        hits = []
        for k in range(j, kmax + 1):
            res = OT._standing(h[j:k + 1], l[j:k + 1], c[j:k + 1], idx[j:k + 1], r["side"],
                               float(r["wall"]), float(r["sl"]), float(r["tp"]),
                               rt, PAD, MIN_SL, MIN_TP, TRIG_SPREAD)
            if res is not None:
                hits.append((k, res))
        if not hits:
            out = None
        elif et:
            # 約定した本＝約定足の1本前（cut-1）に立っていた注文で比べる
            same = [x for x in hits if x[0] == cut - 1]
            out = same[0] if same else hits[-1]
            exact_bar = bool(same)
        else:
            out = hits[0]
        rec = {"id": rid, "status": st, "R": ra.get("R"), "side": r["side"],
               "exact_bar": exact_bar,
               "entry": ra.get("entry"), "sl": ra.get("sl"),
               "ticket_trigger": None, "ticket_sl": None, "case": ""}
        if out is None:
            rec["case"] = "注文票は作れない"
        else:
            k, (trig, tsl, ext, waited) = out
            rec["ticket_trigger"], rec["ticket_sl"] = trig, tsl
            rec["ticket_bar"] = int(ts[k])
            if et:
                ok_t = abs(float(ra["entry"]) - trig) < 0.011
                ok_s = abs(float(ra["sl"]) - tsl) < 0.011
                rec["case"] = "一致" if (ok_t and ok_s) else ("トリガーのみ違う" if ok_s else
                                                            ("SLのみ違う" if ok_t else "両方違う"))
            else:
                # 撃たなかった本: 次の足で逆指値に触れていたか？
                nxt = k + 1
                if nxt < len(ts):
                    hit = (l[nxt] <= trig) if r["side"] == "SELL" else (h[nxt] >= trig + TRIG_SPREAD)
                    rec["case"] = "撃つべきだった疑い" if hit else "注文はあったが触れず"
                else:
                    rec["case"] = "まだ決着前"
        rows.append(rec)

    df = pd.DataFrame(rows)
    out = []
    P = out.append
    P("# 注文票の検算 第2版 — 撃たなかった本も含めて作り直す")
    P("")
    P("生成 %s ／ 足の窓 %s 〜 %s（%d本・source=%s）" %
      (pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
       idx[0].tz_convert("Asia/Tokyo").strftime("%m-%d %H:%M"),
       idx[-1].tz_convert("Asia/Tokyo").strftime("%m-%d %H:%M"), len(idx), src))
    P("")
    P("窓の中でリテスト済みの候補 **%d本**（約定 %d / 不約定 %d）" %
      (len(df), int((df["status"] == "closed").sum()), int((df["status"] != "closed").sum())))
    P("")
    P("## ① 約定した本（前回はここだけ見ていた）")
    P("")
    fl = df[df["status"] == "closed"]
    P("| 判定 | 本数 | 平均R | 合計R |")
    P("|---|---|---|---|")
    for cse, g in fl.groupby("case"):
        rr = pd.to_numeric(g["R"], errors="coerce")
        P("| %s | %d | %+.3f | %+.2f |" % (cse, len(g), rr.mean(), rr.sum()))
    P("")
    P("うち、約定足のちょうど1本前に注文票が立っていた本 **%d本** ／ それより前の足の注文票で比べた本 %d本"
      % (int((fl["exact_bar"] == True).sum()), int((fl["exact_bar"] == False).sum())))
    P("")
    P("## ② 撃たなかった本（＝今回あらたに調べた所）")
    P("")
    nf = df[df["status"] != "closed"]
    P("| 判定 | 本数 |")
    P("|---|---|")
    for cse, g in nf.groupby("case"):
        P("| %s | %d |" % (cse, len(g)))
    P("")
    sus = nf[nf["case"] == "撃つべきだった疑い"]
    if len(sus):
        P("**撃つべきだった疑いの本（id / 向き / 逆指値 / SL）**")
        P("")
        P("| id | 向き | 逆指値 | SL |")
        P("|---|---|---|---|")
        for _, x in sus.head(40).iterrows():
            P("| %s | %s | %.2f | %.2f |" % (x["id"], x["side"], x["ticket_trigger"], x["ticket_sl"]))
    P("")
    P("## ③ 再現できなかった本の偏り")
    P("")
    bad = fl[~fl["case"].isin(["一致"])]
    rr_all = pd.to_numeric(fl["R"], errors="coerce")
    rr_bad = pd.to_numeric(bad["R"], errors="coerce")
    P("- 一致した本: %d本 平均R %+.3f（勝率 %.0f%%）" %
      (int((fl["case"] == "一致").sum()),
       pd.to_numeric(fl[fl["case"] == "一致"]["R"], errors="coerce").mean(),
       100 * (pd.to_numeric(fl[fl["case"] == "一致"]["R"], errors="coerce") > 0).mean()))
    if len(bad):
        P("- 再現できない本: %d本 平均R %+.3f（勝率 %.0f%%）" %
          (len(bad), rr_bad.mean(), 100 * (rr_bad > 0).mean()))
        P("- 全体 %d本 平均R %+.3f" % (len(fl), rr_all.mean()))
    else:
        P("- 再現できない本: 0本")
    txt = "\n".join(out) + "\n"
    io.open(os.path.join(HERE, "RESULTS_ticket_audit.md"), "w", encoding="utf-8").write(txt)
    df.to_csv(os.path.join(HERE, "ticket_audit_rows.csv"), index=False, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
