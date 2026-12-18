# -*- coding: utf-8 -*-
"""会長GO(2026-12-18)『同じ期間を1本ずつ突き合わせる』。
前向きの紙(2026-09〜12)と、同じ期間に過去検証の道具を当てた結果を、取引単位で照合する。

事前固定（計算前に書いた）:
  - 照合のキー = ブレイク足の時刻(秒) × 向き(side)。両方とも5分足なので同じ瞬間を指す。
  - 比べるもの = ①本数（片方にしか無い本）②建値・損切り・利確の値 ③正味R ④期間合計R。
  - 正味R = 価格R − (実測スプレッド + 手数料0.06)/損切り幅。両側で同じ式を使う（money_score と同じ）。
  - 「紙だけにある本」と「過去検証だけにある本」は**別々に数える**（相殺しない）。
  - 判定は書かない。食い違いの大きさを出すだけ（原因の切り分けは次の工程）。
  ★注意: 過去検証は setup_engine を今の版で呼ぶので **12-18の同足修正が入っている**。
    紙の562本は修正前に記帳された。回帰テストでは25日で3本だけ変わった＝この差は小さいはずだが、ゼロではない。
読取のみ・金ゼロ・発注なし。出力 = tmp/RESULTS_overlap_recon.md
"""
import io, json, os, sys
import numpy as np
import pandas as pd

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
TMP = r"C:\Users\user\.aurel\memory\projects\discretionary\tmp"
sys.path.insert(0, LIVE)
sys.path.insert(0, TMP)

import backtest_reaccel as B
import setup_engine as se
import wallbox
import rules_v1
import money_score as M

B.OUT_JSON = os.path.join(TMP, "overlap_recon_result.json")
B.OUT_MD = os.path.join(TMP, "overlap_recon_result.md")

WARM = "2026-08-01"      # 壁の計算に必要な助走（WALL_WIN 200本ぶん以上）
FROM = "2026-09-01"      # 照合はここから（紙の最初の本に合わせる）
TO = "2026-12-18"
OUT = os.path.join(TMP, "RESULTS_overlap_recon.md")
COMM = 0.06


def netR(priceR, risk, sp):
    return priceR - (sp + COMM) / risk


def backtest_trades():
    m5 = B.load_all(2026, 2026, last=TO)
    m5 = m5[m5.index >= pd.Timestamp(WARM, tz="UTC")]
    print("bars", len(m5), m5.index[0], "..", m5.index[-1], flush=True)
    fb = B.FastBox(m5)
    wallbox.dynamic_box = fb.box
    recs = se.scan(m5, se._load_damashi())
    print("setups", len(recs), flush=True)
    rows = []
    for r in recs:
        ra = r.get("reaccel") or {}
        if ra.get("status") != "closed" or ra.get("R") is None:
            continue
        rows.append({"break_time": int(r["break_time"]), "side": r.get("side"),
                     "wall_kind": r.get("wall_kind"), "entry": float(ra["entry"]),
                     "sl": float(ra["sl"]), "tp": float(ra.get("tp") or np.nan),
                     "priceR": float(ra["R"]), "entry_time": int(ra["entry_time"])})
    return pd.DataFrame(rows)


def paper_trades():
    recs = {}
    for ln in io.open(os.path.join(LIVE, "setup_ledger.jsonl"), encoding="utf-8"):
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
    rows = []
    for sid, r in recs.items():
        ra = r.get("reaccel")
        if not isinstance(ra, dict) or ra.get("status") != "closed" or ra.get("R") is None:
            continue
        rows.append({"id": sid, "break_time": int(r["break_time"]), "side": r.get("side"),
                     "wall_kind": r.get("wall_kind"), "entry": float(ra["entry"]),
                     "sl": float(ra["sl"]), "tp": float(ra.get("tp") or np.nan),
                     "priceR": float(ra["R"]), "entry_time": int(ra.get("entry_time") or 0)})
    return pd.DataFrame(rows)


def main():
    sts, ssp, byh = M.load_spread()

    def sp_for(et):
        i = int(np.searchsorted(sts, et))
        cand = [j for j in (i - 1, i) if 0 <= j < len(sts) and abs(int(sts[j]) - et) <= 300]
        if cand:
            return float(ssp[cand[0]])
        h = int(((et // 3600) + 9) % 24)
        return byh.get(h, M.SPFB)

    bt = backtest_trades()
    pp = paper_trades()
    t0, t1 = int(pd.Timestamp(FROM, tz="UTC").timestamp()), int(pd.Timestamp(TO, tz="UTC").timestamp())
    bt = bt[(bt.break_time >= t0) & (bt.break_time < t1)].copy()
    pp = pp[(pp.break_time >= t0) & (pp.break_time < t1)].copy()
    for d in (bt, pp):
        d["risk"] = (d["entry"] - d["sl"]).abs()
        d["net"] = [netR(r.priceR, r.risk, sp_for(int(r.entry_time or r.break_time)))
                    for r in d.itertuples()]
        d["key"] = d["break_time"].astype(str) + "|" + d["side"].astype(str)

    m = pp.merge(bt, on="key", how="outer", suffixes=("_紙", "_過去"), indicator=True)
    both = m[m["_merge"] == "both"]
    only_p = m[m["_merge"] == "left_only"]
    only_b = m[m["_merge"] == "right_only"]

    L = []
    P = L.append
    P("# 同じ期間を1本ずつ突き合わせる（会長GO 2026-12-18）")
    P("")
    P("窓 %s 〜 %s。再実行 = `tmp/overlap_recon.py`（事前固定の文面はコードの先頭）。生成 %s"
      % (FROM, TO, pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")))
    P("")
    P("## 1. 本数（相殺しないで別々に数える）")
    P("")
    P("| | 本数 | 合計 正味R | 1本あたり |")
    P("|---|---|---|---|")
    P("| 紙（前向きの台帳） | %d | %+.2f | %+.4f |" % (len(pp), pp["net"].sum(), pp["net"].mean() if len(pp) else float("nan")))
    P("| 過去検証の道具を同じ足に当てた結果 | %d | %+.2f | %+.4f |" % (len(bt), bt["net"].sum(), bt["net"].mean() if len(bt) else float("nan")))
    P("| 両方にある | %d | — | — |" % len(both))
    P("| **紙にしか無い** | %d | %+.2f | — |" % (len(only_p), only_p["net_紙"].sum()))
    P("| **過去検証にしか無い** | %d | %+.2f | — |" % (len(only_b), only_b["net_過去"].sum()))
    P("")
    P("## 2. 両方にある本の中身は一致しているか")
    P("")
    if len(both):
        for col, lab in (("entry", "建値"), ("sl", "損切り"), ("tp", "利確")):
            dd = (both[col + "_紙"] - both[col + "_過去"]).abs().dropna()
            if len(dd):
                P("- **%s**: ぴったり一致 %d/%d本（ずれの中央 %.4f ／ 最大 %.4f）"
                  % (lab, int((dd < 0.005).sum()), len(dd), dd.median(), dd.max()))
        dr = (both["net_紙"] - both["net_過去"]).dropna()
        P("- **正味R**: 一致(±0.01) %d/%d本 ／ ずれの中央 %+.4f ／ 平均 %+.4f ／ 最大 %.4f"
          % (int((dr.abs() < 0.01).sum()), len(dr), dr.median(), dr.mean(), dr.abs().max()))
        P("- **紙が得をしている向きの本**: %d本 ／ 過去検証が得をしている向き: %d本"
          % (int((dr > 0.01).sum()), int((dr < -0.01).sum())))
    else:
        P("（両方にある本がゼロ＝キーの作り方が合っていない可能性。先にそこを直す）")
    P("")
    P("## 3. 月別")
    P("")
    P("| 月 | 紙 本数 | 紙 合計R | 過去検証 本数 | 過去検証 合計R |")
    P("|---|---|---|---|---|")
    for d in (pp, bt):
        d["月"] = pd.to_datetime(d["break_time"], unit="s", utc=True).dt.tz_convert("Asia/Tokyo").dt.strftime("%Y-%m")
    for mo in sorted(set(pp["月"]) | set(bt["月"])):
        a, b = pp[pp["月"] == mo], bt[bt["月"] == mo]
        P("| %s | %d | %+.2f | %d | %+.2f |" % (mo, len(a), a["net"].sum(), len(b), b["net"].sum()))
    P("")
    P("## 4. 壁の種類べつ")
    P("")
    P("| 壁 | 紙 本数 | 紙 1本あたり | 過去検証 本数 | 過去検証 1本あたり |")
    P("|---|---|---|---|---|")
    for wk, lab in (("outer", "外壁"), ("mid", "中壁")):
        a, b = pp[pp["wall_kind"] == wk], bt[bt["wall_kind"] == wk]
        P("| %s | %d | %+.4f | %d | %+.4f |" % (lab, len(a), a["net"].mean() if len(a) else float("nan"),
                                                 len(b), b["net"].mean() if len(b) else float("nan")))
    P("")
    P("※ 過去検証側は setup_engine を**今の版**で呼ぶので、12-18の同足修正が入っている（紙の記帳は修正前）。")
    P("※ 足のデータ源が違う（過去＝Dukascopy の M1 から作った5分足／紙＝業者のライブ足）。価格が僅かに違うので、")
    P("　 ぴったり一致しない本があること自体は想定内。見るのは**ずれの向きと大きさ**。")
    txt = "\n".join(L) + "\n"
    io.open(OUT, "w", encoding="utf-8").write(txt)
    try:
        print(txt)
    except UnicodeEncodeError:
        print("wrote", OUT)


if __name__ == "__main__":
    main()
