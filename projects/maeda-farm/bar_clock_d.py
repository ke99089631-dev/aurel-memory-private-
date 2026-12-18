# -*- coding: utf-8 -*-
"""
土台D: 日付ラベルのずれが「横の比較(相関・尻尾)」に効いているかを測る。
  仮説: FXの行tの終値は t日の“始まり”＝実質 t-1日の終値。
        ならば FXの日次変化は、株の日次変化に対して1日先行して見える。
  測り方: AUDUSD/NZDUSD/USDJPY(リスク選好の代理) と SPY の日次変化の相関を
          ずらし -1 / 0 / +1 で比べる。FX以外どうし(SPY vs QQQ)を対照に置く。
読取専用。
"""
import csv, os, math, statistics as st

DATA = r"C:/Users/user/AssetEmpire/empire/data"


def rets(sym):
    p = os.path.join(DATA, f"bars_{sym}.csv")
    out = {}
    prev = None; prevd = None
    with open(p, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                c = float(r["close"])
            except Exception:
                continue
            if c <= 0:
                continue
            if prev:
                out[r["date"]] = math.log(c / prev)
            prev = c
    return out


def corr(a, b, lag):
    """corr( a[t], b[t+lag] )"""
    xs, ys = [], []
    keys = sorted(set(a) & set(b))
    kl = sorted(set(b))
    idx = {d: i for i, d in enumerate(kl)}
    for d in keys:
        i = idx[d] + lag
        if 0 <= i < len(kl):
            xs.append(a[d]); ys.append(b[kl[i]])
    if len(xs) < 50:
        return float("nan"), 0
    mx, my = st.mean(xs), st.mean(ys)
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if sx == 0 or sy == 0:
        return float("nan"), len(xs)
    cv = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return cv / (sx * sy), len(xs)


if __name__ == "__main__":
    print("=== 土台D: 日付ラベルのずれは横の比較に効くか（相関・2010年以降）===")
    spy = {d: v for d, v in rets("SPY").items() if d >= "2010-01-01"}
    qqq = {d: v for d, v in rets("QQQ").items() if d >= "2010-01-01"}
    print(f"{'組':22s} {'前日ずらし':>10s} {'同日':>10s} {'翌日ずらし':>10s}  n")
    pairs = [("AUDUSD", spy, "SPY"), ("NZDUSD", spy, "SPY"), ("EURUSD", spy, "SPY"),
             ("USDJPY", spy, "SPY"), ("USDCHF", spy, "SPY"),
             ("QQQ", spy, "SPY"), ("BTC", spy, "SPY"), ("XAUUSD", spy, "SPY")]
    for sym, other, oname in pairs:
        a = {d: v for d, v in rets(sym).items() if d >= "2010-01-01"}
        c_m1, n1 = corr(a, other, -1)
        c_0, n0 = corr(a, other, 0)
        c_p1, n2 = corr(a, other, +1)
        print(f"{sym+' vs '+oname:22s} {c_m1:+10.3f} {c_0:+10.3f} {c_p1:+10.3f}  {n0}")
    print("\n読み方: FXの行tが実質t-1日なら、FX同日 < FX『翌日ずらし』(=株のt+1と組ませた時)で相関が最大になる。")
