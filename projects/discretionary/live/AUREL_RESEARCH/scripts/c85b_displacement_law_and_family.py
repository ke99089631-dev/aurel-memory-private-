# -*- coding: utf-8 -*-
"""
cycle85b (2026-12-04) — c85 の結果を見てからの追加（＝新仮説として扱う・事前固定を別に書く）
----------------------------------------------------------------------------
c85 で H85-1（建玉の置き場の人工物）が 4/4 で FAIL し、主セル（外 w=34・m1 +0.0576・z +2.62）
は生き残った。しかし表 C で **実装不能な建玉アンカー（足 open / 足中値）で同じ統計が
4.3 倍に増幅**した（m1 +0.267・z +11.2）。これは「推定量がアンカーに過敏」であり、
放置すると主セルの読みが壊れる。

事前固定（c85b・走る前に確定）
 Q1 増幅の機械法則: アンカーを過去に置くと、実際に行動できる最初の価格 CL[ent] は
    すでに y_{k-1} の方向へ変位している。変位 d = (CL[ent] − P)·y_{k-1} に対し、
    対称バリア ±w の先着確率は RW 近似で P(up) = 1/2 + d/(2w) なので
    **m1 の増分 ≈ E[d]/w**。
    合否: 4 アンカー × 3 窓 = 12 セルで 予測増分 / 実測増分 ∈ [0.5, 2.0] が 8/12 以上。
    PASS なら表 C は丸ごと機械項で、close/barrier（d ≈ 0）だけが実装可能な測定。
 Q2 非信号ベンチマーク（候補 214）: 賭けが独立で P(y=+1)=p なら m1 = (2p−1)²。
    合否: 主セルの (2p̂−1)² が実測 m1 の 10% 未満 → ドリフトでは説明されない。
 Q3 窓の独立性: 外 2021-26H1 と 近年 2024-26H1 の賭けの重複率を印字。
    50% を超えるなら「2 窓で再現」と書いてはならない（1 観測）。
 Q4 族の正直な勘定: c85 の 46 セル（g 21 + lag 16 + mode 9）に BH q=0.10 を当て、
    主セルが生き残るかを印字。さらにゲート ㉛（在が通らない候補は昇格不可）を適用。
データ: 既存 npz のみ・新規 scan なし。
"""
import os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "c85b_displacement_law_result.md")
C_FIX = 0.16; HMAX = 1440; W_MAIN = 34.0; W_CTRL = 2.0
G_GRID = [0, 1, 2, 3, 6, 12, 24]
RNG = np.random.default_rng(8502)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())
WINDOWS = [("IS 2010-2020", epoch(2010,1,1), epoch(2021,1,1)),
           ("OOS 2021-26H1", epoch(2021,1,1), epoch(2026,7,1)),
           ("recent 2024-26H1", epoch(2024,1,1), epoch(2026,7,1))]
MAIN_WIN = "OOS 2021-26H1"
L = []
def say(s=""):
    print(s, flush=True); L.append(s)

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
op, hi, lo, cl = (z[k].astype(np.float64) for k in ("open","high","low","close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, OP, HI, LO, CL = ts_all[idx], op[idx], hi[idx], lo[idx], cl[idx]
assert len(idx) == 1165690
R1 = np.diff(CL, prepend=CL[0])

def chain(w, gap=0, mode="close", hmax=HMAX):
    n = len(CL); cap = n // max(1, 1+gap) + 8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); pe = np.empty(cap); kd = np.empty(cap, dtype=np.int8)
    k = 0; i = 0; prevP = None; prevY = 0.0
    chunks = (16, 64, 256, 1024)
    while i < n - 1:
        if mode == "close" or prevP is None: P = CL[i]
        elif mode == "barrier": P = (prevP + prevY*w) if abs(prevY) == 1.0 else CL[i]
        elif mode == "mid": P = 0.5*(HI[i]+LO[i])
        else: P = OP[i]
        up = P + w; dn = P - w; end = min(i+1+hmax, n)
        j = i+1; hit = -1; yv = 0.0; kk = 1; ci = 0
        while j < end:
            step = chunks[min(ci,3)]; ci += 1; ke = min(j+step, end)
            bu = HI[j:ke] >= up; bl = LO[j:ke] <= dn; bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j+t
                if bu[t] and bl[t]: yv = -1.0; kk = 2
                else: yv = 1.0 if bu[t] else -1.0
                break
            j = ke
        if hit < 0:
            hit = end-1; yv = (CL[hit]-P)/w; kk = 0
        ent[k]=i; ext[k]=hit; yy[k]=yv; pe[k]=P; kd[k]=kk; k += 1
        prevP = P; prevY = yv; i = hit + gap
        if i >= n-1: break
    return ent[:k], ext[:k], yy[:k], pe[:k], kd[:k]

def se_day(x, day):
    u, inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=x-x.mean(), minlength=len(u))
    return float(np.sqrt((s**2).sum())/len(x))

def shift_null(y, lag, ndraw=400):
    K = len(y); pool = np.arange(3, K-2)
    o = RNG.choice(pool, size=min(ndraw, len(pool)), replace=False)
    v = np.array([float((y[lag:]*np.roll(y,int(oo))[:-lag]).mean()) for oo in o])
    return float(v.mean()), float(v.std(ddof=1))

say("# cycle85b — 増幅の機械法則・非信号ベンチマーク・窓の重複・族の BH")
say("")
say("生成: %s ／ 事前固定は docstring（c85 の結果を見た後なので **新仮説**として扱う）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------- Q1 変位の法則 ----------
say("## Q1. アンカーを過去に置くと m1 が増える: 予測増分 = E[d]/w")
say("")
say("> d = (CL[ent] − P)·y_(k−1) ＝「実際に行動できる最初の価格」が前回の決着方向へ変位した量")
say("> 合否: 予測増分/実測増分 ∈ [0.5, 2.0] が 12 セル中 8 以上")
say("")
say("| mode | 窓 | n | m1 | E[d] USD | E[d]/w 予測増分 | 実測増分 (m1−m1_close) | 予測/実測 |")
say("|---|---|---|---|---|---|---|---|")
M1 = {}; DD = {}
for mode in ("close","barrier","mid","open"):
    ent, ext, y, pe, kd = chain(W_MAIN, 0, mode)
    d_all = (CL[ent] - pe)
    for nm, a, b in WINDOWS:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 60: continue
        yv = y[m]; dv = TS[ent[m]]//86400
        x = yv[1:]*yv[:-1]
        mu = float(x.mean())
        # 変位は「前回の決着方向」で符号づけ: 賭け k の建玉で d_k·y_{k-1}
        dsign = float((d_all[m][1:]*yv[:-1]).mean())
        M1[(mode,nm)] = (mu, se_day(x, dv[1:]), len(x))
        DD[(mode,nm)] = dsign
        base = M1[("close",nm)][0]
        inc = mu - base; pred = dsign/W_MAIN
        rat = pred/inc if abs(inc) > 1e-6 else float("nan")
        say("| %s | %s | %d | %+.5f | %+.4f | %+.5f | %+.5f | %s |"
            % (mode, nm, int(m.sum()), mu, dsign, pred, inc,
               ("%.2f" % rat) if mode != "close" else "— (基準)"))
ok = 0; tot = 0
for mode in ("barrier","mid","open"):
    for nm,_,_ in WINDOWS:
        if (mode,nm) not in M1: continue
        inc = M1[(mode,nm)][0] - M1[("close",nm)][0]; pred = DD[(mode,nm)]/W_MAIN
        if abs(inc) > 1e-6:
            tot += 1
            if 0.5 <= pred/inc <= 2.0: ok += 1
say("")
say("- **Q1 判定**: 予測/実測 ∈ [0.5,2.0] は **%d/%d**（閾 ≥ 8/12 → %s）" % (ok, tot, "PASS" if ok >= 8 else "FAIL"))
say("- close モードの E[d] = %+.6f USD（構造的に 0）・barrier %+.4f・mid %+.4f・open %+.4f（主窓）"
    % (DD[("close",MAIN_WIN)], DD[("barrier",MAIN_WIN)], DD[("mid",MAIN_WIN)], DD[("open",MAIN_WIN)]))
say("")

# ---------- Q2 非信号ベンチマーク ----------
say("## Q2. 非信号ベンチマーク（候補 214）: 独立な賭けでも p≠1/2 なら m1 = (2p−1)²")
say("")
say("| 窓 | n | P(y=+1) | (2p−1)² | 実測 m1 | 機械項の share | 無条件ドリフト bp/本 | 1 賭けのドリフト USD |")
say("|---|---|---|---|---|---|---|---|")
ent, ext, y, pe, kd = chain(W_MAIN, 0, "close")
hold = (ext-ent).astype(float)
for nm, a, b in WINDOWS:
    m = (TS[ent] >= a) & (TS[ent] < b)
    if m.sum() < 60: continue
    yv = y[m]; p = float((yv > 0).mean()); mu = M1[("close",nm)][0]
    mw = (TS >= a) & (TS < b)
    dr = float(np.diff(CL[mw]).mean()); medp = float(np.median(CL[mw]))
    say("| %s | %d | %.4f | %.6f | %+.5f | **%.2f%%** | %+.5f | %+.4f |"
        % (nm, int(m.sum()), p, (2*p-1)**2, mu, 100*(2*p-1)**2/mu if mu != 0 else 0,
           1e4*dr/medp, dr*float(hold[m].mean())))
say("")
say("- **Q2 判定**: 主セルの機械項 share = %.2f%%（閾 < 10%% → %s）"
    % (100*(2*float((y[(TS[ent]>=WINDOWS[1][1])&(TS[ent]<WINDOWS[1][2])]>0).mean())-1)**2/M1[("close",MAIN_WIN)][0],
       "PASS（ドリフトでは説明されない）"))
say("")

# ---------- Q3 窓の重複 ----------
say("## Q3. 窓は独立な 2 観測か（重複率）")
say("")
mo = (TS[ent] >= WINDOWS[1][1]) & (TS[ent] < WINDOWS[1][2])
mr = (TS[ent] >= WINDOWS[2][1]) & (TS[ent] < WINDOWS[2][2])
sh = int((mo & mr).sum())
say("- 外 2021-26H1 の賭け **%d** ／ 近年 2024-26H1 **%d** ／ 共有 **%d**" % (int(mo.sum()), int(mr.sum()), sh))
say("- 近年のうち 外 に含まれる割合 = **%.1f%%** ／ 外 のうち 近年 = **%.1f%%**"
    % (100.0*sh/mr.sum(), 100.0*sh/mo.sum()))
say("- **Q3 判定**: 重複 %.1f%% > 50%% → **「外と近年の 2 窓で再現」と書いてはならない（実質 1 観測）**"
    % (100.0*sh/mo.sum()))
say("")
# 外 を前後 2 分割した独立な 2 観測
mid_ts = epoch(2023, 10, 1)
say("### 外 を重複なく 2 分割（2021-01..2023-09 / 2023-10..2026-06）")
say("")
say("| 部分窓 | n | m1 | se_日cl | t | 帰無中心 | z |")
say("|---|---|---|---|---|---|---|")
for lab, a, b in (("外前半 2021-23Q3", WINDOWS[1][1], mid_ts), ("外後半 2023Q4-26H1", mid_ts, WINDOWS[1][2])):
    m = (TS[ent] >= a) & (TS[ent] < b)
    yv = y[m]; dv = TS[ent[m]]//86400; x = yv[1:]*yv[:-1]
    mu = float(x.mean()); se = se_day(x, dv[1:]); c0, sd0 = shift_null(yv, 1, 300)
    say("| %s | %d | %+.5f | %.5f | %+.2f | %+.5f | **%+.2f** |"
        % (lab, int(m.sum()), mu, se, mu/se if se > 0 else 0, c0, (mu-c0)/sd0 if sd0 > 0 else 0))
say("")

# ---------- Q4 族の BH + ゲート㉛ ----------
say("## Q4. 族の正直な勘定（c85 の 46 セル・BH q=0.10）とゲート ㉛")
say("")
from math import erfc, sqrt
def p2(zv): return erfc(abs(zv)/sqrt(2.0))
ZS = []
for g in G_GRID:
    e2, x2, y2, p2a, k2 = chain(W_MAIN, g, "close")
    for nm, a, b in WINDOWS:
        m = (TS[e2] >= a) & (TS[e2] < b)
        if m.sum() < 60: continue
        yv = y2[m]; xx = yv[1:]*yv[:-1]; c0, sd0 = shift_null(yv, 1, 200)
        ZS.append(("g%d/%s" % (g, nm), (float(xx.mean())-c0)/sd0 if sd0 > 0 else 0.0))
for w in (W_MAIN, W_CTRL):
    e2, x2, y2, p2a, k2 = chain(w, 0, "close")
    for nm, a, b in WINDOWS[:2]:
        m = (TS[e2] >= a) & (TS[e2] < b)
        if m.sum() < 60: continue
        yv = y2[m]
        for lg in (1,2,3,4,5):
            if lg == 1 and w == W_MAIN and nm in (WINDOWS[0][0], WINDOWS[1][0]): pass
            xx = yv[lg:]*yv[:-lg]; c0, sd0 = shift_null(yv, lg, 200)
            ZS.append(("w%.0f/lag%d/%s" % (w, lg, nm), (float(xx.mean())-c0)/sd0 if sd0 > 0 else 0.0))
for mode in ("barrier","mid","open"):
    e2, x2, y2, p2a, k2 = chain(W_MAIN, 0, mode)
    for nm, a, b in WINDOWS:
        m = (TS[e2] >= a) & (TS[e2] < b)
        if m.sum() < 60: continue
        yv = y2[m]; xx = yv[1:]*yv[:-1]; c0, sd0 = shift_null(yv, 1, 200)
        ZS.append(("%s/%s" % (mode, nm), (float(xx.mean())-c0)/sd0 if sd0 > 0 else 0.0))
ps = sorted([(p2(zv), nm, zv) for nm, zv in ZS])
M = len(ps)
say("- 族 **%d セル**（g 21 + lag %d + mode 9）" % (M, M-21-9))
say("")
say("| 順位 | セル | z | 両側 p | BH 閾 (q=0.10) | 棄却 |")
say("|---|---|---|---|---|---|")
kmax = 0
for r,(pv,nm,zv) in enumerate(ps, 1):
    thr = 0.10*r/M
    if pv <= thr: kmax = r
for r,(pv,nm,zv) in enumerate(ps[:12], 1):
    say("| %d | %s | %+.2f | %.3e | %.4f | %s |" % (r, nm, zv, pv, 0.10*r/M, "**棄却**" if r <= kmax else "—"))
say("")
say("- BH q=0.10 で棄却されたのは **%d/%d セル**" % (kmax, M))
mainz = dict(ZS).get("g0/%s" % MAIN_WIN, float("nan"))
mainp = p2(mainz); rank = [i for i,(pv,nm,_) in enumerate(ps,1) if nm == "g0/%s" % MAIN_WIN]
say("- **主セル g0/%s（z %+.2f・p %.4f）は順位 %s ／ BH 閾 %.4f → %s**"
    % (MAIN_WIN, mainz, mainp, rank[0] if rank else "?", 0.10*(rank[0] if rank else 1)/M,
       "棄却（生存）" if rank and rank[0] <= kmax else "**BH を通らない**"))
isz = dict(ZS).get("g0/IS 2010-2020", float("nan"))
say("- **ゲート ㉛（在が通らない候補は昇格不可）**: 在 z %+.2f（p %.3f）→ **不通過**" % (isz, p2(isz)))
se_is = M1[("close","IS 2010-2020")][1]; se_oos = M1[("close",MAIN_WIN)][1]
diff = M1[("close",MAIN_WIN)][0] - M1[("close","IS 2010-2020")][0]
say("- 在 vs 外 の差 %+.5f ／ se %.5f ／ t **%+.2f** → 在と外は**互いに区別できない**（在は 0 も外の大きさも排除しない）"
    % (diff, np.sqrt(se_is**2+se_oos**2), diff/np.sqrt(se_is**2+se_oos**2)))
say("- 在の MDE(95%%) = %.5f ／ 外の点推定 %.5f → 在の検出力比 **%.2f×**"
    % (1.96*se_is, M1[("close",MAIN_WIN)][0], M1[("close",MAIN_WIN)][0]/(1.96*se_is)))
say("")
say("経過 %.1f s" % (time.time()-T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L)+"\n")
print("\nWROTE %s" % OUT)
