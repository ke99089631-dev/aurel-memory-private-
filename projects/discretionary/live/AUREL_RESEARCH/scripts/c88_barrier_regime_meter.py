# -*- coding: utf-8 -*-
"""
cycle88 (2026-12-07) — backlog cycle85 実験 A（持ち越し 4 サイクル目）をそのまま実行
=====================================================================================
標的 = c84/c85 の barrier 族（金 M5 close・対称バリア ±w・連鎖）の唯一の生存セル
       「m1 = mean(y_t · y_{t-1}) > 0（＝前の賭けの決着方向への継続）」。

c85 の自己反証（§5）: 生存は **事後に引いた期間ラベル**（S1 2010-15 / S4 2023Q4-26H1）に
乗っていて、符号は 2/4 に割れ、プール z +1.90・異質性 Q p 0.020（＝ w 尺度の定数ではない）。
backlog cycle85 実験 A 逐語:
  「レジームを事後の期間でなく客観メーターで切る。既存 data/macro/XAU_daily_er* の
    建玉日 ER（または RV）三分位を事前固定し、ローリング σ₁ で w = 24.1σ₁ にして m1 を測る。
    期間ラベルを一切使わない。走る前に両群の MDE を印字。両群とも MDE 以下なら『測れない』で終える。」

------------------------------------------------------------------------------------
事前固定（走る前に確定・以後変更しない）
------------------------------------------------------------------------------------
[母数] XAU_m5_ohlc.npz の有効足（ts 差 300 ∧ close 変化 ≠ 0）= 1165690 本（c84/c85 と同一）。
       新規 M5 scan なし・新規 path キャッシュなし・既存 npz と既存 CSV のみ。

[幅]   c85c の「窓ごとの定数 w」を **ローリング**に置き換える（期間ラベルの排除）:
         σ₁(i) = 1.2533 × mean|Δclose| over 直前 N=2000 有効足（厳密に過去・i を含まない）
         w_i   = 24.1 × σ₁(i)      （24.1 = c85 主セルの無次元幾何）
       → 全期間で w/σ₁ ≡ 24.1。c85c が 4 期間で 50.0/56.8/42.1/16.8 と 3.4 倍動いた欠陥を構造的に消す。

[連鎖] 建玉 = 有効足の close、バリア ±w_i、打切り hmax=1440 本。
       tie（同一足で両側接触）→ y = −1（保守・c84/c85 と同一）。
       TIME → y = (close_exit − P)/w（端数・c85 と同一）。次の建玉 = 直前の決着足。

[統計] 賭け t に対し x_t = y_t · y_{t-1}（= 建玉時に既知の y_{t-1} 方向に張る損益、単位 R）。
       m1 = mean(x)、se = 建玉日クラスタ SE、帰無 = y の巡回シフト（中心と sd を別々に印字・候補 213）。

[メーター] data/macro/XAU_daily_er.csv の er20。賭け t の建玉時刻 TS[ent_t] に対し
       **known ≤ TS[ent_t] の最終行**（searchsorted・pandas の datetime 単位の罠 c70 を回避）。
       三分位の切り口は **在のみで固定**し、外では再推定しない。
       期間ラベルは一切使わない（三分位の名前は LOW/MID/HIGH = ER 低/中/高）。

[窓] 在 = 建玉 ts < 2021-01-01 ／ 外 = 2021-01-01 .. 2026-07-01。

[主仮説] H88-A（レジーム局在・c85 の生存の救済仮説）:
       在で m1 が最大の三分位（在で選ぶ＝真 OOS）を主セルとし、
         (a) 外 z ≥ 2.0  かつ  (b) 外 m1 ≥ 0.5 × 在 m1
       の両方を満たせば PASS。
[対立] H88-B（メーター無関係）: 三分位間で m1 は平坦（異質性 Q が非有意）かつ主セルの外が (a)(b) に届かない。

[分解能の事前宣言・候補 150/200/93]
       参照効果 = c85 主セルの点推定 **+0.0576**。各セルで MDE = 2.8·se を印字し、
       **MDE > 0.0576 のセルは「判定不能」と宣言して結論に使わない**（走る前に機械的に適用）。
       候補 236: 「平坦」を主張する前に異質性 Q と **τ の 95% 上限** を印字する。

[プラセボ・反証（走る前に登記）]
       P1 偽メーター: er20 を暦で +180 日ずらして同じ三分位を当てる（分布と持続を保ったまま整列だけ壊す）。
          期待 = 本物より弱い。P1 が同大なら「三分位に切る操作そのもの」の産物。
       P2 陽性対照: 合成 y（y_t = y_{t-1} を確率 (1+δ)/2 で採用・δ=0.0576）を同じセル機構に通し回収率を印字。
       P3 期間組成: 各三分位の暦年組成を印字（メーターが期間ラベルの言い換えになっていないかの直視）。

[経済] 門 = 0.16 USD（c80 の固定 USD オーバーヘッド）÷ w_i → R 単位。m1 と門を並べる（候補 195）。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import erfc, sqrt

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
ERC = os.path.join(BASE, "data", "macro", "XAU_daily_er.csv")
OUT = os.path.join(BASE, "data", "c88_barrier_regime_meter.md")

C_FIX = 0.16
HMAX = 1440
TARGET_SIG = 24.1
NROLL = 2000
REF = 0.05761          # c85 主セルの点推定（参照効果）
RNG = np.random.default_rng(8801)
CHI95 = {1: 3.841, 2: 5.991, 3: 7.815, 4: 9.488, 5: 11.070}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

T_OOS = epoch(2021, 1, 1)
T_END = epoch(2026, 7, 1)

def p2(zv):
    return erfc(abs(zv) / sqrt(2.0))

def se_day(x, day):
    u, inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=x - x.mean(), minlength=len(u))
    return float(np.sqrt((s ** 2).sum()) / len(x))

def shift_null(y, lag=1, ndraw=400):
    K = len(y)
    pool = np.arange(3, K - 3)           # 候補 201: 退化オフセット（0, ±1, n-1）を除く
    if len(pool) < 10:
        return 0.0, float("nan")
    o = RNG.choice(pool, size=min(ndraw, len(pool)), replace=False)
    v = np.array([float((y[lag:] * np.roll(y, int(oo))[:-lag]).mean()) for oo in o])
    return float(v.mean()), float(v.std(ddof=1))

def tau_upper(ms, ses):
    """Q-profile: Q(tau) = chi2_.95(df) を満たす tau（上限）。"""
    df = len(ms) - 1
    if df < 1:
        return float("nan")
    tgt = CHI95[min(df, 5)]
    def Q(t):
        w = 1.0 / (ses ** 2 + t ** 2)
        mu = (w * ms).sum() / w.sum()
        return float((w * (ms - mu) ** 2).sum())
    if Q(0.0) <= tgt:
        lo, hi = 0.0, 1.0
        while Q(hi) > tgt:
            hi *= 2.0
            if hi > 10:
                return float("nan")
        # Q(0)<=tgt なら上限は Q が減る方向にしか動かない → 0 が上限
        return 0.0
    lo, hi = 0.0, 1.0
    while Q(hi) > tgt:
        hi *= 2.0
        if hi > 10:
            return float("nan")
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if Q(mid) > tgt:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)

# ---------------------------------------------------------------- 母数
z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, HI, LO, CL = ts_all[idx], hi[idx], lo[idx], cl[idx]
assert len(idx) == 1165690, len(idx)
n = len(CL)

# ---------------------------------------------------------------- ローリング σ₁
absd = np.abs(np.diff(CL))
cum = np.concatenate(([0.0], np.cumsum(absd)))      # cum[k] = Σ_{j<k} |Δ_j|
SIG = np.full(n, np.nan)
k = np.arange(NROLL, n)
SIG[k] = 1.2533 * (cum[k] - cum[k - NROLL]) / NROLL
W = TARGET_SIG * SIG

def chain_rolling(wvec, hmax=HMAX, i0=NROLL):
    cap = n // 2 + 8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); kd = np.empty(cap, dtype=np.int8); ww = np.empty(cap)
    kc = 0; i = i0; chunks = (16, 64, 256, 1024)
    while i < n - 1:
        w = wvec[i]
        if not np.isfinite(w) or w <= 0:
            i += 1; continue
        P = CL[i]; up = P + w; dn = P - w; end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; yv = 0.0; kk = 1; ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1; ke = min(j + step, end)
            bu = HI[j:ke] >= up; bl = LO[j:ke] <= dn; bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    yv = -1.0; kk = 2
                else:
                    yv = 1.0 if bu[t] else -1.0
                break
            j = ke
        if hit < 0:
            hit = end - 1; yv = (CL[hit] - P) / w; kk = 0
        ent[kc] = i; ext[kc] = hit; yy[kc] = yv; kd[kc] = kk; ww[kc] = w; kc += 1
        i = hit
        if i >= n - 1:
            break
    return ent[:kc], ext[:kc], yy[:kc], kd[:kc], ww[:kc]

ENT, EXT, Y, KD, WB = chain_rolling(W)
TSE = TS[ENT]
sel = (TSE < T_END)
ENT, EXT, Y, KD, WB, TSE = ENT[sel], EXT[sel], Y[sel], KD[sel], WB[sel], TSE[sel]
NB = len(Y)
DAY = TSE // 86400
HOLD = (EXT - ENT).astype(float)

# ---------------------------------------------------------------- メーター
raw = np.genfromtxt(ERC, delimiter=",", names=True)
m_known = raw["known"].astype(np.int64)
m_er20 = raw["er20"].astype(np.float64)
ok = np.isfinite(m_er20)
m_known, m_er20 = m_known[ok], m_er20[ok]
srt = np.argsort(m_known, kind="mergesort")
m_known, m_er20 = m_known[srt], m_er20[srt]

def meter_at(tsv, shift_days=0):
    """known <= ts（- shift）の最終行の er20。shift_days>0 は偽メーター（整列を壊す）。"""
    q = tsv - int(shift_days) * 86400
    pos = np.searchsorted(m_known, q, side="right") - 1
    out = np.full(len(tsv), np.nan)
    good = pos >= 0
    out[good] = m_er20[pos[good]]
    return out

ER = meter_at(TSE, 0)
ER_P = meter_at(TSE, 180)

# ---------------------------------------------------------------- セル推定
def cell_stats(mask, lagpair=True):
    """mask は賭け t（= x_t = y_t·y_{t-1} の添字 t>=1）に対する選択。"""
    xs = Y[1:] * Y[:-1]
    dd = DAY[1:]
    mm = mask[1:]
    if mm.sum() < 40:
        return None
    x = xs[mm]; d = dd[mm]
    mu = float(x.mean()); se = se_day(x, d)
    return dict(n=int(mm.sum()), m=mu, se=se, t=mu / se if se > 0 else 0.0,
                mde=2.8 * se, days=int(len(np.unique(d))))

def cell_null(mask, ndraw=300):
    """巡回シフト帰無: y 列全体を roll して同じ mask で m1 を取る（セル内の構造を保つ）。"""
    xs_idx = np.arange(1, NB)
    mm = mask[1:]
    sub = xs_idx[mm]
    pool = np.arange(3, NB - 3)
    o = RNG.choice(pool, size=min(ndraw, len(pool)), replace=False)
    v = np.empty(len(o))
    for q, oo in enumerate(o):
        Yr = np.roll(Y, int(oo))
        v[q] = float((Y[sub] * Yr[sub - 1]).mean())
    return float(v.mean()), float(v.std(ddof=1))

say("# cycle88 — barrier 族の生存セルを「客観メーター（建玉日 ER20 三分位）」で切る")
say("")
say("生成: %s ／ 事前固定は本スクリプトの docstring（走る前に確定）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
say("## 0. 母数と幾何（ローリング σ₁ で w/σ₁ ≡ %.1f に固定＝期間ラベルの排除）" % TARGET_SIG)
say("")
say("- 有効足 **%d**（ts 差 300 ∧ Δclose≠0）・ローリング窓 N=%d 有効足（厳密に過去）" % (n, NROLL))
say("- 賭け **%d** 本（建玉 ts < 2026-07-01）・建玉日数 %d・平均 hold %.1f 本・TIME 率 %.1f%%・tie 率 %.2f%%"
    % (NB, len(np.unique(DAY)), HOLD.mean(), 100 * (KD == 0).mean(), 100 * (KD == 2).mean()))
say("")
IS = TSE < T_OOS; OS = ~IS
say("| 窓 | 賭け n | w USD 中位 | w/σ₁ | E[T] 本 | TIME 率 | 門 c/w [R] 中位 |")
say("|---|---|---|---|---|---|---|")
for nm, mk in (("在 2010-2020", IS), ("外 2021-26H1", OS)):
    say("| %s | %d | %.2f | %.1f | %.1f | %.1f%% | %.5f |"
        % (nm, int(mk.sum()), float(np.median(WB[mk])), TARGET_SIG,
           float(HOLD[mk].mean()), 100 * float((KD[mk] == 0).mean()),
           float(np.median(C_FIX / WB[mk]))))
say("")
say("> c85c は同じ族を**窓ごとの定数 w** で測り w/σ₁ = 50.0/56.8/42.1/16.8（3.4 倍）だった。本サイクルは構造的に 24.1 固定。")
say("")

# 三分位の切り口は在のみで固定
er_is = ER[IS]
cut = np.nanpercentile(er_is[np.isfinite(er_is)], [100.0 / 3.0, 200.0 / 3.0])
say("## 1. メーター三分位（切り口は**在のみ**で固定・外では再推定しない）")
say("")
say("- 在の er20 三分位 切り口 = **%.4f / %.4f**（在 n %d・有限 %d）"
    % (cut[0], cut[1], int(IS.sum()), int(np.isfinite(er_is).sum())))
BANDS = [("LOW (ER 低)", lambda v: v <= cut[0]),
         ("MID", lambda v: (v > cut[0]) & (v <= cut[1])),
         ("HIGH (ER 高)", lambda v: v > cut[1])]
say("- 三分位の占有（賭け本数）:")
say("")
say("| 帯 | 在 n | 外 n |")
say("|---|---|---|")
for nm, fn in BANDS:
    b = fn(ER) & np.isfinite(ER)
    say("| %s | %d | %d |" % (nm, int((b & IS).sum()), int((b & OS).sum())))
say("")

# ---------------------------------------------------------------- 走る前の分解能
say("## 2. ★走る前の分解能（候補 150/200/93: MDE > 参照効果 %.4f のセルは判定不能と宣言）" % REF)
say("")
say("| セル | n | 日 | MDE = 2.8·se | 参照効果/MDE | 事前の宣言 |")
say("|---|---|---|---|---|---|")
PRE = {}
for wn, wm in (("在", IS), ("外", OS)):
    for nm, fn in BANDS:
        mk = fn(ER) & np.isfinite(ER) & wm
        st = cell_stats(mk)
        key = "%s %s" % (wn, nm)
        if st is None:
            say("| %s | <40 | — | — | — | 標本不足 |" % key); PRE[key] = None; continue
        dec = "測れる" if st["mde"] <= REF else "**判定不能**"
        PRE[key] = (st["mde"] <= REF)
        say("| %s | %d | %d | %.5f | %.2f× | %s |"
            % (key, st["n"], st["days"], st["mde"], REF / st["mde"], dec))
    mk = wm.copy()
    st = cell_stats(mk)
    key = "%s 全体" % wn
    PRE[key] = (st["mde"] <= REF)
    say("| %s | %d | %d | %.5f | %.2f× | %s |"
        % (key, st["n"], st["days"], st["mde"], REF / st["mde"],
           "測れる" if st["mde"] <= REF else "**判定不能**"))
say("")

# ---------------------------------------------------------------- 主検定
say("## 3. 主検定 — m1 = mean(y_t·y_(t-1)) をメーター三分位 × 窓 で")
say("")
say("| セル | n | m1 | se_日cl | t | 帰無中心 | 帰無sd | **z** | MDE | 判定可 |")
say("|---|---|---|---|---|---|---|---|---|---|")
RES = {}
for wn, wm in (("在", IS), ("外", OS)):
    for nm, fn in BANDS + [("全体", lambda v: np.ones(len(v), dtype=bool))]:
        mk = (fn(ER) if nm != "全体" else np.ones(NB, dtype=bool)) & np.isfinite(ER) & wm
        st = cell_stats(mk)
        if st is None:
            continue
        c0, sd0 = cell_null(mk)
        zz = (st["m"] - c0) / sd0 if sd0 > 0 else float("nan")
        key = "%s %s" % (wn, nm)
        RES[key] = dict(st, z=zz, c0=c0, sd0=sd0)
        say("| %s | %d | %+.5f | %.5f | %+.2f | %+.5f | %.5f | **%+.2f** | %.5f | %s |"
            % (key, st["n"], st["m"], st["se"], st["t"], c0, sd0, zz, st["mde"],
               "可" if st["mde"] <= REF else "不可"))
say("")

# 在で主セルを選ぶ（真 OOS）
isk = [("在 %s" % nm) for nm, _ in BANDS if ("在 %s" % nm) in RES]
best = max(isk, key=lambda k: RES[k]["m"])
bname = best.replace("在 ", "")
okey = "外 %s" % bname
say("- **在で選んだ主セル = %s**（在 m1 %+.5f・z %+.2f）→ 外の同じ帯で検定"
    % (bname, RES[best]["m"], RES[best]["z"]))
if okey in RES:
    o = RES[okey]
    cond_a = o["z"] >= 2.0
    cond_b = o["m"] >= 0.5 * RES[best]["m"]
    say("  - 外 m1 = **%+.5f**（se %.5f・t %+.2f・z %+.2f・n %d）"
        % (o["m"], o["se"], o["t"], o["z"], o["n"]))
    say("  - 事前固定 (a) 外 z ≥ 2.0 → **%s**（%+.2f）／ (b) 外 m1 ≥ 0.5×在 m1 = %+.5f → **%s**（%+.5f）"
        % ("PASS" if cond_a else "FAIL", o["z"], 0.5 * RES[best]["m"],
           "PASS" if cond_b else "FAIL", o["m"]))
    say("  - **H88-A = %s**" % ("PASS" if (cond_a and cond_b) else "FAIL"))
say("")

# 異質性（候補 236: τ の 95% 上限を必ず併記）
say("## 4. 三分位間の異質性（候補 236: 「平坦」を言う前に Q と τ の 95% 上限）")
say("")
say("| 窓 | 帯 k | プール m1 | プール se | z | Q | df | p | **τ 95% 上限** | 主張する帯幅との比 |")
say("|---|---|---|---|---|---|---|---|---|---|")
for wn in ("在", "外"):
    ks = [("%s %s" % (wn, nm)) for nm, _ in BANDS if ("%s %s" % (wn, nm)) in RES]
    ms = np.array([RES[k]["m"] for k in ks]); ses = np.array([RES[k]["se"] for k in ks])
    w_ = 1.0 / ses ** 2
    pm = float((w_ * ms).sum() / w_.sum()); pse = float(1.0 / sqrt(w_.sum()))
    Qv = float((w_ * (ms - pm) ** 2).sum()); df = len(ks) - 1
    tu = tau_upper(ms, ses)
    span = float(ms.max() - ms.min())
    say("| %s | %d | %+.5f | %.5f | %+.2f | %.2f | %d | %.3f | %.5f | %.2f× |"
        % (wn, len(ks), pm, pse, pm / pse, Qv, df, p2(sqrt(max(Qv, 0.0))), tu,
           (tu / span) if span > 0 else float("nan")))
say("")

# ---------------------------------------------------------------- プラセボ
say("## 5. P1 偽メーター（er20 を暦で +180 日ずらす・分布と持続は保存・整列だけ壊す）")
say("")
say("| セル | n | m1 | se | t | z | 本物の m1 | 偽/本物 |")
say("|---|---|---|---|---|---|---|---|")
cut_p = np.nanpercentile(ER_P[IS][np.isfinite(ER_P[IS])], [100.0 / 3.0, 200.0 / 3.0])
BANDS_P = [("LOW (ER 低)", lambda v: v <= cut_p[0]),
           ("MID", lambda v: (v > cut_p[0]) & (v <= cut_p[1])),
           ("HIGH (ER 高)", lambda v: v > cut_p[1])]
for wn, wm in (("在", IS), ("外", OS)):
    for (nm, fn), (_, _) in zip(BANDS_P, BANDS):
        mk = fn(ER_P) & np.isfinite(ER_P) & wm
        st = cell_stats(mk)
        if st is None:
            continue
        c0, sd0 = cell_null(mk, 200)
        zz = (st["m"] - c0) / sd0 if sd0 > 0 else float("nan")
        real = RES.get("%s %s" % (wn, nm), {}).get("m", float("nan"))
        say("| %s %s | %d | %+.5f | %.5f | %+.2f | %+.2f | %+.5f | %.2f× |"
            % (wn, nm, st["n"], st["m"], st["se"], st["t"], zz, real,
               (st["m"] / real) if real not in (0.0,) and np.isfinite(real) else float("nan")))
say("")

say("## 6. P2 陽性対照（合成 y: y_t=y_(t-1) を確率 (1+δ)/2・δ=%.4f）＝ 推定子の回収率" % REF)
say("")
ysyn = np.empty(NB); ysyn[0] = 1.0
u = RNG.random(NB)
for i2 in range(1, NB):
    ysyn[i2] = ysyn[i2 - 1] if u[i2] < (1 + REF) / 2 else -ysyn[i2 - 1]
Ybak = Y.copy()
Y = ysyn
rec = {}
for wn, wm in (("在", IS), ("外", OS)):
    for nm, fn in BANDS:
        mk = fn(ER) & np.isfinite(ER) & wm
        st = cell_stats(mk)
        if st is None:
            continue
        rec["%s %s" % (wn, nm)] = st
Y = Ybak
say("| セル | n | 合成 m1 | se | 回収率 (m1/δ) |")
say("|---|---|---|---|---|")
for k2, st in rec.items():
    say("| %s | %d | %+.5f | %.5f | %.3f |" % (k2, st["n"], st["m"], st["se"], st["m"] / REF))
say("")

say("## 7. P3 期間組成（メーターが期間ラベルの言い換えになっていないかの直視）")
say("")
yr = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).year for t in TSE])
years = sorted(set(yr.tolist()))
say("| 帯 | " + " | ".join(str(y) for y in years) + " |")
say("|---|" + "---|" * len(years))
for nm, fn in BANDS:
    b = fn(ER) & np.isfinite(ER)
    row = []
    for y in years:
        tot = int((yr == y).sum())
        row.append("%.0f%%" % (100.0 * ((b & (yr == y)).sum() / tot) if tot else 0))
    say("| %s | " % nm + " | ".join(row) + " |")
say("")

say("## 8. 経済（門 = %.2f USD ÷ w・候補 195: 無次元ハードルを並べる）" % C_FIX)
say("")
say("| セル | m1 | 門 [R] | m1 − 門 | m1/門 | 賭け/年 | 名目 R/年 |")
say("|---|---|---|---|---|---|---|")
for wn, wm in (("在", IS), ("外", OS)):
    yrs = (float(TSE[wm].max() - TSE[wm].min())) / (365.25 * 86400)
    for nm, fn in BANDS + [("全体", None)]:
        mk = (np.ones(NB, dtype=bool) if fn is None else fn(ER) & np.isfinite(ER)) & wm
        key = "%s %s" % (wn, nm)
        if key not in RES:
            continue
        g = float(np.median(C_FIX / WB[mk]))
        m1 = RES[key]["m"]; nn = RES[key]["n"]
        say("| %s | %+.5f | %.5f | %+.5f | %.2f× | %.0f | %+.1f |"
            % (key, m1, g, m1 - g, m1 / g, nn / yrs, (m1 - g) * nn / yrs))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
