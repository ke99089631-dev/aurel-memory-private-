# 保険売りの一番の弱点を数で出す: 値付けが「スキュー無しのモデル価格」。
# 実物のS&P500オプションは、下側の権利ほど高い(スキュー)。VIX自体もATMより高い。
# 両方とも「受け取る保険料が実際より多く見える」向きに効く。どれだけ効くかを測る。読取専用。
import sys, math, json
sys.path.insert(0, r"C:\Users\user\AssetEmpire\empire")
from circulation import vol_sell as vs

TD = vs._TRADING_DAYS
def condor_credit(S0, sig_m, atm, put_slope, call_slope, vix_prem, T):
    """sig_m=その月のσ(VIXから)。各脚を、実物に近い形の面で値付けし直す。
       atm = VIX - vix_prem（VIXはATMより高いので下げる）。m=σ単位の行使価格。"""
    K = {"ps": S0*math.exp(-1.0*sig_m), "pl": S0*math.exp(-2.0*sig_m),
         "cs": S0*math.exp(+1.0*sig_m), "cl": S0*math.exp(+2.0*sig_m)}
    def vol(m):   # m: -1,-2,+1,+2（σ単位）
        return atm + (put_slope*(-m) if m < 0 else call_slope*(-m))
    v = (vs._bs(S0, K["ps"], vol(-1), T, False) - vs._bs(S0, K["pl"], vol(-2), T, False)
         + vs._bs(S0, K["cs"], vol(+1), T, True) - vs._bs(S0, K["cl"], vol(+2), T, True))
    return v/S0

# simulate をなぞって、各サイクルの入口条件を取り直す
closes = vs._bar_closes(vs.UNDERLYING); iv = dict(vs._bar_closes(vs.IV_SYMBOL))
dates = [d for d, _ in closes]; px = [p for _, p in closes]
ivd = sorted(iv)
def vix_le(d):
    import bisect
    i = bisect.bisect_right(ivd, d) - 1
    return iv[ivd[i]] if i >= 0 else None
months = {}
for i, d in enumerate(dates): months.setdefault(d[:7], []).append(i)

rows = []
for i, d in enumerate(dates):
    mi = months[d[:7]]
    if i != mi[0] or i < vs.RV_LOOKBACK+1 or len(mi) < 5: continue
    ivp = vix_le(dates[i-1])
    hist = [px[k]/px[k-1]-1.0 for k in range(i-vs.RV_LOOKBACK, i)]
    m = sum(hist)/len(hist)
    rv = math.sqrt(sum((x-m)**2 for x in hist)/max(1, len(hist)-1))*math.sqrt(TD)
    if ivp is None or rv <= 0 or (ivp/100.0)/rv < vs.IV_OVER_RV_MIN: continue
    S0 = px[i-1]
    complete = (mi[-1] < len(dates)-1) and dates[-1][:7] != d[:7]
    Tdays = len(mi) if complete else 21
    T = Tdays/TD
    sig_m = (ivp/100.0)*math.sqrt(T)
    # 今の値付け（VIXをそのまま全脚に）
    flat = condor_credit(S0, sig_m, ivp/100.0, 0.0, 0.0, 0.0, T)
    # 実物に近い面: ATM = VIX - 1.5pt、下側は1σごとに+3pt、上側は1σごとに-1.3pt（S&P500の典型・実測ではない）
    atm = max(0.03, ivp/100.0 - 0.015)
    real = condor_credit(S0, sig_m, atm, 0.030, 0.013, 0.015, T)
    # 控えめな面（スキューの半分）
    mid = condor_credit(S0, sig_m, max(0.03, ivp/100.0-0.0075), 0.015, 0.0065, 0.0075, T)
    rows.append((d[:7], flat, mid, real, ivp, rv*100))

n = len(rows)
sf = sum(r[1] for r in rows); sm = sum(r[2] for r in rows); sr = sum(r[3] for r in rows)
yrs = (len(dates))/252.0
print(f"売った月 {n}回 / 窓 {dates[0]}〜{dates[-1]} ({yrs:.1f}年)")
print(f"受け取る保険料の合計（想定元本比）")
print(f"  今の値付け（VIXを全部の脚に・スキュー無し）: {sf*100:+.1f}%   1回あたり {sf/n*100:.3f}%")
print(f"  控えめな実物の面（スキュー半分）          : {sm*100:+.1f}%   1回あたり {sm/n*100:.3f}%  差 {(sm-sf)*100:+.1f}%")
print(f"  実物に近い面（典型のスキュー）            : {sr*100:+.1f}%   1回あたり {sr/n*100:.3f}%  差 {(sr-sf)*100:+.1f}%")
sim = vs.simulate(); ser = sim["trades"][vs.LEG]; tot = sum(ser)
print(f"\n今の帳簿の利益合計 {tot*100:+.1f}% → 年{tot/yrs*100:+.2f}%")
for lab, s in (("控えめな面", sm), ("実物に近い面", sr)):
    t2 = tot + (s - sf)
    print(f"  {lab}で値付けし直すと: 合計{t2*100:+.1f}%  年{t2/yrs*100:+.2f}%")
print("\n※この面の形は『S&P500の典型』を置いただけで、実測ではない。実際の板を1枚も見ていない。")
