# -*- coding: utf-8 -*-
"""注文票（standing order ticket）— 「注文の前に決めた」ことを機械が残す。

なぜ要るか（2026-12-17 会長GO）:
  第二の主体に測定器ごと読ませた監査で、**確定556本すべてで、再加速の建値/SL/TPが初めて揃った
  台帳の行は約定足の開始より後**（中央+316秒）だった。これは不正の証明ではなく **証拠の不在**。
  紙は毎回「過去の足を走査して結果まで一気に書く」ので、前向きに動いていても「先に決めていた」
  証拠が1行も残らない。どんなに良い仮説も、最後にこれで死ぬ。

何をするか:
  再加速が「待ち（リテスト済み・トリガー未発動）」の間、**次の足で実際に出す逆指値**を
  その時の壁時計の時刻つきで別ファイルに追記する。約定足より前の行が残るので、後から
  「この注文は約定足の前に決まっていた」を1件ずつ検算できる。

設計の約束:
  - 追記のみ・別ファイル（台帳とレポートには触らない）
  - 撃ち方・判定・記帳を1つも変えない（この器は読むだけで、何も返さない）
  - 例外は握りつぶして呼び出し側に返さない（紙の記帳と執行を絶対に止めない）
  - 同じ(id, 足)の二重記録はしない
"""
import io, json, os, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))


def _path(ledger):
    # 台帳名から作る（15分車線は LEDGER を差し替えて sync_once を呼ぶ＝固定名だとID衝突）
    return os.path.splitext(ledger)[0] + "_order_tickets.jsonl"


def _seen(path):
    seen = set()
    if not os.path.exists(path):
        return seen
    for ln in io.open(path, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            d = json.loads(ln)
        except Exception:
            continue
        seen.add((d.get("id"), int(d.get("bar_time") or 0)))
    return seen


def _standing(h, l, c, idx, side, wall, sl_base, tp, retest_t, pad, min_sl, min_tp, trig_spread):
    """最後の確定足までの情報だけで、次の足に出す逆指値を作る。先読みゼロ。
       返すのは (trigger, sl, ext, n_bars_since_retest) か None。"""
    sell = (side == "SELL")
    ts = [int(t.timestamp()) for t in idx]
    h = list(h); l = list(l); c = list(c)
    try:
        j = ts.index(int(retest_t))
    except ValueError:
        return None
    k = len(ts) - 1                      # 最後の確定足
    if k < j:
        return None
    # k == j（リテスト足そのもの）でも注文は成立する＝次足のトリガーはリテスト足の安値/高値
    ext = h[j] if sell else l[j]
    for m in range(j + 1, k + 1):
        # 崩壊済み（終値が構造の外）なら注文は出ない
        if (sell and c[m] >= sl_base) or ((not sell) and c[m] <= sl_base):
            return None
        ext = max(ext, h[m]) if sell else min(ext, l[m])
    trig = float(l[k]) if sell else float(h[k])
    entry = trig            # 建値＝逆指値そのもの（買いのaskは発動判定にだけ効く＝_reaccel_from と同じ）
    sl = max(sl_base, ext + pad) if sell else min(sl_base, ext - pad)
    sl = max(sl, entry + min_sl) if sell else min(sl, entry - min_sl)
    if not ((sl > entry > tp) if sell else (tp > entry > sl)):
        return None
    if abs(float(tp) - entry) < min_tp:
        return None
    return round(trig, 3), round(float(sl), 3), round(float(ext), 3), k - j


def emit(recs, m5, ledger, consts):
    """待ち状態の再加速ぶんだけ注文票を追記する。戻り: 書いた枚数（失敗しても0を返す）。"""
    try:
        path = _path(ledger)
        h = m5["high"].to_numpy(); l = m5["low"].to_numpy(); c = m5["close"].to_numpy()
        idx = m5.index
        bar_time = int(idx[-1].timestamp())
        seen = _seen(path)
        now = dt.datetime.now()
        rows = []
        for rid, r in recs.items():
            ra = r.get("reaccel")
            if not isinstance(ra, dict):
                continue
            if ra.get("status") != "waiting" or not ra.get("retest_time"):
                continue                      # リテスト前／決着済みは注文が存在しない
            if (rid, bar_time) in seen:
                continue
            st = _standing(h, l, c, idx, r["side"], float(r["wall"]), float(r["sl"]), float(r["tp"]),
                           ra["retest_time"], consts["pad"], consts["min_sl"], consts["min_tp"],
                           consts["trig_spread"])
            if st is None:
                continue
            trig, sl, ext, waited = st
            rows.append({
                "id": rid, "kind": "standing_order", "ledger": os.path.basename(ledger),
                "bar_time": bar_time,                       # この注文の根拠になった最後の確定足
                "bar_jst": idx[-1].strftime("%Y-%m-%d %H:%M"),
                "decided_at": now.strftime("%Y-%m-%d %H:%M:%S"),   # ★壁時計（これが証拠）
                "decided_epoch": int(now.timestamp()),
                "side": r["side"], "wall": r["wall"], "wall_kind": r.get("wall_kind"),
                "trigger": trig, "sl": sl, "tp": r["tp"], "swing": ext,
                "bars_since_retest": waited, "retest_time": ra.get("retest_time"),
            })
        if not rows:
            return 0
        with io.open(path, "a", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return len(rows)
    except Exception:
        return 0


def audit(ledger=None):
    """検算: 約定した本について、注文票が約定足より前に残っているかを数える（読取のみ）。"""
    ledger = ledger or os.path.join(HERE, "setup_ledger.jsonl")
    path = _path(ledger)
    tick = {}
    if os.path.exists(path):
        for ln in io.open(path, encoding="utf-8"):
            ln = ln.strip()
            if not ln:
                continue
            try:
                d = json.loads(ln)
            except Exception:
                continue
            k = d.get("id")
            tick.setdefault(k, []).append(d)
    recs = {}
    for ln in io.open(ledger, encoding="utf-8"):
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
            for k2, v in r.items():
                if k2 not in ("kind", "target"):
                    recs[r["target"]][k2] = v
    tot = pre = 0
    for rid, r in recs.items():
        ra = r.get("reaccel")
        if not isinstance(ra, dict) or not ra.get("entry_time"):
            continue
        tot += 1
        et = int(ra["entry_time"])
        if any(int(t.get("bar_time") or 0) < et for t in tick.get(rid, [])):
            pre += 1
    return {"filled": tot, "with_pre_fill_ticket": pre, "tickets": sum(len(v) for v in tick.values()),
            "file": os.path.basename(path)}


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
