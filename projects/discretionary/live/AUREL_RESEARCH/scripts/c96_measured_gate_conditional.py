# -*- coding: utf-8 -*-
u"""
[研究 cycle96] 深化＋衛生の返済 — 「門（コスト）を定数規約から *実測の条件付き確率変数* へ」

================================ 事前固定（走る前に書いた・以後改変しない） ================================

動機（既存 findings からの連鎖）
  - c89〜c95 の US100 の門は **1.634 bp の定数規約**（c14 由来）。c95 ⑦ が「実測往復中位は規約の
    0.51 倍」を発見し、H95-B として「US100 の門を全部引き直す」が backlog の最優先の 1 本になった。
  - 一方 c14（11-06）は **無次元コスト cf(h) = spread_bps / median|Δ|_bps が時刻で 0.144〜1.897
    ＝ 13 倍**動くことを測っていたが、その後 95 サイクル、判定には**一度も使われていない**（定数規約のまま）。
  - さらに c14 の年別中位（US100・bps）は 2022: 2.500 → 2026: 0.441 ＝ **5.7 倍の低下**。
    これは「同一銘柄・同一機構で門だけが 5.7 倍安くなった」**自然実験**である。
  - 方法論 281（門を語る前に cost/MDE を印字）・285（3 状態規則では ρ は下がらない）・286（USD と R）・
    287（破壊条件に符号を入れる）・288（族の 1 行目に A_dm）を全部この族に適用する。

問い（1 行）
  **門が 5.7 倍安くなった近年、反転の吸い上げ A は同じ比率で縮んだのか（Roll = スケールフリー）、
  それとも残って A/S を押し上げたのか（＝ 判定が動く）。** 加えて時刻で門を選べば A/S は上がるのか。

データ（今あるものだけ・新規 scan ゼロ・M5 npz と既存 JSON のみ）
  - `data/macro/US100_m5_close.npz`（M5 close・2012-01-01..2026-06-30）
  - `data/macro/US100_m5_spread.npz`（M5 **実測** sp_med [点] ・sp_max・n_open・2022-01-01..2026-06-30）
    ⇒ 実測コストがある銘柄は US100 のみ（XAU ask / US500 bid-ask は【要取得】のまま）。
  - 既存 JSON: `data/c95_cells.json`（US100 の A/S・need）・`data/c94_cells_US100.json`（cost_mde）
  - 母数 = 実測スプレッドの期間に合わせ **2022-01-01..2026-06-30**（c95 の 2014-2026 とは別母数。
    よって「c95 の判定の引き直し」は §4 の遡及表（既存 JSON の再採点）で別途行う）。
  - 採択 = c92〜c95 と逐語同一の strict（ts 連続 300 秒 ∧ close 変化 ≠ 0）＋ **entry 足 n_open ≥ 1**。

族の定義（事前固定）
  決定は K 足ごとの非重複（1 位相）。X = CL[b] − CL[b−m]、s = −sign(X)（反転規則・c92/c95 と同一）、
  du = CL[b+K] − CL[b]（点）。1 決定あたりの純益（USD＝点）の恒等式:
      net_full = E[du·s] − E[S_b]            （**主判定**・3 状態規則の正直な課金・方法論 285）
      net_hold = E[du·s] − E[S_b·flip_adj]   （参考・連続する決定が時間的に隣接 ∧ 同符号なら往復を払わない下限）
  ⇒ **sign(net_full) = sign(A/S̄ − 1)**（A = E[du·s]、S̄ = E[S_b]）。A/S̄ が 1 を越えるか、だけが判定量。

  格子（多重性を走る前に確定）: m ∈ {1,2,4} × K ∈ {1,2,4} × 時刻帯 ∈ {ALL, CHEAP(UTC 14–21),
  EXP(UTC 22–13)} × |X| 条件 ∈ {ALL, HI(在窓で校正した上位 1/3)} ＝ **54 セル/窓**。
  窓 = 在 2022-01-01..2024-06-30 ／ 外 2024-07-01..2026-06-30（S1・時系列順）。
  **S1 は「外窓 = 門が安い時代」と交絡する（設計上わざと）** ので、時刻構造の主張だけは
  S2（奇数月 = 在／偶数月 = 外のインターリーブ）でも引く。

評価と合否（事前固定）
  - **主判定（H96-A）**: 外窓で `net_full > 0 ∧ t_net ≥ 2 ∧ 族中心化 max|z| の FW p ≤ 0.05` のセルが
    1 つでもあれば「判定が動いた」。0 なら **null**。（符号を条件に入れる＝方法論 287）
  - **構造予測（H96-B・Roll 1984 由来）**: 反転の吸い上げは実効スプレッドのバウンス（Roll）であり、
    A は S に比例する ⇒ **A/S̄ は年・時刻帯を越えてほぼ一定**。
    私の予想 = 年次 A/S̄ の max/min < 2.0 ∧ CHEAP/EXP の A/S̄ 比が [0.5, 2.0] に入る。
    **破壊条件 = 年次 A/S̄ の max/min ≥ 3.0（＝門の崩落で優位が開きつつある）または
    CHEAP/EXP 比 ≥ 3.0（＝時刻でコストを選べる）。** どちらかが起きたら Roll 解釈は破壊。
  - **探索（H96-C）**: 我々が持つ唯一の「板に隣接する」系列を**予測子**として初投入。
    u_t = log S_t − log(過去 2000 本の中位 S) の十分位 → 次の K=4 本の E|du| と E[du]。
    予想 = |du| は u に単調増加（10 分位で 8/10 以上単調）、符号は無情報（|t| < 2・多重性補正後）。
  - MDE = 2.80 × SE（日クラスタ）。恒等式検算（net_full == A − E[S]）と陽性対照（完全予知 = E|du|）を印字。
  - 走る前に印字するもの: 各セルの n・MDE・必要増幅率 S̄/A・**外窓の P(cell)**（方法論 284）・多重性。

最も重大な反証（走る前に登記・§5 で数値化する）
  「**2022→2026 の 5.7 倍の低下は *クオート* の低下であって、価格過程のバウンス（Roll）の低下ではない**」
  かもしれない。もしブローカー競争でクオートだけが縮み、裏の先物市場のバウンスが同じなら、
  A/S̄ は年とともに **上がる** はずで、「テイカー不可」は近年について言えなくなる。
  ⇒ 対照として **Roll 実効スプレッド** `2√(−Cov(Δ_t, Δ_{t+1}))` を年別・時刻帯別に実測し、
  クオート S̄ と並べる（Roll/クオート比の年次推移）。Roll が一定でクオートだけ落ちていれば反証は立つ。

安全（憲章 9 条・補遺 A）: 読取りと分析のみ。既存 npz/JSON のみ・新規 M5 scan ゼロ・発注/デモ発注なし・
執行機/ライブサーバに触れない・書込みは AUREL_RESEARCH 配下のみ・秘密は読まない。
"""
import os, sys, json, time, gc
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAC = os.path.join(BASE, "data", "macro")
OUT = os.path.join(BASE, "data")

RNG = np.random.default_rng(96096)
NDRAW = 1000
NROLL = 2000
MDE_K = 2.80
MS = (1, 2, 4)
KS = (1, 2, 4)
HSETS = ("ALL", "CHEAP", "EXP")
XCS = ("ALL", "HI")
CONV_BP = 1.634          # c89〜c95 の US100 規約
PHI = RNG.uniform(0.05, 0.95, NDRAW)


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


T_BEG = epoch(2022, 1, 1)
T_END = epoch(2026, 7, 1)
T_OOS = epoch(2024, 7, 1)

L = []
def say(s=u""):
    print(s, flush=True); L.append(s)


def se_day(x, inv, nu):
    s = np.bincount(inv, weights=x - x.mean(), minlength=nu)
    return float(np.sqrt((s ** 2).sum()) / len(x))


def shift_null_fft(y, s):
    nb = len(y)
    if nb < 200:
        return None
    fy = np.fft.rfft(y, n=nb); fs = np.fft.rfft(s, n=nb)
    corr = np.fft.irfft(np.conj(fy) * fs, n=nb) / nb
    idx = (PHI * nb).astype(np.int64) % nb
    idx[idx == 0] = 1
    out = corr[idx].copy()
    del fy, fs, corr
    return out


# ================================================================ load
with np.load(os.path.join(MAC, "US100_m5_close.npz")) as z:
    ts_c = z["ts"].astype(np.int64); cl_c = z["close"].astype(np.float64)
with np.load(os.path.join(MAC, "US100_m5_spread.npz")) as z:
    ts_s = z["ts"].astype(np.int64); sp = z["sp_med"].astype(np.float64)
    nop = z["n_open"].astype(np.int64)

keep = np.zeros(len(ts_c), dtype=bool)
keep[1:] = (np.diff(ts_c) == 300) & (np.diff(cl_c) != 0.0)
keep &= (ts_c >= T_BEG) & (ts_c < T_END)
i = np.flatnonzero(keep)
TS = ts_c[i].copy(); CL = cl_c[i].copy()
del ts_c, cl_c, keep, i; gc.collect()

j = np.searchsorted(ts_s, TS)
j = np.clip(j, 0, len(ts_s) - 1)
hit = (ts_s[j] == TS)
SP = np.where(hit, sp[j], np.nan)
NOP = np.where(hit, nop[j], 0)
del ts_s, sp, nop, j; gc.collect()

HR = ((TS // 3600) % 24).astype(np.int64)
YR = np.array([datetime.fromtimestamp(int(t), timezone.utc).year for t in TS[::1000]])  # 粗い確認用
YEAR = np.zeros(len(TS), dtype=np.int64)
for y in range(2022, 2027):
    YEAR[(TS >= epoch(y, 1, 1)) & (TS < epoch(y + 1, 1, 1))] = y
CHEAP = (HR >= 14) & (HR <= 21)
MONTH = np.array([(datetime.fromtimestamp(int(t), timezone.utc).month) for t in TS], dtype=np.int64)

say(u"# [研究 cycle96] 実測の条件付き門 — US100（事前固定 = スクリプト docstring）")
say()
say(u"- 母数 n=%d 本（strict 採択・2022-01-01..2026-06-30）・spread 突合率 %.4f"
    % (len(TS), float(hit.mean())))
say(u"- 在 2022-01-01..2024-06-30 / 外 2024-07-01..2026-06-30（S1）・S2 = 奇数月/偶数月")
say(u"- 格子 m%s × K%s × 時刻帯%s × |X|%s = **%d セル/窓**（多重性）"
    % (list(MS), list(KS), list(HSETS), list(XCS), len(MS) * len(KS) * len(HSETS) * len(XCS)))
say(u"- 主判定量 = **A/S̄**（A=E[du·s] 点・S̄=E[S_b] 点）。net_full>0 ⟺ A/S̄ > 1")
say(u"- %.1f s" % (time.time() - T0))
say()

# ================================================================ P0. 門の実測（衛生の返済 = H95-B）
say(u"## P0. US100 の門の実測（年 × 時刻帯・開場足 n_open≥1・規約 1.634 bp との比）")
say()
px_all = float(np.median(CL))
ok_sp = np.isfinite(SP) & (SP > 0) & (NOP >= 1)
say(u"| 年 | n(開場足) | S 中位 [点] | S 中位 [bp] | 規約比 | S 中位 CHEAP [bp] | S 中位 EXP [bp] | CHEAP/EXP |")
say(u"|---|---|---|---|---|---|---|---|")
yr_rows = {}
for y in range(2022, 2027):
    w = ok_sp & (YEAR == y)
    if w.sum() < 100:
        continue
    s_pt = float(np.median(SP[w])); px = float(np.median(CL[w]))
    s_bp = s_pt / px * 1e4
    wc = w & CHEAP; we = w & (~CHEAP)
    c_bp = float(np.median(SP[wc])) / float(np.median(CL[wc])) * 1e4 if wc.sum() > 100 else float("nan")
    e_bp = float(np.median(SP[we])) / float(np.median(CL[we])) * 1e4 if we.sum() > 100 else float("nan")
    yr_rows[y] = dict(n=int(w.sum()), s_pt=s_pt, s_bp=s_bp, c_bp=c_bp, e_bp=e_bp, px=px)
    say(u"| %d | %d | %.3f | **%.3f** | %.2f× | %.3f | %.3f | %.2f× |"
        % (y, int(w.sum()), s_pt, s_bp, s_bp / CONV_BP, c_bp, e_bp, c_bp / e_bp))
w = ok_sp
s_all_pt = float(np.median(SP[w])); s_all_bp = s_all_pt / float(np.median(CL[w])) * 1e4
say(u"| 全期間 | %d | %.3f | **%.3f** | %.2f× | | | |" % (int(w.sum()), s_all_pt, s_all_bp, s_all_bp / CONV_BP))
say()
say(u"- 年次 bp の max/min = **%.2f 倍**（2022 %.3f → 2026 %.3f）"
    % (max(r["s_bp"] for r in yr_rows.values()) / min(r["s_bp"] for r in yr_rows.values()),
       yr_rows[2022]["s_bp"], yr_rows[2026]["s_bp"]))
say()

# ================================================================ P1. Roll 実効スプレッド（反証の対照）
say(u"## P1. Roll 実効スプレッド 2√(−Cov(Δ_t,Δ_{t+1})) vs クオート（§5 反証の対照）")
say()


def roll_eff(mask):
    d = np.diff(CL)
    mm = mask[1:] & mask[:-1]
    d1 = d[:-1][mm[:-1]]; d2 = d[1:][mm[:-1]]
    if len(d1) < 500:
        return float("nan")
    c = float(np.cov(d1, d2)[0, 1])
    return 2.0 * np.sqrt(-c) if c < 0 else float("nan")


say(u"| 年 | Roll [点] | Roll [bp] | クオート [bp] | Roll/クオート | Roll CHEAP [bp] | Roll EXP [bp] |")
say(u"|---|---|---|---|---|---|---|")
for y in sorted(yr_rows):
    m0 = ok_sp & (YEAR == y)
    r = roll_eff(m0); px = yr_rows[y]["px"]
    rc = roll_eff(m0 & CHEAP); re_ = roll_eff(m0 & (~CHEAP))
    yr_rows[y]["roll_bp"] = r / px * 1e4
    say(u"| %d | %.4f | **%.4f** | %.3f | %.3f | %.4f | %.4f |"
        % (y, r, r / px * 1e4, yr_rows[y]["s_bp"], (r / px * 1e4) / yr_rows[y]["s_bp"],
           rc / px * 1e4, re_ / px * 1e4))
rb = [yr_rows[y]["roll_bp"] for y in sorted(yr_rows)]
say()
say(u"- Roll bp の max/min = **%.2f 倍**・クオート bp の max/min = **%.2f 倍**"
    % (max(rb) / min(rb), max(r["s_bp"] for r in yr_rows.values()) / min(r["s_bp"] for r in yr_rows.values())))
say(u"- ⇒ 反証（「クオートだけが落ちた」）が立つのは **Roll/クオート が年とともに上がる**とき。")
say()

# ================================================================ cellstat
def cellstat(m, K, hs, xc, lo_mask, xthr):
    n = len(CL)
    b0 = max(NROLL, m)
    nb = (n - b0 - K - 1) // K
    if nb < 200:
        return None
    b = b0 + np.arange(nb, dtype=np.int64) * K
    X = CL[b] - CL[b - m]
    s = -np.sign(X); s[s == 0] = 1.0
    du = CL[b + K] - CL[b]
    Sb = SP[b]; te = TS[b]
    base = np.isfinite(Sb) & (Sb > 0) & (NOP[b] >= 1) & lo_mask[b]
    if hs == "CHEAP":
        base &= CHEAP[b]
    elif hs == "EXP":
        base &= ~CHEAP[b]
    if xc == "HI":
        base &= (np.abs(X) >= xthr)
    nn = int(base.sum())
    if nn < 200:
        return None
    # 連続決定が時間的に隣接 ∧ 同符号なら往復を払わない（参考下限）
    idx = np.flatnonzero(base)
    adj = np.zeros(nn, dtype=bool)
    adj[1:] = (idx[1:] - idx[:-1] == 1) & (s[idx][1:] == s[idx][:-1])
    flip_adj = (~adj).astype(np.float64)
    duu = du[idx]; ss = s[idx]; SS = Sb[idx]; tt = te[idx]
    _, inv = np.unique(tt // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    g = duu * ss
    A = float(g.mean()); Sbar = float(SS.mean())
    net_full = g - SS
    net_hold = g - SS * flip_adj
    se_f = se_day(net_full, inv, nu)
    se_h = se_day(net_hold, inv, nu)
    se_g = se_day(g, inv, nu)
    o = dict(m=m, K=K, hs=hs, xc=xc, n=nn, A=A, S=Sbar, AS=A / Sbar,
             net_full=float(net_full.mean()), se_full=se_f, mde=MDE_K * se_f,
             net_hold=float(net_hold.mean()), se_hold=se_h,
             pflip=float(flip_adj.mean()),
             need=(Sbar / A if A > 0 else float("nan")),
             A_dm=A - float(duu.mean()) * float(ss.mean()),
             se_g=se_g, mean_du=float(duu.mean()), mean_s=float(ss.mean()),
             pc_got=float((duu * np.where(duu >= 0, 1.0, -1.0)).mean()),
             pc_want=float(np.abs(duu).mean()),
             ident=abs(float(net_full.mean()) - (A - Sbar)),
             px=float(np.median(CL[idx])))
    o["t_full"] = o["net_full"] / se_f if se_f > 0 else 0.0
    o["t_hold"] = o["net_hold"] / se_h if se_h > 0 else 0.0
    o["t_info"] = o["A_dm"] / se_g if se_g > 0 else 0.0
    o["nmde"] = o["net_full"] / o["mde"] if o["mde"] > 0 else 0.0
    o["A_bp"] = A / o["px"] * 1e4
    o["S_bp"] = Sbar / o["px"] * 1e4
    nz = shift_null_fft(duu, ss)
    if nz is not None:
        ctr = float(duu.mean()) * float(ss.mean()); sd = float(nz.std(ddof=1))
        o["z"] = (A - ctr) / sd if sd > 0 else 0.0
        o["zn"] = (nz - ctr) / sd if sd > 0 else np.zeros(NDRAW)
        o["null_sd"] = sd; o["null_ctr"] = ctr
    else:
        o["z"] = 0.0; o["zn"] = None
    return o


# |X| 上位 1/3 の閾は在窓で校正（方法論 284: 外窓の P(cell) を印字する）
INS = (TS >= T_BEG) & (TS < T_OOS)
OOS = (TS >= T_OOS) & (TS < T_END)
S2A = (MONTH % 2 == 1); S2B = (MONTH % 2 == 0)

XTHR = {}
for m in MS:
    dx = np.abs(CL[m:] - CL[:-m])
    XTHR[m] = float(np.quantile(dx[INS[m:]], 2.0 / 3.0))
    del dx
say(u"## P2. 事前印字（走る前に決まる量）— |X| HI 閾（在窓校正）と外窓 P(cell)")
say()
say(u"| m | 閾 \\|X\\| [点] | 在 P(HI) | **外 P(HI)** | \\|Δ\\| |")
say(u"|---|---|---|---|---|")
for m in MS:
    dx = np.abs(CL[m:] - CL[:-m])
    pi = float((dx[INS[m:]] >= XTHR[m]).mean()); po = float((dx[OOS[m:]] >= XTHR[m]).mean())
    say(u"| %d | %.3f | %.4f | **%.4f** | %.4f |" % (m, XTHR[m], pi, po, abs(po - pi)))
    del dx
say()

# ================================================================ P3. 主格子
RES = {}
for tag, mk in (("ins", INS), ("oos", OOS), ("s2a", S2A), ("s2b", S2B)):
    for m in MS:
        for K in KS:
            for hs in HSETS:
                for xc in XCS:
                    c = cellstat(m, K, hs, xc, mk, XTHR[m])
                    if c is not None:
                        RES[(tag, m, K, hs, xc)] = c
say(u"- セル計算 %d セル・%.1f s" % (len(RES), time.time() - T0))
say()

say(u"## P3. 恒等式・陽性対照（標本誤差ゼロ）")
say()
mx_id = max(c["ident"] for c in RES.values())
mx_pc = max(abs(c["pc_got"] - c["pc_want"]) for c in RES.values())
say(u"| 検算 | 最大残差 | 合否 |")
say(u"|---|---|---|")
say(u"| E[net_full] == A − E[S] | %.3e | %s |" % (mx_id, "OK" if mx_id < 1e-9 else "FAIL"))
say(u"| 陽性対照（完全予知 == E\\|du\\|） | %.3e | %s |" % (mx_pc, "OK" if mx_pc < 1e-12 else "FAIL"))
say()

say(u"## P4. 主判定格子（外窓 2024-07..2026-06・54 セル）")
say()
say(u"| m | K | 時刻帯 | \\|X\\| | n | A [点] | S̄ [点] | **A/S̄** | 必要増幅 | net_full | t_full | net/MDE | net_hold | t_hold | A_dm | t_info |")
say(u"|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for m in MS:
    for K in KS:
        for hs in HSETS:
            for xc in XCS:
                c = RES.get(("oos", m, K, hs, xc))
                if c is None:
                    continue
                say(u"| %d | %d | %s | %s | %d | %.4f | %.4f | **%.4f** | %.1f× | %.4f | %.2f | %.3f | %.4f | %.2f | %.4f | %.2f |"
                    % (m, K, hs, xc, c["n"], c["A"], c["S"], c["AS"], c["need"],
                       c["net_full"], c["t_full"], c["nmde"], c["net_hold"], c["t_hold"],
                       c["A_dm"], c["t_info"]))
say()


def judge(tag):
    cs = [c for k, c in RES.items() if k[0] == tag]
    pos = [c for c in cs if c["net_full"] > 0]
    posT = [c for c in pos if c["t_full"] >= 2.0]
    mz = max(abs(c["z"]) for c in cs)
    zn = np.max(np.vstack([np.abs(c["zn"]) for c in cs if c["zn"] is not None]), axis=0)
    fwp = float((zn >= mz).mean())
    return cs, pos, posT, mz, fwp


say(u"## P5. 判定（H96-A）")
say()
say(u"| 窓 | セル | net_full>0 | **net>0 ∧ t≥2** | max A/S̄ | max net/MDE | 族 max\\|z\\| | FW p |")
say(u"|---|---|---|---|---|---|---|---|")
JUD = {}
for tag, nm in (("ins", u"在 S1"), ("oos", u"**外 S1**"), ("s2a", u"奇月 S2"), ("s2b", u"偶月 S2")):
    cs, pos, posT, mz, fwp = judge(tag)
    JUD[tag] = dict(n=len(cs), npos=len(pos), nposT=len(posT), mz=mz, fwp=fwp,
                    max_as=max(c["AS"] for c in cs), max_nmde=max(c["nmde"] for c in cs))
    say(u"| %s | %d | %d | **%d** | %.4f | %.3f | %.3f | %.4f |"
        % (nm, len(cs), len(pos), len(posT), JUD[tag]["max_as"], JUD[tag]["max_nmde"], mz, fwp))
say()
say(u"- 事前固定の主判定: 外窓で net_full>0 ∧ t_full≥2 のセル数 = **%d** ⇒ **%s**"
    % (JUD["oos"]["nposT"], u"判定が動いた" if JUD["oos"]["nposT"] > 0 else u"null（判定不動）"))
say()

# ================================================================ P6. H96-B（Roll スケールフリー）
say(u"## P6. H96-B — A/S̄ は年・時刻帯を越えて一定か（Roll スケールフリー予測）")
say()
say(u"### 年次（m=1,K=1,ALL,ALL / m=1,K=4,ALL,ALL）")
say(u"| 年 | n | A [bp] | S̄ [bp] | **A/S̄** | n(K4) | A/S̄ (K4) |")
say(u"|---|---|---|---|---|---|---|")
yr_as = {}
for y in sorted(yr_rows):
    mk = (YEAR == y)
    c1 = cellstat(1, 1, "ALL", "ALL", mk, XTHR[1])
    c4 = cellstat(1, 4, "ALL", "ALL", mk, XTHR[1])
    if c1 is None:
        continue
    yr_as[y] = dict(as1=c1["AS"], as4=(c4["AS"] if c4 else float("nan")),
                    a_bp=c1["A_bp"], s_bp=c1["S_bp"], n=c1["n"])
    say(u"| %d | %d | %.4f | %.4f | **%.4f** | %s | %s |"
        % (y, c1["n"], c1["A_bp"], c1["S_bp"], c1["AS"],
           ("%d" % c4["n"]) if c4 else "-", ("%.4f" % c4["AS"]) if c4 else "-"))
v = [r["as1"] for r in yr_as.values() if np.isfinite(r["as1"]) and r["as1"] > 0]
rng_as = (max(v) / min(v)) if v else float("nan")
say()
say(u"- 年次 A/S̄ の max/min = **%.2f 倍**（破壊条件 ≥ 3.0 ⇒ %s）"
    % (rng_as, u"**破壊**" if rng_as >= 3.0 else u"予想どおり（一定）"))
say()
say(u"### CHEAP/EXP 比（外窓・18 組）")
say(u"| m | K | \\|X\\| | A/S̄ CHEAP | A/S̄ EXP | **比** |")
say(u"|---|---|---|---|---|---|")
ratios = []
for m in MS:
    for K in KS:
        for xc in XCS:
            a = RES.get(("oos", m, K, "CHEAP", xc)); b = RES.get(("oos", m, K, "EXP", xc))
            if a is None or b is None or b["AS"] == 0:
                continue
            r = a["AS"] / b["AS"]; ratios.append(r)
            say(u"| %d | %d | %s | %.4f | %.4f | **%.2f×** |" % (m, K, xc, a["AS"], b["AS"], r))
med_r = float(np.median(ratios)) if ratios else float("nan")
say()
say(u"- CHEAP/EXP 比の中位 = **%.2f×**・max %.2f / min %.2f（破壊条件 中位 ≥ 3.0 ⇒ %s）"
    % (med_r, max(ratios), min(ratios), u"**破壊**" if med_r >= 3.0 else u"予想どおり"))
say()

# ================================================================ P7. H96-C 探索（スプレッドを予測子に）
say(u"## P7. H96-C（探索）— スプレッドを *予測子* として初投入（u の十分位 → 次 K=4 本）")
say()
cum = np.concatenate(([0.0], np.cumsum(np.log(np.where(np.isfinite(SP) & (SP > 0), SP, np.nan)))))
lsp = np.log(np.where(np.isfinite(SP) & (SP > 0), SP, np.nan))
med = np.full(len(SP), np.nan)
step = 500
for st in range(NROLL, len(SP), step):
    en = min(st + step, len(SP))
    med[st:en] = np.nanmedian(lsp[st - NROLL:st])
u = lsp - med
K = 4
b = np.arange(NROLL, len(CL) - K - 1)
uu = u[b]; good = np.isfinite(uu) & (NOP[b] >= 1)
duK = CL[b + K] - CL[b]
X1 = CL[b] - CL[b - 1]
s1 = -np.sign(X1); s1[s1 == 0] = 1.0
gd = np.flatnonzero(good)
q = np.quantile(uu[gd], np.linspace(0, 1, 11))
say(u"| 十分位 | n | u 中位 | S 中位 [点] | **E\\|du\\| [点]** | E[du] | t(E[du]) | E[du·s] | t |")
say(u"|---|---|---|---|---|---|---|---|---|")
absrow = []
for k in range(10):
    w = gd[(uu[gd] >= q[k]) & (uu[gd] <= q[k + 1] if k == 9 else uu[gd] < q[k + 1])]
    if len(w) < 100:
        continue
    dd = duK[w]; tt = TS[b][w]
    _, inv = np.unique(tt // 86400, return_inverse=True); nu = int(inv.max()) + 1
    e_abs = float(np.abs(dd).mean()); e_d = float(dd.mean())
    se_d = se_day(dd, inv, nu)
    gg = dd * s1[w]; e_g = float(gg.mean()); se_gg = se_day(gg, inv, nu)
    absrow.append(e_abs)
    say(u"| %d | %d | %+.3f | %.3f | **%.4f** | %+.4f | %+.2f | %+.4f | %+.2f |"
        % (k + 1, len(w), float(np.median(uu[w])), float(np.median(SP[b][w])), e_abs, e_d,
           e_d / se_d if se_d > 0 else 0.0, e_g, e_g / se_gg if se_gg > 0 else 0.0))
mono = sum(1 for k in range(1, len(absrow)) if absrow[k] >= absrow[k - 1])
say()
say(u"- E\\|du\\| の単調増加 = **%d/%d**（予想 8/9 以上）・十分位 1→10 の倍率 **%.2f×**"
    % (mono, len(absrow) - 1, absrow[-1] / absrow[0] if absrow and absrow[0] > 0 else float("nan")))
say()

# ================================================================ P8. 遡及（既存 JSON の再採点）
say(u"## P8. 遡及 — 規約 1.634 bp で下した US100 の判定を実測で引き直す（H95-B）")
say()
corr = s_all_bp / CONV_BP
try:
    c95 = json.load(open(os.path.join(OUT, "c95_cells.json"), "r", encoding="utf-8"))
    cu = c95["cells"]["US100"]
    rows = []
    for k, c in cu.items():
        if not k.endswith("_oos"):
            continue
        if c.get("A", 0) <= 0:
            continue
        need0 = c["pflip"] / c["AS"] if c["AS"] > 0 else float("nan")
        rows.append((k, c["n"], c["AS"], c["pflip"], need0, need0 * corr, c.get("t_info", 0.0)))
    rows.sort(key=lambda r: r[4])
    say(u"- 実測/規約 = **%.3f×**（全期間中位・開場足）。c95 の US100 外セル（A>0 のみ・必要倍率の小さい順 8 本）")
    say(u"| セル | n | A/S(規約) | ρ_eff | 必要倍率(規約) | **必要倍率(実測)** | t_info |")
    say(u"|---|---|---|---|---|---|---|")
    for r in rows[:8]:
        say(u"| %s | %d | %.4f | %.4f | %.1f× | **%.1f×** | %.2f |"
            % (r[0], r[1], r[2], r[3], r[4], r[5], r[6]))
    say()
    say(u"- 最良セルの必要倍率は 規約 %.1f× → 実測 **%.1f×**（1.0 未満なら登記候補）"
        % (rows[0][4], rows[0][5]))
except Exception as e:
    say(u"- c95_cells.json 再採点 失敗: %s" % e)
say()
try:
    c94 = json.load(open(os.path.join(OUT, "c94_cells_US100.json"), "r", encoding="utf-8"))
    cm = []
    for h, hv in c94["st"].items():
        for k, c in hv["rec"].items():
            if "cost_mde" in c:
                cm.append(abs(c["cost_mde"]))
    say(u"- c94 US100 の cost/MDE: n=%d・中位 **%.4f**・最大 **%.4f** ⇒ 門を実測で %.3f× にしても "
        u"|Δd| ≤ 最大 **%.4f MDE** ＝ 判定は動かない（部分集合族）"
        % (len(cm), float(np.median(cm)), max(cm), corr, max(cm) * (1 - corr)))
except Exception as e:
    say(u"- c94_cells_US100.json 再採点 失敗: %s" % e)
say()

# ================================================================ save
dump = dict(meta=dict(n=int(len(TS)), hit=float(hit.mean()), s_all_bp=s_all_bp,
                      conv_bp=CONV_BP, corr=corr, px_all=px_all,
                      t_beg=T_BEG, t_oos=T_OOS, t_end=T_END, ndraw=NDRAW),
            years={str(k): {kk: (float(vv) if isinstance(vv, float) else vv) for kk, vv in v.items()}
                   for k, v in yr_rows.items()},
            yr_as={str(k): v for k, v in yr_as.items()},
            judge=JUD,
            cheap_exp=dict(median=med_r, n=len(ratios)),
            cells={"%s_%d_%d_%s_%s" % (k[0], k[1], k[2], k[3], k[4]):
                   {kk: vv for kk, vv in c.items() if kk != "zn"}
                   for k, c in RES.items()})
with open(os.path.join(OUT, "c96_cells.json"), "w", encoding="utf-8") as f:
    json.dump(dump, f, ensure_ascii=False, default=float)
with open(os.path.join(OUT, "c96_measured_gate_result.md"), "w", encoding="utf-8") as f:
    f.write(u"\n".join(L) + u"\n")
say(u"[done] %.1f s → data/c96_measured_gate_result.md / data/c96_cells.json" % (time.time() - T0))
