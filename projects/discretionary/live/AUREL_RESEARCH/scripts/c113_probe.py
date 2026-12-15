# -*- coding: utf-8 -*-
"""[cycle113 probe] 既存キャッシュの衛生確認のみ（新規 scan 禁止）。"""
import os, json, time
import numpy as np, datetime as dt
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); LIVE=os.path.dirname(ROOT)
t0=time.time()
z=np.load(os.path.join(ROOT,"data","macro","XAU_m5_ohlc.npz"))
print("keys:",list(z.keys()))
ts=z["ts"].astype(np.int64)
print("n bars:",len(ts),"load %.1fs"%(time.time()-t0))
print("start",dt.datetime.fromtimestamp(ts[0],dt.timezone.utc),"end",dt.datetime.fromtimestamp(ts[-1],dt.timezone.utc))
d=np.diff(ts); import collections
print("diff counter top:",collections.Counter(d.tolist()).most_common(6))
for k in z.keys():
    a=z[k]; print(" ",k,a.dtype,a.shape,("%.3f..%.3f"%(float(a.min()),float(a.max())) if k!="ts" else ""))
c=z["close"].astype(float); o=z["open"].astype(float)
flat=np.mean(np.diff(c)==0.0); print("flat(close diff==0) %.4f"%flat)
# 週末スロットが格子に含まれるか: 曜日別の flat 率
wd=np.array([dt.datetime.fromtimestamp(int(t),dt.timezone.utc).weekday() for t in ts[::97]])
print("weekday sample counts:",collections.Counter(wd.tolist()))
# 台帳の週末跨ぎ本数を数えるための最小確認
LED=os.path.join(LIVE,"setup_ledger.jsonl")
print("ledger exists",os.path.exists(LED), os.path.getsize(LED))
SP=os.path.join(LIVE,"spread_log.jsonl")
print("spread_log size",os.path.getsize(SP))
with open(SP,"r",encoding="utf-8",errors="replace") as f:
    first=f.readline().strip()
print("spread_log first:",first[:300])
print("probe %.1fs"%(time.time()-t0))
