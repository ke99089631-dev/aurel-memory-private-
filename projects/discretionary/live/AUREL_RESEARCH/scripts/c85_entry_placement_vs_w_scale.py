# -*- coding: utf-8 -*-
"""
cycle85 (2026-12-04) AUREL_RESEARCH 研究レーン
== 深化 ==  反証レーン 12-04 15:40 の「実験 α（high・最優先）」への直接の応答
----------------------------------------------------------------------------
問い: c84 / 反証 12-04 の barrier 族（7w × 3 腕 × 3 窓 = 63 セル）で唯一
      潰れなかった **外 2021-26H1・w=34 の系列依存**
      （m1 = mean(y_k·y_{k-1}) = +0.0582・t_日cl +2.71・巡回プラセボ p 0.0040・
       腕 C 平均 R −0.0761R = 門 0.0047R の 16 倍）は、
      **「建玉を決着足の close に置く」という記帳規約の人工物**なのか、
      それとも **w = 34 USD という尺度に実在する**のか。

経済的な賭け金（候補 183: 増分と絶対水準を並べる）:
  実在なら「継続側に張る」= +0.0761R/賭け、門 0.0047R の **16.2 倍**。
  1661 賭け/5.5 年 ≈ 300 賭け/年 → 名目 +22R/年。**本レーンで最大の未決着セル。**
  人工物なら barrier 族は 63/63 セル閉鎖で、族ごと閉じられる。
  どちらでも情報価値が高い＝資源を 1 サイクル使う正当化。

事前固定（5 条・走る前に確定。結果を見てからの変更は新仮説として扱う）

主セル（1 つだけ・事前に指名）: 窓 外 2021-01-01..2026-06-30 / w = 34.0 USD /
  主統計 **m1 = mean(y_k·y_{k-1})**（腕 C の平均 R ではない＝反証 実験 β の指示。
  腕 C は −sign(R1[ent]) で「直前足の符号」と「直前の賭けの決着方向」の混合物だった）
  主統計の帰無 = **ベット指標の巡回シフト サロゲート**（中心と sd を別々に印字＝候補 213、
  退化オフセット |o| ≤ 2 を除外＝候補 201、400 draw ＝候補 215）→ 報告は t でなく **z**。

H85-1（人工物仮説・私の主仮説）: m1 > 0 は建玉を「決着足の close」に置いたことの帰結。
  P1 建玉を g 本ずらすと z は**速く**減衰する: z(g=2)/z(g=0) ≤ 0.50 かつ g ≥ 6 で |z| ≤ 1.5
  P2 ラグ構造が 1 段だけ: g=0 で m_ℓ (ℓ=2..5) の平均が m1 の 25% 未満（|z_ℓ| ≤ 1.5 が 4/4）
  P3 建玉価格を close から **バリア水準そのもの**（= 前回建玉値 ± w・オーバーシュート 0）に
     替えると z が 50% 以上落ちる
  P4 オーバーシュート（決着 close がバリアを越えた分 ovr = y·(CL[ext] − barrier)）の
     中央値で 2 分割したとき、m1 は **大 ovr 側に局在**（差の |z| ≥ 2）
H85-2（実在仮説・対立）: P1〜P4 がすべて逆（z は g=24 まで 0.6·z(0) 以上残り、ラグ構造が
  2 段以上続き、バリア水準建玉でも残り、ovr 分割で差が出ない）→ 昇格候補ではないが
  「w 尺度の実在」として反証レーンへ 4 番目の窓/M1 データで前向き再現を要求。
  ※ 中間（一部 PASS）の場合は **inconclusive** と書き、機構未同定のまま閉じる（判定を作らない）。

族の定義（正直な勘定・候補 224 の下流）: 本サイクルで新たに走る検定は
  g 格子 7 × 窓 3 ＝ 21（表 A）＋ ラグ 4 × 窓 2 × w 2 ＝ 16（表 B）＋ 建玉価格 3 変種 × 窓 3 ＝ 9（表 C）
  ＝ **46 セル**。主セルは事前に 1 つ指名済みなので主張は 1 本だけ。
  付随表で「新しい正」を主張する場合は BH q=0.10 を 46 セル族に適用して印字する。

衛生（既知・印字する）
  bid のみ / 5 分足の高安は足内順序を持たない / 固定 USD 幅（w=34 は 在 39σ₁ 相当 → 外 15σ₁）/
  tie（同足両抜け）と TIME（hmax 打切り）を除いた列を必ず並べる（候補 226・c53）/
  g を変えると標本が変わる（n を全行印字＝反証 弱点 ③）/
  npz の名乗る母数で時間軸を assert（候補 225）。
データ: AUREL_RESEARCH/data/macro/XAU_m5_ohlc.npz（既存キャッシュのみ・**新規 scan なし**）
"""
import os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "c85_entry_placement_result.md")
BUDGET = 150.0

C_FIX = 0.16
HMAX = 1440
W_MAIN = 34.0
W_CTRL = 2.0
G_GRID = [0, 1, 2, 3, 6, 12, 24]
NDRAW = 400
RNG = np.random.default_rng(8501)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

WINDOWS = [
    ("IS 2010-2020", epoch(2010, 1, 1), epoch(2021, 1, 1)),
    ("OOS 2021-26H1", epoch(2021, 1, 1), epoch(2026, 7, 1)),
    ("recent 2024-26H1", epoch(2024, 1, 1), epoch(2026, 7, 1)),
]
MAIN_WIN = "OOS 2021-26H1"

L = []
def say(s=""):
    print(s, flush=True)
    L.append(s)

# ---------- 0. 母数 ----------
z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
op, hi, lo, cl = (z[k].astype(np.float64) for k in ("open", "high", "low", "close"))
say("# cycle85 — 建玉の置き場 vs w 尺度（唯一の未決着セル 外 w=34 の決着）")
say("")
say("生成: %s ／ 事前固定はスクリプト冒頭の docstring（走る前に確定）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
say("## 0. 母数（既存キャッシュのみ・新規 scan なし）")
say("")
say("- npz 格子 %d 本（= 288 × %d）・assert OK（候補 225）" % (len(ts_all), len(ts_all) // 288))
assert len(ts_all) % 288 == 0
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, OP, HI, LO, CL = ts_all[idx], op[idx], hi[idx], lo[idx], cl[idx]
say("- 有効本（ts 差 300 ∧ close 変化・c78/c81/c84 と同一規約）= **%d**（c84 報告 1165690）" % len(idx))
assert len(idx) == 1165690, "母数が c84 と違う: %d" % len(idx)
assert np.all(LO <= CL + 1e-9) and np.all(CL <= HI + 1e-9)
R1 = np.diff(CL, prepend=CL[0])
for nm, a, b in WINDOWS:
    m = (TS >= a) & (TS < b)
    s1 = float(np.abs(np.diff(CL[m])).mean() * 1.2533)   # ≈ sd from mean|Δ|
    say("- %s: 有効本 %d ／ 価格中央値 %.1f USD ／ σ₁ ≈ %.3f USD/本 → w=%.0f は **%.1fσ₁**"
        % (nm, int(m.sum()), float(np.median(CL[m])), s1, W_MAIN, W_MAIN / s1))
say("")

# ---------- 1. チェーン（建玉オフセット g と建玉価格モードを引数に） ----------
def chain(w, gap=0, mode="close", hmax=HMAX):
    """非重複チェーン。mode: close=CL[ent] / barrier=前回建玉値±w / mid=(hi+lo)/2 / open=OP[ent].
    返り: ent, ext, y, ovr(= y*(CL[ext]-バリア)・オーバーシュート USD), kind(1=barrier,0=TIME,2=tie)"""
    n = len(CL)
    cap = n // max(1, 1 + gap) + 8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); ov = np.empty(cap); kd = np.empty(cap, dtype=np.int8)
    k = 0; i = 0; prevP = None; prevY = 0.0
    chunks = (16, 64, 256, 1024)
    while i < n - 1:
        if mode == "close" or prevP is None:
            P = CL[i]
        elif mode == "barrier":
            P = (prevP + prevY * w) if abs(prevY) == 1.0 else CL[i]
        elif mode == "mid":
            P = 0.5 * (HI[i] + LO[i])
        else:
            P = OP[i]
        up = P + w; dn = P - w
        end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; yv = 0.0; kk_kind = 1
        ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1
            ke = min(j + step, end)
            bu = HI[j:ke] >= up; bl = LO[j:ke] <= dn
            bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    yv = -1.0; kk_kind = 2          # tie: 保守規則（c84 と同一）
                else:
                    yv = 1.0 if bu[t] else -1.0
                break
            j = ke
        if hit < 0:
            hit = end - 1
            yv = (CL[hit] - P) / w
            kk_kind = 0
        ent[k] = i; ext[k] = hit; yy[k] = yv; kd[k] = kk_kind
        ov[k] = (CL[hit] - (P + np.sign(yv) * w)) * np.sign(yv) if kk_kind != 0 else 0.0
        k += 1
        prevP = P; prevY = yv
        i = hit + gap
        if i >= n - 1:
            break
    return ent[:k], ext[:k], yy[:k], ov[:k], kd[:k]

def se_day(x, day):
    """日クラスタ se（c84 と同一の閉形式）"""
    u, inv = np.unique(day, return_inverse=True)
    sums = np.bincount(inv, weights=x - x.mean(), minlength=len(u))
    return float(np.sqrt((sums ** 2).sum()) / len(x))

def m_lag(y, lag):
    return y[lag:] * y[:-lag]

def shift_null(y, lag, ndraw=NDRAW):
    """ベット指標の巡回シフト サロゲート。y の分布・自己相関を保存し対応だけ壊す。
    退化オフセット |o| <= 2 を除外（候補 201）。中心と sd を別々に返す（候補 213）。"""
    K = len(y)
    pool = np.concatenate([np.arange(3, K - 2)])
    o = RNG.choice(pool, size=min(ndraw, len(pool)), replace=False)
    vals = np.empty(len(o))
    for q, oo in enumerate(o):
        yr = np.roll(y, int(oo))
        vals[q] = float((y[lag:] * yr[:-lag]).mean())
    return float(vals.mean()), float(vals.std(ddof=1)), len(o)

def cell(y, day_ent, lag=1):
    x = m_lag(y, lag)
    d = day_ent[lag:]
    mu = float(x.mean()); se = se_day(x, d)
    c0, sd0, nd = shift_null(y, lag)
    return dict(n=len(x), m=mu, se=se, t=mu / se if se > 0 else 0.0,
                c0=c0, sd0=sd0, z=(mu - c0) / sd0 if sd0 > 0 else 0.0, nd=nd)

CACHE = {}
def get(w, gap, mode):
    key = (w, gap, mode)
    if key not in CACHE:
        CACHE[key] = chain(w, gap, mode)
    return CACHE[key]

# ---------- 2. 表 A: 建玉オフセット g の減衰形（主検定 P1） ----------
say("## A. 主検定 P1 — 建玉オフセット g の減衰形（w=%.0f・主統計 m1・z はシフト帰無較正）" % W_MAIN)
say("")
say("> 事前固定 P1（人工物）: **z(g=2)/z(g=0) ≤ 0.50 かつ g ≥ 6 で |z| ≤ 1.5**")
say("")
say("| g | 窓 | 賭け n | 対 n | m1 | se_日cl | t | 帰無中心 | 帰無 sd | **z** | z/z(g=0) |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
A = {}
for g in G_GRID:
    if time.time() - T0 > BUDGET:
        say("> **時間予算 %.0f s 超過: g=%d 以降を打ち切り**" % (BUDGET, g)); break
    ent, ext, y, ov, kd = get(W_MAIN, g, "close")
    for nm, a, b in WINDOWS:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 60:
            continue
        yv = y[m]; dv = TS[ent[m]] // 86400
        c = cell(yv, dv, 1)
        A[(g, nm)] = c
        z0 = A.get((0, nm), c)["z"]
        say("| %d | %s | %d | %d | %+.5f | %.5f | %+.2f | %+.5f | %.5f | **%+.2f** | %s |"
            % (g, nm, int(m.sum()), c["n"], c["m"], c["se"], c["t"], c["c0"], c["sd0"], c["z"],
               ("%+.2f" % (c["z"] / z0)) if abs(z0) > 1e-9 else "—"))
say("")
mz0 = A.get((0, MAIN_WIN)); mz2 = A.get((2, MAIN_WIN))
if mz0 and mz2:
    r2 = mz2["z"] / mz0["z"] if abs(mz0["z"]) > 1e-9 else float("nan")
    far = [abs(A[(g, MAIN_WIN)]["z"]) for g in (6, 12, 24) if (g, MAIN_WIN) in A]
    p1a = r2 <= 0.50
    p1b = (max(far) <= 1.5) if far else False
    say("- **P1 判定**: z(2)/z(0) = %+.3f（閾 ≤ 0.50 → %s） かつ max|z| at g∈{6,12,24} = %.2f（閾 ≤ 1.5 → %s） → **P1 %s**"
        % (r2, "PASS" if p1a else "FAIL", max(far) if far else float("nan"),
           "PASS" if p1b else "FAIL", "PASS（人工物側）" if (p1a and p1b) else "FAIL"))
say("")

# ---------- 3. 表 B: ラグ構造（主検定 P2） ----------
say("## B. 主検定 P2 — ラグ構造（g=0・m_ℓ が 1 段だけなら規約人工物）")
say("")
say("> 事前固定 P2（人工物）: **mean(m_ℓ, ℓ=2..5) < 0.25·m1 かつ |z_ℓ| ≤ 1.5 が 4/4**")
say("")
say("| w | 窓 | ℓ=1 m (z) | ℓ=2 m (z) | ℓ=3 m (z) | ℓ=4 m (z) | ℓ=5 m (z) | mean(ℓ2-5)/m1 |")
say("|---|---|---|---|---|---|---|---|")
B = {}
for w in (W_MAIN, W_CTRL):
    ent, ext, y, ov, kd = get(w, 0, "close")
    for nm, a, b in WINDOWS[:2]:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 60:
            continue
        yv = y[m]; dv = TS[ent[m]] // 86400
        row = [cell(yv, dv, l) for l in (1, 2, 3, 4, 5)]
        B[(w, nm)] = row
        rat = float(np.mean([r["m"] for r in row[1:]]) / row[0]["m"]) if abs(row[0]["m"]) > 1e-12 else float("nan")
        say("| %.0f | %s | %s | %s |" % (w, nm,
            " | ".join("%+.5f (%+.2f)" % (r["m"], r["z"]) for r in row), "%+.3f" % rat))
say("")
rowm = B.get((W_MAIN, MAIN_WIN))
if rowm:
    rat = float(np.mean([r["m"] for r in rowm[1:]]) / rowm[0]["m"])
    nz = sum(1 for r in rowm[1:] if abs(r["z"]) <= 1.5)
    say("- **P2 判定**: mean(m_ℓ, ℓ2-5)/m1 = %+.3f（閾 < 0.25 → %s）／|z_ℓ| ≤ 1.5 は %d/4（閾 4/4 → %s） → **P2 %s**"
        % (rat, "PASS" if rat < 0.25 else "FAIL", nz, "PASS" if nz == 4 else "FAIL",
           "PASS（人工物側）" if (rat < 0.25 and nz == 4) else "FAIL"))
say("")

# ---------- 4. 表 C: 建玉価格の置き場（主検定 P3） ----------
say("## C. 主検定 P3 — 建玉価格の置き場（close / バリア水準 / 足中値 / 足 open）")
say("")
say("> 事前固定 P3（人工物）: **mode=barrier（オーバーシュート 0）で |z| が close 比 50% 以上落ちる**")
say("")
say("| mode | 窓 | 賭け n | m1 | se_日cl | t | **z** | z/z(close) | E[T] 本 | mean ovr USD |")
say("|---|---|---|---|---|---|---|---|---|---|")
C = {}
for mode in ("close", "barrier", "mid", "open"):
    if time.time() - T0 > BUDGET:
        say("> **時間予算超過: mode=%s 以降を打ち切り**" % mode); break
    ent, ext, y, ov, kd = get(W_MAIN, 0, mode)
    for nm, a, b in WINDOWS:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 60:
            continue
        yv = y[m]; dv = TS[ent[m]] // 86400
        c = cell(yv, dv, 1); C[(mode, nm)] = c
        zc = C.get(("close", nm), c)["z"]
        say("| %s | %s | %d | %+.5f | %.5f | %+.2f | **%+.2f** | %s | %.1f | %+.4f |"
            % (mode, nm, int(m.sum()), c["m"], c["se"], c["t"], c["z"],
               ("%+.2f" % (c["z"] / zc)) if abs(zc) > 1e-9 else "—",
               float((ext[m] - ent[m]).mean()), float(ov[m][kd[m] != 0].mean() if (kd[m] != 0).any() else 0.0)))
say("")
cc = C.get(("close", MAIN_WIN)); cb = C.get(("barrier", MAIN_WIN))
if cc and cb:
    drop = 1.0 - abs(cb["z"]) / abs(cc["z"]) if abs(cc["z"]) > 1e-9 else float("nan")
    say("- **P3 判定**: |z| の低下 = %.1f%%（閾 ≥ 50%% → %s） → **P3 %s**"
        % (100 * drop, "PASS" if drop >= 0.50 else "FAIL", "PASS（人工物側）" if drop >= 0.50 else "FAIL"))
say("")

# ---------- 5. 表 D: オーバーシュート分割（主検定 P4） + tie/TIME 除外 ----------
say("## D. 主検定 P4 — オーバーシュートで 2 分割（局在すれば置き場の人工物）＋ tie/TIME 除外（候補 226）")
say("")
say("> 事前固定 P4（人工物）: **大 ovr 側と小 ovr 側の m1 の差の |z| ≥ 2**")
say("")
ent, ext, y, ov, kd = get(W_MAIN, 0, "close")
say("| 窓 | 部分集合 | 対 n | m1 | se_日cl | t | 帰無中心 | **z** |")
say("|---|---|---|---|---|---|---|---|")
D = {}
for nm, a, b in WINDOWS:
    m = (TS[ent] >= a) & (TS[ent] < b)
    if m.sum() < 60:
        continue
    yv = y[m]; dv = TS[ent[m]] // 86400; ovv = ov[m]; kdv = kd[m]
    x = m_lag(yv, 1); d1 = dv[1:]
    # 直前の賭け（k-1）の ovr で分割
    ov_prev = ovv[:-1]
    med = float(np.median(ov_prev[ov_prev > -1e9]))
    hiq = ov_prev > med
    subs = [("all", np.ones(len(x), dtype=bool)),
            ("ovr 大 (>%.3f USD)" % med, hiq),
            ("ovr 小", ~hiq),
            ("tie 除外", (kdv[:-1] != 2) & (kdv[1:] != 2)),
            ("tie+TIME 除外", (kdv[:-1] == 1) & (kdv[1:] == 1))]
    for lab, sel in subs:
        if sel.sum() < 40:
            continue
        xs = x[sel]; ds = d1[sel]
        mu = float(xs.mean()); se = se_day(xs, ds)
        # シフト帰無は部分集合でも y 系列を振って同じ選択を当てる（近似: 全体の中心を使う）
        c0, sd0, _ = shift_null(yv, 1, ndraw=200)
        zz = (mu - c0) / (sd0 * np.sqrt(len(x) / max(len(xs), 1))) if sd0 > 0 else 0.0
        D[(nm, lab)] = (mu, se, len(xs))
        say("| %s | %s | %d | %+.5f | %.5f | %+.2f | %+.5f | **%+.2f** |"
            % (nm, lab, len(xs), mu, se, mu / se if se > 0 else 0.0, c0, zz))
say("")
kh = (MAIN_WIN, [k[1] for k in D if k[0] == MAIN_WIN and k[1].startswith("ovr 大")][0]) if any(
    k[0] == MAIN_WIN and k[1].startswith("ovr 大") for k in D) else None
if kh and (MAIN_WIN, "ovr 小") in D:
    mh, sh, nh = D[kh]; ml, sl, nl = D[(MAIN_WIN, "ovr 小")]
    zd = (mh - ml) / np.sqrt(sh ** 2 + sl ** 2)
    say("- **P4 判定**: 大 ovr m1 %+.5f vs 小 ovr %+.5f ／ 差 %+.5f ／ |z_差| = %.2f（閾 ≥ 2 → %s） → **P4 %s**"
        % (mh, ml, mh - ml, abs(zd), "PASS" if abs(zd) >= 2 else "FAIL",
           "PASS（人工物側）" if abs(zd) >= 2 else "FAIL"))
say("")

# ---------- 6. 経済換算（候補 183: 増分と絶対水準を並べる） ----------
say("## E. 経済換算（主セルの絶対水準・門との比・tie/TIME 除外後）")
say("")
say("| 窓 | 部分集合 | 継続側 平均 R/賭け | se_日cl | t | 門 c/w [R] | 平均R ÷ 門 | net (平均R − 門) |")
say("|---|---|---|---|---|---|---|---|")
gate = C_FIX / W_MAIN
for nm, a, b in WINDOWS:
    m = (TS[ent] >= a) & (TS[ent] < b)
    if m.sum() < 60:
        continue
    yv = y[m]; dv = TS[ent[m]] // 86400; kdv = kd[m]
    for lab, sel in (("all", np.ones(len(yv) - 1, dtype=bool)),
                     ("tie+TIME 除外", (kdv[:-1] == 1) & (kdv[1:] == 1))):
        # 「継続側に張る」= s_k = y_{k-1} → payoff = y_k*y_{k-1} = m1 の各項
        xs = (yv[1:] * yv[:-1])[sel]; ds = dv[1:][sel]
        if len(xs) < 40:
            continue
        mu = float(xs.mean()); se = se_day(xs, ds)
        say("| %s | %s | %+.5f | %.5f | %+.2f | %.5f | **%.1f×** | %+.5f |"
            % (nm, lab, mu, se, mu / se if se > 0 else 0.0, gate, mu / gate, mu - gate))
say("")
say("- 門 = %.2f USD / %.0f USD = %.5f R（c78 以降の規約・c80 の 0.26 USD 版は %.5f R）"
    % (C_FIX, W_MAIN, gate, 0.26 / W_MAIN))
say("")
say("経過 %.1f s" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
