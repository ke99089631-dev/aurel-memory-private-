# -*- coding: utf-8 -*-
"""家にある53市場・日足の教科書トレンドフォロー(TSMOM)を、独立に組み直して
日々の損益の系列・シャープ・落ち幅を出す（2026-12-18）。

なぜ作るか: 既存の `circulation/trend_follow.py` は累計損益(+1.052)と勝率しか保存しておらず、
**シャープと最大落ち幅がディスクに無い**。設計の判断にはこの2つが要る。
production のコードとデータには一切触らない（読み取りのみ・別ファイルに出力）。

事前固定（計算前に書いた）:
  - 定義は既存エンジンの自己申告どおりに写す:
      方向 = (20, 60, 250)営業日リターンの符号の平均（前日終値基準）
      重み = 63日ボラの逆数、グロス合計 = 1
      月次リバランス（各月の最初の営業日）
      コスト = cost_table の片道bps、リバランスで変わった分だけ払う
      point-in-time（当日の情報は使わない）
  - 除外 = 非取引(VIX, DXY)と暗号の重複(BTCUSDT, ETHUSDT, SOLUSDT)
  - 出すもの = 年率リターン / 年率ボラ / シャープ / 最大落ち幅 / 年別 / 近年(2024-26)
  - 既存エンジンの累計(+1.052)と突き合わせ、ズレたらズレを書く（合わせ込みをしない）
  - 判定は書かない。
読取のみ・金ゼロ・発注なし。出力 = tmp/RESULTS_tsmom_replicate.md
"""
import io, json, os, glob
import numpy as np
import pandas as pd

EMP = r"C:\Users\user\AssetEmpire\empire"
TMP = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(TMP, "RESULTS_tsmom_replicate.md")

EXCLUDE = {"VIX", "DXY", "BTCUSDT", "ETHUSDT", "SOLUSDT"}
LOOKBACKS = [20, 60, 250]
VOL_LB = 63
START = "1997-04-01"

# ---- costs ----
ct = json.load(io.open(os.path.join(EMP, "data", "circulation", "cost_table.json"), encoding="utf-8"))
floor_bps = float(ct.get("floor_bps", 0.272))
rows = None
for k, v in ct.items():
    if isinstance(v, dict) and len(v) > 20:
        rows = v
        break
def cost_bps(sym):
    if rows and sym in rows:
        r = rows[sym]
        if isinstance(r, dict):
            for kk in ("cost_bps", "total_bps", "bps", "spread_bps"):
                if kk in r:
                    return float(r[kk])
        else:
            try:
                return float(r)
            except Exception:
                pass
    return floor_bps

# ---- load bars ----
px = {}
for p in glob.glob(os.path.join(EMP, "data", "bars_*.csv")):
    sym = os.path.basename(p)[5:-4]
    if sym in EXCLUDE:
        continue
    try:
        df = pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index()
    except Exception:
        continue
    if "close" not in df.columns or len(df) < 400:
        continue
    px[sym] = df["close"].astype(float)

close = pd.DataFrame(px).sort_index()
close = close[close.index >= pd.Timestamp(START)]
close = close.ffill()
syms = list(close.columns)

ret = close.pct_change()

# ---- signal: mean sign of 20/60/250-day returns, as of previous close ----
sig = None
for lb in LOOKBACKS:
    s = np.sign(close.pct_change(lb))
    sig = s if sig is None else sig + s
sig = (sig / len(LOOKBACKS)).shift(1)

# ---- inverse-vol weights (63d), gross = 1 ----
vol = ret.rolling(VOL_LB).std().shift(1)
raw = sig / vol.replace(0.0, np.nan)
raw = raw.replace([np.inf, -np.inf], np.nan)
gross = raw.abs().sum(axis=1)
w_target = raw.div(gross.replace(0.0, np.nan), axis=0)

# ---- monthly rebalance: hold last rebalance weights until next month start ----
month_id = pd.Series(close.index.year * 100 + close.index.month, index=close.index)
is_reb = month_id != month_id.shift(1)
w = w_target.copy()
w.loc[~is_reb.values] = np.nan
w = w.ffill().fillna(0.0)

valid = (~vol.isna()) & (~sig.isna())
w = w.where(valid.reindex_like(w).fillna(False), 0.0)

# ---- pnl and costs ----
pnl_gross = (w * ret).sum(axis=1)
turn = (w - w.shift(1)).abs()
cb = pd.Series({s: cost_bps(s) for s in syms})
cost = (turn * (cb / 1e4)).sum(axis=1)
pnl = (pnl_gross - cost).dropna()

first = pnl.ne(0).idxmax()
pnl = pnl[pnl.index >= first]

def stats(x):
    if len(x) < 30:
        return dict(n=len(x), ann=np.nan, vol=np.nan, sharpe=np.nan, mdd=np.nan)
    ann = x.mean() * 252
    vol_ = x.std() * np.sqrt(252)
    eq = x.cumsum()
    mdd = (eq - eq.cummax()).min()
    return dict(n=len(x), ann=ann, vol=vol_, sharpe=(ann / vol_ if vol_ else np.nan), mdd=mdd)

L = []
def w_(s=""):
    L.append(s)

a = stats(pnl)
w_("# 53市場・日足トレンドフォローの独立な組み直し 2026-12-18")
w_("")
w_("再実行 = `tmp/tsmom_replicate.py`（事前固定の文面はコード先頭）。")
w_("production のコード/データは読み取りのみ。既存エンジンの定義を自己申告どおりに写した版。")
w_("")
w_("## 1. 全期間（グロス合計=1、無レバ、コスト後）")
w_("")
w_("| 期間 | 日数 | 年率リターン | 年率ボラ | **シャープ** | 最大落ち幅 |")
w_("|---|---|---|---|---|---|")
w_("| %s 〜 %s | %d | %.2f%% | %.2f%% | **%.2f** | %.2f%% |"
   % (pnl.index[0].date(), pnl.index[-1].date(), a["n"], a["ann"]*100, a["vol"]*100, a["sharpe"], a["mdd"]*100))
w_("")
w_("累計 = %.4f（既存エンジンの保存値 1.0521 との差 = %.4f）" % (pnl.sum(), pnl.sum() - 1.052081))
w_("")

w_("## 2. 年別")
w_("")
w_("| 年 | 日数 | 年率リターン | 年率ボラ | シャープ |")
w_("|---|---|---|---|---|")
for y, g in pnl.groupby(pnl.index.year):
    s = stats(g)
    w_("| %d | %d | %.2f%% | %.2f%% | %.2f |" % (y, s["n"], s["ann"]*100, s["vol"]*100, s["sharpe"]))
w_("")

w_("## 3. 区間べつ（レジームの変化を見るため）")
w_("")
w_("| 区間 | 日数 | 年率リターン | 年率ボラ | **シャープ** | 最大落ち幅 |")
w_("|---|---|---|---|---|---|")
for lab, lo, hi in [("1997-2007", 1997, 2007), ("2008-2015", 2008, 2015),
                    ("2016-2023", 2016, 2023), ("2024-2026(近年)", 2024, 2026)]:
    g = pnl[(pnl.index.year >= lo) & (pnl.index.year <= hi)]
    s = stats(g)
    w_("| %s | %d | %.2f%% | %.2f%% | **%.2f** | %.2f%% |"
       % (lab, s["n"], s["ann"]*100, s["vol"]*100, s["sharpe"], s["mdd"]*100))
w_("")
w_("## 4. 銘柄数とコスト")
w_("")
w_("- 使った銘柄 = %d本（除外 = %s）" % (len(syms), ", ".join(sorted(EXCLUDE))))
w_("- 払ったコストの累計 = %.4f（既存エンジンの保存値 0.0504）" % cost.loc[pnl.index].sum())
w_("- 1日あたり平均の建玉回転 = %.4f" % turn.loc[pnl.index].sum(axis=1).mean())
w_("")
w_("※ シャープは無レバ（グロス=1）の値。ボラ目標を掛ければリターンとボラは同じ倍率で動き、**シャープは変わらない**。")
w_("※ 自己相関・取引の詰まり・最小ロットの床・スワップは入っていない。")

io.open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print("wrote", OUT)
print(open(OUT, encoding="utf-8").read())
