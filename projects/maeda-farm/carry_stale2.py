# 金利が2025-07で止まっている影響: 直近1年の中身を割る。読取専用。
import importlib, sys, io, os, datetime
sys.argv=['x']
src = io.open("carry_check.py",encoding="utf-8").read()
# print を黙らせて run() だけ使う
ns = {}
head = src.split("R = run()")[0]
exec(compile(head.replace('print(','(lambda *a,**k: None)('),"carry_head","exec"), ns)
run = ns["run"]
a = run(); b = run(no_carry=True)
for k,lbl in ((252,"直近1年"),(505,"金利が止まってからの期間(約2年)"),(1260,"直近5年")):
    pa=a['port'][-k:]; pb=b['port'][-k:]; d=a['dates'][-k:]
    y=(datetime.date.fromisoformat(d[-1])-datetime.date.fromisoformat(d[0])).days/365.25
    print(f"{lbl:34} ({d[0]}〜{d[-1]})  全部 年{sum(pa)/y*100:+6.2f}%  値動きだけ 年{sum(pb)/y*100:+6.2f}%  金利差ぶん 年{(sum(pa)-sum(pb))/y*100:+6.2f}%")
# 2025-08以降（金利が凍った後）だけ
ii=[i for i,dd in enumerate(a['dates']) if dd>='2025-08-01']
d=[a['dates'][i] for i in ii]
y=(datetime.date.fromisoformat(d[-1])-datetime.date.fromisoformat(d[0])).days/365.25
pa=[a['port'][i] for i in ii]; pb=[b['port'][i] for i in ii]
print(f"\n金利が凍った後だけ ({d[0]}〜{d[-1]}・{len(d)}日/{y:.2f}年)")
print(f"  全部 年{sum(pa)/y*100:+.2f}%   値動きだけ 年{sum(pb)/y*100:+.2f}%   凍った金利差ぶん 年{(sum(pa)-sum(pb))/y*100:+.2f}%")
