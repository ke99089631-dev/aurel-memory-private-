# -*- coding: utf-8 -*-
"""[rf143] 構造プローブ — 応答(LRV/LRNG/RET)に一切触れない。
目的: 事前固定を書く前に「反証の母数」だけを測る。
  (1) 日内の活動バー数（lr!=0 の本数）の曜日別分布 = c143 の `cnt_in>=200` が効いているか
  (2) FOMC_dates.csv の構成（年あたり本数・曜日・臨時会合の候補）
  (3) c143 の巡回帰無 cyclic_null が実際に生む「ラベル重なり」構造（応答不使用）
  (4) MEND/OPEX の定義揺らぎ = 日数のみ
読取のみ・新規 scan ゼロ・書込は AUREL_RESEARCH/ 配下のみ。
"""
import os, sys, json, time, datetime
import numpy as np

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
OUT = {}


def dow(d):
    return datetime.datetime.strptime(d, "%Y-%m-%d").weekday()


# ---- npz（c143 と同一の読み方） ----
z = np.load(os.path.join(MAC, "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64)
cl = z["close"]
dayi = ts // 86400
uq, inv = np.unique(dayi, return_inverse=True)
nd = len(uq)
lr = np.zeros(len(ts)); lr[1:] = np.diff(np.log(cl))
newday = np.empty(len(ts), bool); newday[0] = True; newday[1:] = inv[1:] != inv[:-1]
lr[newday] = 0.0
cnt_in = np.bincount(inv, weights=(~newday).astype(float), minlength=nd)      # c143 の分母
nact = np.bincount(inv, weights=((lr != 0) & (~newday)).astype(float), minlength=nd)  # 実活動バー数
absr = np.bincount(inv, weights=np.abs(lr), minlength=nd)

dstr = np.array([datetime.datetime.fromtimestamp(int(x) * 86400, datetime.timezone.utc).strftime("%Y-%m-%d")
                 for x in uq])
wd = np.array([dow(d) for d in dstr])
keep = (wd <= 4) & (absr > 0) & (cnt_in >= 200)      # c143 の keep（そのまま）
OUT["c143_keep"] = dict(n_keep=int(keep.sum()),
                        n_dropped_by_cnt_in=int((((wd <= 4) & (absr > 0)) & ~(cnt_in >= 200)).sum()),
                        cnt_in_min=float(cnt_in[wd <= 4].min()), cnt_in_max=float(cnt_in.max()),
                        note="cnt_in>=200 が 1 日も落としていなければフィルタは不活性")

dk, wk, nk = dstr[keep], wd[keep], nact[keep]
byw = {}
for w in range(5):
    s = wk == w
    byw[["Mon", "Tue", "Wed", "Thu", "Fri"][w]] = dict(
        n_days=int(s.sum()), nact_p01=float(np.percentile(nk[s], 1)),
        nact_p05=float(np.percentile(nk[s], 5)), nact_p50=float(np.percentile(nk[s], 50)),
        n_lt_100=int((nk[s] < 100).sum()), n_lt_150=int((nk[s] < 150).sum()),
        n_lt_200=int((nk[s] < 200).sum()), n_lt_250=int((nk[s] < 250).sum()))
OUT["activity_by_weekday"] = byw
OUT["activity_overall"] = dict(p50=float(np.median(nk)), n_lt_200=int((nk < 200).sum()),
                               n_lt_250=int((nk < 250).sum()), n_days=int(len(nk)))

# 低活動日が曜日のどこに集まるか（純粋に度数）
low = nk < 200
OUT["low_activity_days_by_weekday"] = {["Mon", "Tue", "Wed", "Thu", "Fri"][w]: int((low & (wk == w)).sum())
                                       for w in range(5)}
OUT["low_activity_sample_dates"] = sorted(dk[low].tolist())[:25]
OUT["low_activity_mmdd_top"] = {}
mmdd = {}
for d in dk[low]:
    mmdd[d[5:]] = mmdd.get(d[5:], 0) + 1
OUT["low_activity_mmdd_top"] = dict(sorted(mmdd.items(), key=lambda kv: -kv[1])[:15])

# ---- FOMC ファイルの構成 ----
fo = []
with open(os.path.join(MAC, "FOMC_dates.csv"), encoding="utf-8") as f:
    hdr = next(f)
    for line in f:
        line = line.strip()
        if line:
            fo.append(line.split(",")[0])
OUT["FOMC_header"] = hdr.strip()
peryear = {}
for d in fo:
    peryear[d[:4]] = peryear.get(d[:4], 0) + 1
OUT["FOMC_per_year"] = peryear
OUT["FOMC_dow"] = {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][dow(d)]: sum(1 for x in fo if dow(x) == dow(d))
                   for d in fo}
OUT["FOMC_non_wed"] = sorted([d for d in fo if dow(d) != 2])
OUT["FOMC_years_gt8"] = {y: n for y, n in peryear.items() if n > 8}

# ---- c143 の巡回帰無が作るラベル重なり（応答不使用・ラベルだけ） ----
yrA = np.array([int(d[:4]) for d in dk])
MON = (wk == 0)
uy = np.unique(yrA)
groups = [np.where(yrA == y)[0] for y in uy]
maxs = min(min(len(g) for g in groups), 250)
glen = {int(y): int(len(g)) for y, g in zip(uy, groups)}
OUT["cyclic_groups"] = dict(n_groups=len(groups), maxs=int(maxs), n_shifts=int(maxs - 1),
                            group_len=glen,
                            multiplier_m={int(y): int(1 + (len(g) % 7)) for y, g in zip(uy, groups)})
ov = []
for sh in range(1, maxs):
    Lp = MON.copy()
    for g in groups:
        Lp[g] = np.roll(MON[g], sh * (1 + (len(g) % 7)) % max(len(g), 1))
    ov.append(float((Lp & MON).sum() / MON.sum()))     # 月曜に写った割合（1.0 = 帰無が対立と一致）
ov = np.array(ov)
OUT["cyclic_MON_overlap"] = dict(mean=float(ov.mean()), max=float(ov.max()), min=float(ov.min()),
                                 n_ge_0p5=int((ov >= 0.5).sum()), n_ge_0p8=int((ov >= 0.8).sum()),
                                 first20=[round(v, 4) for v in ov[:20].tolist()],
                                 expected_if_random=float(MON.sum() / len(MON)))
# 単純ロール（multiplier なし）での重なり周期 = 取引日インデックス上の月曜の周期
ov2 = []
for sh in range(1, 31):
    Lp = MON.copy()
    for g in groups:
        Lp[g] = np.roll(MON[g], sh)
    ov2.append(float((Lp & MON).sum() / MON.sum()))
OUT["plainroll_MON_overlap_sh1to30"] = [round(v, 4) for v in ov2]

# ---- MEND / OPEX の定義揺らぎ（日数だけ） ----
dl = sorted(dk.tolist())
bym = {}
for d in dl:
    bym.setdefault(d[:7], []).append(d)
var = {}
for nlast in (1, 2, 3):
    for nfirst in (0, 1, 2):
        s = set()
        for m, v in bym.items():
            for d in v[-nlast:]:
                s.add(d)
            for d in v[:nfirst]:
                s.add(d)
        var[f"last{nlast}_first{nfirst}"] = len(s)
OUT["MEND_variants_ndays"] = var
op = {}
for which in (1, 2, 3, 4):
    s = set()
    for m, v in bym.items():
        fr = [d for d in v if dow(d) == 4]
        if len(fr) >= which:
            s.add(fr[which - 1])
    op[f"friday_{which}"] = len(s)
OUT["OPEX_variants_ndays"] = op

OUT["runtime_sec"] = round(time.time() - T0, 1)
with open(os.path.join(ROOT, "data", "rf143_probe.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(json.dumps(OUT, ensure_ascii=False, indent=1, default=float))
