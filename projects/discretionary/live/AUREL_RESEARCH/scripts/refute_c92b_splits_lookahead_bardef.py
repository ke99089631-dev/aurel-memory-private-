# -*- coding: utf-8 -*-
"""
[REFUTE cycle92 / B] 別の在外分割・独立再実装・先読み・**バー採択規則の定義依存**
=====================================================================================
攻撃対象 = findings/2026-12-08.md `[研究 cycle92]`（判定 R2 = CLOSED 3 銘柄）。
refute_c92a（キャッシュのみ）で 10 本撃って 1 本しか当たらなかったので、npz に戻って
憲章補遺 C の未消化項目（**別の在外分割**・look-ahead・定義依存）を潰す。

■ 走る前に固定（破壊条件）
  B11【別の在外分割】c92 は 2021-01-01 の 1 分割のみ。固定分割を 2017..2024 の 8 本に増やし、
     各分割で 在 argmax t_d → 外 d(h*) を測る。
     **破壊条件**: 8 分割のうち **2 本以上**で 外 d(h*) > 0 ∧ t_d ≥ 2 ⇒ 2021 分割は代表的でない。
     併せて 歩行前進（毎年 h* を選び直して翌年に適用・連結）の d と t を出す。
  B12【独立再実装】c89 の load_sym / sigma1 / se_day を **exec で借りずに自分で書き直し**
     （σ₁ は累積和でなく逐次窓和・SE は bincount でなく dict 集計）、c92 の主要セルの 外 d/se_d を再現。
     **破壊条件**: |差| > 1e-4（＝結果が実装依存）。
  B13【先読み・情報漏れ】(a) σ₁ を CL[:m] で計算したものが全系列版の index < m と**ビット一致**するか。
     (b) 将来バー（n−50）を +5% 摂動して、それ以前に決着する全賭けの y・s が**ビット一致**するか。
     **破壊条件**: 不一致が 1 件でも。
  B14【★バー採択規則の定義依存（新しい攻撃面）】c92/c89 の母数は keep = (Δts==300) **かつ (Δclose ≠ 0)**。
     後者は **結果（終値が動いたか）を見てバーを採択する規則**で、σ₁ を上に歪め・「動かない時間」を
     母数から落とし・暦対応 β を歪める。keep2 = (Δts==300) のみ（終値を見ない）で全格子を引き直す。
     **破壊条件**: 外セルの 1/3 以上（≥ 3/7 地平・銘柄ごと）で d の符号が変わる、または β が 10% 以上動く。
  B15【block bootstrap】正規近似 t を使わず建玉日ブロックの stationary bootstrap（2000 draw）で
     外の最良 d と最良 d_dm の 95% CI を出す。**破壊条件**: 最良 d_dm の CI が 0 を含まない。

■ 走る前に見ていた数字: refute_c92a の出力全部。**見ていないもの** = 本出力の全部。

安全: 読取り・分析のみ。既存 npz のみ（**新規 M5 scan ゼロ**）・発注なし・本番/プロップ不触・MT5 非接続。
      本機は commit が細いので **銘柄ごとに別プロセス**（候補 270）・実行機は不触。
"""
import os, sys, gc, json, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
MAC = os.path.join(BASE, "data", "macro")
NAMES = ("XAU", "US500", "US100")
FILES = {"XAU": "XAU_m5_ohlc", "US500": "US500_m5_close", "US100": "US100_m5_close"}
HS = [32, 64, 128, 288, 576, 1152, 2304]
NROLL = 2000
MDE_K = 2.80
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
M_DAY = 0.03 / 365.0


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


T_BEG, T_END, T_OOS = epoch(2014, 1, 1), epoch(2026, 6, 9), epoch(2021, 1, 1)
SPLITS = [epoch(y, 1, 1) for y in range(2017, 2025)]


def my_sigma1(cl, nroll=NROLL):
    """1.2533 * 直近 nroll 本の mean|Δclose|。厳密に過去のみ。c89 とは別実装（逐次窓和）。"""
    n = len(cl)
    a = np.abs(np.diff(cl))
    out = np.full(n, np.nan)
    run = float(a[:nroll].sum())
    out[nroll] = 1.2533 * run / nroll
    for i in range(nroll + 1, n):
        run += float(a[i - 1]) - float(a[i - nroll - 1])
        out[i] = 1.2533 * run / nroll
    del a
    return out


def my_se(x, day):
    """日クラスタ SE = sqrt(Σ_g (Σ_{i∈g}(x_i − x̄))²)/n。bincount を使わず dict 集計（別実装）。"""
    xb = float(x.mean())
    acc = {}
    for i in range(len(x)):
        k = int(day[i])
        acc[k] = acc.get(k, 0.0) + (float(x[i]) - xb)
    return float(np.sqrt(sum(v * v for v in acc.values())) / len(x))


def my_load(name, strict):
    """strict: c92/c89 と同じ keep=(Δts==300)&(Δcl≠0)。loose: 終値を見ない keep2=(Δts==300)。"""
    with np.load(os.path.join(MAC, "%s.npz" % name)) as z:
        ts = z["ts"].astype(np.int64)
        cl = z["close"].astype(np.float64)
    k = np.zeros(len(ts), dtype=bool)
    dts = np.diff(ts) == 300
    k[1:] = (dts & (np.diff(cl) != 0.0)) if strict else dts
    k &= (ts >= T_BEG) & (ts < T_END)
    i = np.flatnonzero(k)
    TS, CL = ts[i].copy(), cl[i].copy()
    del ts, cl, k, dts, i
    gc.collect()
    return TS, CL


def bets(TS, CL, SG, h):
    n = len(CL)
    nb = (n - NROLL - 1) // h
    b = NROLL + np.arange(nb, dtype=np.int64) * h
    sg = SG[b]
    ok = np.isfinite(sg) & (sg > 0)
    y = (CL[b + h] - CL[b]) / (sg * np.sqrt(h))
    sp = np.sign(y[:-1]); sp[sp == 0] = 1.0
    k = np.flatnonzero(ok[1:] & ok[:-1]) + 1
    out = (TS[b[k]], y[k], sp[k - 1], CL[b[k]],
           (TS[b[k] + h] - TS[b[k]]) / 86400.0, sg[k], b[k])
    del b, sg, ok, y, sp, k
    return out


def cell(y, s, px, cal, sg, tse, h, S):
    if len(y) < 10:
        return None
    rr = sg * np.sqrt(h)
    gf = S / rr
    d = y * (s - 1.0) - gf
    sh = s < 0
    ey = float(y.mean()); ps = float(sh.mean())
    eys = float(y[sh].mean()) if sh.any() else float("nan")
    se = my_se(d, tse // 86400)
    return dict(n=int(len(y)), d=float(d.mean()), se_d=se,
                t_d=float(d.mean()) / se if se > 0 else 0.0,
                gf=float(gf.mean()), gc=float((M_DAY * px * cal / rr).mean()),
                cal=float(cal.mean()), ey=ey, pshort=ps, eyshort=eys,
                ddm=(-2.0 * ps * (eys - ey)) if sh.any() else 0.0,
                m1=float((y * s).mean()))


def years_of(tse):
    return (tse.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)


def worker(nm):
    res = {"strict": {}, "loose": {}, "meta": {}, "boot": {}}
    for mode, strict in (("strict", True), ("loose", False)):
        TS, CL = my_load(FILES[nm], strict)
        SG = my_sigma1(CL)
        n = len(CL)
        mo = TS >= T_OOS
        pxo = float(np.median(CL[mo])); sgo = float(np.nanmedian(SG[mo]))
        pxf = float(np.median(CL)); sgf = float(np.nanmedian(SG))
        del mo
        Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
        So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
        res["meta"][mode] = [pxf, sgf, pxo, sgo, Sf, So, int(n)]

        if mode == "strict":
            m = n // 2
            s2 = my_sigma1(CL[:m])
            res["la_sigma"] = [int(np.array_equal(s2[NROLL:m], SG[NROLL:m])),
                               float(np.nanmax(np.abs(s2[NROLL:m] - SG[NROLL:m])))]
            del s2; gc.collect()
            CL2 = CL.copy(); CL2[n - 50] *= 1.05
            SG2 = my_sigma1(CL2)
            t0, y0, s0 = bets(TS, CL, SG, 288)[:3]
            t1, y1, s1 = bets(TS, CL2, SG2, 288)[:3]
            cut = int(TS[n - 50 - 288])
            m0 = {int(t0[i]): (y0[i], s0[i]) for i in range(len(t0)) if t0[i] < cut}
            m1_ = {int(t1[i]): (y1[i], s1[i]) for i in range(len(t1)) if t1[i] < cut}
            common = sorted(set(m0) & set(m1_))
            res["la_pert"] = [int(all(m0[k][0] == m1_[k][0] for k in common)),
                              int(all(m0[k][1] == m1_[k][1] for k in common)),
                              len(common), len(m0), len(m1_)]
            del CL2, SG2, t0, y0, s0, t1, y1, s1, m0, m1_, common
            gc.collect()

        for h in HS:
            tse, y, s, px, cal, sg, bi = bets(TS, CL, SG, h)
            ins = tse < T_OOS
            rec = {"ins": cell(y[ins], s[ins], px[ins], cal[ins], sg[ins], tse[ins], h, Sf),
                   "oos": cell(y[~ins], s[~ins], px[~ins], cal[~ins], sg[~ins], tse[~ins], h, So)}
            if mode == "strict":
                sp = {}
                for T in SPLITS:
                    a = tse < T; b = ~a
                    if a.sum() < 10 or b.sum() < 10:
                        continue
                    S_ = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * float(np.median(px[b]))
                    ca = cell(y[a], s[a], px[a], cal[a], sg[a], tse[a], h, Sf)
                    cb = cell(y[b], s[b], px[b], cal[b], sg[b], tse[b], h, S_)
                    if ca and cb:
                        sp[str(T)] = [ca["t_d"], cb["d"], cb["t_d"], cb["n"], MDE_K * cb["se_d"], cb["ddm"]]
                rec["splits"] = sp
                yv = years_of(tse)
                yr = {}
                for Y in range(2015, 2027):
                    m2 = yv == Y
                    if m2.sum() >= 10:
                        c2 = cell(y[m2], s[m2], px[m2], cal[m2], sg[m2], tse[m2], h, So)
                        yr[str(Y)] = [c2["d"], c2["se_d"], c2["n"], c2["ddm"], c2["ey"]]
                rec["years"] = yr
                if h >= 128:
                    ii = ~ins
                    rr = sg[ii] * np.sqrt(h)
                    dd = y[ii] * (s[ii] - 1.0) - So / rr
                    res["boot"][str(h)] = [[round(float(v), 8) for v in dd],
                                           [int(v) for v in (tse[ii] // 86400)],
                                           [round(float(v), 8) for v in y[ii]],
                                           [int(v) for v in s[ii]]]
                    del rr, dd
            res[mode][str(h)] = rec
            del tse, y, s, px, cal, sg, bi, ins, rec
            gc.collect()
        del TS, CL, SG
        gc.collect()
    with open(os.path.join(BASE, "data", "refute_c92b_%s.json" % nm), "w", encoding="utf-8") as f:
        json.dump(res, f)
    print("[worker %s] OK %.1f s" % (nm, time.time() - T0))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "worker":
        worker(sys.argv[2])
        raise SystemExit(0)
    print("usage: refute_c92b_splits_lookahead_bardef.py worker <SYM>")
