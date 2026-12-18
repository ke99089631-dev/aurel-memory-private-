# 保険売り(vol_sell)を仕分けの3つの物差しで見る: 寸法 / コスト / 後出し。読取専用(simulate は保存しない)。
import sys, os, math, json, statistics as st
sys.path.insert(0, r"C:\Users\user\AssetEmpire\empire")
from circulation import vol_sell as vs

sim = vs.simulate()
ser = sim["trades"][vs.LEG]; dates = sim["dates"]
print(f"窓 {sim['window'][0]}〜{sim['window'][1]}  日数{sim['n_days']}  "
      f"売った月{sim['cycles_sold']}  休んだ月{sim['cycles_skipped']}  払ったコスト合計{sim['cost_paid']*100:.3f}%")
yrs = (len(ser)/252.0)
tot = sum(ser)
eq = pk = dd = 0.0
for x in ser:
    eq += x; pk = max(pk, eq); dd = min(dd, eq-pk)
sd = st.pstdev(ser)
print(f"合計 {tot*100:+.1f}%  年{tot/yrs*100:+.2f}%  揺れ{sd*math.sqrt(252)*100:.1f}%  "
      f"安定度{(tot/yrs)/(sd*math.sqrt(252)):.2f}  最大落ち幅{dd*100:.2f}%")

# 月ごと・年ごと
mon = {}
for d, x in zip(dates, ser): mon[d[:7]] = mon.get(d[:7], 0.0) + x
yr = {}
for k, v in mon.items(): yr[k[:4]] = yr.get(k[:4], 0.0) + v
worst = sorted(mon.items(), key=lambda kv: kv[1])[:8]
print("\n最悪の月 8つ:", "  ".join(f"{k} {v*100:+.2f}%" for k, v in worst))
for k in ("1998-08", "2000-04", "2001-09", "2008-09", "2008-10", "2010-05", "2011-08", "2015-08",
          "2018-02", "2018-12", "2020-02", "2020-03", "2022-06", "2024-08", "2025-04"):
    if k in mon: print(f"  危機の月 {k}: {mon[k]*100:+.2f}%")
print("\n年ごと:", "  ".join(f"{k}{v*100:+.1f}" for k, v in sorted(yr.items())))

# サイクル明細を取り直す（simulate は last_cycles しか返さないので自前で再現）
closes = vs._bar_closes(vs.UNDERLYING)
print(f"\n直近の様子: {json.dumps(sim['positions'][vs.LEG].get('open_cycle'), ensure_ascii=False)}")
print(f"最後の6サイクル: {json.dumps(sim['last_cycles'], ensure_ascii=False)[:600]}")

# コストの感度: 今は 4本 x 0.5bp = 2bp/回。現実はもっと高い。
n = sim["cycles_sold"]
print(f"\n--- コストの感度（売った月 {n} 回・1回あたりの上乗せ）---")
for bps in (0.5, 2, 5, 10, 20):
    extra = n * 4 * bps/1e4
    print(f"  権利1本あたり{bps:>4.1f}bp → 年{ (tot - (extra - sim['cost_paid']))/yrs*100:+.2f}%")
