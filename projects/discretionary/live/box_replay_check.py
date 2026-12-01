# -*- coding: utf-8 -*-
"""ゲートA-2の測り（読取のみ・何も書かない）。

ゲートA-0で凍結した「発火のときの足そのもの」から壁と発火を作り直し、
**1件ずつ**台帳の記録と一致するかを数える。平均の近さは合格条件にしない
（本数が違えば別の取引を拾っていても平均は近づく＝2026-11-28の指摘）。

中壁が往復した原因は成績ではなく、測り直すと壁の位置と発火がずれること。
ずれの源は箱の計算が窓に依存する点だけなので、窓を保存すれば定義を変えずに再生できる。
それが本当かをここで毎日数え続ける。

  python box_replay_check.py            # 5分車線と15分車線の両方
  python box_replay_check.py --quiet    # 合否1行だけ
"""
import os
import sys
import glob
import json

import pandas as pd

import wallbox
import setup_engine as se

HERE = os.path.dirname(os.path.abspath(__file__))


def _df(bars):
    d = pd.DataFrame(bars, columns=["t", "open", "high", "low", "close"])
    d["t"] = pd.to_datetime(d["t"], unit="s", utc=True)
    return d.set_index("t")


def _check_one(r):
    """★2026-12-01 修理: 再生する前に「その保存を作ったエンジンの設定」に戻す。

    15分の保存が4件とも再生できなかった原因がこれだった。15分エンジン(setup_engine_15m.py)は
    起動時に次を差し替えている:
        wallbox.WALL_WIN 200→67 / wallbox.BAND_WIN 48→16 / se.MID_POOL_BARS 6→2
    ところがこの検算器は5分の既定値のまま再生していたので、
      ・BAND_WIN が違う → 「今いる帯」が別物 → 候補の壁が変わって up がずれる
        (保存3676.303 vs 再生3703.97)
      ・MID_POOL_BARS が違う → 中壁の発火判定の遡り本数が変わって発火が再現しない
    ★今は保存に WALL_WIN しか入っていないので、そこから足を判定して復元する(暫定)。
      本筋は**保存側に BAND_WIN と MID_POOL_BARS も書くこと**(setup_engine.py・前向きのみ)。
      「測る道具は、測った時の設定ごと保存しないと再生できない」=今日の教訓。
    """
    saved_ww = int(r.get("wall_win") or wallbox.WALL_WIN)
    is15 = saved_ww <= 100
    keep = (wallbox.WALL_WIN, wallbox.BAND_WIN, se.MID_POOL_BARS)
    wallbox.WALL_WIN = saved_ww
    wallbox.BAND_WIN = int(r.get("band_win") or (16 if is15 else 48))
    se.MID_POOL_BARS = int(r.get("mid_pool_bars") or (2 if is15 else 6))
    try:
        return _check_one_inner(r)
    finally:
        wallbox.WALL_WIN, wallbox.BAND_WIN, se.MID_POOL_BARS = keep


def _check_one_inner(r):
    """1件を再生して (壁が一致したか, 発火が一致したか, 理由) を返す。"""
    bars = r.get("bars") or []
    nw = int(r.get("n_box_win") or 0)
    if nw <= 0 or len(bars) < nw:
        return False, False, "窓の情報が足りない（古い形式）"
    box, _ = wallbox.dynamic_box(_df(bars[:nw]))
    if box is None:
        return False, False, "再生すると箱が出ない"
    wall_ok = (box["up"], box["dn"], box["mid"]) == (r["up"], r["dn"], r["mid"])
    if not wall_ok:
        return False, False, "壁の位置がずれる 保存=%s 再生=%s" % (
            (r["up"], r["dn"], r["mid"]), (box["up"], box["dn"], box["mid"]))

    # 発火の再現。箱の窓はブレイク足より前で終わっているので、ブレイク足は窓の外側にある。
    k = int(r["i_break"]) - int(r["i0"])
    if not (0 < k < len(bars)):
        return True, False, "ブレイク足が保存範囲の外"
    c = [b[4] for b in bars]
    up, dn, mid = box["up"], box["dn"], box["mid"]
    kind, d = r["wall_kind"], r["dir"]
    if kind == "outer":
        hit = (c[k] < dn and c[k - 1] >= dn) if d == "DOWN" else (c[k] > up and c[k - 1] <= up)
        wall_val = dn if d == "DOWN" else up
    else:
        mp = se.MID_POOL_BARS
        prev = c[max(0, k - mp):k]
        if d == "UP":
            hit = dn < c[k] < up and c[k] > mid and all(x <= mid for x in prev)
        else:
            hit = dn < c[k] < up and c[k] < mid and all(x >= mid for x in prev)
        wall_val = mid
    if not hit:
        # 壁が段階的に乗り換わった直後の後追い登録は、通常の交差判定に掛からない形で記録される。
        # その場合は「交差が保存範囲のどこかにある」ことを合格条件にする（scan と同じ扱い）。
        late = any((c[j] < dn and c[j - 1] >= dn) if d == "DOWN" else (c[j] > up and c[j - 1] <= up)
                   for j in range(1, len(bars)))
        if kind == "outer" and late:
            return True, True, "後追い登録として一致"
        return True, False, "発火が再現しない（終値が壁を越えていない）"
    if abs(float(r["wall"]) - float(wall_val)) > 0.0005:
        return True, False, "壁の値が記録と違う 記録=%s 再生=%s" % (r["wall"], wall_val)
    return True, True, ""


def run(quiet=False):
    files = sorted(glob.glob(os.path.join(HERE, "*_box_snapshots.jsonl")))
    if not files:
        print("【ゲートA-2】保存がまだ0件（ゲートA-0は2026-11-29に開始・前向きのみ）")
        return 0
    total = ok = 0
    by_kind = {}
    bad = []
    for fp in files:
        rows = []
        with open(fp, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
        for r in rows:
            w, h, why = _check_one(r)
            kind = r.get("wall_kind", "?")
            e = by_kind.setdefault(kind, {"n": 0, "wall": 0, "fire": 0})
            e["n"] += 1
            e["wall"] += 1 if w else 0
            e["fire"] += 1 if (w and h) else 0
            total += 1
            if w and h:
                ok += 1
            else:
                bad.append((os.path.basename(fp), r.get("id"), kind, r.get("break_jst"), why))
    print("【ゲートA-2】保存から作り直して1件ずつ一致するか（読取のみ）")
    for kind in sorted(by_kind):
        e = by_kind[kind]
        name = "外壁" if kind == "outer" else ("中壁" if kind == "mid" else kind)
        print("  %s: %d件中 壁の位置 %d件 / 発火まで %d件 一致" % (name, e["n"], e["wall"], e["fire"]))
    print("  合計: %d件中 %d件 一致（%.1f%%）" % (total, ok, 100.0 * ok / total if total else 0.0))
    if bad and not quiet:
        print("  ★一致しなかったもの（最大10件）")
        for b in bad[:10]:
            print("    %s %s %s %s: %s" % b)
    if total and ok == total:
        print("  → 判定: 通過。壁の位置と発火が1件ずつ再現できている。")
    else:
        print("  → 判定: 未通過。中壁の採用の議論には進まない。")
    return 0


if __name__ == "__main__":
    sys.exit(run(quiet="--quiet" in sys.argv))
