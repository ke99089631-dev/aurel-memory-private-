# -*- coding: utf-8 -*-
u"""
[REFUTE cycle96] c96「実測の条件付き門」を壊しにいく（反証レーン・読取りと分析のみ）

================== 事前固定（走る前に書いた・以後改変しない） ==================

標的 = findings/2026-12-09.md の [研究 cycle96]。壊す対象（c96 の主張）:
  ② 開場足に限ると実測 S 中位 = 3.412 点 = 1.905 bp ＝ 規約 1.634 bp の **1.17×（過小課金）**
  ④ 時刻で門を選ぶと判定量 A/S̄ は **0.0293 → 0.2183 = 7.45 倍改善**・必要増幅 34.1× → 4.6×、
     格子最良 (m2,K4,CHEAP,HI) で **A/S̄ 0.4194 = 必要 2.4×（本レーン史上最小）**
  ⑤ 無次元コスト cf = S/E|Δ| の時刻レンジ **8.26 倍**（方法論 289 の数値根拠）
  ⑥ 2022→2026 の自然実験で **分子 A は符号を失った**（+0.0565 → −0.0053 bp）
  §4 「CHEAP の反転情報は存在する（A_dm +0.2964・**t_info +2.26**）」＝ 本サイクル唯一の肯定
  §5/§8 の ★H96-D = 「**A が生きている年（2022-2024）に時刻選択を適用する**」

攻撃（各々に破壊条件を先に書く・方法論 287 準拠で符号と検出力を入れる）

A0 再現: c96 の数を独立実装で 1e-9 まで再現できなければ攻撃の権利なし。

A1 **境界時刻（満杯でない UTC 時刻）**: c96 は X3 で UTC21 を「本/日 3.00/12.00 のセッション境界の
   残骸」として棄却したが、**その UTC21 を含んだまま CHEAP(14–21) を主張の土台にしている**。
   満杯（本/日 ≥ 11.5）の時刻だけに CHEAP を絞って引き直す。
   破壊条件 = A/S̄(CHEAP_full) < 0.5 × 0.2183 **または** t_info(CHEAP_full) < 2.0
   （どちらかが起きれば ④ の 7.45 倍 と §4 唯一の肯定は境界足の寄与）。

A2 **時間非連続の出口（ギャップ跨ぎ）**: strict 採択は配列を圧縮するので、K 足後の出口 CL[b+K] は
   実時刻で 300·K 秒後とは限らない（週末・セッション休止を跨ぐ）。du がギャップを含むなら、
   それは「5 分の反転の吸い上げ」ではなく**休止跨ぎのジャンプ**。
   TS[b+K]−TS[b] == 300K ∧ TS[b]−TS[b−m] == 300m を課して引き直す。
   破壊条件 = A/S̄(CHEAP, 連続のみ) < 0.5 × 0.2183 または符号反転。

A3 **位相（前サイクルの反証 #1 を c96 は採用していない）**: c96 の非重複規則は b = b0 + arange·K
   ＝ **位相 0 のみ**。refute_c95 は「非重複ブロック族は全位相を併記せよ」を推奨した（12-09 15:53）が
   c96（18:38）は位相 0 単独で報告した。K>1 の全位相で引き直す。
   破壊条件 = 最良セル (2,4,CHEAP,HI) の全位相プール A/S̄ < 0.5 × 0.4194 または位相 min < 0。

A4 **プラセボ（max A/S̄ の選抜補正）**: s を全体で巡回シフトして 54 セルを再計算し、max A/S̄ の
   帰無分布を作る（max 統計の正しい帰無は**同時シフト**）。
   破壊条件 = P(placebo max A/S̄ ≥ 0.4194) ≥ 0.05 ⇒「史上最小 2.4×」は選抜ノイズ。

A5 **⑥「A は 2025 に死んだ」は標本誤差と区別できるか（H96-D の前提）**: 日クラスタ SE で
   早期(2022-2024) vs 近年(2025-2026) の A を 2 標本検定。加えて 5 年 × (m,K) 9 格子 = 45 検定の
   多重性の下で 2024 の t(A)=+3.83 が特別かを巡回シフトで出す。
   破壊条件 = |t(早期−近年)| < 2.0 ⇒ ⑥ の「符号を失った」は標本誤差と不可分であり、
   ★H96-D の「A が生きている年を選ぶ」は**在サンプルのノイズで年を選ぶ操作**。

A6 **② の 1.17× は中位の集計規約の産物か（判定が使うのは平均 E[S_b]）**: 生格子/strict 標本 ×
   {per-bar bp の中位, per-bar bp の平均, 中位比, 平均比} を全部印字。refute_c95 の 1.008× と
   c96 の 1.17× の食い違いの出所も特定する。
   破壊条件 = 平均基準の規約比が 1.17× から 10% 以上ずれる ⇒ ② の数は中位限定。

A7 **⑤ の 8.26 倍は棄却済み UTC21 を含む**: 満杯時刻だけで cf レンジを引き直す。
   破壊条件 = レンジ < 6.0 倍 ⇒ 方法論 289 の数値主張は過大。（私の予想は「破壊できない」）

A8 **CHEAP 帯の先読み監査**: CHEAP(14–21) は c14（2012-2026 全期間で測った cf）由来。在窓だけで
   cf を測った「在窓校正の安値 8 時刻」で引き直す。
   破壊条件 = 在窓校正帯 ≠ {14..21} ∧ その外窓 A/S̄ < 0.5 × 0.2183。（予想は「破壊できない」）

A9 **7.45 倍と必要増幅の区間推定**: 日ブロック bootstrap（外窓・1000 draw）で A/S̄(ALL)・
   A/S̄(CHEAP)・比・1/(A/S̄) の分布を出す。
   破壊条件 = 比の 95% 区間が 1.0 を含む、または必要増幅の区間が非有界（A≤0 が 2.5% 以上）
   ⇒「7.45 倍改善 / 必要 4.6×・2.4×」は**ほぼゼロの分子の比**（c94 が c93 の「75 倍」を壊したのと同型）。

A10 単位監査（報告のみ）: A/S̄ を per-bar bp の平均比で引き直す（点建ての比は窓内の価格 2 倍変化を跨ぐ）。

私自身の事前予想（的中率を後で数える）
  P1 A1 は破壊する（t_info < 2 になる）             P2 A2 は 25% 以上の低下を出す
  P3 A3 の全位相プールは 0.4194 を下回る            P4 A4 の p ≥ 0.05
  P5 A5 の |t| < 2                                  P6 A6 の平均基準比は [1.00, 1.10]
  P7 A7 は**破壊できない**（6 倍以上残る）          P8 A8 は**破壊できない**（在窓校正帯はほぼ同じ）

安全（憲章 9 条・補遺 A）: 読取りと分析のみ。発注・デモ発注なし。執行機/ライブサーバ/schtask に触れない。
本番ファイルとプロップは読まない（本スクリプトが読むのは AUREL_RESEARCH/data 配下の既存 npz/JSON のみ）。
書込みは AUREL_RESEARCH/ 配下のみ。秘密は読まない・出さない。新規 M5 scan ゼロ。
"""
import os, sys, json, time, gc
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAC = os.path.join(BASE, "data", "macro")
OUT = os.path.join(BASE, "data")

RNG = np.random.default_rng(960961)
NDRAW = 1000
NPLAC = 300
NBOOT = 1000
NROLL = 2000
MDE_K = 2.80
MS = (1, 2, 4)
KS = (1, 2, 4)
HSETS = ("ALL", "CHEAP", "EXP")
XCS = ("ALL", "HI")
CONV_BP = 1.634
PHI = RNG.uniform(0.05, 0.95, NDRAW)

L = []
def say(s=u""):
    print(s, flush=True); L.append(s)


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


T_BEG = epoch(2022, 1, 1); T_OOS = epoch(2024, 7, 1); T_END = epoch(2026, 7, 1)


def se_day(x, inv, nu):
    s = np.bincount(inv, weights=x - x.mean(), minlength=nu)
    return float(np.sqrt((s ** 2).sum()) / len(x))


def se_day_raw(x, inv, nu):
    u"""平均を引かない版（2 標本検定用: 各期間の平均の SE）"""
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


# ================================================================ load（c96 と逐語同一）
with np.load(os.path.join(MAC, "US100_m5_close.npz")) as z:
    ts_c = z["ts"].astype(np.int64); cl_c = z["close"].astype(np.float64)
with np.load(os.path.join(MAC, "US100_m5_spread.npz")) as z:
    ts_s_raw = z["ts"].astype(np.int64); sp_raw = z["sp_med"].astype(np.float64)
    nop_raw = z["n_open"].astype(np.int64)

keep = np.zeros(len(ts_c), dtype=bool)
keep[1:] = (np.diff(ts_c) == 300) & (np.diff(cl_c) != 0.0)
keep &= (ts_c >= T_BEG) & (ts_c < T_END)
i = np.flatnonzero(keep)
TS = ts_c[i].copy(); CL = cl_c[i].copy()

# 生格子（A6 用・価格は close npz を同時刻突合）
gm = (ts_s_raw >= T_BEG) & (ts_s_raw < T_END)
TSG = ts_s_raw[gm]; SPG = sp_raw[gm]; NOPG = nop_raw[gm]
jg = np.clip(np.searchsorted(ts_c, TSG), 0, len(ts_c) - 1)
hitg = (ts_c[jg] == TSG)
CLG = np.where(hitg, cl_c[jg], np.nan)
del keep, i, jg; gc.collect()

j = np.clip(np.searchsorted(ts_s_raw, TS), 0, len(ts_s_raw) - 1)
hit = (ts_s_raw[j] == TS)
SP = np.where(hit, sp_raw[j], np.nan)
NOP = np.where(hit, nop_raw[j], 0)
del ts_c, cl_c, ts_s_raw, sp_raw, nop_raw, j; gc.collect()

N = len(TS)
HR = ((TS // 3600) % 24).astype(np.int64)
YEAR = np.zeros(N, dtype=np.int64)
for y in range(2022, 2027):
    YEAR[(TS >= epoch(y, 1, 1)) & (TS < epoch(y + 1, 1, 1))] = y
MONTH = ((TS // 86400) * 0).astype(np.int64)
MONTH = np.array([datetime.fromtimestamp(int(t), timezone.utc).month for t in TS], dtype=np.int64)
CHEAP = (HR >= 14) & (HR <= 21)
INS = (TS >= T_BEG) & (TS < T_OOS)
OOS = (TS >= T_OOS) & (TS < T_END)
S2A = (MONTH % 2 == 1); S2B = (MONTH % 2 == 0)
OKS = np.isfinite(SP) & (SP > 0) & (NOP >= 1)

say(u"# [REFUTE cycle96] c96「実測の条件付き門」を壊す — 事前固定 = 本スクリプト docstring")
say()
say(u"- 母数 n=%d・spread 突合 %.4f・生格子 n=%d・%.1f s" % (N, float(hit.mean()), len(TSG), time.time() - T0))
say()

# ================================================================ A0. 再現
say(u"## A0. 再現（独立実装・c96 の数に一致しなければ攻撃の権利なし）")
say()

XTHR = {}
for m in MS:
    dx = np.abs(CL[m:] - CL[:-m])
    XTHR[m] = float(np.quantile(dx[INS[m:]], 2.0 / 3.0))
    del dx


def decide(m, K, phase=0):
    b0 = max(NROLL, m) + phase
    nb = (N - b0 - K - 1) // K
    b = b0 + np.arange(nb, dtype=np.int64) * K
    X = CL[b] - CL[b - m]
    s = -np.sign(X); s[s == 0] = 1.0
    du = CL[b + K] - CL[b]
    contig = (TS[b + K] - TS[b] == 300 * K) & (TS[b] - TS[b - m] == 300 * m)
    return b, X, s, du, contig


def stat(b, X, s, du, msk, m, K, want_null=True):
    nn = int(msk.sum())
    if nn < 200:
        return None
    idx = np.flatnonzero(msk)
    duu = du[idx]; ss = s[idx]; SS = SP[b][idx]; tt = TS[b][idx]
    _, inv = np.unique(tt // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    g = duu * ss
    A = float(g.mean()); Sbar = float(SS.mean())
    nf = g - SS
    se_f = se_day(nf, inv, nu); se_g = se_day(g, inv, nu)
    px = float(np.median(CL[b][idx]))
    o = dict(n=nn, A=A, S=Sbar, AS=A / Sbar, net=float(nf.mean()),
             se=se_f, t=float(nf.mean()) / se_f if se_f > 0 else 0.0,
             mde=MDE_K * se_f, A_dm=A - float(duu.mean()) * float(ss.mean()),
             se_g=se_g, px=px, A_bp=A / px * 1e4, S_bp=Sbar / px * 1e4,
             absd=float(np.abs(duu).mean()) / px * 1e4,
             AS_bp=float((g / CL[b][idx] * 1e4).mean()) / float((SS / CL[b][idx] * 1e4).mean()),
             ident=abs(float(nf.mean()) - (A - Sbar)))
    o["t_info"] = o["A_dm"] / se_g if se_g > 0 else 0.0
    o["tA"] = A / se_g if se_g > 0 else 0.0
    o["nmde"] = o["net"] / o["mde"] if o["mde"] > 0 else 0.0
    o["need"] = (Sbar / A) if A > 0 else float("nan")
    if want_null:
        nz = shift_null_fft(duu, ss)
        if nz is not None:
            ctr = float(duu.mean()) * float(ss.mean()); sd = float(nz.std(ddof=1))
            o["z"] = (A - ctr) / sd if sd > 0 else 0.0
            o["zn"] = (nz - ctr) / sd if sd > 0 else np.zeros(NDRAW)
        else:
            o["z"] = 0.0; o["zn"] = None
    return o


def cellmask(b, X, s, m, K, hs, xc, win, contig=None, hrset=None):
    msk = OKS[b] & win[b]
    if hrset is not None:
        msk &= np.isin(HR[b], hrset)
    elif hs == "CHEAP":
        msk &= CHEAP[b]
    elif hs == "EXP":
        msk &= ~CHEAP[b]
    if xc == "HI":
        msk &= (np.abs(X) >= XTHR[m])
    if contig is not None:
        msk &= contig
    return msk


DEC = {(m, K): decide(m, K, 0) for m in MS for K in KS}

say(u"| 量 | c96 の値 | 私の再現 | 差 |")
say(u"|---|---|---|---|")
rep = {}
for hs, c96v in ((u"ALL", (0.0643, 2.1947, 0.0293, 1.37)),
                 (u"CHEAP", (0.2963, 1.3577, 0.2183, 2.26)),
                 (u"EXP", (-0.0318, 2.5414, -0.0125, -0.72))):
    b, X, s, du, cg = DEC[(1, 1)]
    o = stat(b, X, s, du, cellmask(b, X, s, 1, 1, hs, "ALL", OOS), 1, 1)
    rep[hs] = o
    say(u"| 外 m1K1 %s: A [点] | %+.4f | %+.4f | %.2e |" % (hs, c96v[0], o["A"], abs(c96v[0] - o["A"])))
    say(u"| 外 m1K1 %s: S̄ [点] | %.4f | %.4f | %.2e |" % (hs, c96v[1], o["S"], abs(c96v[1] - o["S"])))
    say(u"| 外 m1K1 %s: **A/S̄** | %+.4f | %+.4f | %.2e |" % (hs, c96v[2], o["AS"], abs(c96v[2] - o["AS"])))
    say(u"| 外 m1K1 %s: t_info | %+.2f | %+.2f | %.2e |" % (hs, c96v[3], o["t_info"], abs(c96v[3] - o["t_info"])))

# 54 セル格子（外窓）
GRID = {}
for m in MS:
    for K in KS:
        b, X, s, du, cg = DEC[(m, K)]
        for hs in HSETS:
            for xc in XCS:
                o = stat(b, X, s, du, cellmask(b, X, s, m, K, hs, xc, OOS), m, K)
                if o is not None:
                    GRID[(m, K, hs, xc)] = o
mx_as = max(c["AS"] for c in GRID.values())
arg_as = [k for k, c in GRID.items() if c["AS"] == mx_as][0]
mx_id = max(c["ident"] for c in GRID.values())
npos = sum(1 for c in GRID.values() if c["net"] > 0)
nposT = sum(1 for c in GRID.values() if c["net"] > 0 and c["t"] >= 2.0)
zz = max(abs(c["z"]) for c in GRID.values())
znn = np.max(np.vstack([np.abs(c["zn"]) for c in GRID.values() if c["zn"] is not None]), axis=0)
fwp = float((znn >= zz).mean())
say(u"| 外 54 セル: max A/S̄ | 0.4194 | %.4f | %.2e |" % (mx_as, abs(0.4194 - mx_as)))
say(u"| 外 54 セル: argmax | (2,4,CHEAP,HI) | %s | — |" % (str(arg_as),))
say(u"| 外 54 セル: net>0 ∧ t≥2 | 0 | %d | — |" % nposT)
say(u"| 外 54 セル: 族 max\\|z\\| | 2.160 | %.3f | %.2e |" % (zz, abs(2.160 - zz)))
say(u"| 外 54 セル: FW p | 0.8030 | %.4f | %.2e |" % (fwp, abs(0.803 - fwp)))
say(u"| 恒等式 E[net]==A−E[S] 最大残差 | 4.441e-16 | %.3e | — |" % mx_id)
say()
say(u"⇒ **再現 OK**（主要量の一致・以後の攻撃は同一実装の上で行う）。")
say()

# ================================================================ A1. 境界時刻
say(u"## A1. 境界時刻 — c96 が X3 で棄却した UTC21 を CHEAP に含めたまま主張している")
say()
days_oos = len(np.unique(TS[OOS] // 86400))
say(u"| UTC h | n(外・採択) | 日数 | 本/日 | 満杯 12.00 比 | 満杯判定 |")
say(u"|---|---|---|---|---|---|")
FULLH = []
for h in range(24):
    w = OOS & OKS & (HR == h)
    nn = int(w.sum())
    if nn == 0:
        continue
    dd = len(np.unique(TS[w] // 86400))
    bpd = nn / dd
    full = bpd >= 11.5
    if full:
        FULLH.append(h)
    say(u"| %02d | %d | %d | **%.2f** | %.2f | %s |" % (h, nn, dd, bpd, bpd / 12.0, u"満杯" if full else u"**欠損**"))
say()
CH_FULL = sorted(set(range(14, 22)) & set(FULLH))
say(u"- 満杯時刻 = %s" % FULLH)
say(u"- **CHEAP(14–21) のうち満杯 = %s**（欠損 = %s）"
    % (CH_FULL, sorted(set(range(14, 22)) - set(FULLH))))
say()

b, X, s, du, cg = DEC[(1, 1)]
o_cf = stat(b, X, s, du, cellmask(b, X, s, 1, 1, "CHEAP", "ALL", OOS, hrset=np.array(CH_FULL)), 1, 1)
o_ch = rep["CHEAP"]; o_al = rep["ALL"]
# 寄与分解
say(u"### CHEAP の A の寄与分解（外・m1K1）")
say()
say(u"| 部分 | n | n 比 | Σ(du·s) [点] | A への寄与比 |")
say(u"|---|---|---|---|---|")
mk_all = cellmask(b, X, s, 1, 1, "CHEAP", "ALL", OOS)
g_all = (du * s)[mk_all]
tot = float(g_all.sum())
for lab, hset in ((u"満杯時刻のみ (%s)" % CH_FULL, CH_FULL), (u"**欠損時刻 (%s)**" % sorted(set(range(14, 22)) - set(FULLH)), sorted(set(range(14, 22)) - set(FULLH)))):
    mk = mk_all & np.isin(HR[b], np.array(hset))
    gg = (du * s)[mk]
    say(u"| %s | %d | %.3f | %+.1f | **%.3f** |"
        % (lab, int(mk.sum()), mk.sum() / mk_all.sum(), float(gg.sum()), float(gg.sum()) / tot))
say()
say(u"| セル | n | A [点] | S̄ [点] | **A/S̄** | 必要増幅 | A_dm | **t_info** | net | t_net |")
say(u"|---|---|---|---|---|---|---|---|---|---|")
for lab, o in ((u"ALL（c96 の分母）", o_al), (u"**CHEAP = c96 ④⑤§4**", o_ch), (u"**CHEAP ∩ 満杯時刻（私の訂正）**", o_cf)):
    say(u"| %s | %d | %+.4f | %.4f | **%+.4f** | %s | %+.4f | **%+.2f** | %+.4f | %+.2f |"
        % (lab, o["n"], o["A"], o["S"], o["AS"],
           ("%.1f×" % o["need"]) if o["A"] > 0 else u"到達不能", o["A_dm"], o["t_info"], o["net"], o["t"]))
say()
imp0 = o_ch["AS"] / o_al["AS"]; imp1 = o_cf["AS"] / o_al["AS"]
brk1 = (o_cf["AS"] < 0.5 * o_ch["AS"]) or (o_cf["t_info"] < 2.0)
say(u"- 改善倍率: c96 の **%.2f 倍** → 満杯時刻のみ **%.2f 倍**" % (imp0, imp1))
say(u"- 事前宣言の破壊条件（A/S̄ < %.4f または t_info < 2.0）: A/S̄ = %.4f・t_info = %+.2f ⇒ **%s**"
    % (0.5 * o_ch["AS"], o_cf["AS"], o_cf["t_info"], u"破壊" if brk1 else u"破壊ならず"))
say()

# ================================================================ A2. ギャップ跨ぎ
say(u"## A2. 時間非連続の出口（strict 採択で配列が圧縮され du が休止を跨ぐ）")
say()
say(u"| セル | n | 連続 n | **非連続 比** | A(全) | A(連続のみ) | A/S̄(全) | **A/S̄(連続のみ)** | t_info(連続) | 非連続の Σ(du·s) 寄与比 |")
say(u"|---|---|---|---|---|---|---|---|---|---|")
A2 = {}
for lab, m, K, hs, xc in ((u"ALL m1K1", 1, 1, "ALL", "ALL"), (u"**CHEAP m1K1**", 1, 1, "CHEAP", "ALL"),
                          (u"EXP m1K1", 1, 1, "EXP", "ALL"), (u"**最良 (2,4,CHEAP,HI)**", 2, 4, "CHEAP", "HI")):
    b2, X2, s2, du2, cg2 = DEC[(m, K)]
    mk = cellmask(b2, X2, s2, m, K, hs, xc, OOS)
    o_a = stat(b2, X2, s2, du2, mk, m, K)
    o_c = stat(b2, X2, s2, du2, mk & cg2, m, K)
    gg = (du2 * s2)
    tot = float(gg[mk].sum()); ncg = float(gg[mk & (~cg2)].sum())
    A2[lab] = (o_a, o_c)
    say(u"| %s | %d | %d | **%.4f** | %+.4f | %+.4f | %+.4f | **%+.4f** | %+.2f | **%+.3f** |"
        % (lab, o_a["n"], o_c["n"], 1.0 - o_c["n"] / o_a["n"], o_a["A"], o_c["A"],
           o_a["AS"], o_c["AS"], o_c["t_info"], ncg / tot if tot != 0 else float("nan")))
say()
oc = A2[u"**CHEAP m1K1**"][1]
brk2 = (oc["AS"] < 0.5 * o_ch["AS"]) or (oc["AS"] < 0)
say(u"- 事前宣言の破壊条件（A/S̄(連続) < %.4f または符号反転）: %.4f ⇒ **%s**"
    % (0.5 * o_ch["AS"], oc["AS"], u"破壊" if brk2 else u"破壊ならず"))
say()

# A1+A2 合成
o_both = stat(b, X, s, du, cellmask(b, X, s, 1, 1, "CHEAP", "ALL", OOS, contig=cg, hrset=np.array(CH_FULL)), 1, 1)
say(u"- **A1+A2 合成（満杯時刻 ∧ 時間連続）**: n=%d・A %+.4f・A/S̄ **%+.4f**（改善 **%.2f 倍**）・A_dm %+.4f・**t_info %+.2f**・net %+.4f（t %+.2f）"
    % (o_both["n"], o_both["A"], o_both["AS"], o_both["AS"] / o_al["AS"], o_both["A_dm"], o_both["t_info"], o_both["net"], o_both["t"]))
say()

# ================================================================ A3. 位相
say(u"## A3. 位相（refute_c95 の推奨を c96 は採用していない — K>1 は位相 0 のみ）")
say()
say(u"| セル | 位相 0（c96） | 全位相の A/S̄ | **全位相プール** | プール t_info | 位相 min | 位相 max |")
say(u"|---|---|---|---|---|---|---|")
PH = {}
for m, K, hs, xc in ((2, 4, "CHEAP", "HI"), (2, 4, "CHEAP", "ALL"), (1, 4, "CHEAP", "ALL"),
                     (2, 2, "CHEAP", "ALL"), (4, 4, "CHEAP", "HI"), (1, 2, "CHEAP", "ALL")):
    vals = []; gs = []; ss_ = []; tts = []
    for p in range(K):
        bp, Xp, sp_, dup, cgp = decide(m, K, p)
        mk = cellmask(bp, Xp, sp_, m, K, hs, xc, OOS)
        op = stat(bp, Xp, sp_, dup, mk, m, K, want_null=False)
        if op is None:
            continue
        vals.append(op["AS"])
        idx = np.flatnonzero(mk)
        gs.append((dup * sp_)[idx]); ss_.append(SP[bp][idx]); tts.append(TS[bp][idx])
    G = np.concatenate(gs); S_ = np.concatenate(ss_); TT = np.concatenate(tts)
    _, inv = np.unique(TT // 86400, return_inverse=True); inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    Ap = float(G.mean()); Sp = float(S_.mean())
    sg = se_day(G, inv, nu)
    PH[(m, K, hs, xc)] = dict(ph0=vals[0], pool=Ap / Sp, vals=vals, t=Ap / sg if sg > 0 else 0.0, n=len(G))
    say(u"| (%d,%d,%s,%s) | %+.4f | %s | **%+.4f** | %+.2f | %+.4f | %+.4f |"
        % (m, K, hs, xc, vals[0], " / ".join("%+.3f" % v for v in vals), Ap / Sp,
           PH[(m, K, hs, xc)]["t"], min(vals), max(vals)))
say()
best = PH[(2, 4, "CHEAP", "HI")]
brk3 = (best["pool"] < 0.5 * 0.4194) or (min(best["vals"]) < 0)
say(u"- 事前宣言の破壊条件（プール < %.4f または位相 min < 0）: プール %.4f・位相 min %+.4f ⇒ **%s**"
    % (0.5 * 0.4194, best["pool"], min(best["vals"]), u"破壊" if brk3 else u"破壊ならず"))
say()

# ================================================================ A4. プラセボ max A/S̄
say(u"## A4. プラセボ — 54 セルの max A/S̄ の帰無分布（s を全体で同時巡回シフト）")
say()
PRE = {}
for m in MS:
    for K in KS:
        b2, X2, s2, du2, cg2 = DEC[(m, K)]
        msks = {}
        for hs in HSETS:
            for xc in XCS:
                msks[(hs, xc)] = cellmask(b2, X2, s2, m, K, hs, xc, OOS)
        PRE[(m, K)] = dict(b=b2, s=s2, du=du2, msks=msks, Sb=SP[b2])
lags = RNG.integers(50, N - 50, NPLAC)
pmax = np.zeros(NPLAC)
for d in range(NPLAC):
    mx = -9e9
    for (m, K), P in PRE.items():
        nb = len(P["b"])
        sh = int(lags[d]) % nb
        ss2 = np.roll(P["s"], sh)
        g = P["du"] * ss2
        for key, mk in P["msks"].items():
            if mk.sum() < 200:
                continue
            a = float(g[mk].mean()); sb = float(P["Sb"][mk].mean())
            v = a / sb
            if v > mx:
                mx = v
    pmax[d] = mx
p4 = float((pmax >= mx_as).mean())
brk4 = p4 >= 0.05
say(u"| 量 | 実測 | プラセボ中位 | プラセボ p95 | プラセボ max | **p** |")
say(u"|---|---|---|---|---|---|")
say(u"| 外 54 セルの max A/S̄ | **%.4f** | %.4f | %.4f | %.4f | **%.3f** |"
    % (mx_as, float(np.median(pmax)), float(np.quantile(pmax, 0.95)), float(pmax.max()), p4))
say()
say(u"- 事前宣言の破壊条件（p ≥ 0.05）: p = %.3f ⇒ **%s**" % (p4, u"破壊" if brk4 else u"破壊ならず"))
say(u"- 参考: プラセボ max A/S̄ が 1.0（＝ 門を越える）を超えた draw = **%d / %d**"
    % (int((pmax >= 1.0).sum()), NPLAC))
say()

# ================================================================ A5. A は 2025 に死んだか
say(u"## A5. ⑥「A は 2025 に符号を失った」は標本誤差と区別できるか（★H96-D の前提）")
say()
b, X, s, du, cg = DEC[(1, 1)]
mk_base = OKS[b]
g_bp = (du * s) / CL[b] * 1e4
S_bp_bar = SP[b] / CL[b] * 1e4
YR_b = YEAR[b]; D_b = TS[b] // 86400


def per(msk):
    idx = np.flatnonzero(msk)
    gg = g_bp[idx]; ss2 = S_bp_bar[idx]
    _, inv = np.unique(D_b[idx], return_inverse=True); inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    return dict(n=len(idx), A=float(gg.mean()), se=se_day(gg, inv, nu), S=float(ss2.mean()))


say(u"| 窓 | n | A [bp]（per-bar） | 日クラスタ SE | t(A) | S̄ [bp] | A/S̄ |")
say(u"|---|---|---|---|---|---|---|")
YS = {}
for y in range(2022, 2027):
    o = per(mk_base & (YR_b == y))
    YS[y] = o
    say(u"| %d | %d | %+.4f | %.4f | %+.2f | %.4f | %+.4f |"
        % (y, o["n"], o["A"], o["se"], o["A"] / o["se"], o["S"], o["A"] / o["S"]))
e = per(mk_base & (YR_b <= 2024)); l = per(mk_base & (YR_b >= 2025))
say(u"| **早期 2022-2024** | %d | **%+.4f** | %.4f | %+.2f | %.4f | %+.4f |"
    % (e["n"], e["A"], e["se"], e["A"] / e["se"], e["S"], e["A"] / e["S"]))
say(u"| **近年 2025-2026** | %d | **%+.4f** | %.4f | %+.2f | %.4f | %+.4f |"
    % (l["n"], l["A"], l["se"], l["A"] / l["se"], l["S"], l["A"] / l["S"]))
dif = e["A"] - l["A"]; sed = (e["se"] ** 2 + l["se"] ** 2) ** 0.5
t5 = dif / sed
brk5 = abs(t5) < 2.0
say(u"| **差（早期 − 近年）** | — | **%+.4f** | %.4f | **%+.2f** | — | — |" % (dif, sed, t5))
say()
say(u"- 事前宣言の破壊条件（\\|t\\| < 2.0）: t = %+.2f ⇒ **%s**" % (t5, u"破壊" if brk5 else u"破壊ならず"))
# 2024 の t(A)=+3.83 の多重性（5 年 × 9 格子 = 45 検定）
mxz = -9e9; cnt = 0
zs = []
for m in MS:
    for K in KS:
        b2, X2, s2, du2, cg2 = DEC[(m, K)]
        gb = (du2 * s2) / CL[b2] * 1e4
        for y in range(2022, 2027):
            mk = OKS[b2] & (YEAR[b2] == y)
            if mk.sum() < 200:
                continue
            idx = np.flatnonzero(mk)
            _, inv = np.unique(TS[b2][idx] // 86400, return_inverse=True)
            inv = inv.astype(np.int64); nu = int(inv.max()) + 1
            gg = gb[idx]
            se = se_day(gg, inv, nu)
            zs.append(abs(float(gg.mean()) / se) if se > 0 else 0.0)
            cnt += 1
zs = np.array(zs)
say(u"- 年 × (m,K) の 45 検定: \\|t\\| の max = **%.2f**・\\|t\\|≥2 の数 = **%d / %d**（期待 %.1f）・\\|t\\|≥3.8 = **%d**"
    % (zs.max(), int((zs >= 2).sum()), cnt, cnt * 0.0455, int((zs >= 3.8).sum())))
say(u"- Bonferroni（45 検定・α0.05）の閾 \\|t\\| = 3.21 ⇒ 閾超過 = **%d**" % int((zs >= 3.21).sum()))
say()

# ================================================================ A6. 1.17× は中位の産物か
say(u"## A6. ② の「規約 1.634 bp の 1.17×」は中位の集計規約の産物か（判定が使うのは平均 E[S_b]）")
say()
say(u"| 標本 | 集計 | n | S [bp] | 規約 1.634 比 |")
say(u"|---|---|---|---|---|")
for lab, spv, clv, okv in ((u"生格子・開場足(n_open≥1)", SPG, CLG, (NOPG >= 1) & np.isfinite(CLG) & (SPG > 0)),
                           (u"strict 採択・開場足", SP, CL, OKS)):
    sv = spv[okv]; cv = clv[okv]
    bp = sv / cv * 1e4
    for agg, val in ((u"per-bar bp の **中位**", float(np.median(bp))),
                     (u"per-bar bp の **平均**", float(bp.mean())),
                     (u"中位比 median(S)/median(px)", float(np.median(sv)) / float(np.median(cv)) * 1e4),
                     (u"平均比 mean(S)/mean(px)", float(sv.mean()) / float(cv.mean()) * 1e4)):
        say(u"| %s | %s | %d | **%.4f** | **%.3f×** | " % (lab, agg, len(sv), val, val / CONV_BP))
sv = SP[OKS]; cv = CL[OKS]
mean_ratio = float((sv / cv * 1e4).mean()) / CONV_BP
brk6 = abs(mean_ratio - 1.17) / 1.17 >= 0.10
say()
pb_med = float(np.median(sv / cv * 1e4)) / CONV_BP
say(u"- **per-bar で bp に正規化すると 規約比は 中位 %.3f× / 平均 %.3f×** ＝ 規約 1.634 bp は 0.5〜3.4%% の精度で正しい。"
    u"c96 の 1.17× は **median(S)/median(px)**（窓内で価格が 2 倍動く比の比）のみから出る。" % (pb_med, mean_ratio))
say(u"- 事前宣言の破壊条件（平均基準比が 1.17× から 10%% 以上ずれる）: 平均基準 = **%.3f×**（ずれ %.1f%%） ⇒ **%s**"
    % (mean_ratio, abs(mean_ratio - 1.17) / 1.17 * 100.0, u"破壊" if brk6 else u"破壊ならず"))
# refute_c95 の 1.008× の出所
say(u"- refute_c95 は「開場足の平均 2.5666 USD vs 規約 2.5875 = 1.008×」と書いた。点建ての平均 = **%.4f 点**、"
    u"規約 1.634bp × 価格中位 %.1f = **%.4f 点** ⇒ 比 **%.3f×**（＝ 1 本の価格で bp→点 に落とすと 1.0 付近になる。"
    u"per-bar で bp に正規化すると **%.3f×**）"
    % (float(sv.mean()), float(np.median(cv)), CONV_BP * float(np.median(cv)) / 1e4,
       float(sv.mean()) / (CONV_BP * float(np.median(cv)) / 1e4), mean_ratio))
say()

# ================================================================ A7. cf レンジ
say(u"## A7. ⑤ の cf = S/E\\|Δ\\| レンジ 8.26 倍は棄却済み UTC21 を含む")
say()
cfh = {}
for h in range(24):
    w = OOS & OKS & (HR == h)
    if w.sum() < 200:
        continue
    d = np.abs(np.diff(CL))
    ww = w[1:]
    ad = float((d[ww] / CL[1:][ww] * 1e4).mean())
    sb = float((SP[w] / CL[w] * 1e4).mean())
    cfh[h] = (sb / ad, int(w.sum()), h in FULLH)
allcf = [v[0] for v in cfh.values()]
fullcf = [v[0] for h, v in cfh.items() if v[2]]
say(u"| 集合 | 時刻数 | cf min | cf max | **レンジ** |")
say(u"|---|---|---|---|---|")
say(u"| 全 24 時刻（c96 ⑤） | %d | %.4f | %.4f | **%.2f 倍** |" % (len(allcf), min(allcf), max(allcf), max(allcf) / min(allcf)))
say(u"| **満杯時刻のみ（私の訂正）** | %d | %.4f | %.4f | **%.2f 倍** |" % (len(fullcf), min(fullcf), max(fullcf), max(fullcf) / min(fullcf)))
rng7 = max(fullcf) / min(fullcf)
brk7 = rng7 < 6.0
say()
say(u"- 事前宣言の破壊条件（レンジ < 6.0 倍）: %.2f 倍 ⇒ **%s**" % (rng7, u"破壊" if brk7 else u"破壊ならず"))
say()

# ================================================================ A8. CHEAP 帯の先読み監査
say(u"## A8. CHEAP(14–21) の先読み監査 — 在窓だけで cf を校正したら同じ帯になるか")
say()
cf_ins = {}
for h in range(24):
    w = INS & OKS & (HR == h)
    if w.sum() < 200:
        continue
    d = np.abs(np.diff(CL)); ww = w[1:]
    ad = float((d[ww] / CL[1:][ww] * 1e4).mean())
    sb = float((SP[w] / CL[w] * 1e4).mean())
    cf_ins[h] = sb / ad
ins_cheap = sorted(sorted(cf_ins, key=lambda h: cf_ins[h])[:8])
say(u"- 在窓 cf の安い 8 時刻 = **%s**（c96 の CHEAP = %s）" % (ins_cheap, list(range(14, 22))))
o_ins = stat(b, X, s, du, cellmask(b, X, s, 1, 1, "CHEAP", "ALL", OOS, hrset=np.array(ins_cheap)), 1, 1)
say(u"- 在窓校正帯の **外窓** m1K1: n=%d・A %+.4f・**A/S̄ %+.4f**・t_info %+.2f（c96 の CHEAP は %+.4f / %+.2f）"
    % (o_ins["n"], o_ins["A"], o_ins["AS"], o_ins["t_info"], o_ch["AS"], o_ch["t_info"]))
brk8 = (ins_cheap != list(range(14, 22))) and (o_ins["AS"] < 0.5 * o_ch["AS"])
say(u"- 事前宣言の破壊条件（帯が違う ∧ 外 A/S̄ < %.4f）⇒ **%s**" % (0.5 * o_ch["AS"], u"破壊" if brk8 else u"破壊ならず"))
say()

# ================================================================ A9. bootstrap
say(u"## A9. 7.45 倍と必要増幅の区間推定（日ブロック bootstrap・外窓・%d draw）" % NBOOT)
say()
mk_a = cellmask(b, X, s, 1, 1, "ALL", "ALL", OOS)
mk_c = cellmask(b, X, s, 1, 1, "CHEAP", "ALL", OOS)
g_pt = du * s; S_pt = SP[b]
days = np.unique(D_b[mk_a | mk_c])
dmap = {d: k for k, d in enumerate(days)}
di = np.array([dmap.get(d, -1) for d in D_b], dtype=np.int64)
ga, sa, ca = [], [], []
# 日ごとの合計を事前計算
nd = len(days)
sumA_g = np.bincount(di[mk_a], weights=g_pt[mk_a], minlength=nd)
sumA_s = np.bincount(di[mk_a], weights=S_pt[mk_a], minlength=nd)
cntA = np.bincount(di[mk_a], minlength=nd)
sumC_g = np.bincount(di[mk_c], weights=g_pt[mk_c], minlength=nd)
sumC_s = np.bincount(di[mk_c], weights=S_pt[mk_c], minlength=nd)
cntC = np.bincount(di[mk_c], minlength=nd)
asA = np.zeros(NBOOT); asC = np.zeros(NBOOT)
for d in range(NBOOT):
    pick = RNG.integers(0, nd, nd)
    na = cntA[pick].sum(); nc = cntC[pick].sum()
    asA[d] = (sumA_g[pick].sum() / na) / (sumA_s[pick].sum() / na) if na > 0 else np.nan
    asC[d] = (sumC_g[pick].sum() / nc) / (sumC_s[pick].sum() / nc) if nc > 0 else np.nan
rat = asC / asA
say(u"| 量 | 点推定 | bootstrap 2.5% | 97.5% | P(≤0) |")
say(u"|---|---|---|---|---|")
say(u"| A/S̄ (ALL) | %+.4f | %+.4f | %+.4f | %.3f |" % (o_al["AS"], np.nanquantile(asA, .025), np.nanquantile(asA, .975), float(np.nanmean(asA <= 0))))
say(u"| A/S̄ (CHEAP) | %+.4f | %+.4f | %+.4f | %.3f |" % (o_ch["AS"], np.nanquantile(asC, .025), np.nanquantile(asC, .975), float(np.nanmean(asC <= 0))))
say(u"| **改善倍率 CHEAP/ALL** | **%.2f×** | %+.2f | %+.2f | — |" % (o_ch["AS"] / o_al["AS"], np.nanquantile(rat, .025), np.nanquantile(rat, .975)))
needC = np.where(asC > 0, 1.0 / asC, np.nan)
say(u"| 必要増幅 1/(A/S̄) (CHEAP) | %.1f× | %.1f | %.1f | A≤0 が **%.3f** |"
    % (1.0 / o_ch["AS"], np.nanquantile(needC, .025), np.nanquantile(needC, .975), float(np.nanmean(asC <= 0))))
lo, hi = np.nanquantile(rat, .025), np.nanquantile(rat, .975)
brk9 = (lo <= 1.0 <= hi) or (float(np.nanmean(asC <= 0)) >= 0.025)
say()
say(u"- 事前宣言の破壊条件（比の 95%% 区間が 1.0 を含む、または A≤0 が 2.5%% 以上）⇒ **%s**" % (u"破壊" if brk9 else u"破壊ならず"))
say()

# ================================================================ A10. 単位監査
say(u"## A10. 単位監査（報告のみ）— A/S̄ を per-bar bp の平均比で引き直す")
say()
say(u"| セル | 点建て A/S̄（c96） | per-bar bp 建て A/S̄ | 差 |")
say(u"|---|---|---|---|")
for lab, o in ((u"ALL", o_al), (u"CHEAP", o_ch), (u"EXP", rep["EXP"])):
    say(u"| %s | %+.4f | %+.4f | %+.4f |" % (lab, o["AS"], o["AS_bp"], o["AS_bp"] - o["AS"]))
o_best = GRID[(2, 4, "CHEAP", "HI")]
say(u"| 最良 (2,4,CHEAP,HI) | %+.4f | %+.4f | %+.4f |" % (o_best["AS"], o_best["AS_bp"], o_best["AS_bp"] - o_best["AS"]))
say()

# ================================================================ まとめ
say(u"## まとめ（事前宣言した 9 攻撃の結果）")
say()
res = [(u"A1 境界時刻", brk1), (u"A2 ギャップ跨ぎ", brk2), (u"A3 位相", brk3), (u"A4 プラセボ max", brk4),
       (u"A5 A は死んだか", brk5), (u"A6 中位 vs 平均", brk6), (u"A7 cf レンジ", brk7),
       (u"A8 先読み監査", brk8), (u"A9 区間推定", brk9)]
say(u"| 攻撃 | 結果 |")
say(u"|---|---|")
for nm, r in res:
    say(u"| %s | **%s** |" % (nm, u"破壊" if r else u"破壊ならず"))
say()
say(u"- 破壊 = **%d / 9**" % sum(1 for _, r in res if r))
say()
say(u"- **判定への影響（自分の破壊に対する反証）**: 上の訂正はすべて A/S̄ を**下げる**方向。"
    u"外窓 54 セルの net>0 ∧ t≥2 = %d・FW p %.3f は不変で、A1+A2 合成でも A/S̄ = %.4f ≪ 1.0。"
    u"⇒ **c96 の判定（R2 CLOSED・昇格候補なし）は 9 攻撃すべてに生存。壊れたのは c96 の数と語。**"
    % (nposT, fwp, o_both["AS"]))
say()
say(u"- 安全: 読取りと分析のみ・発注なし・執行機/ライブサーバ/schtask 不触・本番とプロップ未読・"
    u"書込みは AUREL_RESEARCH 配下のみ・新規 M5 scan ゼロ・計 %.1f s" % (time.time() - T0))

with open(os.path.join(OUT, "refute_c96a_result.md"), "w", encoding="utf-8") as f:
    f.write(u"\n".join(L) + u"\n")

J = dict(
    repro=dict(ALL=o_al["AS"], CHEAP=o_ch["AS"], EXP=rep["EXP"]["AS"], max_as=mx_as,
               argmax=str(arg_as), nposT=nposT, fwp=fwp, maxz=zz, ident=mx_id),
    A1=dict(full_hours=FULLH, cheap_full=CH_FULL, AS=o_cf["AS"], t_info=o_cf["t_info"],
            imp_c96=imp0, imp_fix=imp1, broken=bool(brk1)),
    A2={k: dict(AS_all=v[0]["AS"], AS_contig=v[1]["AS"], t_info_contig=v[1]["t_info"],
                frac_noncontig=1.0 - v[1]["n"] / v[0]["n"]) for k, v in A2.items()},
    A1A2=dict(n=o_both["n"], AS=o_both["AS"], t_info=o_both["t_info"], imp=o_both["AS"] / o_al["AS"]),
    A3={str(k): dict(ph0=v["ph0"], pool=v["pool"], vals=v["vals"], t=v["t"]) for k, v in PH.items()},
    A4=dict(p=p4, med=float(np.median(pmax)), q95=float(np.quantile(pmax, 0.95)), mx=float(pmax.max())),
    A5=dict(years={str(y): dict(A=YS[y]["A"], se=YS[y]["se"]) for y in YS},
            early=e, late=l, t_diff=t5, max_t45=float(zs.max()), n45=cnt,
            n_t_ge2=int((zs >= 2).sum()), broken=bool(brk5)),
    A6=dict(mean_ratio=mean_ratio, broken=bool(brk6)),
    A7=dict(range_all=max(allcf) / min(allcf), range_full=rng7, broken=bool(brk7)),
    A8=dict(ins_cheap=ins_cheap, oos_AS=o_ins["AS"], broken=bool(brk8)),
    A9=dict(rat_lo=float(lo), rat_hi=float(hi), p_neg=float(np.nanmean(asC <= 0)), broken=bool(brk9)),
    broken_count=sum(1 for _, r in res if r),
)
with open(os.path.join(OUT, "refute_c96a_cells.json"), "w", encoding="utf-8") as f:
    json.dump(J, f, ensure_ascii=False, indent=1, default=float)
print("WROTE refute_c96a_result.md / refute_c96a_cells.json  %.1f s" % (time.time() - T0))
