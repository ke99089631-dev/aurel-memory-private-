# -*- coding: utf-8 -*-
"""同じ足での突き合わせ（データ源の違いという交絡を消す）。 2026-12-18

★2026-12-18 訂正（Codex の指摘・結果を出した後）: これを「決定打」と呼んだのは誤り。
  紙と過去検証の差の 90% は 9〜10月に集中しており（9〜10月 +49.86R / 11〜12月 +5.53R）、
  この検査が届くのは 11-24 以降＝紙がすでにゼロの期間だけ。
  「9〜10月は再起動/欠測で負けが選択的に消え、11月以降は安定した」という世界は、
  この検査の完全一致と矛盾しない。言ってよいことは次の2行に限る:
    一致   → 保存された足から台帳を再現できた（検査対象期間では）。過去の潔白は示さない。
    不一致 → 検査対象期間で、入力・状態・処理・記帳のどこかに差がある。入口が原因とは断定できない。
  また同じ判定コードを両側に使う以上、両側に共通する甘い処理（同足で TP/SL 両方に届いた時の
  優先順など）はこの検査では永久に見つからない。


なぜやるか:
  12-18 10:14 の overlap_recon は「紙 +45.33R / 過去検証 -10.07R」を出したが、足のデータ源が違う
  （紙＝業者のライブ足／過去＝Dukascopy の M1 合成）。価格が僅かに違うので、
  「紙の記帳が壊れている」のか「足が違うだけ」なのかを分離できていなかった。
  ここでは **業者のライブ足（紙が実際に見ていた足そのもの）** に同じ判定コードを当てて、
  同じ窓の紙の台帳と1本ずつ照合する。足が同じなら、残った食い違いは記帳の問題しかない。

事前固定（結果を一度も見ずに書いた）:
  - 足 = チャートサーバ API の直近5000本（紙が毎サイクル読んでいるのと同じ配信）。
  - 判定 = setup_engine.scan を今の版で、助走（WALL_WIN=200本）を除いた全区間に1回だけ当てる。
    ※ scan の箱は「直前200本だけ」で決まる（経路非依存）ので、フレーム長の違いは結果を変えない。
  - 照合キー = ブレイク足の時刻(秒) × 向き(side)。
  - 窓 = 足の先頭 + 200本 以降 〜 最後。紙側も同じ窓で切る。
  - 比べるもの = ①本数（片方にしか無い本を相殺せずに別々に）②建値・損切り・利確がぴったり一致するか
    ③正味R ④片方にしか無い本の損益の向き。
  - 正味R = 価格R − (実測スプレッド + 0.06)/損切り幅（money_score と同じ式を両側に）。
  - 既知の非対称（結果を見る前に宣言）:
    (a) 今の版には 12-18 08時の「同じ足で発動と崩壊」修正が入っている。紙の古い記帳には入っていない。
        → 該当本は same_bar_order 印で別掲する。
    (b) 紙は未決着（open/waiting）の本を抱えている。照合は両側とも closed だけ。
    (c) 紙は欠測（配信が古い時）のサイクルを丸ごと飛ばす。飛んだ間のブレイクは紙に存在しない。
        → これは「紙の入口が落ちた本」であり、同じ足での再実行では再現されない。別枠で数える。
  - 判定は書かない。食い違いの大きさと向きを出すだけ。
読取のみ・金ゼロ・発注なし。出力 = tmp/RESULTS_samebars_recon.md
"""
import io, json, os, sys
import numpy as np
import pandas as pd

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
TMP = r"C:\Users\user\.aurel\memory\projects\discretionary\tmp"
sys.path.insert(0, LIVE)
sys.path.insert(0, TMP)

import setup_engine as se
import wallbox
import money_score as M

OUT = os.path.join(TMP, "RESULTS_samebars_recon.md")
BARS_CACHE = os.path.join(TMP, "samebars_bars.csv")
COMM = 0.06


def netR(priceR, risk, sp):
    if not risk or risk <= 0:
        return float("nan")
    return priceR - (sp + COMM) / risk


def get_bars():
    df = se._fetch_bars(5000)
    if df is None or len(df) < 1000:
        raise SystemExit("bars fetch failed / too few: %s" % (0 if df is None else len(df)))
    df.to_csv(BARS_CACHE)          # 後から検算できるように凍結
    return df


def engine_trades(m5):
    recs = se.scan(m5, se._load_damashi())
    rows = []
    for r in recs:
        ra = r.get("reaccel") or {}
        if ra.get("status") != "closed" or ra.get("R") is None:
            continue
        rows.append({"break_time": int(r["break_time"]), "side": r.get("side"),
                     "wall_kind": r.get("wall_kind"), "entry": float(ra["entry"]),
                     "sl": float(ra["sl"]), "tp": float(ra.get("tp") or np.nan),
                     "priceR": float(ra["R"]), "entry_time": int(ra["entry_time"]),
                     "same_bar": bool(ra.get("same_bar_order"))})
    return pd.DataFrame(rows), len(recs)


def paper_records():
    recs = {}
    order = []
    for ln in io.open(os.path.join(LIVE, "setup_ledger.jsonl"), encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            r = json.loads(ln)
        except Exception:
            continue
        if r.get("kind") == "setup":
            recs[r["id"]] = dict(r); order.append(r["id"])
        elif r.get("kind") == "update" and recs.get(r.get("target")):
            for k, v in r.items():
                if k not in ("kind", "target"):
                    recs[r["target"]][k] = v
    return recs


def paper_trades(recs):
    rows = []
    for sid, r in recs.items():
        ra = r.get("reaccel")
        if not isinstance(ra, dict) or ra.get("status") != "closed" or ra.get("R") is None:
            continue
        rows.append({"id": sid, "break_time": int(r["break_time"]), "side": r.get("side"),
                     "wall_kind": r.get("wall_kind"), "entry": float(ra["entry"]),
                     "sl": float(ra["sl"]), "tp": float(ra.get("tp") or np.nan),
                     "priceR": float(ra["R"]), "entry_time": int(ra.get("entry_time") or 0),
                     "same_bar": bool(ra.get("same_bar_order"))})
    return pd.DataFrame(rows)


def paper_all_setups(recs):
    """closed に限らず、紙がそのブレイク足を『見つけていたか』を見るための集合。"""
    rows = []
    for sid, r in recs.items():
        if "break_time" not in r:
            continue
        ra = r.get("reaccel") or {}
        rows.append({"break_time": int(r["break_time"]), "side": r.get("side"),
                     "status": (ra.get("status") or r.get("status") or "-")})
    return pd.DataFrame(rows)


def main():
    m5 = get_bars()
    t_start = int(pd.Timestamp(m5.index[wallbox.WALL_WIN]).timestamp())
    t_end = int(pd.Timestamp(m5.index[-1]).timestamp())
    print("bars", len(m5), m5.index[0], "..", m5.index[-1], flush=True)

    bt, n_setups = engine_trades(m5)
    recs = paper_records()
    pp = paper_trades(recs)
    allp = paper_all_setups(recs)

    bt = bt[(bt.break_time >= t_start) & (bt.break_time <= t_end)].copy()
    pp = pp[(pp.break_time >= t_start) & (pp.break_time <= t_end)].copy()
    allp = allp[(allp.break_time >= t_start) & (allp.break_time <= t_end)].copy()

    sts, ssp, byh = M.load_spread()

    def sp_for(et):
        i = int(np.searchsorted(sts, et))
        cand = [j for j in (i - 1, i) if 0 <= j < len(sts) and abs(int(sts[j]) - et) <= 300]
        if cand:
            return float(ssp[cand[0]])
        h = int(((et // 3600) + 9) % 24)
        return byh.get(h, M.SPFB)

    for d in (bt, pp):
        d["risk"] = (d["entry"] - d["sl"]).abs()
        d["net"] = [netR(r.priceR, r.risk, sp_for(int(r.entry_time or r.break_time)))
                    for r in d.itertuples()]
        d["key"] = d["break_time"].astype(str) + "|" + d["side"].astype(str)
    allp["key"] = allp["break_time"].astype(str) + "|" + allp["side"].astype(str)

    m = pp.merge(bt, on="key", how="outer", suffixes=("_紙", "_機"), indicator=True)
    both = m[m["_merge"] == "both"]
    only_p = m[m["_merge"] == "left_only"]
    only_b = m[m["_merge"] == "right_only"]

    # 機械にしか無い本が、紙では「見つけてはいたが未決着扱い」なのか「存在しない」のか
    seen = set(allp["key"])
    ob_keys = list(only_b["key"])
    ob_seen = [k for k in ob_keys if k in seen]
    ob_unseen = [k for k in ob_keys if k not in seen]
    st_counts = {}
    if ob_seen:
        sub = allp[allp["key"].isin(ob_seen)]
        st_counts = sub["status"].value_counts().to_dict()

    L = []
    P = L.append
    P("# 同じ足での突き合わせ（データ源の違いを消した版） 2026-12-18")
    P("")
    P("> **この表から言ってよいことの上限**（訂正記録 `tmp/SAMEBARS-SCOPE-AMEND-2026-12-18.md`）:")
    P("> 一致＝**検査対象期間では**保存された足から台帳を再現できた。過去の潔白は示さない。")
    P("> 不一致＝検査対象期間で入力・状態・処理・記帳のどこかに差がある。入口が原因とは断定できない。")
    P("> 紙と過去検証の差の**90%は9〜10月**にあり、そこは足も稼働ログも残っていない＝永久に検査不能。")
    P("> 両側に同じ判定コードを使う以上、**両側に共通する甘い処理はこの検査では見つからない**。")
    P("")
    P("再実行 = `tmp/samebars_recon.py`（事前固定の文面はコード先頭）。足の凍結 = `tmp/samebars_bars.csv`。生成 %s"
      % pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"))
    P("")
    P("足 = 業者のライブ配信 %d本（%s 〜 %s UTC）。照合窓 = 助走200本を除いた %s 〜 %s UTC。"
      % (len(m5), m5.index[0], m5.index[-1],
         pd.Timestamp(t_start, unit="s", tz="UTC"), pd.Timestamp(t_end, unit="s", tz="UTC")))
    P("セットアップ総数（機械・決着前含む）= %d本。" % n_setups)
    P("")
    P("## 1. 本数（相殺しないで別々に）")
    P("")
    P("| | 本数 | 合計 正味R | 1本あたり |")
    P("|---|---|---|---|")
    P("| 紙の台帳（この窓・決着済み） | %d | %+.2f | %+.4f |"
      % (len(pp), pp["net"].sum(), pp["net"].mean() if len(pp) else float("nan")))
    P("| 同じ足に判定コードを当てた結果 | %d | %+.2f | %+.4f |"
      % (len(bt), bt["net"].sum(), bt["net"].mean() if len(bt) else float("nan")))
    P("| 両方にある | %d | — | — |" % len(both))
    P("| **紙にしか無い** | %d | %+.2f | — |" % (len(only_p), only_p["net_紙"].sum()))
    P("| **機械にしか無い** | %d | %+.2f | — |" % (len(only_b), only_b["net_機"].sum()))
    P("")
    P("## 2. 両方にある本は、ぴったり一致するか（足が同じなら一致するはず）")
    P("")
    if len(both):
        for col, lab in (("entry", "建値"), ("sl", "損切り"), ("tp", "利確")):
            dd = (both[col + "_紙"] - both[col + "_機"]).abs().dropna()
            if len(dd):
                P("- **%s**: 一致 %d/%d本（ずれ中央 %.4f ／ 最大 %.4f）"
                  % (lab, int((dd < 0.005).sum()), len(dd), dd.median(), dd.max()))
        dr = (both["net_紙"] - both["net_機"]).dropna()
        P("- **正味R**: 一致(±0.01) %d/%d本 ／ ずれ中央 %+.4f ／ 平均 %+.4f ／ 最大 %.4f"
          % (int((dr.abs() < 0.01).sum()), len(dr), dr.median(), dr.mean(), dr.abs().max()))
        P("- **紙が得をしている向き**: %d本 ／ 機械が得をしている向き: %d本"
          % (int((dr > 0.01).sum()), int((dr < -0.01).sum())))
        P("- 食い違った本のうち、機械側に「同じ足」印が付いているもの: %d本"
          % int(both.loc[dr.abs() >= 0.01, "same_bar_機"].fillna(False).sum()))
    else:
        P("（両方にある本がゼロ＝キーの作り方を疑う）")
    P("")
    P("## 3. 片方にしか無い本の中身")
    P("")
    if len(only_b):
        w = only_b["net_機"]
        P("- **機械にしか無い %d本**: 勝ち %d / 負け %d ／ 合計 %+.2fR ／ 1本あたり %+.4f"
          % (len(only_b), int((w > 0).sum()), int((w <= 0).sum()), w.sum(), w.mean()))
        P("  - そのうち **紙がブレイク足自体は見つけていた**（台帳に別状態で載っている）: %d本 → 状態の内訳 %s"
          % (len(ob_seen), st_counts))
        P("  - **紙に影も形も無い**（サイクルごと落ちた疑い）: %d本" % len(ob_unseen))
        P("  - 「同じ足」印が付いているもの: %d本" % int(only_b["same_bar_機"].fillna(False).sum()))
    if len(only_p):
        w = only_p["net_紙"]
        P("- **紙にしか無い %d本**: 勝ち %d / 負け %d ／ 合計 %+.2fR ／ 1本あたり %+.4f"
          % (len(only_p), int((w > 0).sum()), int((w <= 0).sum()), w.sum(), w.mean()))
    P("")
    P("## 4. 壁の種類べつ")
    P("")
    P("| 壁 | 紙 本数 | 紙 1本あたり | 機械 本数 | 機械 1本あたり |")
    P("|---|---|---|---|---|")
    for wk, lab in (("outer", "外壁"), ("mid", "中壁")):
        a, b = pp[pp["wall_kind"] == wk], bt[bt["wall_kind"] == wk]
        P("| %s | %d | %+.4f | %d | %+.4f |"
          % (lab, len(a), a["net"].mean() if len(a) else float("nan"),
             len(b), b["net"].mean() if len(b) else float("nan")))
    P("")
    P("## 5. 日べつ（どこで食い違ったか）")
    P("")
    for d in (pp, bt):
        d["日"] = pd.to_datetime(d["break_time"], unit="s", utc=True).dt.tz_convert("Asia/Tokyo").dt.strftime("%m-%d")
    P("| 日 | 紙 本数 | 紙 合計R | 機械 本数 | 機械 合計R |")
    P("|---|---|---|---|---|")
    for day in sorted(set(pp["日"]) | set(bt["日"])):
        a, b = pp[pp["日"] == day], bt[bt["日"] == day]
        P("| %s | %d | %+.2f | %d | %+.2f |" % (day, len(a), a["net"].sum(), len(b), b["net"].sum()))
    P("")
    P("※ 既知の非対称は冒頭の事前固定 (a)(b)(c) を参照。")

    # 片方にしか無い本の一覧（検算用）
    def dump(d, suf, name):
        cols = [c for c in ("key", "id", "break_time" + suf, "side" + suf, "wall_kind" + suf,
                            "entry" + suf, "sl" + suf, "priceR" + suf, "net" + suf,
                            "same_bar" + suf) if c in d.columns]
        d[cols].to_csv(os.path.join(TMP, name), index=False)

    dump(only_b, "_機", "samebars_only_engine.csv")
    dump(only_p, "_紙", "samebars_only_paper.csv")

    txt = "\n".join(L) + "\n"
    io.open(OUT, "w", encoding="utf-8").write(txt)
    try:
        print(txt)
    except UnicodeEncodeError:
        print("wrote", OUT)


if __name__ == "__main__":
    main()
