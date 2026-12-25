# -*- coding: utf-8 -*-
"""[c143] PROBE — 母数と被覆のみ。応答（RV/R）には一切触れない。
目的: 「カレンダー由来の日次ラベル」の前方被覆と、各ラベルの日数を事前固定の前に確定する。
読取のみ。"""
import os, sys, json, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rf137_common as C

ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
FREEZE = "2026-12-24 12:30:00"
out = {}

# ---------- 1. 外部カレンダー・ファイルの前方被覆 ----------
def readdates(fn):
    ds = []
    with open(os.path.join(MAC, fn), encoding="utf-8") as f:
        next(f)
        for line in f:
            line = line.strip()
            if line:
                ds.append(line.split(",")[0])
    return sorted(set(ds))

fomc = readdates("FOMC_dates.csv")
cpi = readdates("CPI_dates.csv")
out["calendar_files"] = {
    "FOMC": dict(n=len(fomc), first=fomc[0], last=fomc[-1]),
    "CPI": dict(n=len(cpi), first=cpi[0], last=cpi[-1]),
}

# ---------- 2. 16年 M5 キャッシュの日次インデックス（本数のみ） ----------
z = np.load(os.path.join(MAC, "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64)
days = np.array([datetime.datetime.fromtimestamp(int(t), datetime.timezone.utc).strftime("%Y-%m-%d")
                 for t in ts])
uq, idx, cnt = np.unique(days, return_index=True, return_counts=True)
out["m5_cache"] = dict(bars=int(len(ts)), days=int(len(uq)), first=str(uq[0]), last=str(uq[-1]),
                       bars_per_day_p05=float(np.percentile(cnt, 5)),
                       bars_per_day_p50=float(np.percentile(cnt, 50)),
                       bars_per_day_p95=float(np.percentile(cnt, 95)),
                       days_ge_200bars=int((cnt >= 200).sum()))

# ---------- 3. カレンダー・ラベルの日数（応答に触れない） ----------
def dow(d):
    return datetime.datetime.strptime(d, "%Y-%m-%d").weekday()

def label_counts(daylist):
    dl = sorted(daylist)
    bymonth = {}
    for d in dl:
        bymonth.setdefault(d[:7], []).append(d)
    mend, mfirst = set(), set()
    for m, v in bymonth.items():
        for d in v[-2:]:
            mend.add(d)
        mfirst.add(v[0])
    # OPEX = 第3金曜
    opex = set()
    for m, v in bymonth.items():
        fr = [d for d in v if dow(d) == 4]
        if len(fr) >= 3:
            opex.add(fr[2])
    labs = {
        "MON": [d for d in dl if dow(d) == 0],
        "MEND": [d for d in dl if (d in mend or d in mfirst)],
        "OPEX": sorted(opex),
        "FOMC": [d for d in dl if d in set(fomc)],
        "CPI": [d for d in dl if d in set(cpi)],
    }
    return {k: len(v) for k, v in labs.items()}, labs

cache_days = [str(d) for d, c in zip(uq, cnt) if c >= 200]
cc, _ = label_counts(cache_days)
out["label_counts_16y"] = dict(n_days=len(cache_days), **cc)

# ---------- 4. ライブ台帳の取引日とラベル日数 ----------
for lane, fn in C.LANES:
    rows, byday = C.load_lane(fn, freeze=FREEZE)
    tdays = sorted(set(r["day"] for r in rows))
    lc, labs = label_counts(tdays)
    out.setdefault("live", {})[lane] = dict(
        n_trades=len(rows), n_tdays=len(tdays), first=tdays[0], last=tdays[-1],
        label_days=lc, fomc_days=labs["FOMC"], opex_days=labs["OPEX"], cpi_days=labs["CPI"])

print(json.dumps(out, ensure_ascii=False, indent=1))
with open(os.path.join(ROOT, "data", "c143_probe.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
