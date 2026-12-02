# -*- coding: utf-8 -*-
"""
実弾版の成績（2026-12-02 会長GO「できるだけ実弾で売っているならという仮定に近い方がいい」）。
今の表示は「正味R = 表示R − 0.56 ÷ 損切り幅」の一律控除。これを実測に置き換えて並べる。
読取のみ・発注なし・既存の数字は消さない（横に並べるだけ）。

コストの当て方（方向で場所が違う。往復で spread 1回分 + 手数料）:
  買い: 入口が ask（= bid + spread）で不利。出口は bid 判定・bid 決済＝紙と同じ。
  売り: 入口が bid ＝紙と同じ。出口が ask（= bid + spread）で不利。
  → どちらも「spread 1回 + 手数料0.06」。

3つ並べる:
  A 今の表示     : 0.56 一律
  B 実弾版       : その本の時刻の実測スプレッド + 手数料0.06
  C 悪い日の版   : B + 入口の滑り（デモ実測の90%点）

★まだ入っていないもの（正直に記す）: 売りの SL/TP は ask で判定されるので、紙(bid)より
  損切りが早く発動し、利確は届きにくい。これは足を使った再計算でしか測れず、足が直近3週間
  しか無いので未実装。前向きで入れるなら執行機の変更＝別GOが必要。
"""
import os, json, io
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LED = os.path.join(HERE, "setup_ledger.jsonl")
SPREAD = os.path.join(HERE, "spread_log.jsonl")
DEMO = os.path.join(HERE, "demo_exec_ledger.jsonl")
OUT = os.path.join(HERE, "RESULTS_real_money_pnl.md")

COMMISSION = 0.06
OLD_FLAT = 0.56
SPREAD_FALLBACK = 0.16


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
    order = np.argsort(np.array(ts))
    return np.array(ts)[order], np.array(sp)[order], {h: float(np.median(v)) for h, v in byh.items()}


def entry_slip_p90():
    """デモの実約定から入口の滑り（紙より不利な側をプラス）の90%点。"""
    vals = []
    for ln in io.open(DEMO, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            d = json.loads(ln)
        except Exception:
            continue
        if d.get("kind") != "live" or not d.get("ok"):
            continue
        ref, fill = d.get("entry_ref"), d.get("fill_price")
        if ref is None or fill is None:
            continue
        v = (float(ref) - float(fill)) if d.get("side") == "SELL" else (float(fill) - float(ref))
        vals.append(v)
    if not vals:
        return 0.0, 0
    return float(np.percentile(vals, 90)), len(vals)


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
            sid = r.get("target")
            if sid in recs:
                for k in ("reaccel", "status"):
                    if k in r:
                        recs[sid][k] = r[k]
    return recs


def main():
    sts, ssp, byh = load_spread()
    slip90, nslip = entry_slip_p90()
    rows = []
    for sid, r in fold().items():
        ra = r.get("reaccel") if isinstance(r.get("reaccel"), dict) else None
        if not ra or ra.get("status") != "closed" or ra.get("R") is None:
            continue
        risk = abs(float(ra["entry"]) - float(ra["sl"]))
        if risk <= 0:
            continue
        et = int(ra.get("entry_time") or r.get("break_time") or 0)
        ts = pd.Timestamp(et, unit="s", tz="UTC").tz_convert("Asia/Tokyo")
        # その本の時刻の実測スプレッド（前後5分以内の記録を使う。無ければ時間帯の中央値）
        i = int(np.searchsorted(sts, et))
        cand = [j for j in (i - 1, i) if 0 <= j < len(sts) and abs(int(sts[j]) - et) <= 300]
        sp = float(ssp[cand[0]]) if cand else byh.get(ts.hour, SPREAD_FALLBACK)
        R = float(ra["R"])
        rows.append({"id": sid, "ts": ts, "month": ts.strftime("%Y-%m"), "kind": r.get("wall_kind"),
                     "risk": risk, "sp": sp, "gross": R,
                     "A": R - OLD_FLAT / risk,
                     "B": R - (sp + COMMISSION) / risk,
                     "C": R - (sp + COMMISSION + slip90) / risk})
    df = pd.DataFrame(rows).sort_values("ts")
    L = ["# 実弾版の成績（2026-12-02 会長GO）", ""]
    L.append("生成 %s ／ 再加速 確定 %d本 ／ 読取のみ・発注なし" % (pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), len(df)))
    L.append("")
    L.append("実測の中身: スプレッドは記録 %d件（全体の中央 %.2f）／ 入口の滑りはデモ実約定 %d件の90%%点 %+.2f ドル／ 手数料 %.2f" % (
        len(sts), float(np.median(ssp)), nslip, slip90, COMMISSION))
    L.append("")
    L.append("| 版 | 引くもの | 平均R | 合計R | 勝率 |")
    L.append("|---|---|---|---|---|")
    for key, name, what in (("gross", "引く前", "なし"),
                            ("A", "今の表示", "0.56を一律"),
                            ("B", "**実弾版**", "その時刻の実スプレッド+手数料"),
                            ("C", "悪い日の版", "実弾版＋入口の滑り90%点")):
        s = df[key]
        L.append("| %s | %s | **%+.4f** | %+.1f | %.0f%% |" % (name, what, s.mean(), s.sum(), 100 * (s > 0).mean()))
    L.append("")
    L.append("## 月ごと（実弾版）")
    L.append("")
    L.append("| 月 | 本数 | 今の表示 | 実弾版 | 悪い日の版 |")
    L.append("|---|---|---|---|---|")
    for m, g in df.groupby("month"):
        L.append("| %s | %d | %+.3f | **%+.3f** | %+.3f |" % (m, len(g), g.A.mean(), g.B.mean(), g.C.mean()))
    L.append("")
    s = df["B"]
    t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))
    L.append("実弾版の t = **%.2f**（偶然との線は約2.0）。今の表示での t = %.2f。" % (
        t, df.A.mean() / (df.A.std(ddof=1) / np.sqrt(len(df)))))
    L.append("")
    L.append("## まだ入っていないもの（この版でも実弾と違う点）")
    L.append("")
    L.append("1. **売りの損切り/利確は ask で判定される**。紙は bid なので、売りは損切りが早く発動し利確は届きにくい。")
    L.append("   足を使った再計算が必要で、足が直近3週間しか残っていないため未実装。前向きで入れるなら執行機の変更＝別GO。")
    L.append("2. **入口で約定を落とす穴**（崩壊判定が逆指値の発動より先に走る）。実測22件中4件・-1.15R が記帳されていない。")
    L.append("3. 同時に持てる本数の制限（紙は無制限・デモは2本）。")
    L.append("")
    L.append("## 実測で分かったこと（思い込みの訂正）")
    L.append("")
    L.append("- **損切りの滑りはほぼゼロだった**（デモで実際にSLが発動した11件すべて ±0.005ドル以内）。")
    L.append("  サーバーに置いた注文が指定価格で約定している。「実弾では必ず滑る」は、この業者のこの条件では当たらない。")
    L.append("- **入口の滑りは中央では有利**（-0.15ドル＝紙より良い値で約定）。ただし尾は不利で90%点 +1.95ドル。")
    L.append("- 実スプレッドは中央 0.16・最大 0.23 で安定。**今の一律 0.56 は実測の倍以上＝今の表示はむしろ厳しすぎた。**")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
