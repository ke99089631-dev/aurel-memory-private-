# -*- coding: utf-8 -*-
"""
cycle84 (2026-12-04) AUREL_RESEARCH 研究レーン
== 探索 ==  「賭けの幾何（バリア幅 w）は分解能を買えるのか」
----------------------------------------------------------------------------
事前固定（5 条・走る前に確定。結果を見てからの変更は新仮説として扱う）

背景（c81 §6）: naked な h 本保持の族は per-bet se が h に比例して悪化し
（c81 h 則・c82 の f(L/h) で L≈h の対角）、日次以上の地平は N_req ∝ h² で
取得不能（288 本 = 1.2〜266 年）。ところが本番 scan（損切り壁つき = bounded
risk）は 1 賭け sd 1.0864R（naked 2.476R の 0.439×）で、h ≈ 44 本相当でも
CLOSED になった。c81 はこれを 1 点しか測っていない。
→ 問い: **バリアを入れること（＝払い出しの形を変えること）は分解能を買うのか。
   買うなら幅 w のどこが最良か。本番の幾何はその最良に近いか。**

H84-A（代数の予測・経験的に検証する）
  対称 ±w USD の二重バリア賭け（M5 の高安で先着判定）について
   A1 E[T] ∝ w^2（拡散）           合否: log-log 傾き ∈ [1.75, 2.25]
   A2 sd(R) は w に不変（有界）     合否: |傾き| ≤ 0.15
   A3 固定 USD コスト門は R 単位で g(w) = c_fix / w で、1 賭けあたり 1 回。
      標本期間を固定すると N ∝ 1/E[T] ∝ 1/w^2 なので se ∝ w。
      ゆえに分解能比 ρ(w) = 1.96·se/g ∝ w^2。
      合否: log ρ vs log w の傾き ∈ [1.6, 2.4]
  → A1-A3 が通れば「bounded risk が買うのは **水準（0.44 倍）だけで、法則は
     naked と同じ h（= w²）則**」。買えるのは定数倍。

H84-B（本体の帰無・在/外）
  事前固定した向き s（下記 3 腕）で net 平均 R = mean(s·y) − g(w) が
  正であると主張するのは、**外（2021-26H1）で t > 2 かつ 在と同符号**のときのみ。
  それ以外は null（上限を印字して CLOSED / UNDECIDED に分ける・c81 の読み方）。

H84-C（最重大の反証を同じ走りで検定する）
  反証: 「ρ(w) ∝ w² で小さい w が有利」は**単位の錯覚**（c82 候補 210 の別衣装）。
  R は w で割った量なので、w を縮めれば優位も機械的に縮む。
  経済的に不変な量は **単位時間あたりの USD 優位** e(w) = mean(s·y)·w / E[T]。
  予測: 非信号腕 N（常に買い）では e(w) は w に平坦で、かつ**独立に測った
  無条件ドリフト μ̂ = mean(r) [USD/本] に一致する**（最適停止の恒等式）。
  合否: |傾き of e(w) vs log w| ≤ 0.3·|μ̂| 相当 かつ e(w)/μ̂ ∈ [0.7, 1.4] が 腕N の過半。
  ※ これは代数的な同語反復ではない（先着時間と先着方向の実測が独立に μ̂ を再現するか）
    ＝ 候補 211 を避けた陽性対照。

腕（向き s・すべて事前固定・当てはめ無し）
  N: s = +1（非信号ベンチマーク＝候補 214）
  C: s = −sign(直前の有効本リターン)（c78/c19 で唯一実在が確認された情報＝lag1 平均回帰）
  M: s = +sign(直前 12 有効本の累積リターン)（1 時間モメンタム・対照）
  ※ バリアは対称なので **出口足と y（上先着 +1/下先着 −1）は向きに依らない**
    → 1 回の走査で 3 腕すべてが出る（選択の自由度ゼロ）。

母数・データ
  AUREL_RESEARCH/data/macro/XAU_m5_ohlc.npz（既存キャッシュのみ・新規 scan なし）
  有効本 = c78/c81 と同一規約（ts 差 300 ∧ close 変化）→ 1165690 本を印字で確認。
  地平は暦でなく event time（有効本）。hmax = 1440 有効本で打ち切り（TIME は端数 R）。
  窓: 在 2010-01-01..2020-12-31 / 外 2021-01-01..2026-06-30 / 近年 2024-01-01..2026-06-30
  門: c_fix = 0.16 USD（口座スプレッド固定・c78 以降の規約）。感度 0.26 USD（c80 の
      FEED_TOL 込みオーバーヘッド）。
  同足両抜け（tie）は保守的に負け（y=−1）。tie 率と反対規則の感度を印字。

衛生（既知・印字する）
  bid のみ / 固定 USD 幅は価格水準 1312→3078 USD をまたぐと無次元幅が変わる
  / 5 分足の高安は足内の順序を持たない（先着の曖昧さ）/ r==0 落としは静かな時間の弱い選択。
"""
import os, sys, time, json
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "c84_barrier_geometry_result.md")
BUDGET = 165.0  # s: これを超えたら w グリッドを打ち切って既測分だけ報告

C_FIX = 0.16
C_FIX2 = 0.26
HMAX = 1440
W_GRID = [34.0, 21.0, 13.0, 8.0, 5.0, 3.0, 2.0]  # 高い w = 安い。安い順に回す

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

WINDOWS = [
    ("IS 2010-2020", epoch(2010, 1, 1), epoch(2021, 1, 1)),
    ("OOS 2021-26H1", epoch(2021, 1, 1), epoch(2026, 7, 1)),
    ("recent 2024-26H1", epoch(2024, 1, 1), epoch(2026, 7, 1)),
]

L = []
def say(s=""):
    print(s, flush=True)
    L.append(s)

# ---------- 1. 母数 ----------
z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
op, hi, lo, cl = (z[k].astype(np.float64) for k in ("open", "high", "low", "close"))
say("# cycle84 — 賭けの幾何（バリア幅 w）と分解能 / barrier geometry vs resolution")
say("")
say("生成: %s  （事前固定はスクリプト冒頭の docstring・走る前に確定）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
say("## 0. 母数（既存キャッシュのみ・新規 scan なし）")
say("")
say("- npz 本数 %d（完全格子 288×%d）" % (len(ts_all), len(ts_all) // 288))
d_ts = np.diff(ts_all)
d_cl = np.diff(cl)
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (d_ts == 300) & (d_cl != 0.0)
idx = np.flatnonzero(keep)
say("- 有効本（ts 差 300 ∧ close 変化・c78/c81 と同一規約）= **%d**（%.2f%%・c78 報告 1165690）"
    % (len(idx), 100.0 * len(idx) / len(ts_all)))
TS = ts_all[idx]; HI = hi[idx]; LO = lo[idx]; CL = cl[idx]
assert np.all(LO <= CL + 1e-9) and np.all(CL <= HI + 1e-9), "lo<=cl<=hi 違反"
say("- 衛生 lo ≤ close ≤ hi: 違反 0 本（c68 と同じ検査）")
R1 = np.diff(CL, prepend=CL[0])
MED_P = float(np.median(CL))
say("- 価格 中央値 %.2f USD（min %.2f / max %.2f）→ 門 %.2f USD = %.3f bp" %
    (MED_P, CL.min(), CL.max(), C_FIX, 1e4 * C_FIX / MED_P))
# 窓ごとの独立に測った無条件ドリフト（H84-C の陽性対照の相手）
MU = {}
for nm, a, b in WINDOWS:
    m = (TS >= a) & (TS < b)
    r = np.diff(CL[m])
    MU[nm] = (float(r.mean()), float(np.median(CL[m])), int(m.sum()))
    say("- 無条件ドリフト μ̂[%s] = %+.6f USD/本 (= %+.5f bp/本・n %d)"
        % (nm, MU[nm][0], 1e4 * MU[nm][0] / MU[nm][1], MU[nm][2]))
say("")

# ---------- 2. 先着（非重複チェーン） ----------
def chain(w, hmax=HMAX):
    """close[i] から ±w の先着。非重複（出口足から次の建玉）。
    返り: ent(建玉 index), ext(決着 index), y(+1 上先着 / -1 下先着 / 端数 TIME), tie 件数"""
    n = len(CL)
    ent = np.empty(n // 2 + 2, dtype=np.int64)
    ext = np.empty_like(ent)
    yy = np.empty(len(ent), dtype=np.float64)
    k = 0; ties = 0; ntime = 0
    i = 0
    chunks = (16, 64, 256, 1024)
    while i < n - 1:
        p = CL[i]; up = p + w; dn = p - w
        end = min(i + 1 + hmax, n)
        j = i + 1
        hit = -1; yv = 0.0
        ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1
            kk = min(j + step, end)
            hs = HI[j:kk]; ls = LO[j:kk]
            bu = hs >= up; bl = ls <= dn
            bb = bu | bl
            if bb.any():
                t = int(bb.argmax())
                hit = j + t
                if bu[t] and bl[t]:
                    ties += 1; yv = -1.0          # 保守規則
                elif bu[t]:
                    yv = 1.0
                else:
                    yv = -1.0
                break
            j = kk
        if hit < 0:
            hit = end - 1
            yv = (CL[hit] - p) / w               # TIME は端数で畳む（c53 規約）
            ntime += 1
        ent[k] = i; ext[k] = hit; yy[k] = yv; k += 1
        i = hit                                   # 非重複: 決着足を次の建玉足に
        if i >= n - 1:
            break
    return ent[:k], ext[:k], yy[:k], ties, ntime

ARMS = ("N", "C", "M")
MOM_L = 12
cum = np.concatenate(([0.0], np.cumsum(R1)))
res = {}   # (w, win, arm) -> dict
geo = {}   # (w, win) -> dict
done_w = []
for w in W_GRID:
    if time.time() - T0 > BUDGET:
        say("> **時間予算（%.0f s）で w=%.0f 以下を打ち切り**" % (BUDGET, w))
        break
    t1 = time.time()
    ent, ext, y, ties, ntime = chain(w)
    hold = (ext - ent).astype(np.float64)
    s = {"N": np.ones(len(ent)),
         "C": -np.sign(R1[ent]),
         "M": np.sign(cum[ent + 1] - cum[np.maximum(ent + 1 - MOM_L, 0)])}
    for nm, a, b in WINDOWS:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        geo[(w, nm)] = dict(n=int(m.sum()), ET=float(hold[m].mean()),
                            sdy=float(y[m].std(ddof=1)),
                            tie=ties, ntime=ntime,
                            medp=float(np.median(CL[ent[m]])))
        day = TS[ent[m]] // 86400
        for ar in ARMS:
            x = s[ar][m] * y[m]
            n = len(x); mu = float(x.mean()); sd = float(x.std(ddof=1))
            se = sd / np.sqrt(n)
            # 日クラスタ se
            u, inv = np.unique(day, return_inverse=True)
            gsum = np.bincount(inv, weights=x - mu)
            se_cl = float(np.sqrt((gsum ** 2).sum()) / n) if len(u) > 1 else se
            res[(w, nm, ar)] = dict(n=n, mu=mu, sd=sd, se=se, se_cl=se_cl,
                                    frac_long=float((s[ar][m] > 0).mean()))
    done_w.append(w)
    say("- w=%5.1f USD: 賭け %d 本 / 平均保持 %.1f 有効本 / tie %d (%.3f%%) / TIME %d (%.3f%%) / %.1f s"
        % (w, len(ent), hold.mean(), ties, 100.0 * ties / len(ent), ntime,
           100.0 * ntime / len(ent), time.time() - t1))
say("")
W = sorted(done_w)

# ---------- 3. H84-A 幾何の法則 ----------
def slope(xs, ys):
    xs = np.log(np.asarray(xs, float)); ys = np.log(np.asarray(ys, float))
    A = np.vstack([xs, np.ones_like(xs)]).T
    b, a = np.linalg.lstsq(A, ys, rcond=None)[0]
    pred = A @ np.array([b, a])
    ss = float(((ys - pred) ** 2).sum()); tot = float(((ys - ys.mean()) ** 2).sum())
    return float(b), (1 - ss / tot if tot > 0 else float("nan"))

say("## 1. H84-A: 幾何の法則（E[T] ∝ w² / sd(R) 不変 / ρ ∝ w²）")
say("")
say("| 窓 | 量 | " + " | ".join("w=%g" % w for w in W) + " | log-log 傾き | 事前閾値 | 判定 |")
say("|---|---|" + "---|" * (len(W) + 3))
A_ver = {}
for nm, a, b in WINDOWS:
    ws = [w for w in W if (w, nm) in geo]
    if len(ws) < 3:
        continue
    ET = [geo[(w, nm)]["ET"] for w in ws]
    sdC = [res[(w, nm, "C")]["sd"] for w in ws]
    sl_T, r2T = slope(ws, ET)
    sl_s, r2s = slope(ws, sdC)
    ok_T = "PASS" if 1.75 <= sl_T <= 2.25 else "**FAIL**"
    ok_s = "PASS" if abs(sl_s) <= 0.15 else "**FAIL**"
    say("| %s | E[T] 有効本 | %s | **%+.3f** (R² %.3f) | [1.75,2.25] | %s |"
        % (nm, " | ".join("%.1f" % v for v in ET), sl_T, r2T, ok_T))
    say("| %s | sd(R) 腕C | %s | **%+.3f** | \\|傾き\\|≤0.15 | %s |"
        % (nm, " | ".join("%.3f" % v for v in sdC), sl_s, ok_s))
    A_ver[nm] = (sl_T, ok_T, sl_s, ok_s)
say("")

# ---------- 4. 門・分解能・net ----------
say("## 2. 分解能フロンティア（門 = 固定 USD / w）と net 平均 R")
say("")
say("> 門 g(w) = c_fix/w [R]。ρ = 1.96·se_cl/g。ρ ≤ 1 を **CLOSED**、> 1 を **UNDECIDED**（c81 の読み方）。")
say("> MDE = 2.80·se_cl（c29 規約）。net = 粗 mean R − g。")
say("")
ROWS = {}
for nm, a, b in WINDOWS:
    ws = [w for w in W if (w, nm) in geo]
    if len(ws) < 2:
        continue
    say("### %s" % nm)
    say("")
    say("| w USD | 門 g [R] | 賭け n | E[T] | 腕 | 粗 mean R | se_cl | t | net R | MDE | ρ=1.96se/g | 判定 |")
    say("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for w in ws:
        g = C_FIX / w
        for ar in ARMS:
            d = res[(w, nm, ar)]
            t = d["mu"] / d["se_cl"] if d["se_cl"] > 0 else float("nan")
            rho = 1.96 * d["se_cl"] / g
            ROWS[(w, nm, ar)] = dict(g=g, rho=rho, t=t, net=d["mu"] - g, mde=2.8 * d["se_cl"])
            say("| %g | %.4f | %d | %.1f | %s | %+.5f | %.5f | %+.2f | %+.5f | %.4f | **%.2f** | %s |"
                % (w, g, d["n"], geo[(w, nm)]["ET"], ar, d["mu"], d["se_cl"], t,
                   d["mu"] - g, 2.8 * d["se_cl"], rho,
                   "CLOSED" if rho <= 1 else "UNDECIDED"))
    say("")
    # ρ の傾き
    rr = [ROWS[(w, nm, "C")]["rho"] for w in ws]
    sl_r, r2r = slope(ws, rr)
    ok_r = "PASS" if 1.6 <= sl_r <= 2.4 else "**FAIL**"
    say("- **A3: log ρ vs log w の傾き = %+.3f（R² %.3f）／事前閾値 [1.6,2.4] → %s**" % (sl_r, r2r, ok_r))
    say("")
    A_ver.setdefault(nm, (None,) * 4)
    A_ver[nm] = A_ver[nm] + (sl_r, ok_r)

# ---------- 5. H84-C 単位の錯覚（陽性対照） ----------
say("## 3. H84-C: 単位の錯覚の検定（USD/本 に戻す・陽性対照 = 無条件ドリフト）")
say("")
say("> e(w) = mean(s·y)·w / E[T] [USD/有効本]。腕 N（常に買い）は最適停止の恒等式で μ̂ に一致するはず。")
say("> これは代数的同語反復ではない（先着時間と先着方向の実測が、独立に測った μ̂ を再現するか）＝候補 211 を避けた対照。")
say("")
C_ver = {}
for nm, a, b in WINDOWS:
    ws = [w for w in W if (w, nm) in geo]
    if len(ws) < 3:
        continue
    mu_hat = MU[nm][0]
    say("**%s**（μ̂ = %+.6f USD/本）" % (nm, mu_hat))
    say("")
    say("| 腕 | " + " | ".join("w=%g" % w for w in ws) + " | 傾き(e vs log w) | e/μ̂ の中央値 |")
    say("|---|" + "---|" * (len(ws) + 2))
    for ar in ARMS:
        e = [res[(w, nm, ar)]["mu"] * w / geo[(w, nm)]["ET"] for w in ws]
        A = np.vstack([np.log(ws), np.ones(len(ws))]).T
        bb = np.linalg.lstsq(A, np.array(e), rcond=None)[0][0]
        rat = np.median(np.array(e) / mu_hat) if mu_hat != 0 else float("nan")
        say("| %s | %s | %+.6f | %+.3f |" % (ar, " | ".join("%+.6f" % v for v in e), bb, rat))
        if ar == "N":
            C_ver[nm] = (float(bb), float(rat), [float(v) for v in e], mu_hat)
    say("")

# ---------- 6. 感度・要約 ----------
say("## 4. 感度（門 0.26 USD＝c80 のオーバーヘッド込み）と tie 規則")
say("")
say("| 窓 | w | ρ(0.16) | ρ(0.26) | net(0.16) | net(0.26) | tie 率 |")
say("|---|---|---|---|---|---|---|")
for nm, a, b in WINDOWS:
    for w in [x for x in W if (x, nm) in geo]:
        d = res[(w, nm, "C")]
        g1 = C_FIX / w; g2 = C_FIX2 / w
        say("| %s | %g | %.2f | %.2f | %+.5f | %+.5f | %.3f%% |"
            % (nm, w, 1.96 * d["se_cl"] / g1, 1.96 * d["se_cl"] / g2,
               d["mu"] - g1, d["mu"] - g2, 100.0 * geo[(w, nm)]["tie"] / max(1, geo[(w, nm)]["n"])))
say("")
say("## 5. 事前固定の合否まとめ")
say("")
for nm in A_ver:
    v = A_ver[nm]
    if len(v) >= 6 and v[0] is not None:
        say("- **%s**: A1 傾き %+.3f %s ／ A2 傾き %+.3f %s ／ A3 傾き %+.3f %s" %
            (nm, v[0], v[1], v[2], v[3], v[4], v[5]))
for nm in C_ver:
    bb, rat, e, mu_hat = C_ver[nm]
    say("- **%s** C: 腕N e(w) の傾き %+.6f USD/本 ／ e/μ̂ 中央値 %+.3f（合否: [0.7,1.4]）→ %s"
        % (nm, bb, rat, "PASS" if 0.7 <= rat <= 1.4 else "**FAIL**"))
say("")
# H84-B の判定
say("### H84-B（優位の主張）")
say("")
claim = []
for w in W:
    for ar in ARMS:
        k_is = (w, "IS 2010-2020", ar); k_oo = (w, "OOS 2021-26H1", ar)
        if k_is in ROWS and k_oo in ROWS:
            if ROWS[k_oo]["t"] > 2.0 and np.sign(res[k_is]["mu"]) == np.sign(res[k_oo]["mu"]):
                claim.append((w, ar, ROWS[k_oo]["t"]))
say("- 事前規則（外 t>2 かつ 在と同符号）を満たすセル: **%d / %d**%s"
    % (len(claim), len(W) * len(ARMS),
       ("  → " + ", ".join("w=%g 腕%s t=%+.2f" % c for c in claim)) if claim else "（＝優位の主張ゼロ）"))
say("")
say("経過 %.1f s" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE", OUT)
