# 第二研究員の指摘「2020年3月は本当は売っているはず」を解剖する。読取専用。
import sys, math, bisect, json
sys.path.insert(0, r"C:\Users\user\AssetEmpire\empire")
from circulation import vol_sell as vs
TD = vs._TRADING_DAYS
closes = vs._bar_closes(vs.UNDERLYING); iv = dict(vs._bar_closes(vs.IV_SYMBOL))
dates = [d for d, _ in closes]; px = [p for _, p in closes]; ivd = sorted(iv)
def vix_le(d):
    i = bisect.bisect_right(ivd, d) - 1
    return iv[ivd[i]] if i >= 0 else None
months = {}
for i, d in enumerate(dates): months.setdefault(d[:7], []).append(i)
TARGET = ("2008-09", "2008-10", "2008-11", "2018-02", "2018-12", "2020-01", "2020-02", "2020-03", "2020-04", "2022-06", "1998-08")
print(f"{'月':8} {'初日':11} {'前日VIX':>7} {'実現ボラ':>8} {'比':>5} {'判定':6} {'建値':>8} {'月末':>8} "
      f"{'受取':>7} {'清算':>7} {'差引':>8}")
for mk in TARGET:
    mi = months.get(mk)
    if not mi: print(f"{mk}: データ無し"); continue
    i = mi[0]
    ivp = vix_le(dates[i-1])
    hist = [px[k]/px[k-1]-1.0 for k in range(i-vs.RV_LOOKBACK, i)]
    m = sum(hist)/len(hist)
    rv = math.sqrt(sum((x-m)**2 for x in hist)/max(1, len(hist)-1))*math.sqrt(TD)*100
    ratio = (ivp/rv) if (ivp and rv) else None
    sell = bool(ivp and rv > 0 and (ivp/100.0)/(rv/100.0) >= vs.IV_OVER_RV_MIN) and len(mi) >= 5 and i >= vs.RV_LOOKBACK+1
    S0 = px[i-1]; Send = px[mi[-1]]
    if sell:
        Tdays = len(mi); T = Tdays/TD
        sig = (ivp/100.0)*math.sqrt(T)
        K = {"ps": S0*math.exp(-1.0*sig), "pl": S0*math.exp(-2.0*sig),
             "cs": S0*math.exp(+1.0*sig), "cl": S0*math.exp(+2.0*sig)}
        credit = vs._condor_value(S0, K, ivp/100.0, T)/S0
        settle = vs._condor_value(Send, K, 0.0, 0.0)/S0
        print(f"{mk:8} {dates[i]:11} {ivp:7.2f} {rv:8.2f} {ratio:5.2f} {'売る':6} {S0:8.2f} {Send:8.2f} "
              f"{credit*100:+6.2f}% {settle*100:+6.2f}% {(credit-settle)*100:+7.2f}%")
    else:
        print(f"{mk:8} {dates[i]:11} {ivp if ivp else 0:7.2f} {rv:8.2f} {ratio if ratio else 0:5.2f} {'見送り':6} "
              f"{S0:8.2f} {Send:8.2f} {'':7} {'':7} {'0.00':>7}%")
# 帳簿の月ごとの実績と突き合わせ
sim = vs.simulate(); ser = sim["trades"][vs.LEG]; dts = sim["dates"]
mon = {}
for d, x in zip(dts, ser): mon[d[:7]] = mon.get(d[:7], 0.0) + x
print("\n帳簿の月ごとの実績:")
for mk in TARGET:
    if mk in mon: print(f"  {mk}: {mon[mk]*100:+.2f}%")
