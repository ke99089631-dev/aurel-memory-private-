# -*- coding: utf-8 -*-
"""
本命レシピ(素の24時間高安箱・2タッチ=touch2sb)のデモ成績を毎日印字する。
2026-12-17 に発見した監視の穴を塞ぐためのレポート: このレーンだけ日次の表が1枚も無く、
12月の12連敗に気づくのが遅れた。

読取のみ・発注なし・撃ち方は変えない。台帳は1行も書き換えない。
元データ: touch2sb_ledger.jsonl(発火) / demo_exec_ledger.jsonl(実射・決済) /
          demo_closes_archive.jsonl(45日で消えるデモ決済の保全・2026-11-28〜)
Rは (決済値 - 建値) / 損切り幅 の符号つき。デモの実約定値を使うのでスプレッドは込み。
"""
import io, json, os, collections
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
T2 = os.path.join(HERE, "touch2sb_ledger.jsonl")
DEMO = os.path.join(HERE, "demo_exec_ledger.jsonl")
ARCH = os.path.join(HERE, "demo_closes_archive.jsonl")
OUT = os.path.join(HERE, "RESULTS_touch2sb.md")


def jread(path):
    if not os.path.exists(path):
        return []
    out = []
    for ln in io.open(path, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            out.append(json.loads(ln))
        except Exception:
            continue
    return out


def build():
    fires = {}
    for d in jread(T2):
        ct = int(d.get("confirm_time") or 0)
        if ct:
            fires["T2-%d" % ct] = d
    live, closes, skips = {}, {}, collections.Counter()
    for d in jread(DEMO):
        sid = str(d.get("sid") or "")
        if not sid.startswith("T2-"):
            continue
        k = d.get("kind")
        if k == "live":
            live[sid] = d
        elif k == "close":
            closes[sid] = d
        elif k == "skip":
            skips[str(d.get("reason") or d.get("why") or "理由不明")] += 1
    arch = {}
    for d in jread(ARCH):
        sid = str(d.get("sid") or d.get("comment") or "")
        if sid.startswith("T2-"):
            arch[sid] = d

    rows = []
    for sid in sorted(set(list(arch) + list(closes))):
        src = fires.get(sid, {})
        a = arch.get(sid, {})
        c = closes.get(sid, {})
        # ★2026-12-17 修正(第二の主体の指摘): 入口は「発火台帳の予定値」ではなく
        #   デモの実約定値(live の fill_price)と実際に送った損切り値を使う。
        #   予定値で採点すると、滑った分だけ成績が実際と違う方向にずれる。
        lv = live.get(sid, {})
        ent = lv.get("fill_price") or src.get("entry")
        sl = lv.get("sl") or src.get("sl")
        side = lv.get("side") or src.get("side")
        ex = c.get("exit") or a.get("exit")
        risk = abs(ent - sl) if (ent and sl) else None
        R = None
        if risk and ex and side:
            R = (ex - ent) / risk if side == "BUY" else (ent - ex) / risk
        ts = pd.Timestamp(int(sid.split("-")[1]), unit="s", tz="UTC").tz_convert("Asia/Tokyo")
        rows.append({"sid": sid, "ts": ts, "month": ts.strftime("%Y-%m"), "side": side,
                     "reason": c.get("reason") or a.get("reason"), "risk_px": risk, "R": R,
                     "usd": a.get("profit")})
    df = pd.DataFrame(rows).sort_values("ts").reset_index(drop=True) if rows else pd.DataFrame()
    open_sids = [s for s in live if s not in arch and s not in closes]
    return df, fires, live, skips, open_sids


def main():
    df, fires, live, skips, open_sids = build()
    L = []
    P = L.append
    P("# 本命レシピ(2タッチ)のデモ成績 — 読取のみ")
    P("")
    P("生成 %s ／ 発火%d件・実射%d件・決済%d件・建玉%d件" % (
        pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), len(fires), len(live),
        0 if df.empty else int(df["R"].notna().sum()), len(open_sids)))
    P("")
    P("Rはデモの実約定値から計算（スプレッド込み）。**サンプル不足**（優位の判定には足りない）。")
    P("")
    if df.empty or df["R"].notna().sum() == 0:
        P("決済の記録がまだ無い。")
    else:
        g = df[df["R"].notna()]
        P("| 月 | 本数 | 勝ち | 1本あたりR | 合計R | **デモ実損益(USD)** |")
        P("|---|---|---|---|---|---|")
        for m, x in g.groupby("month"):
            P("| %s | %d | %d | %+.3f | %+.2f | **%+.2f** |" % (
                m, len(x), int((x["R"] > 0).sum()), x["R"].mean(), x["R"].sum(), x["usd"].fillna(0).sum()))
        P("| **通算** | **%d** | **%d** | **%+.3f** | **%+.2f** | **%+.2f** |" % (
            len(g), int((g["R"] > 0).sum()), g["R"].mean(), g["R"].sum(), g["usd"].fillna(0).sum()))
        P("")
        P("★採点の正本は**右端の金額**(2026-12-17)。Rは診断用。R と 金額 で符号が食い違うことがある。")
        P("")
        # 連敗・連勝
        s = (g["R"] <= 0).astype(int).tolist()
        run = 0
        for v in s[::-1]:
            if v:
                run += 1
            else:
                break
        wins = g[g["R"] > 0]
        P("- 直近の連敗: **%d本**（最後の勝ちは %s）" % (
            run, wins["ts"].max().strftime("%Y-%m-%d") if len(wins) else "なし"))
        P("- 出口の内訳: %s" % " / ".join("%s %d本" % kv for kv in collections.Counter(
            [r for r in g["reason"].fillna("不明")]).most_common()))
        P("- 1本の損切り幅のばらつき: %.1f 〜 %.1f（%.1f倍）＝金額で見ると順位が変わる" % (
            g["risk_px"].min(), g["risk_px"].max(), g["risk_px"].max() / max(g["risk_px"].min(), 1e-9)))
        P("")
        P("## 1本ずつ")
        P("")
        P("| 発火 | 向き | 出口 | 損切り幅 | R |")
        P("|---|---|---|---|---|")
        for _, r in g.iterrows():
            P("| %s | %s | %s | %.2f | %+.2f |" % (
                r["ts"].strftime("%m-%d %H:%M"), r["side"], r["reason"], r["risk_px"], r["R"]))
    P("")
    if skips:
        P("## 撃たなかった理由（デモ）")
        P("")
        for k, v in skips.most_common():
            P("- %s: %d件" % (k, v))
        P("")
    P("※ デモの決済は45日で口座から消えるため、保全ファイル(demo_closes_archive)が唯一の記録。")
    P("　保全が始まったのは 2026-11-28 なので、それ以前の決済は欠けている可能性がある。")
    with io.open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
