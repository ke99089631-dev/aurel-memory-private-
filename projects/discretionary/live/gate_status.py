# -*- coding: utf-8 -*-
"""
R-01(トレンド避け)と R-08(悪い賭けを抜く)の節目を毎日印字し、到達したらその場で判定文を出す。
事前固定の正本: fertilizer/PREREGISTERED-RULES.md R-01(出口は2026-12-06 会長GOで改訂) /
               fertilizer/PREREG-TPGATE-2026-12-01.md (R-08・関門は30本のまま)
読取のみ・発注なし・撃ち方は変えない。節目を黙って通り過ぎないための見張り。
"""
import io, json, os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LED = os.path.join(HERE, "setup_ledger.jsonl")
SPREAD = os.path.join(HERE, "spread_log.jsonl")
LABELS = os.path.join(HERE, "reaccel_regime_labels.json")
OUT = os.path.join(HERE, "RESULTS_gate_status.md")

COMM, FLAT, SPFB = 0.06, 0.56, 0.16
ER_TREND, TP_MIN = 0.12, 1.0
ADOPT = pd.Timestamp("2026-11-16 17:00", tz="Asia/Tokyo")   # R-01 採用の瞬間
R08_START = pd.Timestamp("2026-12-01", tz="Asia/Tokyo")     # R-08 前向き窓の開始
GATE_ALLTIME, GATE_FWD, GATE_R08 = 60, 60, 30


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


def t_of(s):
    s = np.asarray(s, float)
    if len(s) < 2 or s.std(ddof=1) == 0:
        return float("nan")
    return s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))


def row(name, g):
    if len(g) == 0:
        return "| %s | 0 | — | — | — | — |" % name
    return "| %s | %d | %+.3f | %+.1f | %.0f%% | %.2f |" % (
        name, len(g), g["real"].mean(), g["real"].sum(), 100 * (g["real"] > 0).mean(), t_of(g["real"]))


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
        rows.append({"id": sid, "ts": ts, "er": None if er is None else float(er),
                     "plan": abs(float(tp) - float(e)) / risk,
                     "flat": R - FLAT / risk, "real": R - (sp + COMM) / risk})
    return pd.DataFrame(rows).sort_values("ts").reset_index(drop=True)


def main():
    df = build()
    lab = df[df["er"].notna()]
    L = []
    P = L.append
    P("# 節目の見張り — トレンド避け(R-01) / 悪い賭けを抜く(R-08)")
    P("")
    P("生成 %s ／ 再加速 確定%d本（ERラベル%d本）／ コストは実弾版（その時刻の実測スプレッド+手数料0.06）"
      % (pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), len(df), len(lab)))
    P("")
    P("読取のみ・発注なし・撃ち方は変えていない。**節目を黙って通り過ぎないための見張り。**")
    P("")

    # ---------- R-01 ----------
    tr_all = lab[lab["er"] >= ER_TREND]
    tr_fwd = tr_all[tr_all["ts"] >= ADOPT]
    P("## R-01 トレンド避け")
    P("")
    P("| 数え方 | 進み | 節目 |")
    P("|---|---|---|")
    P("| ①原文（全期間の累計・11-16に書いた文面） | **%d本** | %d本 |" % (len(tr_all), GATE_ALLTIME))
    P("| ②改訂（採用後 11-16 17時〜・12-06 会長GO） | **%d本** | %d本 |" % (len(tr_fwd), GATE_FWD))
    P("")
    P("| 区分 | 本数 | 平均R | 合計R | 勝率 | t |")
    P("|---|---|---|---|---|---|")
    for th in (0.10, ER_TREND, 0.15):
        P(row("トレンド側 %.2f以上（外す側）" % th, lab[lab["er"] >= th]))
    P(row("チョップ側 0.12未満（撃つ側）", lab[lab["er"] < ER_TREND]))
    P("")
    P("採用後（11-16 17時〜）だけ:")
    P("")
    P("| 区分 | 本数 | 平均R | 合計R | 勝率 | t |")
    P("|---|---|---|---|---|---|")
    fwd = lab[lab["ts"] >= ADOPT]
    P(row("トレンド側（外す側）", fwd[fwd["er"] >= ER_TREND]))
    P(row("チョップ側（撃つ側）", fwd[fwd["er"] < ER_TREND]))
    P("")
    P("※「影」=本来は執行機が skip-trend で外した本の紙R。肥料の実弾は R-03 で停止中のため外した本は0本。")
    P("　12-06 会長GOの改訂で、停止中は**紙トレンド側そのもの**を影の代用として数える（代用である事実を明記する）。")
    P("")
    if len(tr_all) >= GATE_ALLTIME:
        s = tr_all["real"].sum()
        P("### ★①原文の節目に到達（%d本） — 判定" % len(tr_all))
        P("")
        P("影の代用（紙トレンド側）の合計R = **%+.1f** → **%s**" % (
            s, "プラス＝ゲート解除（TREND_GATE_ENABLED=False を会長GOで）" if s > 0 else "マイナス＝ゲートは継続（解除しない）"))
        P("")
        P("この判定は①で閉じる。**60本のうち %d本は採用を決めた窓（11-16以前）** なので、"
          % int((tr_all["ts"] < ADOPT).sum()))
        P("優位の証拠としては読まない。次の判定は②（採用後60本）で行う。")
    else:
        P("### ①原文の節目まで あと %d本（サンプル不足）" % (GATE_ALLTIME - len(tr_all)))
    P("")
    if len(tr_fwd) >= GATE_FWD:
        s = tr_fwd["real"].sum()
        P("### ★②改訂の節目に到達（採用後%d本） — 判定" % len(tr_fwd))
        P("")
        P("採用後トレンド側の合計R = **%+.1f** → **%s**" % (
            s, "プラス＝ゲート解除" if s > 0 else "マイナス＝ゲートは継続"))
    else:
        P("### ②改訂の節目まで あと %d本（サンプル不足）" % (GATE_FWD - len(tr_fwd)))
    P("")
    P("※閾値の選び直し（0.126 などへ）は **R-01b として新しく事前固定し前向きだけで判定**する。")
    P("　12-06 の実測で崖は0.126あたりと分かっているが、**後から見つけた最適点なので 0.12 は動かさない**。")
    P("")

    # ---------- R-08 ----------
    f8 = df[df["ts"] >= R08_START]
    bad = f8[f8["plan"] < TP_MIN]
    good = f8[f8["plan"] >= TP_MIN]
    P("## R-08 悪い賭けを抜く（影の観測）")
    P("")
    P("**進捗: わるい賭け %d/%d本**%s" % (len(bad), GATE_R08, "" if len(bad) >= GATE_R08 else "（サンプル不足）"))
    P("")
    P("| 区分 | 本数 | 平均R | 合計R | 勝率 | t |")
    P("|---|---|---|---|---|---|")
    P(row("全部撃つ（今のやり方）", f8))
    P(row("よい賭け（残す）", good))
    P(row("わるい賭け（外す側）", bad))
    P("")
    if len(good) and len(bad):
        diff = good["real"].mean() - bad["real"].mean()
        P("差（よい − わるい）= **%+.3fR**（合格には +0.10R 以上が必要）" % diff)
        P("")
        if len(bad) >= GATE_R08:
            ok1 = bad["real"].mean() <= 0
            ok2 = diff >= 0.10
            P("### ★節目に到達（わるい賭け%d本） — 判定" % len(bad))
            P("")
            P("- 条件① わるい側の平均R ≤ 0 : %+.3f → **%s**" % (bad["real"].mean(), "満たす" if ok1 else "満たさない"))
            P("- 条件② 差 ≥ +0.10R : %+.3f → **%s**" % (diff, "満たす" if ok2 else "満たさない"))
            P("- 判定: **%s**" % ("合格（撃ち方を変えるかは会長の判断）" if (ok1 and ok2) else "不合格 → B（無効）へ移す"))
            P("")
            P("※この関門は 差0.10R を見分ける検出力が無い（数百本必要）。**「不合格」を出す用途でのみ有効**。")
            P("　本数を増やして測り直すなら R-08b として新しく事前固定する。")
        else:
            P("条件① わるい側の平均R ≤ 0 : 今 %+.3f → %s" % (
                bad["real"].mean(), "満たす" if bad["real"].mean() <= 0 else "満たさない"))
    P("")
    P("発見に使った窓（%s より前・判定に使わない）:" % R08_START.strftime("%Y-%m-%d"))
    d8 = df[df["ts"] < R08_START]
    if len(d8):
        dg, db = d8[d8["plan"] >= TP_MIN], d8[d8["plan"] < TP_MIN]
        P("")
        P("- よい %d本 %+.3f / わるい %d本 %+.3f / 差 %+.3f" % (
            len(dg), dg["real"].mean(), len(db), db["real"].mean(), dg["real"].mean() - db["real"].mean()))
    with io.open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
