# -*- coding: utf-8 -*-
u"""
[研究 cycle95] H94-A「m1 反転情報をブロック集約して符号を持続させても情報が残るか」
================================================================================================
動機（backlog cycle94 ★実験 1 を逐語採択・high・次サイクル第一候補・既存キャッシュのみ）
  「ρ が決定的な唯一の場所は gross が gf 以内の族 ＝ c92 の h=1〜2 反転（外 m1 XAU −0.00804 t −4.05 /
   US500 −0.00937 t −4.20・族 FW p 0.000・必要会場 XAU 21.6 倍狭く / US500 39.7 / US100 83.4）。
   ρ を 21.6 倍下げれば XAU の必要往復は 0.0074 → 0.160 USD ＝ 実クオートに一致。
   ⇒ s = −sign(過去 m 本の和) を K 本保持した集約版で ρ–情報(t) トレードオフ曲線を描く。
   **破壊条件（走る前に宣言）= ρ を 21.6 倍下げた点で外 |t| < 2。**」

c92 の会計との違い（ここが本サイクルの 1 点）
  c92 ⑥ は**毎賭けに往復 gf を課した**（cellstat: net = y·s − gf − gc）＝ ρ=1 の会計。
  本サイクルは (a) 信号の遡及長 m と (b) 保持長 K を**分離**し、(c) コストを**符号が反転した賭けだけ**に課す。
  これで ρ_eff ≡ E[gf·1{flip}]/E[gf] = P(flip) を設計量として 1 → 0 に動かせる（c94 の K 軸の正しい置き場所）。

★走る前に書く解析核（標本に依らない恒等式・これが当たると 2 次元格子は 1 次元に潰れる）
  1 ブロックの R 建て純益は  net_R = y·s/(σ₁√K) − (S/(σ₁√K))·1{flip}
  ⇒ **E[net_R] ≈ (A − S·ρ_eff) / (σ₁√K)**,  A ≡ E[(CL[b+K]−CL[b])·s]（USD 建ての吸い上げ量）
  すなわち **sign(E[net_R]) = sign(A/S − ρ_eff) ≡ sign(slack)**。
  K は R 建ての分子（信号）と分母（門）を**同じ √K で割る**ので、符号を動かす力を原理的に持たない。
  動かせるのは (i) A（遡及長 m で大きくなるか）と (ii) ρ_eff（持続 K/m で小さくなるか）だけ。
  ⇒ 本サイクルの実質的な問い = **「A/S > ρ_eff にできる (m,K) が在るか」**。

族の定義（事前固定・既存 npz のみ・新規 M5 scan ゼロ）
  銘柄 = XAU / US500 / US100（c92/c93/c94 と同一の npz）。母数 2014-01-01..2026-06-09。
  在 < 2021-01-01 ／ 外 >= 2021-01-01（entry 時刻で切る・c92 と同一）。
  採択 = **厳格**（diff(ts)==300 ∧ diff(close)!=0・c92 ⑥ と逐語同一。refute_c92e E2 で緩い採択 0.64×・
    隣接のみ 0.89× と確認済なので主判定は厳格のまま、勝ちセルにだけ緩い採択を併記）。
  σ₁ = ローリング 2000 本 1.2533·mean|Δclose|（厳密に過去）。NROLL=2000。
  非重複ブロック: b_j = max(NROLL,m) + j·K、決着 b_j+K。
  信号 X_j = CL[b_j] − CL[b_j − m]（厳密に過去）。**s_j = −sign(X_j)**（0 → +1）= 反転規則。
  y_j = (CL[b_j+K] − CL[b_j]) / (σ₁(b_j)·√K)。flip_j = 1{s_j ≠ s_{j−1}}（j=0 は 1）。
  往復 S: XAU 0.16 USD / 米株 1.634 bp（窓ごとの中位価格で USD 化）＝ c92/c94 と逐語同一。
  格子 m ∈ {1,2,4,8,16,48,144,288} × K ∈ {1,2,4,8,16,48,144,288} ＝ **64 セル/銘柄・多重性 192**。
  carry（保有比例門）は **方向中立規則なので除外**（E[s]≈0・c92 の「d では受動ロングと相殺」規約の継承）。
    ⇒ §7 に継承仮定として登記。ドリフト中立版 gross_dm = A − E[Δ]·E[s] も全セルに併記（候補 260/268）。

事前固定した統計量（P0〜P6）
  P0【恒等式・標本誤差ゼロ】全セルで mean(net_usd) == A − S·P(flip) を 1e-9 で検算。
     ＋陽性対照: 完全予知 s*=sign(y) で gross_R == E|y| を検算。
  P1【走る前に印字する格子】セルごと: n・P(flip)=ρ_eff・A[USD]・A/S・**slack = A/S − ρ_eff**・
     net_R・SE(日クラスタ)・MDE=2.80·SE・net/MDE・t_net・年率 net_R・gross_dm。
  P2【★ρ–情報フロンティア】m 固定で K を動かした時の (ρ_eff, t_info) 曲線。
     t_info = (A − E[Δ]E[s]) / SE(日クラスタ, gross) ＝ 情報の t（コストを含まない）。
  P3【主判定・1 自由度・先読みゼロ】銘柄ごとに **在 で net/MDE 最大のセル → 外** の net・t・net/MDE。
  P4【族帰無・巡回シフト（候補 274/279）】s をブロック列上で巡回シフト（P(flip) と周辺分布を厳密保存・
     y との整合だけ壊す）。**全シフトを FFT 循環相関で一括算出**し、1000 本の共有分数 φ∈(0.05,0.95) を
     抽出（セル間の相関を保つ）。中心は**解析値 mean(y)·mean(s)**（MC 平均で中心化しない）。
     z = (gross − mean(y)mean(s))/sd_null、銘柄ごとに 64 セルの max|z| 帰無分布 → FW p → 3 銘柄 Holm。
  P5【ρ 21.6 倍低下点の判定＝H94-A の破壊条件】ρ_eff <= 1/21.6 = 0.0463 のセル群（c92 の ρ=1 会計基準）
     と ρ_eff <= P(flip|m=1,K=1)/21.6 のセル群の両方で、外 |t_net| >= 2 の個数を印字。
  P6【検出力の天井（候補 273/280）】ε_escape = (0.5·MDE − net) を外窓のみ・1 自由度セルと族中位で、
     refute_c92e の訂正床（XAU 0.0256 / US500 0.0384 / US100 0.0290 R）の倍数で印字。

判定規則（**走る前に固定**・実測を見て変えない・c93/c94 と逐語同一）
  R1（登記＝候補・昇格ではない）: 外 net > 0 ∧ t_net >= 2.0 ∧ 外格子 max(net/MDE) >= 1.0
      ∧ 銘柄内 FW p <= 0.05（P4 の 64 セル族 max）∧ 3 銘柄 Holm 調整後も <= 0.05。
  R2（CLOSED）: ある銘柄で max_cells(net/MDE) < 0.5 が **在・外の両方**で成立。
  R3（UNDECIDED）: 上記以外。
  **H94-A の破壊条件（backlog 逐語）**: 「ρ を 21.6 倍下げた点で外 |t| < 2」なら **H94-A は破壊（null）**。
  いずれでも PROMOTED.md は触らない（憲章 9 条）。

走る前の予想（候補 150・外したら外したと書く）
  ① ρ_eff は m/K に単調減少し、格子内に ρ_eff <= 0.0463 のセルが**存在する**（持続は設計できる＝c94 と同じ）。
  ② **A は √m で伸びない**: A(m,K=1)/A(1,1) < √m / 2 が m >= 16 で成立（吸い上げは 1 ラグ共分散に飽和）。
  ③ **slack < 0 が 3 銘柄 × 64 セル × 在/外 の全部で成立** ⇒ 全セル net < 0 ⇒ **R2 CLOSED**。
  ④ H94-A の破壊条件は**成立**（ρ を 21.6 倍下げた点で外 |t_net| < 2）＝ H94-A は null。
     理由 = ρ を下げるには m >> K が必要で、m を伸ばすと A は飽和し、同時に 1 ブロックに乗る
     「反転が効く最初の 1 本」の比率が 1/K に落ちる。ρ と A は**同じ向きに**動かせない。
  ⑤ **max_grid A < Roll 含意往復 2√(−γ₁)**（refute_c92e E2-d: XAU 0.03609 / US500 0.34601 /
     US100 0.69675 USD）。実クオート（0.16 / 0.75091 / 2.58753）は Roll 含意の 2.2〜3.7 倍。
     ⇒ 「反転情報は実在するがテイカーのものではない」を (m,K) に依らない形で確定（c92 ⑥ の射程確定）。

安全: 読取り・分析のみ。既存 npz のみ・**新規 M5 scan ゼロ**・発注/デモ発注なし・
      執行機/ライブサーバ/schtask 不触・本番ファイルとプロップ不触・書込みは AUREL_RESEARCH 配下のみ。
"""
import os, gc, sys, json, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(_HERE)
MAC = os.path.join(BASE, "data", "macro")
DAT = os.path.join(BASE, "data")
OUT = os.path.join(DAT, "c95_reversal_turnover_frontier_result.md")
RNG = np.random.default_rng(9501)

SMOKE = os.environ.get("C95_SMOKE", "") == "1"
NDRAW = 200 if SMOKE else 1000
NROLL = 2000
MDE_K = 2.80
MS = [1, 288] if SMOKE else [1, 2, 4, 8, 16, 48, 144, 288]
KS = [1, 288] if SMOKE else [1, 2, 4, 8, 16, 48, 144, 288]
NAMES = ("XAU",) if SMOKE else ("XAU", "US500", "US100")
FILES = {"XAU": "XAU_m5_ohlc", "US500": "US500_m5_close", "US100": "US100_m5_close"}
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
RHO_TARGET = 1.0 / 21.6
# refute_c92e E2-d（読取り再利用・定数）
ROLL_IMPLIED = {"XAU": 0.03609, "US500": 0.34601, "US100": 0.69675}
REAL_QUOTE = {"XAU": 0.16000, "US500": 0.75091, "US100": 2.58753}
# refute_c92e の訂正床（近年窓）
FLOOR = {"XAU": 0.0256, "US500": 0.0384, "US100": 0.0290}


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


T_BEG = epoch(2014, 1, 1)
T_END = epoch(2026, 6, 9)
T_OOS = epoch(2021, 1, 1)

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def sigma1(cl, nroll=NROLL):
    n = len(cl)
    cum = np.concatenate(([0.0], np.cumsum(np.abs(np.diff(cl)))))
    s = np.full(n, np.nan)
    k = np.arange(nroll, n)
    s[k] = 1.2533 * (cum[k] - cum[k - nroll]) / nroll
    return s


def se_day(x, inv, nu):
    s = np.bincount(inv, weights=x - x.mean(), minlength=nu)
    return float(np.sqrt((s ** 2).sum()) / len(x))


def load_lean(name, strict=True):
    u"""c92/c93/c94 load_lean と逐語同一（strict=False は refute_c92e の緩い採択）。"""
    with np.load(os.path.join(MAC, "%s.npz" % name)) as z:
        ts = z["ts"].astype(np.int64)
        cl = z["close"].astype(np.float64)
    keep = np.zeros(len(ts), dtype=bool)
    if strict:
        keep[1:] = (np.diff(ts) == 300) & (np.diff(cl) != 0.0)
    else:
        keep[1:] = (np.diff(ts) == 300)
    keep &= (ts >= T_BEG) & (ts < T_END)
    i = np.flatnonzero(keep)
    TS = ts[i].copy(); CL = cl[i].copy()
    del ts, cl, keep, i
    gc.collect()
    return TS, CL


PHI = RNG.uniform(0.05, 0.95, NDRAW)


def shift_null_fft(y, s):
    u"""全巡回シフトの mean(y·s_shift) を FFT 循環相関で一括算出 → 共有分数 φ で抽出。
    中心は解析値 mean(y)·mean(s)（全シフト平均と厳密に一致）。"""
    nb = len(y)
    if nb < 200:
        return None
    fy = np.fft.rfft(y, n=nb)
    fs = np.fft.rfft(s, n=nb)
    corr = np.fft.irfft(np.conj(fy) * fs, n=nb) / nb
    idx = (PHI * nb).astype(np.int64) % nb
    idx[idx == 0] = 1
    out = corr[idx].copy()
    del fy, fs, corr
    return out


def cellstat(TS, CL, SG, m, K, S, nmask_lo, nmask_hi):
    u"""1 セル（m,K）× 1 窓。nmask_lo/hi = entry 時刻の窓境界（秒）。"""
    n = len(CL)
    b0 = max(NROLL, m)
    nb = (n - b0 - 1) // K
    if nb < 200:
        return None
    b = b0 + np.arange(nb, dtype=np.int64) * K
    sg = SG[b]
    ok = np.isfinite(sg) & (sg > 0)
    X = CL[b] - CL[b - m]
    s_all = -np.sign(X)
    s_all[s_all == 0] = 1.0
    du = CL[b + K] - CL[b]
    ts_e = TS[b]
    flip = np.ones(nb, dtype=np.float64)
    flip[1:] = (s_all[1:] != s_all[:-1]).astype(np.float64)
    w = ok & (ts_e >= nmask_lo) & (ts_e < nmask_hi)
    nn = int(w.sum())
    if nn < 200:
        return None
    sg = sg[w]; s = s_all[w]; du = du[w]; fl = flip[w]; te = ts_e[w]
    rr = sg * np.sqrt(K)
    y = du / rr
    gf = S / rr
    gross_R = y * s
    cost_R = gf * fl
    net_R = gross_R - cost_R
    _, inv = np.unique(te // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    A = float((du * s).mean())
    pflip = float(fl.mean())
    gross_usd = du * s
    gdm = A - float(du.mean()) * float(s.mean())
    se_g = se_day(gross_usd, inv, nu)
    se_net = se_day(net_R, inv, nu)
    se_gR = se_day(gross_R, inv, nu)
    years = (float(te.max()) - float(te.min())) / (365.25 * 86400.0)
    o = dict(m=m, K=K, n=nn, pflip=pflip, A=A, AS=A / S, slack=A / S - pflip,
             net=float(net_R.mean()), se_net=se_net, mde=MDE_K * se_net,
             gross=float(gross_R.mean()), se_gross=se_gR,
             gdm=gdm, t_info=(gdm / se_g if se_g > 0 else 0.0),
             S=S, years=years, bpy=(nn / years if years > 0 else float("nan")),
             mean_du=float(du.mean()), mean_s=float(s.mean()),
             ident=abs(float((du * s - S * fl).mean()) - (A - S * pflip)))
    o["t_net"] = o["net"] / se_net if se_net > 0 else 0.0
    o["nmde"] = o["net"] / o["mde"] if o["mde"] > 0 else 0.0
    o["net_year"] = o["net"] * o["bpy"] if np.isfinite(o["bpy"]) else float("nan")
    # 陽性対照（完全予知）
    sstar = np.sign(y); sstar[sstar == 0] = 1.0
    o["pc_gross"] = float((y * sstar).mean()); o["pc_want"] = float(np.abs(y).mean())
    nullz = shift_null_fft(y, s)
    if nullz is not None:
        ctr = float(y.mean()) * float(s.mean())
        sd = float(nullz.std(ddof=1))
        o["z"] = (o["gross"] - ctr) / sd if sd > 0 else 0.0
        o["null_ctr"] = ctr; o["null_sd"] = sd
        o["null_mc_mean"] = float(nullz.mean())
        o["zn"] = ((nullz - ctr) / sd if sd > 0 else np.zeros(NDRAW))
    else:
        o["z"] = 0.0; o["zn"] = None
    del b, sg, s, du, fl, te, rr, y, gf, gross_R, cost_R, net_R, gross_usd, s_all, X, flip, ok, ts_e
    gc.collect()
    return o


def run_symbol(nm):
    TS, CL = load_lean(FILES[nm])
    SG = sigma1(CL)
    n = len(CL)
    mo = TS >= T_OOS
    pxf = float(np.median(CL[~mo])); pxo = float(np.median(CL[mo]))
    Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
    So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
    del mo
    cells = {}
    for m in MS:
        for K in KS:
            for tag, lo, hi, S in (("ins", T_BEG, T_OOS, Sf), ("oos", T_OOS, T_END, So)):
                c = cellstat(TS, CL, SG, m, K, S, lo, hi)
                if c is not None:
                    cells[(m, K, tag)] = c
    meta = dict(n=n, pxf=pxf, pxo=pxo, Sf=Sf, So=So,
                t0=int(TS[0]), t1=int(TS[-1]))
    del TS, CL, SG
    gc.collect()
    return meta, cells


# ================================================================ run
say(u"# [研究 cycle95] H94-A — m1 反転のブロック集約（ρ–情報フロンティア）")
say()
say(u"事前固定は `scripts/c95_reversal_turnover_frontier.py` の docstring（走る前に書いた・改変なし）。")
say(u"- 格子 m %s × K %s ＝ %d セル/銘柄・多重性 %d" % (MS, KS, len(MS) * len(KS), len(MS) * len(KS) * len(NAMES)))
say(u"- 母数 2014-01-01..2026-06-09・在 < 2021-01-01 / 外 >= 2021-01-01・採択=厳格・新規 scan ゼロ")
say(u"- 解析核（標本に依らない）: **sign(E[net_R]) = sign(A/S − ρ_eff)**。K は信号と門を同じ √K で割る。")
say()

ALL = {}
META = {}
for nm in NAMES:
    META[nm], ALL[nm] = run_symbol(nm)
    say(u"[load %s] n=%d  S(在)=%.5f  S(外)=%.5f  cells=%d  %.1f s"
        % (nm, META[nm]["n"], META[nm]["Sf"], META[nm]["So"], len(ALL[nm]), time.time() - T0))
say()

# ---------------------------------------------------------------- P0
say(u"## P0. 恒等式と陽性対照（標本誤差ゼロ）")
say()
mx_id = 0.0; pc_bad = 0.0
for nm in NAMES:
    for k, c in ALL[nm].items():
        mx_id = max(mx_id, c["ident"])
        pc_bad = max(pc_bad, abs(c["pc_gross"] - c["pc_want"]))
say(u"| 検算 | 最大残差 | 合否 |")
say(u"|---|---|---|")
say(u"| mean(net_usd) == A − S·P(flip) | %.3e | %s |" % (mx_id, "OK" if mx_id < 1e-9 else "FAIL"))
say(u"| 陽性対照 完全予知 gross_R == E\\|y\\| | %.3e | %s |" % (pc_bad, "OK" if pc_bad < 1e-12 else "FAIL"))
say()

# ---------------------------------------------------------------- P1 格子
say(u"## P1. 格子（外窓・全セル）— ρ_eff・A/S・slack・net/MDE")
say()
for nm in NAMES:
    say(u"### %s（外・S=%.5f USD）" % (nm, META[nm]["So"]))
    say(u"| m | K | n | ρ_eff=P(flip) | A [USD] | **A/S** | **slack** | net_R | t_net | net/MDE | 年率 net_R | t_info |")
    say(u"|---|---|---|---|---|---|---|---|---|---|---|---|")
    for m in MS:
        for K in KS:
            c = ALL[nm].get((m, K, "oos"))
            if c is None:
                continue
            say(u"| %d | %d | %d | %.4f | %+.5f | %.4f | %+.4f | %+.6f | %+.2f | %+.3f | %+.2f | %+.2f |"
                % (m, K, c["n"], c["pflip"], c["A"], c["AS"], c["slack"], c["net"],
                   c["t_net"], c["nmde"], c["net_year"], c["t_info"]))
    say()

say(u"### 在窓の要約（セル単位の最良値）")
say(u"| 銘柄 | 窓 | max slack | その (m,K) | max net/MDE | その (m,K) | max t_info | その (m,K) | min ρ_eff |")
say(u"|---|---|---|---|---|---|---|---|---|")
SUM = {}
for nm in NAMES:
    for tag in ("ins", "oos"):
        cs = [(k, c) for k, c in ALL[nm].items() if k[2] == tag]
        bs = max(cs, key=lambda kc: kc[1]["slack"])
        bn = max(cs, key=lambda kc: kc[1]["nmde"])
        bi = max(cs, key=lambda kc: kc[1]["t_info"])
        mr = min(cs, key=lambda kc: kc[1]["pflip"])
        SUM[(nm, tag)] = dict(slack=bs, nmde=bn, info=bi, rho=mr, cs=cs)
        say(u"| %s | %s | %+.4f | (%d,%d) | %+.3f | (%d,%d) | %+.2f | (%d,%d) | %.4f |"
            % (nm, tag, bs[1]["slack"], bs[0][0], bs[0][1], bn[1]["nmde"], bn[0][0], bn[0][1],
               bi[1]["t_info"], bi[0][0], bi[0][1], mr[1]["pflip"]))
say()

# ---------------------------------------------------------------- P2 フロンティア
say(u"## P2. ★ρ–情報フロンティア（外窓・m 固定で K を動かす）")
say()
for nm in NAMES:
    say(u"### %s" % nm)
    say(u"| m | K | ρ_eff | ρ_eff(1,1)/ρ_eff | A [USD] | A/S | t_info | net/MDE |")
    say(u"|---|---|---|---|---|---|---|---|")
    r11 = ALL[nm][(MS[0], KS[0], "oos")]["pflip"]
    for m in MS:
        for K in KS:
            c = ALL[nm].get((m, K, "oos"))
            if c is None:
                continue
            say(u"| %d | %d | %.4f | %.1f× | %+.5f | %.4f | %+.2f | %+.3f |"
                % (m, K, c["pflip"], (r11 / c["pflip"] if c["pflip"] > 0 else float("inf")),
                   c["A"], c["AS"], c["t_info"], c["nmde"]))
    say()

say(u"### 予想 ② の検定 — A は √m で伸びるか（K=1 固定・外窓）")
say(u"| 銘柄 | m | A(m,1) | A(m,1)/A(1,1) | √m/2 | 予想②（< √m/2）|")
say(u"|---|---|---|---|---|---|")
p2_hit = 0; p2_tot = 0
for nm in NAMES:
    a11 = ALL[nm][(MS[0], KS[0], "oos")]["A"]
    for m in MS:
        c = ALL[nm].get((m, KS[0], "oos"))
        if c is None or m < 16:
            continue
        rat = c["A"] / a11 if a11 != 0 else float("nan")
        thr = np.sqrt(m) / 2.0
        ok = rat < thr
        p2_tot += 1; p2_hit += int(ok)
        say(u"| %s | %d | %+.5f | %+.2f× | %.2f | %s |" % (nm, m, c["A"], rat, thr, "的中" if ok else "**外れ**"))
say()
say(u"- 予想 ② の的中 = **%d / %d**" % (p2_hit, p2_tot))
say()

# ---------------------------------------------------------------- P3 主判定
say(u"## P3. 主判定（1 自由度・在で選んで外で見る・先読みゼロ）")
say()
say(u"| 銘柄 | 在 最良セル (m,K) | 在 net/MDE | **外 net_R** | **外 t_net** | 外 net/MDE | 外 ρ_eff | 外 A/S | 外 slack |")
say(u"|---|---|---|---|---|---|---|---|---|")
PICK = {}
for nm in NAMES:
    (m, K, _), ci = SUM[(nm, "ins")]["nmde"]
    co = ALL[nm].get((m, K, "oos"))
    PICK[nm] = (m, K, ci, co)
    if co is None:
        say(u"| %s | (%d,%d) | %+.3f | — | — | — | — | — | — |" % (nm, m, K, ci["nmde"]))
        continue
    say(u"| %s | (%d,%d) | %+.3f | %+.6f | %+.2f | %+.3f | %.4f | %.4f | %+.4f |"
        % (nm, m, K, ci["nmde"], co["net"], co["t_net"], co["nmde"], co["pflip"], co["AS"], co["slack"]))
say()

# ---------------------------------------------------------------- P4 族帰無
say(u"## P4. 族帰無（巡回シフト・FFT 全シフト → 共有 φ %d 本・解析中心）" % NDRAW)
say()
say(u"| 銘柄 | 窓 | セル数 | max\\|z\\| 観測 | 帰無 max\\|z\\| 95% | **FW p** | 帰無 sd 校正(中位) | 解析中心 vs MC 平均(最大差) |")
say(u"|---|---|---|---|---|---|---|---|")
FWP = {}
for nm in NAMES:
    for tag in ("ins", "oos"):
        cs = [c for k, c in ALL[nm].items() if k[2] == tag and c.get("zn") is not None]
        if not cs:
            continue
        Z = np.vstack([c["zn"] for c in cs])          # セル × draw
        mx = np.abs(Z).max(axis=0)
        obs = max(abs(c["z"]) for c in cs)
        fw = float((mx >= obs).mean())
        FWP[(nm, tag)] = fw
        sdcal = float(np.median([c["null_sd"] for c in cs]))
        dctr = max(abs(c["null_ctr"] - c["null_mc_mean"]) / c["null_sd"] for c in cs)
        say(u"| %s | %s | %d | %.2f | %.2f | **%.3f** | %.6f | %.3f sd |"
            % (nm, tag, len(cs), obs, float(np.percentile(mx, 95)), fw, sdcal, dctr))
        del Z, mx
say()
# Holm（外窓・3 銘柄）
ps = sorted([(FWP[(nm, "oos")], nm) for nm in NAMES if (nm, "oos") in FWP])
say(u"### Holm 調整（外窓・3 銘柄）")
say(u"| 順 | 銘柄 | FW p | 乗数 | Holm p | <= 0.05 |")
say(u"|---|---|---|---|---|---|")
run_max = 0.0
for i, (p, nm) in enumerate(ps):
    mult = len(ps) - i
    hp = max(run_max, min(1.0, p * mult)); run_max = hp
    say(u"| %d | %s | %.3f | %d | **%.3f** | %s |" % (i + 1, nm, p, mult, hp, "yes" if hp <= 0.05 else "no"))
say()

# ---------------------------------------------------------------- P5 破壊条件
say(u"## P5. ★H94-A の破壊条件（ρ を 21.6 倍下げた点で 外 \\|t_net\\| < 2 か）")
say()
say(u"| 銘柄 | 基準 | 閾 ρ_eff | 該当セル数 | うち 外 \\|t_net\\|>=2 | うち 外 net>0 ∧ t>=2 | 該当内 max net/MDE | 該当内 max slack |")
say(u"|---|---|---|---|---|---|---|---|")
BREAK = {}
for nm in NAMES:
    r11 = ALL[nm][(MS[0], KS[0], "oos")]["pflip"]
    for lab, thr in ((u"c92 基準 (ρ=1 の 1/21.6)", RHO_TARGET), (u"(1,1) 実測の 1/21.6", r11 / 21.6)):
        cs = [c for k, c in ALL[nm].items() if k[2] == "oos" and c["pflip"] <= thr]
        n2 = sum(1 for c in cs if abs(c["t_net"]) >= 2.0)
        n3 = sum(1 for c in cs if c["net"] > 0 and c["t_net"] >= 2.0)
        mn = max([c["nmde"] for c in cs], default=float("nan"))
        msl = max([c["slack"] for c in cs], default=float("nan"))
        BREAK[(nm, lab)] = (len(cs), n2, n3)
        say(u"| %s | %s | %.4f | %d | %d | %d | %+.3f | %+.4f |" % (nm, lab, thr, len(cs), n2, n3, mn, msl))
say()

# ---------------------------------------------------------------- P6 天井 + Roll
say(u"## P6. 検出力の天井と Roll 境界（予想 ⑤）")
say()
say(u"| 銘柄 | 外 1 自由度 ε_escape | /床 | 外 族中位 ε_escape | /床 | max_grid A [USD] | Roll 含意往復 | A/Roll | 実クオート | Roll/実 |")
say(u"|---|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    m, K, ci, co = PICK[nm]
    fl = FLOOR[nm]
    e1 = (0.5 * co["mde"] - co["net"]) if co else float("nan")
    cs = [c for k, c in ALL[nm].items() if k[2] == "oos"]
    emed = float(np.median([0.5 * c["mde"] - c["net"] for c in cs]))
    amax = max(c["A"] for c in cs)
    ri = ROLL_IMPLIED[nm]; rq = REAL_QUOTE[nm]
    say(u"| %s | %+.4f | %.1f× | %+.4f | %.1f× | %+.5f | %.5f | %.3f× | %.5f | %.2f× |"
        % (nm, e1, e1 / fl, emed, emed / fl, amax, ri, amax / ri, rq, ri / rq))
say()

# ---------------------------------------------------------------- 判定
say(u"## 判定（事前固定した R1/R2/R3 を機械的に適用）")
say()
say(u"| 銘柄 | 在 max net/MDE | 外 max net/MDE | 外 FW p | Holm | **判定** |")
say(u"|---|---|---|---|---|---|")
VER = {}
hm = {}
run_max = 0.0
for i, (p, nm) in enumerate(ps):
    mult = len(ps) - i
    hp = max(run_max, min(1.0, p * mult)); run_max = hp
    hm[nm] = hp
for nm in NAMES:
    mi = SUM[(nm, "ins")]["nmde"][1]["nmde"]
    mo = SUM[(nm, "oos")]["nmde"][1]["nmde"]
    co = PICK[nm][3]
    fw = FWP.get((nm, "oos"), float("nan"))
    r1 = (co is not None and co["net"] > 0 and co["t_net"] >= 2.0 and mo >= 1.0
          and fw <= 0.05 and hm.get(nm, 1.0) <= 0.05)
    r2 = (mi < 0.5 and mo < 0.5)
    v = "R1 登記候補" if r1 else ("**R2 CLOSED**" if r2 else "R3 UNDECIDED")
    VER[nm] = v
    say(u"| %s | %+.3f | %+.3f | %.3f | %.3f | %s |" % (nm, mi, mo, fw, hm.get(nm, float("nan")), v))
say()
say(u"- 予想 ③（slack < 0 が全セル・全窓）: %s"
    % ("**的中**" if all(c["slack"] < 0 for nm in NAMES for c in ALL[nm].values()) else "**外れ**（下に正の slack セルを印字）"))
pos = [(nm, k, c["slack"], c["net"], c["t_net"]) for nm in NAMES for k, c in ALL[nm].items() if c["slack"] >= 0]
for p_ in pos[:30]:
    say(u"  - %s %s slack %+.4f net %+.6f t %+.2f" % (p_[0], p_[1], p_[2], p_[3], p_[4]))
say(u"- 予想 ①（格子内に ρ_eff <= %.4f のセルが存在）: %s"
    % (RHO_TARGET, "**的中**" if any(c["pflip"] <= RHO_TARGET for nm in NAMES for k, c in ALL[nm].items() if k[2] == "oos") else "**外れ**"))
say(u"- 予想 ④（H94-A 破壊条件 = ρ 21.6 倍低下点で 外 \\|t_net\\| < 2）: %s"
    % ("**成立＝H94-A は null**" if all(v[1] == 0 for v in BREAK.values()) else "**不成立＝H94-A 生存の可能性**"))
say(u"- 予想 ⑤（max_grid A < Roll 含意往復）: %s"
    % ("**的中**" if all(max(c["A"] for k, c in ALL[nm].items() if k[2] == "oos") < ROLL_IMPLIED[nm] for nm in NAMES) else "**外れ**"))
say()

# ------------------------------------------------- 事後診断（smoke 後に追加・主判定ではない）
say(u"## 事後診断 D（**smoke 4 セルを見た後に追加**・主判定 R1/R2/R3 と P5 は改変していない）")
say()
say(u"smoke で予想 ③/⑤ が外れた原因の診断 = **A は方向ドリフトを通過させる**（mean(s)≠0 × E[Δ]≠0）。")
say(u"c92 の d は受動ロングを基準にして同じ穴を塞いでいた。ここでは A の代わりに")
say(u"**A_dm = A − E[Δ]·E[s]** を使った slack_dm = A_dm/S − ρ_eff を併記する（候補 260/268 のドリフト 1 次除去）。")
say()
say(u"| 銘柄 | 窓 | max slack_dm | その (m,K) | その t_info | 全セルで slack_dm<0 | max A_dm [USD] | Roll 含意往復 | A_dm/Roll |")
say(u"|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    for tag in ("ins", "oos"):
        cs = [(k, c) for k, c in ALL[nm].items() if k[2] == tag]
        for k, c in cs:
            c["slack_dm"] = c["gdm"] / c["S"] - c["pflip"]
        b = max(cs, key=lambda kc: kc[1]["slack_dm"])
        admax = max(c["gdm"] for _, c in cs)
        say(u"| %s | %s | %+.4f | (%d,%d) | %+.2f | %s | %+.5f | %.5f | %.3f× |"
            % (nm, tag, b[1]["slack_dm"], b[0][0], b[0][1], b[1]["t_info"],
               "yes" if all(c["slack_dm"] < 0 for _, c in cs) else "**no**",
               admax, ROLL_IMPLIED[nm], admax / ROLL_IMPLIED[nm]))
say()
say(u"| 銘柄 | 窓 | slack_dm>0 ∧ t_info>=2 のセル数 | slack_dm>0 ∧ t_net>=2 | **D 判定** |")
say(u"|---|---|---|---|---|")
for nm in NAMES:
    for tag in ("ins", "oos"):
        cs = [c for k, c in ALL[nm].items() if k[2] == tag]
        a = sum(1 for c in cs if c["slack_dm"] > 0 and c["t_info"] >= 2.0)
        b = sum(1 for c in cs if c["slack_dm"] > 0 and c["t_net"] >= 2.0)
        say(u"| %s | %s | %d | %d | %s |" % (nm, tag, a, b, "情報も収支も無し" if a == 0 and b == 0 else "要追検"))
say()
say(u"所要 %.1f s" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
js = {nm: {("%d_%d_%s" % k): {kk: (vv if not isinstance(vv, np.ndarray) else None)
                              for kk, vv in c.items() if kk != "zn"}
           for k, c in ALL[nm].items()} for nm in NAMES}
with open(os.path.join(DAT, "c95_cells.json"), "w", encoding="utf-8") as f:
    json.dump(dict(meta={k: v for k, v in META.items()}, cells=js,
                   fwp={"%s_%s" % k: v for k, v in FWP.items()}), f)
print("WROTE %s" % OUT)
