# -*- coding: utf-8 -*-
"""
[cycle72b 研究レーン] 2026-11-30 — c72 の【最重大反証の決着】

c72 §3 は「T／S は前セッション高安の近傍に、レンジ内部プラセボより +1.3〜3.1 pp 多く乗る
（在 t 8.9／外 t 4.2・在外一貫）」を出した。これは**発見ではなく設計の記述である疑い**が最重大の反証
（事前固定の (2) 同義反復）。決着する 2 問を、同じキャッシュで数秒で測る:

Q1（境界の特別さ）: ET 18:00 のセッション境界が特別なのか、「**最近の高安一般**」なのか。
  (a) k 個前の有効セッション（k=1..8）の高安で同じ超過を測る。k=1 だけ大きければ境界は特別。
      k によらず一定なら「我々の壁は直近数日の高安のどれか」という一般的記述。
  (b) 境界を 12 時間ずらした擬似セッション（06:00 ET 始まり）の直前窓の高安。
      超過が同じなら ET 18:00 の制度的境界は無関係＝「約 1 日の窓の極値」に過ぎない。
Q2（規模）: 「我々の壁は直近 N 本（N=72/144/288/576 = 6h/12h/1d/2d）のローリング極値か」。
  一致率が高ければ、壁の正体は「直近の極値」であり前セッション高安の超過はその影。
  これは**同定の本体**（壁の正体を数で言う）であり、c72 §3 の解釈をどちらにも振る。
δ は c72 と同じ（0.25·risk 主／1.0 USD 副）。プラセボは窓内部点 m=0.25/0.5/0.75（c57 設計）。
指標は近傍率のみ（条件づけ x は c72 で null・ここでは同定だけ）。窓は 在/外/近年。
データ: refute_c4_scan_paths_2010_2026.json ＋ XAU_m5_ohlc.npz のみ。seed 20261130。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c72b_wall_identity_followup.md")
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = d["frozen"]["FEED_TOL"]
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; HI = z["high"]; LO = z["low"]
te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te); assert (ts[ix] == te).all()
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)
P1 = np.where(s > 0, LO[ix] + tr["mae_bar0"].values * risk, HI[ix] - tr["mae_bar0"].values * risk)
P2 = np.where(s > 0, HI[ix] - tr["mfe_bar0"].values * risk, LO[ix] + tr["mfe_bar0"].values * risk)
P = 0.5 * (P1 + P2); T = P + s * b * risk; S = P - s * risk
LEV = {"T 目標壁": T, "S 損切り壁": S}
day = te // 86400; yr = tr["year"].values
W = {"在 2010-2020": (yr >= 2010) & (yr <= 2020), "外 2021-26H1": (yr >= 2021), "近年 2024-26H1": (yr >= 2024)}
DB = {"0.25·risk": 0.25 * risk, "1.0 USD": np.full(len(tr), 1.0)}

def clus_mean(y, cl, msk):
    yy = y[msk].astype(float); cc = cl[msk]; n = len(yy)
    if n < 30: return np.nan, np.nan, 0
    m = yy.mean(); _, inv = np.unique(cc, return_inverse=True)
    h = np.bincount(inv, weights=yy - m)
    return m, np.sqrt((h ** 2).sum()) / n, len(h)

def excess(lev, Hx, Lx, dv, ok, msk):
    """真(高安いずれか) − 窓内部プラセボ平均 の近傍率差（暦日クラスタ SE）"""
    tru = ((np.minimum(np.abs(lev - Hx), np.abs(lev - Lx)) <= dv) & ok).astype(float)
    pls = np.mean([((np.abs(lev - (Lx + m_ * (Hx - Lx))) <= dv) & ok).astype(float)
                   for m_ in (0.25, 0.5, 0.75)], axis=0)
    mm, se, nd = clus_mean(tru - pls, day, msk & ok)
    return 100 * tru[msk & ok].mean(), 100 * pls[msk & ok].mean(), 100 * mm, 100 * se, (mm / se if se > 0 else np.nan)

say(f"# [cycle72b] 壁の正体 — 前セッション境界は特別か／壁は直近の極値か — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"n={len(tr)}、FEED_TOL={FT}、frozen={d['frozen']}")

# ---------- セッション高安（k 個前・境界 2 種） ----------
idx_et = pd.DatetimeIndex(pd.to_datetime(ts, unit="s", utc=True)).tz_convert("America/New_York")
nf = HI > LO
def session_extremes(shift_h):
    loc = (idx_et + pd.Timedelta(hours=shift_h)).tz_localize(None)
    sess = ((loc - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)).to_numpy()
    assert sess.dtype.kind == "i" and len(np.unique(sess)) > 4000
    us, inv = np.unique(sess, return_inverse=True)
    cnt = np.bincount(inv, weights=nf.astype(float)).astype(int)
    SH = np.full(len(us), -np.inf); SL = np.full(len(us), np.inf)
    np.maximum.at(SH, inv, np.where(nf, HI, -np.inf)); np.minimum.at(SL, inv, np.where(nf, LO, np.inf))
    okm = cnt >= 100
    return us[okm], SH[okm], SL[okm], sess

say("")
say("## Q1 (a) k 個前の有効セッションの高安（境界 = ET 18:00・δ=0.25·risk・T 目標壁）")
say("| 窓 | k | 真 一致率 | プラセボ | 超過 (pp) | se | t | n |")
say("|---|---|---|---|---|---|---|---|")
vs, vH, vL, sess0 = session_extremes(6)
st = sess0[ix]
for wn, wm in W.items():
    for k in (1, 2, 3, 4, 6, 8):
        j = np.searchsorted(vs, st) - k
        ok = j >= 0
        Hx = np.where(ok, vH[np.clip(j, 0, None)], np.nan); Lx = np.where(ok, vL[np.clip(j, 0, None)], np.nan)
        r, p_, m, se, t = excess(T, Hx, Lx, DB["0.25·risk"], ok, wm)
        say(f"| {wn} | {k} | {r:.2f}% | {p_:.2f}% | {m:+.2f} | {se:.2f} | {t:+.2f} | {int((wm&ok).sum())} |")

say("")
say("## Q1 (b) 境界を 12 時間ずらした擬似セッション（06:00 ET 始まり・直前窓 k=1）")
say("| 窓 | 水準 | 境界 | 真 一致率 | プラセボ | 超過 (pp) | se | t |")
say("|---|---|---|---|---|---|---|---|")
for shift_h, bname in ((6, "18:00 ET（真）"), (18, "06:00 ET（ずらし）")):
    vs2, vH2, vL2, sess2 = session_extremes(shift_h)
    st2 = sess2[ix]
    for wn in ("在 2010-2020", "外 2021-26H1"):
        wm = W[wn]
        j = np.searchsorted(vs2, st2) - 1
        ok = j >= 0
        Hx = np.where(ok, vH2[np.clip(j, 0, None)], np.nan); Lx = np.where(ok, vL2[np.clip(j, 0, None)], np.nan)
        for ln, lv in LEV.items():
            r, p_, m, se, t = excess(lv, Hx, Lx, DB["0.25·risk"], ok, wm)
            say(f"| {wn} | {ln} | {bname} | {r:.2f}% | {p_:.2f}% | {m:+.2f} | {se:.2f} | {t:+.2f} |")

# ---------- Q2 ローリング極値 ----------
say("")
say("## Q2 直近 N 本のローリング極値（建玉足を含まない・N 本の格子窓）")
say("N=72/144/288/576 本 = 6h/12h/1d/2d（格子なので週末 flat 足を含む）。")
say("")
say("| 窓 | 水準 | N | δ | 真 一致率 | プラセボ | 超過 (pp) | se | t |")
say("|---|---|---|---|---|---|---|---|---|")
sh = pd.Series(HI); sl = pd.Series(LO)
roll = {}
for N in (72, 144, 288, 576):
    roll[N] = (sh.rolling(N).max().to_numpy(), sl.rolling(N).min().to_numpy())
for wn, wm in W.items():
    for ln, lv in LEV.items():
        for N in (72, 144, 288, 576):
            rmax, rmin = roll[N]
            Hx = rmax[ix - 1]; Lx = rmin[ix - 1]
            ok = np.isfinite(Hx) & np.isfinite(Lx)
            for dn, dv in (("0.25·risk", DB["0.25·risk"]),):
                r, p_, m, se, t = excess(lv, Hx, Lx, dv, ok, wm)
                say(f"| {wn} | {ln} | {N} | {dn} | {r:.2f}% | {p_:.2f}% | {m:+.2f} | {se:.2f} | {t:+.2f} |")

say("")
say("### Q2 補足: 壁が「どのくらい近い」か（T と直近 N=288 本 極値の最小距離・risk 単位の分位）")
rmax, rmin = roll[288]
dd = np.minimum(np.abs(T - rmax[ix - 1]), np.abs(T - rmin[ix - 1])) / risk
dds = np.minimum(np.abs(S - rmax[ix - 1]), np.abs(S - rmin[ix - 1])) / risk
for wn, wm in W.items():
    ok = wm & np.isfinite(dd)
    say(f"- {wn}: |T−極値|/risk p10/25/50/75 = {np.percentile(dd[ok],[10,25,50,75]).round(3)}"
        f"／|S−極値|/risk = {np.percentile(dds[ok],[10,25,50,75]).round(3)}"
        f"（≤0.25 の割合 T {100*(dd[ok]<=0.25).mean():.1f}%／S {100*(dds[ok]<=0.25).mean():.1f}%）")
say("")
say(f"総時間 {time.time()-t0:.1f} s")
