# -*- coding: utf-8 -*-
"""
足の鮮度の門（会長GO 2026-12-11「⭕」）。4本のエンジン（再加速5分 / 15分 / ピンバー / 5分vs15分比較）が
/api/data の `source`（live=今の値段 / hist=キャッシュの古い値段）を**見ていなかった**のを直す。

なぜ必要か（事故の記録）:
  - 8793 は MT5 の生データが取れないと黙って `source="hist"`（足キャッシュ）へ落ちる。値段は古いまま形は正常に見える。
  - 2026-11 の作り直しで、11-01〜11-11 のキャッシュは**時刻が1時間ずれていた**ことが判明（API と重なる613本が全部食い違い）。
    古い／ずれた足で紙の入口・出口を判定すれば、実在しない勝ち負けが台帳に入る。
  - 2026-12-08 の障害では、サーバは「立っているが返事をしない」状態になった（ポート監視では見えない）。

設計（事前固定・2026-12-11）:
  1. **止める**: `source != "live"` のサイクルは**何も記録しない**（fetch が None を返す＝既存の「足が足りない」と同じ扱い）。
  2. **黙って捨てない**: 止めた区間は `data_gap_log.jsonl` に**欠測**として残す。
     ★理由（第二の主体 Codex の指摘 2026-12-11）: 鮮度の確認できた足だけ黙って集計すると、
       欠測が荒れた相場に偏った場合に**一番見たい局面だけが抜ける**。欠測率を後から数えられる形にしておく。
  3. **遅れも見る**: `source="live"` でも最新足が古すぎる（既定30分超）なら止める。
     ただし相場が閉まっている時間（土 06:00 JST〜月 08:00 JST）は遅れを理由にしない（正常な静止）。
  4. 記録は**エピソード単位**（始まり・1時間ごとの生存印・終わり）。30秒ごとに同じ行を書かない。
     プロセスが欠測中に落ちても、最後の生存印までは残る（終わりの行が無い＝未終了として読む）。
  5. 過去の台帳は**一切書き換えない**（前向きのみ）。この門は 2026-12-11 以降の記録にだけ効く。

逃げ道: 意図して古い足で作り直す時だけ `AUREL_ALLOW_STALE=1` を立てる（台帳の再構築など）。常用しない。
安全: 読取のみ・発注なし・撃ち方（入口/SL/TP）は1文字も変えていない。
"""
import os
import json
import time
import datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
GAP_LOG = os.path.join(HERE, "data_gap_log.jsonl")
JST = dt.timezone(dt.timedelta(hours=9))

MAX_LAG_SEC = 1800          # live でも最新足がこれより古ければ止める（30分）
TICK_EVERY_SEC = 3600       # 欠測が続く間の生存印の間隔


def _jst(epoch):
    return dt.datetime.fromtimestamp(int(epoch), JST).strftime("%Y-%m-%d %H:%M")


def market_open(epoch=None):
    """金(XAUUSD)の立っている時間か。閉まり=土06:00 JST〜月08:00 JST（保守側に広く取る）。"""
    t = dt.datetime.fromtimestamp(int(epoch or time.time()), JST)
    wd = t.weekday()                     # 月=0 ... 土=5 日=6
    if wd == 5:
        return t.hour < 6
    if wd == 6:
        return False
    if wd == 0:
        return t.hour >= 8
    return True


def evaluate(d, max_lag_sec=MAX_LAG_SEC):
    """/api/data の辞書から鮮度を判定。戻り= dict(ok, reason, source, last_bar, lag_sec)。"""
    src = (d or {}).get("source")
    bars = (d or {}).get("bars") or []
    last_t = int(bars[-1]["time"]) if bars else None
    now = int(time.time())
    # 最新足は形成中なので、確定しているのは last_t+300 の時点まで
    lag = (now - (last_t + 300)) if last_t else None
    info = {"source": src, "last_bar": last_t,
            "last_bar_jst": _jst(last_t) if last_t else None,
            "lag_sec": lag, "market_open": market_open(now)}
    if src != "live":
        info.update(ok=False, reason="source_hist")
        return info
    if lag is not None and lag > max_lag_sec and info["market_open"]:
        info.update(ok=False, reason="lag_%ds" % int(lag))
        return info
    info.update(ok=True, reason=None)
    return info


class Guard:
    """エンジン1本ぶんの門。欠測はエピソードとして data_gap_log.jsonl に追記する。"""

    def __init__(self, engine, max_lag_sec=MAX_LAG_SEC):
        self.engine = engine
        self.max_lag_sec = max_lag_sec
        self._reason = None          # 今の欠測の理由（None=正常）
        self._since = None           # 欠測の開始 epoch
        self._last_tick = 0

    # -- 内部 --------------------------------------------------------------
    def _write(self, rec):
        rec.update(engine=self.engine, ts=int(time.time()), ts_jst=_jst(time.time()))
        try:
            with open(GAP_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except Exception:
            pass                     # 記録に失敗してもエンジンは止めない

    def _start(self, info):
        self._reason = info["reason"]
        self._since = int(time.time())
        self._last_tick = self._since
        self._write({"kind": "gap_start", "reason": info["reason"], "source": info["source"],
                     "last_bar_jst": info["last_bar_jst"], "lag_sec": info["lag_sec"],
                     "market_open": info["market_open"]})

    def _end(self, info):
        dur = int(time.time()) - int(self._since or time.time())
        self._write({"kind": "gap_end", "reason": self._reason, "dur_sec": dur,
                     "dur_min": round(dur / 60.0, 1), "source": info.get("source"),
                     "last_bar_jst": info.get("last_bar_jst")})
        self._reason = None
        self._since = None

    # -- 本体 --------------------------------------------------------------
    def check(self, d):
        """鮮度OKなら True。古ければ False（呼び出し側は fetch を None にして何も記録しない）。"""
        if os.environ.get("AUREL_ALLOW_STALE") == "1":
            return True
        info = evaluate(d, self.max_lag_sec)
        if info["ok"]:
            if self._reason:
                self._end(info)
            return True
        if self._reason != info["reason"]:
            if self._reason:
                self._end(info)
            self._start(info)
        elif int(time.time()) - self._last_tick >= TICK_EVERY_SEC:
            self._last_tick = int(time.time())
            dur = int(time.time()) - int(self._since or time.time())
            self._write({"kind": "gap_tick", "reason": self._reason,
                         "dur_min": round(dur / 60.0, 1), "source": info["source"],
                         "last_bar_jst": info["last_bar_jst"]})
        return False


def guard(engine, max_lag_sec=MAX_LAG_SEC):
    return Guard(engine, max_lag_sec)
