# -*- coding: utf-8 -*-
"""
車線3 収束ループ・エンジン（スナイパースコープの土台）。発注なし・金ゼロ・読取のみ。
  1ブレイク = 1「セットアップ記録」。チャートと同じ壁(wallbox.dynamic_box)で、
    ・外壁ブレイク(黄) / 中間ブレイク(青) を検出
    ・AURELの予測（本物率＝時間帯統計・TP推定＝溜まり幅・理由）を"先に"記録
    ・戻り目(壁リテスト)でエントリー → TP/SL/時間切れ を追跡 → R・最大含み益(MFE)・最大含み損(MAE)
    ・「抜けで即追う」変種(chase)も同じSL/TPで並走記録（会長の"種別"の材料）
    ・検証機が見ない特徴（ブレイク足の勢い/実体/反発ヒゲ/壁タッチ数/溜まりの締まり）
  台帳 setup_ledger.jsonl は追記のみ（kind=setup / kind=update）。会長の実(車線1)とは絶対に混ぜない。
  サーバ(/api/setups)が会長のカード(ledger.jsonl)と自動で紐付け＝両者の予測を1記録に収束させる。
  先読みなし: 各バーの判断はそれ以前のバーだけで壁を計算。形成中の最終バーは使わない。
"""
import os
import sys
import json
import time
import datetime as dt
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import pandas as pd
import wallbox
from wallbox import pool_width, SL_PAD_FR
import touch2sb_engine        # ★本命レシピ(素の高安箱・保ち2回・会長フィルタ)=デモ発火用の独立エンジン
# ★2026-12-11 会長GO: 足の鮮度の門。source=hist(古いキャッシュ)や遅れた足では何も記録せず、欠測として残す。
try:
    import data_fresh
    _FRESH = data_fresh.guard("reaccel_5m")
except Exception:
    _FRESH = None

API = "http://100.73.107.61:8793/api/data?n=2000"   # サーバは Tailscale IP のみ bind
TICK_API = "http://100.73.107.61:8793/api/tick"
LEDGER = os.path.join(HERE, "setup_ledger.jsonl")
T2SB_LEDGER = os.path.join(HERE, "touch2sb_ledger.jsonl")   # ★本命touch2sbの発火記録（demo_execが読んで撃つ・観測も兼ねる）
T2SB_STATE = os.path.join(HERE, "touch2sb_state.json")      # 最後に書いた確認足ts（同じ足での二重記録を防ぐ）
SPREAD_LOG = os.path.join(HERE, "spread_log.jsonl")   # 2分ごとの実測スプレッド(JST時間帯別の中央値→AI成績のコスト控除に使う)
# ★ゲートA-0（2026-11-29 会長GO）: 発火した瞬間の「入力そのもの」を凍結する追記専用の記録。
#   中壁が往復した原因は成績ではなく、測り直すと壁の位置と発火がずれること。wallbox.dynamic_box は
#   渡した窓だけで決まる純粋な計算なので、ずれの源は「どの窓を渡したか」＝足の中身と走査の開始位置だけ。
#   足は後から取り直すと変わる（11-01〜11-11の時刻ずれバグが実例）ので、その場で保存しておけば
#   定義を作り直さずに1件ずつの再生ができる。前向きのみ（過去は復元できない）。
#   ファイル名は台帳から作る。15分車線は se.LEDGER を差し替えて sync_once を呼ぶので、
#   固定名にすると5分と15分の発火が同じファイルに混ざり、連番IDまで衝突する。
def _box_snaps_path():
    return os.path.splitext(LEDGER)[0] + "_box_snapshots.jsonl"
DAMASHI_FILE = os.path.join(HERE, "damashi_hour_jst.json")
INTERVAL = 15           # ★2026-10-22 会長GO: 再加速(肥料)を紙に近づけるため2分→15秒(sync_once実測0.51s=激軽)。setup_ledger/reaccelが15秒更新=fertが鮮度内で掴む
RETRACE_BARS = 12       # 戻り目を待つ本数（1時間）
MAX_HOLD = 288          # 最長保有（24h）
MID_POOL_BARS = 6       # 中間ブレイク認定: 直前この本数の終値が全て反対側（溜まりがあった）
COOLDOWN = 3
LATE_LOOKBACK = 24      # 壁の乗り換え後に価格が既に外だった時、何本前までブレイク足を遡って探すか
REACCEL_BARS = 12       # 再加速変種: 壁リテスト後、直前足の安値割れ(買いは高値超え)を待つ最大本数（1時間）
REACCEL_PAD = 0.2       # 再加速変種: SL＝リテスト区間の極値の外側にこのpt
MIN_TP_W = 1.0          # ★2026-10-24 会長GO: 最小利幅(建値↔TP・ドル)。これ未満のTPは紙でも「invalid(利幅が薄すぎ)」=勝ちに数えない。
                        #   根拠=肥料デモ初日(10-23) S-0332: 紙の利幅0.22 < デモ実スプレッド0.42 → 紙TP/実SL。デモ実スプレッド(≈0.4)の2.5倍・リアル実測中央値0.16の6倍を事前固定。
FEED_TOL = 0.1          # ★2026-10-24 会長GO: 紙の決着を保守側に寄せる足違い許容(ドル)。SLは手前0.1で触れたら損切り扱い・TPは0.1先まで届いて初めて利確扱い。
                        #   根拠=10-23 S-0329(紙の安値がSLの0.04上で生還→デモはSL)・S-0332(同0.07)=コックピット(リアル足)とデモ足の差0.05〜0.1でTP/SLが逆転。同足SL/TP同時はSL優先(従来通り)。
TRIG_SPREAD = 0.22      # ★2026-10-26 会長GO(本筋=紙を実射に寄せる): 買いの逆指値はASKで発動する。紙はbid足なので
                        #   買いトリガー判定を「高値＋スプレッド ≥ トリガー」にする(売りは bid 発動=従来通り)。値=実口座スプレッド実測
                        #   (spread_log 40,977点: 中央値0.16・p90/最大0.22)の上端0.22を事前固定。根拠=10-26 S-0344: 18:15足のbid高値4016.70は
                        #   トリガー4016.89未満だが ask が届いてデモ約定→SL(-1R)、紙は18:25に低く入りSLも低く生還=紙が甘かった。
                        #   建値は従来どおりトリガー価格(=ask約定値・損益はbid基準で整合)。残る近似: 売りのSL/TPはask決着だがFEED_TOL=0.1のまま。
MIN_SL_W = 3.0          # AI最小SL幅(建値↔SL・ドル)。極小SLがR分散の主因(S-0051 SL0.09→net-5.76 / S-0105 SL1.34→+11R)＝当たりくじ化。会長委任で3.0固定(2026-09-30・会長の型の最小実SL2.72に整合)。同期間再シミュ: sd2.58→1.88・標準誤差0.39→0.29・DD-11.6→-6.9、平均Rは+0.36→+0.30でほぼ不変。TPは据え置き、SLだけ外側へ広げる。


def _load_damashi():
    try:
        with open(DAMASHI_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _fetch_tick():
    """現在ティック(bid/ask/spread_pt)。取れなければ None（成績のコスト控除は仮値にフォールバック）。"""
    try:
        with urllib.request.urlopen(TICK_API, timeout=10) as r:
            d = json.loads(r.read().decode("utf-8"))
        t = d.get("tick") or {}
        if t.get("spread_pt") is None:
            return None
        return t
    except Exception:
        return None


def _log_spread(tick):
    """実測スプレッドを1行追記（ts, JST時, spread_pt）。会長の『スプレッドも合わせる』(2026-09-25)のための素材。"""
    if not tick:
        return
    try:
        now = dt.datetime.now(dt.timezone.utc)
        jh = (now.hour + 9) % 24
        with open(SPREAD_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": int(now.timestamp()), "jst_hour": jh,
                                "spread_pt": float(tick["spread_pt"]), "bid": tick.get("bid")}) + "\n")
    except Exception:
        pass


def _fetch_bars(n_bars=None):
    url = API if not n_bars else API.split("?")[0] + "?n=%d" % int(n_bars)
    with urllib.request.urlopen(url, timeout=25) as r:
        d = json.loads(r.read().decode("utf-8"))
    if _FRESH is not None and not _FRESH.check(d):
        return None                       # 古い足＝このサイクルは何も記録しない（欠測は data_gap_log.jsonl）
    bars = d.get("bars", [])
    if len(bars) < 2:
        return None
    bars = bars[:-1]                      # 形成中の最終バーは使わない（判断が揺れないように）
    df = pd.DataFrame(bars)
    df["dt"] = pd.to_datetime(df["time"], unit="s", utc=True)
    return df.set_index("dt")[["open", "high", "low", "close"]]


def _zone(jh):
    return "本物帯" if 7 <= jh < 12 else ("ダマシ巣" if 0 <= jh < 5 else "中立")


def _features(o, h, l, c, i, wall, pool, direction):
    """ブレイク足 i の客観特徴（検証機が記録しない質・文脈）。"""
    n0 = max(0, i - 100)
    trs = [h[k] - l[k] for k in range(max(1, i - 14), i)]
    atr = float(np.mean(trs)) if trs else 0.0
    rng = h[i] - l[i]; body = abs(c[i] - o[i])
    body_ratio = round(body / rng, 3) if rng > 0 else 0.0
    mom = round((c[i] - c[max(0, i - 20)]) / c[i] * 100, 3) if i >= 20 else 0.0
    tol = max(0.1 * pool, 0.3)
    if direction == "DOWN":
        touches = int(sum(1 for k in range(n0, i) if abs(l[k] - wall) <= tol))
    else:
        touches = int(sum(1 for k in range(n0, i) if abs(h[k] - wall) <= tol))
    s0 = max(0, i - 30)
    tight = round(float(np.std(c[s0:i])) / c[i] * 100, 3) if i > s0 else 0.0
    # 抜けた深さ（終値が壁からどれだけ外か、溜まり幅比）
    depth = round(abs(c[i] - wall) / pool, 3) if pool > 0 else 0.0
    return {
        "break_str_atr": round(rng / atr, 2) if atr > 0 else 0.0,
        "break_body_ratio": body_ratio,
        "break_depth_pool": depth,
        "momentum20_pct": mom,
        "wall_touches": touches,
        "tightness_pct": tight,
        "atr14": round(atr, 3),
    }


def _simulate(o, h, l, c, ie, side, entry, sl, tp, n):
    """ie から前進。TP/SL/TIME。MFE/MAE(R)も。未決着なら status=open。"""
    risk = abs(entry - sl)
    k_end = min(ie + MAX_HOLD, n - 1)
    mfe = mae = 0.0
    exit_px = reason = None; exit_k = None
    for k in range(ie, k_end + 1):
        if side == "SELL":
            fav = (entry - l[k]) / risk; adv = (h[k] - entry) / risk
        else:
            fav = (h[k] - entry) / risk; adv = (entry - l[k]) / risk
        mfe = max(mfe, fav); mae = max(mae, adv)
        # ★保守側の決着(2026-10-24 会長GO): SLは FEED_TOL 手前で触れたら損切り・TPは FEED_TOL 先まで届いて利確。同足両方ならSL優先(従来通り)。
        if side == "SELL":
            if h[k] >= sl - FEED_TOL: exit_px, reason, exit_k = sl, "SL", k; break
            if l[k] <= tp - FEED_TOL: exit_px, reason, exit_k = tp, "TP", k; break
        else:
            if l[k] <= sl + FEED_TOL: exit_px, reason, exit_k = sl, "SL", k; break
            if h[k] >= tp + FEED_TOL: exit_px, reason, exit_k = tp, "TP", k; break
    if exit_px is None:
        if ie + MAX_HOLD <= n - 1:
            exit_k = k_end; exit_px = c[k_end]; reason = "TIME"
        else:
            return {"status": "open", "mfe_R": round(mfe, 2), "mae_R": round(mae, 2),
                    "hold_bars": (n - 1) - ie}
    pnl = (exit_px - entry) if side == "BUY" else (entry - exit_px)
    return {"status": "closed", "exit": round(float(exit_px), 3), "exit_reason": reason,
            "exit_k": exit_k, "R": round(pnl / risk, 3),
            "mfe_R": round(mfe, 2), "mae_R": round(mae, 2), "hold_bars": exit_k - ie}


def _ts(idx, k):
    return int(pd.Timestamp(idx[k]).timestamp())


def _jst(idx, k):
    return pd.Timestamp(idx[k]).tz_convert("Asia/Tokyo").strftime("%Y-%m-%d %H:%M")


def _reaccel_from(o, h, l, c, idx, ib, side, wall, sl_base, tp, n):
    """再加速変種（会長の入り方・2026-09-28 T-0008/0009/0010 の3本同型・会長GO 2026-09-29）。
       ブレイク足 ib → 壁リテスト(RETRACE_BARS内・戻り目と同じ検知) → その後 REACCEL_BARS 内で
       「直前足の安値割れ(買いは高値超え)」＝逆指値約定。建値＝直前足の安値(高値)。
       SL ＝ max(既存レーンのSL, リテスト区間の極値＋REACCEL_PAD)（構造の外・既存より内側には置かない）
       TP ＝ 既存レーンと同じ（溜まり幅1個）。→ 入り方だけを変えて比較する。
       崩壊: リテスト中に終値が既存SLの外側＝ブレイク失敗(invalid)。トリガー不発＝no_trigger。"""
    sell = (side == "SELL")
    # リテスト＝壁「付近」まで戻る（会長の眼: T-0008 は機械壁の2.8下で折り返し）。許容＝_features の壁タッチと同じ max(0.1*溜まり, 0.3)
    pool = abs(float(tp) - float(wall))
    tol = max(0.1 * pool, 0.3)
    j = None
    j_last = min(ib + RETRACE_BARS, n - 1)
    for k in range(ib + 1, j_last + 1):
        if (sell and h[k] >= wall - tol) or ((not sell) and l[k] <= wall + tol):
            j = k; break
    if j is None:
        return {"status": "waiting" if ib + RETRACE_BARS > n - 1 else "no_retest"}
    out = {"retest_time": _ts(idx, j), "retest_jst": _jst(idx, j), "retest_tol": round(tol, 2)}
    ext = h[j] if sell else l[j]
    k_last = min(j + REACCEL_BARS, n - 1)
    for k in range(j + 1, k_last + 1):
        trig = l[k - 1] if sell else h[k - 1]
        # ★2026-10-26: 買いは ask(=bid+TRIG_SPREAD) がトリガーに届けば約定扱い。売りは bid 発動なので従来どおり。
        fired = (sell and l[k] < trig) or ((not sell) and h[k] + TRIG_SPREAD > trig)
        # ★2026-12-18 会長GO「直す」: 崩壊(終値が構造の外)の判定を、トリガーが発動しなかった足にだけ適用する。
        #   理由＝逆指値は足の途中で発動し、終値は足が閉じるまで分からない。前の順番では「同じ足で
        #   発動と崩壊が両方起きた本」を撃たなかったことにしていた＝紙が負けを記帳し損ねる向きの誤差。
        #   実測(2026-12-18 ticket_replay_audit): 25日の窓で2本(S-0739/S-0775)・どちらも -1.00R の負け。
        #   前向きのみ（確定済みの記録は REACCEL_DONE で触らない）。撃ち方・建値・SL・TPは1つも変えていない。
        if (not fired) and ((sell and c[k] >= sl_base) or ((not sell) and c[k] <= sl_base)):
            out["status"] = "invalid"; out["why"] = "リテスト中に終値が構造の外"
            return out
        if fired:
            if (sell and c[k] >= sl_base) or ((not sell) and c[k] <= sl_base):
                out["same_bar_order"] = True     # 発動と崩壊が同じ足＝前の版なら撃たなかった事にしていた本
            entry = float(trig)
            sl = max(sl_base, ext + REACCEL_PAD) if sell else min(sl_base, ext - REACCEL_PAD)
            sl = max(sl, entry + MIN_SL_W) if sell else min(sl, entry - MIN_SL_W)   # 最小SL幅フロア(会長委任 2026-09-30・建値基準)
            out.update({"entry": round(entry, 3), "entry_time": _ts(idx, k), "entry_jst": _jst(idx, k),
                        "sl": round(float(sl), 3), "tp": round(float(tp), 3), "swing": round(float(ext), 3),
                        "wait_bars": k - j})
            ok = (sl > entry > tp) if sell else (tp > entry > sl)
            if not ok:
                out["status"] = "invalid"; out["why"] = "建値がSL/TPの外"
                return out
            if abs(float(tp) - entry) < MIN_TP_W:     # ★2026-10-24: 利幅がスプレッド未満のTPは勝ちに数えない(invalid)
                out["status"] = "invalid"; out["why"] = "利幅が薄すぎ(<%.1f)" % MIN_TP_W
                return out
            r = _simulate(o, h, l, c, k, side, entry, sl, tp, n)
            out.update({"status": r["status"], "mfe_R": r["mfe_R"], "mae_R": r["mae_R"], "hold_bars": r["hold_bars"]})
            if r["status"] == "closed":
                out.update({"exit": r["exit"], "exit_reason": r["exit_reason"], "R": r["R"],
                            "exit_time": _ts(idx, r["exit_k"])})
            return out
        ext = max(ext, h[k]) if sell else min(ext, l[k])
    out["status"] = "waiting" if j + REACCEL_BARS > n - 1 else "no_trigger"
    return out


# ── touch2 変種（会長の本命・2026-10-21 会長GO②）────────────────────────────────
# touch_test(保ち2回・TP手前0.85・SL内側)＝金/US100の時代別検証で唯一の本物(+0.18R/Sharpe1.0)。
# 入り: ブレイク足 ib → RETRACE_BARS内に壁へ戻り「保ちタッチ」をN回確認 → 次足始値で成行。
#   保ちタッチ(SELL=壁が天井): 陽線 かつ 高値が壁近く(wall-band)まで戻り 終値は壁を抜けない(<=wall+btol)。
#   床崩壊(invalid): 確定足終値が wall+btol を超える(SELLは上抜け/BUYは下抜け)。
# 出口: TP=壁∓pool*TP_T2(手前0.85)・SL=壁±pool*SL_T2(内側0.33)。★measured move(まるごと)を使わない=勝つ出口。
TOUCH2_N = 2          # 保ちタッチ要求数
TP_T2 = 0.85          # TP=全幅手前
SL_T2 = 0.33          # SL=壁内側
BAND_FR = 0.08        # 壁タッチ許容(全幅比)
BTOL_FR = 0.15        # 床崩壊閾(全幅比)
TOUCH2_WIDTH_MIN = 10 # 箱が狭い日は見送り(本物帯フィルタ=touch_test再現)


def _touch2_from(o, h, l, c, idx, ib, side, wall, width, n):
    # ★width=箱の全幅(up-dn)。TP/SLは「次の壁(pool)」でなく「全幅」基準=touch_test再現(2026-10-21②修正)。
    sell = (side == "SELL")
    if width < TOUCH2_WIDTH_MIN:
        return {"status": "skip", "why": "箱が狭い(width<%d)" % TOUCH2_WIDTH_MIN}
    band = width * BAND_FR; btol = width * BTOL_FR
    tp = (wall - TP_T2 * width) if sell else (wall + TP_T2 * width)
    sl = (wall + SL_T2 * width) if sell else (wall - SL_T2 * width)
    touches = 0; enter_i = None
    k_last = min(ib + RETRACE_BARS, n - 2)
    for k in range(ib + 1, k_last + 1):
        if sell:
            if c[k] > wall + btol:
                return {"status": "invalid", "why": "床崩壊(上抜け)"}
            if c[k] > o[k] and h[k] >= wall - band and c[k] <= wall + btol:
                touches += 1
        else:
            if c[k] < wall - btol:
                return {"status": "invalid", "why": "床崩壊(下抜け)"}
            if c[k] < o[k] and l[k] <= wall + band and c[k] >= wall - btol:
                touches += 1
        if touches >= TOUCH2_N:
            enter_i = k; break
    if enter_i is None:
        return {"status": "waiting" if ib + RETRACE_BARS > n - 1 else "no_retest"}
    ie = enter_i + 1
    if ie > n - 1:
        return {"status": "waiting"}
    entry = float(o[ie])
    sl = max(sl, entry + MIN_SL_W) if sell else min(sl, entry - MIN_SL_W)   # 最小SL幅フロア(建値基準)
    ok = (sl > entry > tp) if sell else (tp > entry > sl)
    if not ok:
        return {"status": "invalid", "why": "建値がSL/TPの外"}
    if abs(float(tp) - entry) < MIN_TP_W:         # ★2026-10-24: 利幅がスプレッド未満のTPは勝ちに数えない(invalid)
        return {"status": "invalid", "why": "利幅が薄すぎ(<%.1f)" % MIN_TP_W}
    out = {"retest_time": _ts(idx, enter_i), "retest_jst": _jst(idx, enter_i),
           "entry": round(entry, 3), "entry_time": _ts(idx, ie), "entry_jst": _jst(idx, ie),
           "sl": round(float(sl), 3), "tp": round(float(tp), 3), "touches": TOUCH2_N}
    r = _simulate(o, h, l, c, ie, side, entry, sl, tp, n)
    out.update({"status": r["status"], "mfe_R": r["mfe_R"], "mae_R": r["mae_R"], "hold_bars": r["hold_bars"]})
    if r["status"] == "closed":
        out.update({"exit": r["exit"], "exit_reason": r["exit_reason"], "R": r["R"], "exit_time": _ts(idx, r["exit_k"])})
    return out


def _box_snapshot(m5, i_box, i_break, start_t):
    """ゲートA-0: 再生に必要な最小の入力を固めて返す（読取のみ・副作用なし）。
       dynamic_box は渡した窓の高安終値しか見ない純粋な計算なので、壁の位置の再現に要るのは
       (1) 窓の足そのもの (2) 箱を計算した足の位置 (3) 走査の開始位置 の3つ。
       ただし**発火**の再現にはブレイク足とその1本前の終値も要る。箱の窓はブレイク足より前で
       終わっている（後読み防止）ので、窓だけ保存すると発火を検算できない。だから保存する範囲は
       「箱の窓の先頭 〜 ブレイク足」まで伸ばし、どこまでが箱の窓かを n_box_win で持たせる。
       寄り値も入れる（特徴量と約定判定が使う）。"""
    i0 = max(0, i_box - wallbox.WALL_WIN)
    iend = max(i_box, i_break)
    sl = m5.iloc[i0:iend + 1]
    o_ = sl["open"].to_numpy(); h_ = sl["high"].to_numpy()
    l_ = sl["low"].to_numpy();  c_ = sl["close"].to_numpy()
    bars = []
    for j, t in enumerate(sl.index):
        bars.append([int(pd.Timestamp(t).timestamp()), round(float(o_[j]), 3),
                     round(float(h_[j]), 3), round(float(l_[j]), 3), round(float(c_[j]), 3)])
    return {
        "wall_win": int(wallbox.WALL_WIN),
        "scan_start_t": int(start_t) if start_t is not None else None,
        "i0": int(i0), "i_box": int(i_box), "i_break": int(i_break),
        "n_box_win": int(i_box - i0),          # bars[:n_box_win] が箱を作った窓
        "box_bar_t": int(pd.Timestamp(m5.index[i_box]).timestamp()),
        "break_bar_t": int(pd.Timestamp(m5.index[i_break]).timestamp()),
        "win_first_t": bars[0][0] if bars else None,
        "win_last_t": bars[-1][0] if bars else None,
        "n_win": len(bars),
        "bars": bars,
    }


def scan(m5, dm, start_t=None):
    """過去→現在へ一方向に走査し、セットアップ記録の列を返す（先読みなし・確定的）。
       start_t: この epoch 以降のバーから走査を始める（台帳の続きから＝窓のズレで過去が湧かない）。"""
    o = m5["open"].to_numpy(); h = m5["high"].to_numpy()
    l = m5["low"].to_numpy();  c = m5["close"].to_numpy()
    idx = m5.index; n = len(c)
    out = []
    i = wallbox.WALL_WIN
    if start_t is not None:
        i0 = int(idx.searchsorted(pd.Timestamp(start_t, unit="s", tz="UTC")))
        i = max(i, i0)
    cooldown_until = -1
    emitted = []             # (壁価格, 方向, ブレイク足) 同じ壁・同じ足を二度登録しない
    while i < n:
        if i <= cooldown_until:
            i += 1; continue
        win = m5.iloc[max(0, i - wallbox.WALL_WIN):i]          # バー i より前だけ
        box, _ = wallbox.dynamic_box(win)
        if box is None:
            i += 1; continue
        up, dn, mid = box["up"], box["dn"], box["mid"]
        ev = None
        if c[i] < dn and c[i - 1] >= dn:
            ev = ("DOWN", "outer", dn)
        elif c[i] > up and c[i - 1] <= up:
            ev = ("UP", "outer", up)
        elif dn < c[i] < up and i >= MID_POOL_BARS:
            prev = c[i - MID_POOL_BARS:i]
            if c[i] > mid and np.all(prev <= mid):
                ev = ("UP", "mid", mid)
            elif c[i] < mid and np.all(prev >= mid):
                ev = ("DOWN", "mid", mid)
        i_break = i
        if ev is None and (c[i] < dn or c[i] > up):
            # 壁が段階的に乗り換わった直後（箱の再アンカー時点で価格が既に外）は、通常の交差判定に掛からない。
            # 直近RETRACE_BARS本内にその壁の交差があれば、その足をブレイク足として後追い登録する（会長の見え方に合わせる）。
            d2 = "DOWN" if c[i] < dn else "UP"; w2 = dn if d2 == "DOWN" else up
            tol = max(1.0, 0.25 * (up - dn))
            dup = any(e[1] == d2 and abs(e[0] - w2) <= tol for e in emitted)
            if not dup:
                for jj in range(i, max(i - LATE_LOOKBACK, 1) - 1, -1):
                    if d2 == "DOWN" and c[jj] < w2 and c[jj - 1] >= w2:
                        ev = (d2, "outer", w2); i_break = jj; break
                    if d2 == "UP" and c[jj] > w2 and c[jj - 1] <= w2:
                        ev = (d2, "outer", w2); i_break = jj; break
                if ev is not None and any(e[2] == i_break for e in emitted):
                    ev = None                          # 同じブレイク足からの二重登録は避ける
        if ev is None:
            i += 1; continue
        direction, kind, wall = ev
        emitted.append((float(wall), direction, i_break))
        i_box = i                                     # 箱を計算した足＝経路依存の源。i はこの後ブレイク足に移る
        i = i_break                                   # 以降の特徴・戻り目探索はブレイク足基準
        if kind == "outer":
            pool = pool_width(dn, mid, up, direction)
        else:
            pool = (up - mid) if direction == "UP" else (mid - dn)   # 中間抜け＝反対側の溜まり(外壁まで)
        if pool <= 0:
            i += 1; continue
        side = "SELL" if direction == "DOWN" else "BUY"
        if direction == "DOWN":
            sl = wall + pool * SL_PAD_FR; tp = wall - pool
            sl = max(sl, wall + MIN_SL_W)          # 最小SL幅フロア(会長委任 2026-09-30): 極小SLの分散源を断つ・TPは据え置き
        else:
            sl = wall - pool * SL_PAD_FR; tp = wall + pool
            sl = min(sl, wall - MIN_SL_W)          # 同上（買いはSLを下へ広げる）
        bt = int(pd.Timestamp(idx[i]).timestamp())
        jst = pd.Timestamp(idx[i]).tz_convert("Asia/Tokyo")
        jh = int(jst.hour)
        hrec = (dm.get("hours") or {}).get(str(jh)) if dm else None
        real_rate = hrec["tp_rate"] if hrec else dm.get("base_tp_rate") if dm else None
        feats = _features(o, h, l, c, i, wall, pool, direction)
        s = {
            "break_time": bt, "break_jst": jst.strftime("%Y-%m-%d %H:%M"),
            "dir": direction, "side": side, "wall_kind": kind,
            "wall": round(float(wall), 3), "pool": round(float(pool), 3),
            "up": round(float(up), 3), "dn": round(float(dn), 3), "mid": round(float(mid), 3),
            "sl": round(float(sl), 3), "tp": round(float(tp), 3),
            "jst_hour": jh, "zone": _zone(jh),
            "pred": {  # ★AURELの事前予測（結果を見る前に固定）
                "p_real": real_rate, "p_source": "時間帯統計(機械n=6108)",
                "tp_est": round(float(tp), 3), "tp_rule": "溜まり幅1個(壁↔中間)",
                "reason": "%s %sブレイク JST%d時(%s) 本物率%s%% 溜まり%.1f 壁タッチ%d 抜け%.2f" % (
                    "下" if direction == "DOWN" else "上", "外壁" if kind == "outer" else "中間",
                    jh, _zone(jh), ("%.0f" % real_rate) if real_rate is not None else "?",
                    pool, feats["wall_touches"], feats["break_depth_pool"]),
            },
            "features": feats,
            "status": "waiting", "entry_mode": "retest",
        }
        # ゲートA-0: 台帳には入れず、新規採録のときだけ別ファイルへ逃がす（台帳の型は変えない）
        try:
            s["_snap"] = _box_snapshot(m5, i_box, i_break, start_t)
        except Exception as e:
            sys.stderr.write("snap build err: %s\n" % e)
        # 追いかけ変種（抜けた足の終値で即エントリー）
        ch_entry = float(c[i])
        ok_ch = (sl > ch_entry > tp) if side == "SELL" else (tp > ch_entry > sl)
        if ok_ch and i + 1 <= n - 1:
            r = _simulate(o, h, l, c, i + 1, side, ch_entry, sl, tp, n)
            s["chase"] = {"entry": round(ch_entry, 3), "status": r["status"],
                          "exit_reason": r.get("exit_reason"), "R": r.get("R"),
                          "mfe_R": r["mfe_R"], "mae_R": r["mae_R"]}
        else:
            s["chase"] = {"entry": round(ch_entry, 3), "status": "invalid"}
        # 再加速変種（会長型・第3レーン）。以後の前進は _advance_reaccel が記録済みの壁/SL/TPだけで行う（凍結）
        s["reaccel"] = _reaccel_from(o, h, l, c, idx, i, side, wall, sl, tp, n)
        # touch2 変種（会長の本命・2026-10-21②）=保ち2回確認×TP手前0.85×SL内側。outerのみ意味を持つ(検証済)。
        s["touch2"] = _touch2_from(o, h, l, c, idx, i, side, wall, float(up - dn), n)

        # 戻り目（壁リテスト）待ち
        j_enter = None
        j_last = min(i + RETRACE_BARS, n - 1)
        for j in range(i + 1, j_last + 1):
            if direction == "DOWN" and h[j] >= wall:
                j_enter = j; break
            if direction == "UP" and l[j] <= wall:
                j_enter = j; break
        exit_k = None
        if j_enter is None:
            s["status"] = "waiting" if (i + RETRACE_BARS > n - 1) else "no_retest"
        else:
            ie = j_enter + 1
            if ie > n - 1:
                s["status"] = "waiting"
            else:
                entry = float(o[ie])
                ok = (sl > entry > tp) if side == "SELL" else (tp > entry > sl)
                # エントリー足の反発ヒゲ（壁での拒否の強さ）
                rng = h[ie] - l[ie]
                wick = (h[ie] - max(o[ie], c[ie])) if side == "SELL" else (min(o[ie], c[ie]) - l[ie])
                s["features"]["reject_wick_ratio"] = round(wick / rng, 3) if rng > 0 else 0.0
                s["entry"] = round(entry, 3)
                s["entry_time"] = int(pd.Timestamp(idx[ie]).timestamp())
                s["entry_jst"] = pd.Timestamp(idx[ie]).tz_convert("Asia/Tokyo").strftime("%Y-%m-%d %H:%M")
                if not ok:
                    s["status"] = "invalid"      # 戻りが深すぎ＝ブレイク失敗（入る前にダマシ確定）
                else:
                    r = _simulate(o, h, l, c, ie, side, entry, sl, tp, n)
                    s["status"] = r["status"]
                    s["mfe_R"] = r["mfe_R"]; s["mae_R"] = r["mae_R"]; s["hold_bars"] = r["hold_bars"]
                    if r["status"] == "closed":
                        exit_k = r["exit_k"]
                        s["exit"] = r["exit"]; s["exit_reason"] = r["exit_reason"]; s["R"] = r["R"]
                        s["exit_time"] = int(pd.Timestamp(idx[exit_k]).timestamp())
                        s["outcome"] = "本物" if r["exit_reason"] == "TP" else (
                            "ダマシ" if r["exit_reason"] == "SL" else "時間切れ")
        out.append(s)
        if s["status"] == "open":
            break                                   # 建玉中は次を探さない（1建玉）
        if s["status"] == "closed":
            i = exit_k + 1
        elif s["status"] == "waiting":
            i += 1
        else:
            cooldown_until = i + COOLDOWN; i += 1
    return out


def _key(s):
    return "%d|%s|%s" % (int(s["break_time"]), s["dir"], s["wall_kind"])


def load_state():
    """台帳を統合（setup + update）。key→record。"""
    recs, by_key, maxn = {}, {}, 0
    if os.path.exists(LEDGER):
        for line in open(LEDGER, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("kind") == "setup":
                recs[r["id"]] = r
                by_key[_key(r)] = r["id"]
                try:
                    maxn = max(maxn, int(r["id"].split("-")[1]))
                except Exception:
                    pass
            elif r.get("kind") == "update":
                t = recs.get(r.get("target"))
                if t:
                    for k, v in r.items():
                        if k not in ("kind", "target", "logged_at"):
                            t[k] = v
    return recs, by_key, maxn


UPDATE_FIELDS = ("status", "entry", "entry_time", "entry_jst", "exit", "exit_time", "exit_reason",
                 "R", "mfe_R", "mae_R", "hold_bars", "outcome", "chase", "features", "spread_pt")


def _advance_open(recs, m5, f, now):
    """建玉中(open)の記録は「記録済みの建値/SL/TP」だけで前進させる（壁の再計算に左右されない）。
       2026-09-25 S-0086 が2分ごとに open↔no_retest を往復した対策: dynamic_box は走査開始位置で壁が変わる(経路依存)ため、
       再走査で同じブレイクの壁がずれ、既に持っている紙建玉が消えたり戻ったりしていた。建玉は一度持ったら凍結。"""
    o = m5["open"].to_numpy(); h = m5["high"].to_numpy()
    l = m5["low"].to_numpy();  c = m5["close"].to_numpy()
    idx = m5.index; n = len(m5)
    t_of = {int(pd.Timestamp(idx[k]).timestamp()): k for k in range(n)}
    updated = 0
    for r in recs.values():
        if r.get("status") != "open" or not r.get("entry_time") or r.get("entry") is None:
            continue
        ie = t_of.get(int(r["entry_time"]))
        if ie is None:
            continue
        res = _simulate(o, h, l, c, ie, r["side"], float(r["entry"]), float(r["sl"]), float(r["tp"]), n)
        upd = {"kind": "update", "target": r["id"], "logged_at": now, "frozen": True}
        if res["status"] == "closed":
            exit_k = res["exit_k"]
            upd.update({"status": "closed", "exit": res["exit"], "exit_reason": res["exit_reason"], "R": res["R"],
                        "mfe_R": res["mfe_R"], "mae_R": res["mae_R"], "hold_bars": res["hold_bars"],
                        "exit_time": int(pd.Timestamp(idx[exit_k]).timestamp()),
                        "outcome": "本物" if res["exit_reason"] == "TP" else ("ダマシ" if res["exit_reason"] == "SL" else "時間切れ")})
        elif (res["mfe_R"], res["mae_R"]) != (r.get("mfe_R"), r.get("mae_R")):
            upd.update({"mfe_R": res["mfe_R"], "mae_R": res["mae_R"], "hold_bars": res["hold_bars"]})
        else:
            continue
        f.write(json.dumps(upd, ensure_ascii=False) + "\n")
        r.update(upd); updated += 1
    return updated


def _advance_chase(recs, m5, f, now):
    """chase変種(抜けで即追う)が open のまま凍結された記録を、記録済みの建値/SL/TP だけで前進させる。
       戻り目待ちが no_retest / invalid で終わっても、chase は独立に自分の TP/SL/TIME まで走る。
       2026-09-28 S-0093/S-0094 が no_retest 確定後に chase を部分値(open)で凍結していた対策。"""
    o = m5["open"].to_numpy(); h = m5["high"].to_numpy()
    l = m5["low"].to_numpy();  c = m5["close"].to_numpy()
    idx = m5.index; n = len(m5)
    t_of = {int(pd.Timestamp(idx[k]).timestamp()): k for k in range(n)}
    updated = 0
    for r in recs.values():
        ch = r.get("chase")
        if not isinstance(ch, dict) or ch.get("status") != "open":
            continue
        ib = t_of.get(int(r["break_time"]))
        if ib is None or ib + 1 > n - 1:
            continue                          # 窓外/直近すぎ＝次サイクルで前進
        res = _simulate(o, h, l, c, ib + 1, r["side"], float(ch["entry"]),
                        float(r["sl"]), float(r["tp"]), n)
        new_ch = {"entry": ch["entry"], "status": res["status"],
                  "exit_reason": res.get("exit_reason"), "R": res.get("R"),
                  "mfe_R": res["mfe_R"], "mae_R": res["mae_R"]}
        if new_ch == ch:
            continue
        upd = {"kind": "update", "target": r["id"], "logged_at": now,
               "chase": new_ch, "chase_frozen": True}
        f.write(json.dumps(upd, ensure_ascii=False) + "\n")
        r.update(upd); updated += 1
    return updated


def _advance_waiting(recs, m5, f, now):
    """戻り目待ち(waiting)の記録を、記録済みの壁/SL/TP だけで決着させる（scan の戻り目ロジックと同一・凍結）。
       2026-09-29 S-0104 対策: dynamic_box は走査開始位置で壁が変わる(経路依存)ため、再走査で同じブレイクが別キーになり、
       waiting の記録が永久に更新されなかった。open になれば以後は _advance_open が前進させる。"""
    o = m5["open"].to_numpy(); h = m5["high"].to_numpy()
    l = m5["low"].to_numpy();  c = m5["close"].to_numpy()
    idx = m5.index; n = len(m5)
    t_of = {_ts(idx, k): k for k in range(n)}
    updated = 0
    for r in recs.values():
        if r.get("status") != "waiting":
            continue
        ib = t_of.get(int(r["break_time"]))
        if ib is None:
            continue
        side = r["side"]; wall = float(r["wall"]); sl = float(r["sl"]); tp = float(r["tp"])
        j_enter = None
        j_last = min(ib + RETRACE_BARS, n - 1)
        for j in range(ib + 1, j_last + 1):
            if (side == "SELL" and h[j] >= wall) or (side == "BUY" and l[j] <= wall):
                j_enter = j; break
        upd = {"kind": "update", "target": r["id"], "logged_at": now, "waiting_resolved": True}
        if j_enter is None:
            if ib + RETRACE_BARS > n - 1:
                continue                                  # まだ窓の中
            upd["status"] = "no_retest"
        else:
            ie = j_enter + 1
            if ie > n - 1:
                continue
            entry = float(o[ie])
            ok = (sl > entry > tp) if side == "SELL" else (tp > entry > sl)
            upd.update({"entry": round(entry, 3), "entry_time": _ts(idx, ie), "entry_jst": _jst(idx, ie)})
            if not ok:
                upd["status"] = "invalid"
            else:
                res = _simulate(o, h, l, c, ie, side, entry, sl, tp, n)
                upd.update({"status": res["status"], "mfe_R": res["mfe_R"], "mae_R": res["mae_R"], "hold_bars": res["hold_bars"]})
                if res["status"] == "closed":
                    upd.update({"exit": res["exit"], "exit_reason": res["exit_reason"], "R": res["R"],
                                "exit_time": _ts(idx, res["exit_k"]),
                                "outcome": "本物" if res["exit_reason"] == "TP" else ("ダマシ" if res["exit_reason"] == "SL" else "時間切れ")})
        f.write(json.dumps(upd, ensure_ascii=False) + "\n")
        r.update(upd); updated += 1
    return updated


REACCEL_DONE = ("closed", "invalid", "no_retest", "no_trigger")


def _advance_reaccel(recs, m5, f, now):
    """再加速変種を、記録済みの壁/SL/TP だけで前進させる（凍結・壁の再計算に左右されない）。
       reaccel が無い記録（2026-09-29 以前の分）はここで初めて計算＝バックフィル。
       open は記録済みの建値/SLで前進、waiting/未計算はブレイク足から再評価。"""
    o = m5["open"].to_numpy(); h = m5["high"].to_numpy()
    l = m5["low"].to_numpy();  c = m5["close"].to_numpy()
    idx = m5.index; n = len(m5)
    t_of = {_ts(idx, k): k for k in range(n)}
    updated = 0
    for r in recs.values():
        ra = r.get("reaccel") if isinstance(r.get("reaccel"), dict) else None
        st = ra.get("status") if ra else None
        if st in REACCEL_DONE:
            continue
        ib = t_of.get(int(r["break_time"]))
        if ib is None or ib + 1 > n - 1:
            continue
        if st == "open" and ra.get("entry_time") is not None:
            ie = t_of.get(int(ra["entry_time"]))
            if ie is None:
                continue
            res = _simulate(o, h, l, c, ie, r["side"], float(ra["entry"]), float(ra["sl"]), float(ra["tp"]), n)
            new = dict(ra)
            new.update({"status": res["status"], "mfe_R": res["mfe_R"], "mae_R": res["mae_R"], "hold_bars": res["hold_bars"]})
            if res["status"] == "closed":
                new.update({"exit": res["exit"], "exit_reason": res["exit_reason"], "R": res["R"],
                            "exit_time": _ts(idx, res["exit_k"])})
        else:
            new = _reaccel_from(o, h, l, c, idx, ib, r["side"], float(r["wall"]), float(r["sl"]), float(r["tp"]), n)
        if new == ra:
            continue
        upd = {"kind": "update", "target": r["id"], "logged_at": now, "reaccel": new, "reaccel_frozen": True}
        f.write(json.dumps(upd, ensure_ascii=False) + "\n")
        r.update(upd); updated += 1
    return updated


def sync_once(n_bars=None):
    dm = _load_damashi()
    m5 = _fetch_bars(n_bars)
    if m5 is None or len(m5) < wallbox.WALL_WIN + 20:
        return 0, 0
    recs, by_key, maxn = load_state()
    now0 = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LEDGER, "a", encoding="utf-8") as f:
        frozen_upd = _advance_waiting(recs, m5, f, now0)
        frozen_upd += _advance_open(recs, m5, f, now0)
        frozen_upd += _advance_chase(recs, m5, f, now0)
        frozen_upd += _advance_reaccel(recs, m5, f, now0)
    # ★注文票（2026-12-17 会長GO）: 待ち状態の再加速について「次の足に出す逆指値」を壁時計つきで
    #   別ファイルに残す＝「注文の前に決めた」証拠。判定も撃ち方も記帳も1つも変えない・追記のみ・
    #   例外は order_ticket 側で握りつぶす（紙の記帳と執行を絶対に止めない）。
    try:
        import order_ticket
        order_ticket.emit(recs, m5, LEDGER, {"pad": REACCEL_PAD, "min_sl": MIN_SL_W,
                                             "min_tp": MIN_TP_W, "trig_spread": TRIG_SPREAD})
    except Exception as e:
        sys.stderr.write("ticket err: %s\n" % e)
    # ★台帳の続きから走査する。取得窓(2000本)が時間とともにずれても、過去に「新規」が湧かないように。
    #   未決着(open/waiting)があればその最初のブレイクから再評価。無ければ最後の記録の直後から。
    start_t = None
    pending = [r for r in recs.values() if r.get("status") in ("open", "waiting")]
    if pending:
        start_t = min(int(r["break_time"]) for r in pending)
    elif recs:
        ends = []
        for r in recs.values():
            if r.get("status") == "closed" and r.get("exit_time"):
                ends.append(int(r["exit_time"]) + 1)
            else:
                ends.append(int(r["break_time"]) + COOLDOWN * 300 + 1)
        start_t = max(ends)
    max_bt = max((int(r["break_time"]) for r in recs.values()), default=-1)
    setups = scan(m5, dm, start_t)
    tick = _fetch_tick()
    _log_spread(tick)
    added = updated = 0
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LEDGER, "a", encoding="utf-8") as f:
        for s in setups:
            snap = s.pop("_snap", None)   # ゲートA-0: 台帳には書かず、新規採録時だけ別ファイルへ
            k = _key(s)
            # 建玉を持った瞬間の実測スプレッドを記録に残す（成績のコスト控除＝実測優先・無ければ時間帯中央値/仮値）
            if s.get("status") == "open" and tick and "spread_pt" not in s:
                s["spread_pt"] = float(tick["spread_pt"])
            if k not in by_key:
                if int(s["break_time"]) <= max_bt:
                    continue                       # 既存より古い「新規」は窓ズレの産物＝採らない
                maxn += 1
                rec = {"id": "S-%04d" % maxn, "kind": "setup", "lane": "3", "logged_at": now}
                rec.update(s)
                # ★ルールセットv1(会長GO 2026-10-06): 採用/除外フラグを建玉時点で固定。先読みなし(過去の決着と事前予測だけ)。
                try:
                    import rules_v1
                    rec["v1"] = rules_v1.evaluate(rec, [r for r in recs.values() if r.get("status") == "closed"])
                except Exception as e:
                    sys.stderr.write("v1 err: %s\n" % e)
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                # ★ゲートA-0: 発火の入力を凍結する。別ファイル・追記のみ・try で囲むので
                #   ここが失敗しても紙の記帳と執行は絶対に止まらない。
                if snap is not None:
                    try:
                        with open(_box_snaps_path(), "a", encoding="utf-8") as sf:
                            row = {"id": rec["id"], "kind": "box_snapshot",
                                   "ledger": os.path.basename(LEDGER),
                                   "break_time": rec["break_time"], "break_jst": rec["break_jst"],
                                   "wall_kind": rec["wall_kind"], "dir": rec["dir"],
                                   "wall": rec["wall"], "up": rec["up"], "dn": rec["dn"],
                                   "mid": rec["mid"], "logged_at": now}
                            row.update(snap)
                            sf.write(json.dumps(row, ensure_ascii=False) + "\n")
                    except Exception as e:
                        sys.stderr.write("snap write err: %s\n" % e)
                by_key[k] = rec["id"]; recs[rec["id"]] = rec
                added += 1
            else:
                old = recs[by_key[k]]
                if old.get("status") == "closed":
                    continue                       # 決着済みは触らない
                if old.get("status") == "open":
                    continue                       # 建玉中は凍結（_advance_open が前進させる）。再走査で壁がずれても消さない
                if old.get("status") != s["status"] or (
                        s["status"] == "open" and old.get("entry") != s.get("entry")):
                    upd = {"kind": "update", "target": old["id"], "logged_at": now}
                    for fld in UPDATE_FIELDS:
                        if fld in s:
                            upd[fld] = s[fld]
                    f.write(json.dumps(upd, ensure_ascii=False) + "\n")
                    old.update(upd)
                    updated += 1
    return added, updated + frozen_upd


SLIP_EVERY = 15          # 30分ごとに、決着済みで滑り未計測の記録をティック再現で埋める（読取のみ）


def touch2sb_emit():
    """本命レシピ(touch2sb)をライブ足で評価し、確認完了＝発火なら touch2sb_ledger に1行追記。
       発注はしない（demo_exec が読んで撃つ）。同じ確認足での二重記録は confirm_time で防ぐ。
       戻り: 新規発火を書いたら1、無ければ0。会長の壁の引き方(素の高安)＝dynamic_boxと別系統。"""
    m5 = _fetch_bars()
    if m5 is None or len(m5) < touch2sb_engine.BOX_WINDOW + 2:
        return 0
    sig = touch2sb_engine.latest_signal(m5, 2, touch2sb_engine.CHAIRMAN)
    if sig is None:
        return 0
    try:
        st = json.load(open(T2SB_STATE, encoding="utf-8"))
    except Exception:
        st = {"last_confirm": 0}
    if int(sig.get("confirm_time", 0)) <= int(st.get("last_confirm", 0)):
        return 0                                   # 同じ(以前の)確認足＝既出
    rec = {"kind": "touch2sb", "logged_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    rec.update(sig)
    with open(T2SB_LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    json.dump({"last_confirm": int(sig["confirm_time"])}, open(T2SB_STATE, "w", encoding="utf-8"))
    return 1


T2SB_TICK = 15          # ★ループ間隔。2026-10-22 会長GO: 15秒に(再加速も15秒更新=紙に近づける)。touch2sbも更に新鮮化(害なし)。sync_once0.51s×毎15s=CPU3%で無害。
SLIP_SEC = 1800         # 滑り実測は30分ごと(時刻ベース・刻み変更に非依存)


def main():
    print("車線3 収束ループ・エンジン起動（走査2分ごと・touch2sb発火は30秒ごと・発注なし・金ゼロ）", flush=True)
    last_sync = 0.0; last_slip = 0.0
    while True:
        now = time.time()
        if now - last_sync >= INTERVAL:
            last_sync = now
            try:
                a, u = sync_once()
                if a or u:
                    print("%s +%d 新規 / %d 更新" % (dt.datetime.now().strftime("%H:%M:%S"), a, u), flush=True)
            except Exception as e:
                sys.stderr.write("sync err: %s\n" % e)
        # ★touch2sb の発火は毎tick(30s)評価＝確認足直後に出す→demo_execが鮮度内に撃てる
        try:
            if touch2sb_emit():
                print("%s ★touch2sb 発火を記録" % dt.datetime.now().strftime("%H:%M:%S"), flush=True)
        except Exception as e:
            sys.stderr.write("touch2sb err: %s\n" % e)
        if now - last_slip >= SLIP_SEC:
            last_slip = now
            try:
                import slippage_sim
                s, n = slippage_sim.run(apply_updates=True, only_missing=True)
                if n:
                    print("%s 滑り実測 追記 %d 本" % (dt.datetime.now().strftime("%H:%M:%S"), n), flush=True)
            except Exception as e:
                sys.stderr.write("slip err: %s\n" % e)
        time.sleep(T2SB_TICK)


def backfill_reaccel(n_bars=5000):
    """再加速変種を過去記録に一度だけ計算（走査はしない・advance のみ）。窓=最大5000本(約17営業日)。"""
    m5 = _fetch_bars(n_bars)
    recs, _, _ = load_state()
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LEDGER, "a", encoding="utf-8") as f:
        u = _advance_reaccel(recs, m5, f, now)
    from collections import Counter
    cnt = Counter((r.get("reaccel") or {}).get("status", "none") for r in recs.values())
    return u, dict(cnt), (m5.index[0].tz_convert("Asia/Tokyo").strftime("%m-%d %H:%M"), len(m5))


if __name__ == "__main__":
    if "--once" in sys.argv:
        print("新規/更新:", sync_once())
    elif "--backfill-reaccel" in sys.argv:
        print("再加速バックフィル 更新/状態/窓:", backfill_reaccel())
    else:
        main()
