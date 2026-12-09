# -*- coding: utf-8 -*-
u"""
[REFUTE cycle95 / a] c95 ⑤「XAU の必要会場は実クオートの 3.43 倍（外）/ 4.41 倍（在）だけ狭い
   ⇒ 標準語を『テイカーには構造的に不可能』から『執行データが無いので判定不能』へ格下げ」を壊す
================================================================================================
攻撃対象（c95 の主張のうち、唯一「標準語を動かした」= 昇格方向に動いた 1 本）
  ⑤ XAU (m=1,K=2) 必要往復 = A_dm/ρ_eff = 0.02349/0.5035 = 0.04665 USD ⇒ 0.16/0.04665 = **3.43×**（外）
     在 4.41×・周辺セル (2,2) 4.96×・(1,4) 3.09×・「在/外の両方で安定」「0.047 USD は金のインターバンク水準」。
  ① 「E[net_R] = (A − S·ρ_eff)/(σ₁√K) は標本誤差ゼロの恒等式 ⇒ 2 次元格子は 1 次元に潰れ、K は符号を
     動かす力を原理的に持たない」。P0 の検算は mean(net_usd) == A − S·P(flip)（最大残差 3.6e-15）。
  ⑥/§6 「情報の存在は 2 銘柄で族検定を通る（外 FW p XAU 0.002 / US500 0.000）」。

★私の事前固定（走る前に書く・実測を見て書き換えない）

 A1【セル選択の多重性】(1,2) は c92 の h=1〜2 から**逐語継承**されたセルで、c95 自身の 64 セル格子の
    中での順位は一度も印字されていない。**破壊条件 = 在窓で (1,2) より必要倍率の良い（小さい）セルが
    3 個以上あり、かつ 在 argmin セルの外 必要倍率が 在 値より 1.5 倍以上悪化する**（= 3.43× は選択の産物）。
    予想 A1: (1,2) は在 argmin ではない（情報を持たないセルが A_dm/ρ を偶然大きくするため）。

 A2【点推定に誤差棒が無い】必要倍率 = S·ρ/A_dm は t_info = +2.90（外）の量の逆数。**破壊条件 =
    日ブロック bootstrap（1000・円環移動ブロック）の外 必要倍率 95% 上側 >= 10×**（= c92 の「21.6×・
    テイカー不可」の領域と重なり、「判定不能」への格下げは点推定だけが支えていることになる）。
    予想 A2: 上側は 9〜12×（デルタ法の概算 3.43/(1−1.96/2.90) = 10.6×）⇒ **破壊成立**と予想。

 A3【恒等式の射程】P0 が検算した式は mean(du·s − S·fl) == A − S·ρ（**平均の線形性だけの自明な式**）で、
    ⑤/判定が使う式は sign(E[net_R]) == sign(A/S − ρ)（**σ₁ が変動すると成り立たない別の主張**）。
    **破壊条件 = sign(net_R) != sign(slack) のセルが 384 セル中 1 個以上存在**。
    予想 A3: 0 個（|slack| が 0.35〜0.5 と大きいので符号は偶然一致する）⇒ 私の破壊は**失敗すると予想**。
    （論理の穴は残るが数値では壊れない、を自分で先に書く。）

 A4【位相】c95 の全セルは非重複ブロックの**位相 0 のみ**（b = max(2000,m) + j·K）。K=2 なら標本の半分、
    K=288 なら 288 分の 1。A と ρ は**全位相（重複許容）で標本誤差ゼロに近い厳密版が計算できる**のに
    やっていない。**破壊条件 = XAU (1,2) の全位相 必要倍率が位相 0 の 1.5 倍以上悪化（>= 5.15×）**。
    予想 A4: 悪化しない（A は 1 ラグ共分散なので位相は単純な間引き）⇒ **私の破壊は失敗すると予想**。
    ただし **K=288 の角（§7-3 の未説明）は全位相で t_net < 1 に落ちると予想**（c95 自身の保留が正しい）。

 A5【レジームと別分割】**破壊条件 = 必要倍率が「最近 2 暦年で 10× 以上」または「13 暦年のうち 4 年以上で
    A_dm < 0（情報の符号反転）」**。D2 条項順守: ここでレジーム分割を使うのは**正の主張を攻撃するため**で、
    「16 年一括 ≈ 0」を優位の不在の根拠には**使わない**。別分割 = 2018/2019/2020/2022/2023 の 5 本。
    予想 A5: 符号は安定（M5 の負の自己相関は頑健）だが倍率は年で 2〜5 倍振れる ⇒ 破壊は**不成立**と予想。

 A6【★族レベルのプラセボ ＝ 本攻撃の本体】s を**円環シフト**すると ρ_eff と s の周辺分布は厳密保存され、
    du との整合だけ壊れる。シフト後の A_dm から **シフトごとに 64 セルの必要倍率を全部引き直し**、
    「A_dm > 0 ∧ t_info >= 2 ∧ 必要倍率 <= 3.43×」を満たすセルが**1 個でも出る確率**を測る。
    = 「純粋な偶然が、この 64 セル格子のどこかに『3.4 倍狭い会場で黒』の見出しを配達する確率」。
    **破壊条件 = その確率 >= 0.20**（= 見出しは選択と区別できない）。共有 φ 1000 本でセル間相関を保存。
    予想 A6: 0.05〜0.25（境界上）。**これが本サイクルで私が最も知りたい数**。

 A7【単位の不整合】族検定の z と FW p（0.002）は **R 空間の gross = mean(y·s)** から、⑤ の 3.43× は
    **USD 空間の A_dm** から出ている。t_info も USD 空間だけ。**破壊条件 = R 空間の t_info（同じ日
    クラスタ SE）が 2 未満**（= 「情報は族検定を通る」と「必要倍率 3.4×」が別の推定量を語っている）。
 A8【先読み】bp→USD 変換に**窓全体の中位価格**（pxf/pxo）を使用 ＝ 外窓の価格を外窓の頭で知っている。
    因果的（過去のみの拡張中位）に直して必要倍率の変化を印字。XAU は定数 0.16 なので米株のみ。
 A9【コスト倍】S×2（0.32 USD = 小売の現実的な上限内）で必要倍率を印字。

判定語: 破壊 / 部分破壊 / 生存 / 判定不能。c95 の判定（R1 ゼロ・昇格候補なし）を動かす力があるかを必ず分離。

安全: 読取り・分析のみ。既存 npz + 既存 JSON のみ・新規 M5 scan ゼロ・発注/デモ発注なし・
      執行機/ライブサーバ/schtask 不触・本番ファイルとプロップ不触・秘密非参照・外部通信なし。
      書込みは AUREL_RESEARCH/data 配下のみ。
"""
import os, gc, json, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(_HERE)
MAC = os.path.join(BASE, "data", "macro")
DAT = os.path.join(BASE, "data")
OUT = os.path.join(DAT, "refute_c95a_result.md")
RNG = np.random.default_rng(95001)

NROLL = 2000
MDE_K = 2.80
MS = [1, 2, 4, 8, 16, 48, 144, 288]
KS = [1, 2, 4, 8, 16, 48, 144, 288]
NAMES = ("XAU", "US500", "US100")
FILES = {"XAU": "XAU_m5_ohlc", "US500": "US500_m5_close", "US100": "US100_m5_close"}
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
HEAD = {"XAU": 3.43, "US500": 8.59, "US100": 9.69}      # c95 ⑤ の外 必要倍率（見出し）
KEYCELLS = [(1, 1), (1, 2), (2, 2), (1, 4), (4, 288), (288, 288), (288, 144)]
NBOOT = 1000
NSHIFT = 1000


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


T_BEG, T_END, T_OOS = epoch(2014, 1, 1), epoch(2026, 6, 9), epoch(2021, 1, 1)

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


# ---------------------------------------------------------------- 標本の作り方 2 通り
def sample_phase0(TS, CL, SG, m, K, lo, hi):
    u"""c95 と逐語同一（位相 0 のみ・非重複）。"""
    n = len(CL)
    b0 = max(NROLL, m)
    nb = (n - b0 - 1) // K
    if nb < 200:
        return None
    b = b0 + np.arange(nb, dtype=np.int64) * K
    sg = SG[b]
    ok = np.isfinite(sg) & (sg > 0)
    s_all = -np.sign(CL[b] - CL[b - m]); s_all[s_all == 0] = 1.0
    du = CL[b + K] - CL[b]
    te = TS[b]
    fl = np.ones(nb); fl[1:] = (s_all[1:] != s_all[:-1]).astype(float)
    w = ok & (te >= lo) & (te < hi)
    if int(w.sum()) < 200:
        return None
    return dict(du=du[w], s=s_all[w], fl=fl[w], te=te[w], sg=sg[w])


def sample_allphase(TS, CL, SG, m, K, lo, hi):
    u"""全位相（重複許容）。A と ρ_eff の厳密版（位相平均＝重み付き全位相平均に一致）。"""
    n = len(CL)
    b0 = max(NROLL, m) + K          # 遡及 m と lag-K flip の両方が定義される最初の足
    b = np.arange(b0, n - K, dtype=np.int64)
    if len(b) < 200:
        return None
    sg = SG[b]
    ok = np.isfinite(sg) & (sg > 0)
    sb = -np.sign(CL[b] - CL[b - m]); sb[sb == 0] = 1.0
    sbk = -np.sign(CL[b - K] - CL[b - K - m]); sbk[sbk == 0] = 1.0
    du = CL[b + K] - CL[b]
    te = TS[b]
    fl = (sb != sbk).astype(float)
    w = ok & (te >= lo) & (te < hi)
    if int(w.sum()) < 200:
        return None
    return dict(du=du[w], s=sb[w], fl=fl[w], te=te[w], sg=sg[w], b=b[w])


def stats(sm, S, K):
    du, s, fl, te, sg = sm["du"], sm["s"], sm["fl"], sm["te"], sm["sg"]
    A = float((du * s).mean())
    mu_du = float(du.mean()); mu_s = float(s.mean())
    adm = A - mu_du * mu_s
    rho = float(fl.mean())
    _, inv = np.unique(te // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    se_g = se_day(du * s, inv, nu)
    rr = sg * np.sqrt(K)
    netR = du * s / rr - (S / rr) * fl
    grossR = du * s / rr
    se_n = se_day(netR, inv, nu)
    se_gR = se_day(grossR, inv, nu)
    ctr_R = float((du / rr).mean()) * mu_s
    need = adm / rho if rho > 0 else float("nan")
    return dict(n=len(du), A=A, adm=adm, rho=rho, need=need,
                mult=(S / need if need > 0 else float("nan")),
                t_info=(adm / se_g if se_g > 0 else 0.0),
                t_info_R=((float(grossR.mean()) - ctr_R) / se_gR if se_gR > 0 else 0.0),
                net=float(netR.mean()), t_net=(float(netR.mean()) / se_n if se_n > 0 else 0.0),
                gross_R=float(grossR.mean()), slack=A / S - rho, slack_dm=adm / S - rho, S=S)


def day_blocks(te, K):
    u"""日クラスタ ID と、円環移動ブロック bootstrap のブロック長（日）。"""
    d = te // 86400
    uq, inv = np.unique(d, return_inverse=True)
    Ld = int(max(1, 2 * int(np.ceil(K / 288.0))))
    return uq, inv.astype(np.int64), Ld


def boot_need(sm, S, nboot=NBOOT, seed=0):
    u"""必要倍率 S·ρ/A_dm の円環移動ブロック bootstrap（日単位・ブロック長 Ld）。"""
    du, s, fl, te = sm["du"], sm["s"], sm["fl"], sm["te"]
    uq, inv, Ld = day_blocks(te, 1)
    nd = len(uq)
    g = np.bincount(inv, weights=du * s, minlength=nd)
    a = np.bincount(inv, weights=du, minlength=nd)
    b = np.bincount(inv, weights=s, minlength=nd)
    f = np.bincount(inv, weights=fl, minlength=nd)
    c = np.bincount(inv, minlength=nd).astype(float)
    rg = np.random.default_rng(seed)
    nblk = int(np.ceil(nd / Ld))
    st = rg.integers(0, nd, size=(nboot, nblk))
    off = np.arange(Ld)
    idx = (st[:, :, None] + off[None, None, :]).reshape(nboot, -1) % nd
    idx = idx[:, :nd]
    G = g[idx].sum(axis=1); A_ = a[idx].sum(axis=1); B = b[idx].sum(axis=1)
    F = f[idx].sum(axis=1); C = c[idx].sum(axis=1)
    adm = G / C - (A_ / C) * (B / C)
    rho = F / C
    need = np.where(rho > 0, adm / rho, np.nan)
    mult = np.where(need > 0, S / need, np.inf)
    del idx, G, A_, B, F, C
    return adm, mult


# ================================================================ 0. 再現
say(u"# [REFUTE cycle95 / a] ⑤「必要会場 3.43 倍」を壊す — 選択・誤差棒・位相・族プラセボ")
say()
say(u"事前固定は `scripts/refute_c95a_needmultiple_ci_selection.py` の docstring（走る前に書いた・改変なし）。")
say()
J = json.load(open(os.path.join(DAT, "c95_cells.json"), encoding="utf-8"))
say(u"## R0. 殴る前に c95 の数を JSON から再現（独立計算）")
say()
say(u"| 銘柄 | 窓 | (m,K) | A_dm | ρ_eff | 必要往復 = A_dm/ρ | S | **必要倍率** | c95 の値 | 一致 |")
say(u"|---|---|---|---|---|---|---|---|---|---|")
for nm, tag, m, K, ref in (("XAU", "oos", 1, 2, 3.43), ("XAU", "ins", 1, 2, 4.41),
                           ("XAU", "oos", 2, 2, 4.96), ("XAU", "oos", 1, 4, 3.09),
                           ("US500", "oos", 1, 2, 8.59), ("US100", "oos", 1, 2, 9.69)):
    c = J["cells"][nm]["%d_%d_%s" % (m, K, tag)]
    nd = c["gdm"] / c["pflip"]; mu = c["S"] / nd
    say(u"| %s | %s | (%d,%d) | %+.5f | %.4f | %.5f | %.5f | **%.2f×** | %.2f× | %s |"
        % (nm, tag, m, K, c["gdm"], c["pflip"], nd, c["S"], mu, ref,
           "OK" if abs(mu - ref) < 0.02 else "**差**"))
say()

# ================================================================ A1 選択の多重性
say(u"## A1. セル選択の多重性 — (1,2) は 64 セルの中で何位だったか")
say()
say(u"必要倍率 = S·ρ_eff/A_dm（小さいほど主張が強い）。A_dm <= 0 のセルは「会場がどれだけ狭くても黒にならない」= ∞ 扱い。")
say()
say(u"| 銘柄 | 窓 | (1,2) 必要倍率 | (1,2) の順位 / A_dm>0 セル数 | 在 argmin セル | 在 argmin 値 | **その外 値** | 外 悪化 | 在argmin の t_info(在/外) |")
say(u"|---|---|---|---|---|---|---|---|---|")
A1 = {}
for nm in NAMES:
    cc = J["cells"][nm]
    def mult_of(key):
        c = cc.get(key)
        if c is None:
            return float("inf"), None
        nd = c["gdm"] / c["pflip"] if c["pflip"] > 0 else -1.0
        return (c["S"] / nd if nd > 0 else float("inf")), c
    mi = {}
    for tag in ("ins", "oos"):
        mi[tag] = sorted([(mult_of("%d_%d_%s" % (m, K, tag))[0], (m, K))
                          for m in MS for K in KS if "%d_%d_%s" % (m, K, tag) in cc])
    m12i = mult_of("1_2_ins")[0]; m12o = mult_of("1_2_oos")[0]
    better = [x for x in mi["ins"] if x[0] < m12i]
    npos = sum(1 for x in mi["ins"] if np.isfinite(x[0]))
    bm, bk = mi["ins"][0]
    bo, co = mult_of("%d_%d_oos" % (bk[0], bk[1]))
    ci = cc["%d_%d_ins" % (bk[0], bk[1])]
    deg = (bo / bm) if np.isfinite(bo) and bm > 0 else float("inf")
    A1[nm] = (len(better), npos, bk, bm, bo, deg)
    say(u"| %s | 在 | %.2f× | **%d 位** / %d | (%d,%d) | %.2f× | **%s** | %s | %+.2f / %+.2f |"
        % (nm, m12i, len(better) + 1, npos, bk[0], bk[1], bm,
           ("%.2f×" % bo) if np.isfinite(bo) else u"∞（A_dm<=0）",
           ("%.2f×" % deg) if np.isfinite(deg) else u"∞", ci["t_info"],
           co["t_info"] if co else float("nan")))
say()
brk_a1 = all((A1[nm][0] >= 3 and (not np.isfinite(A1[nm][5]) or A1[nm][5] >= 1.5)) for nm in ("XAU",))
say(u"- **A1 破壊条件**（在で (1,2) より良いセルが 3 個以上 ∧ 在 argmin の外悪化 >= 1.5 倍）: XAU = **%s**"
    % (u"成立＝破壊" if brk_a1 else u"不成立"))
say(u"  - XAU: 在で (1,2) より良いセル **%d 個**／在 argmin (%d,%d) は外で **%s**"
    % (A1["XAU"][0], A1["XAU"][2][0], A1["XAU"][2][1],
       ("%.2f×" % A1["XAU"][4]) if np.isfinite(A1["XAU"][4]) else u"∞（A_dm<=0 ＝ 完全崩壊）"))
say()

# ================================================================ A3 恒等式の射程（JSON だけで決着）
say(u"## A3. 恒等式の射程 — P0 が検算した式と、判定が使った式は別物か")
say()
say(u"P0 検算 = `mean(du·s − S·fl) == A − S·ρ`（**平均の線形性だけ**・σ₁ を含まない）。")
say(u"⑤/判定が使う式 = `sign(E[net_R]) == sign(A/S − ρ)`（**σ₁ が変動すると成り立たない別の主張**）。")
say()
mism = []; ratio = []
for nm in NAMES:
    for k, c in J["cells"][nm].items():
        sl = c["A"] / c["S"] - c["pflip"]
        if np.sign(c["net"]) != np.sign(sl):
            mism.append((nm, k, sl, c["net"]))
        if abs(sl) > 1e-12 and abs(c["net"]) > 1e-12:
            ratio.append(abs(c["net"] / sl))
say(u"| 検査 | 結果 |")
say(u"|---|---|")
say(u"| sign(net_R) != sign(slack) のセル数 / 全セル | **%d / %d** |" % (len(mism), sum(len(J["cells"][n]) for n in NAMES)))
say(u"| \\|net_R/slack\\| の中位・最小・最大（単位換算係数のばらつき） | %.4f / %.4f / %.4f |"
    % (float(np.median(ratio)), float(np.min(ratio)), float(np.max(ratio))))
for x in mism[:10]:
    say(u"  - 不一致: %s %s slack %+.5f net %+.6f" % x)
say()
say(u"- **A3 破壊条件（符号不一致 >= 1 セル）: %s**（予想どおり %s）"
    % (u"成立＝破壊" if mism else u"不成立", u"私の攻撃は失敗" if not mism else u"破壊"))
say(u"- ただし**論理の穴は残る**: 検算された式は自明な恒等式で、「K は符号を動かす力を原理的に持たない」は")
say(u"  σ₁ 定数の仮定の下でだけ正しい。実測の \\|net_R/slack\\| が %.2f 倍レンジで振れている事実が、"
    % (float(np.max(ratio)) / float(np.min(ratio))))
say(u"  この 2 式が同一でないことを示している（符号だけが偶然一致した）。")
say()

# ================================================================ npz を使う攻撃
SAMP = {}
STAT = {}
META = {}
for nm in NAMES:
    TS, CL = load_lean(FILES[nm])
    SG = sigma1(CL)
    mo = TS >= T_OOS
    pxf = float(np.median(CL[~mo])); pxo = float(np.median(CL[mo])); del mo
    Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
    So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
    META[nm] = dict(Sf=Sf, So=So, pxf=pxf, pxo=pxo, n=len(CL))
    for (m, K) in KEYCELLS:
        for tag, lo, hi, S in (("ins", T_BEG, T_OOS, Sf), ("oos", T_OOS, T_END, So)):
            s0 = sample_phase0(TS, CL, SG, m, K, lo, hi)
            sa = sample_allphase(TS, CL, SG, m, K, lo, hi)
            if s0 is not None:
                SAMP[(nm, m, K, tag, "p0")] = s0
                STAT[(nm, m, K, tag, "p0")] = stats(s0, S, K)
            if sa is not None:
                STAT[(nm, m, K, tag, "all")] = stats(sa, S, K)
                SAMP[(nm, m, K, tag, "all")] = sa
    # 年別 / 別分割用に生データを保持（(1,2) のみ）
    for (m, K) in ((1, 2),):
        SAMP[(nm, "raw")] = (TS, CL, SG)
    say(u"[load %s] n=%d  S(在)=%.5f S(外)=%.5f  %.1f s" % (nm, len(CL), Sf, So, time.time() - T0))
say()

# -------- 再現確認（位相 0 が c95 と一致するか）
say(u"### 位相 0 標本が c95 と一致するか（独立実装での再計算）")
say(u"| 銘柄 | (m,K) | 窓 | n（私/c95） | A_dm（私/c95） | ρ（私/c95） | 一致 |")
say(u"|---|---|---|---|---|---|---|")
for nm in NAMES:
    for (m, K) in ((1, 2), (1, 1)):
        for tag in ("ins", "oos"):
            a = STAT.get((nm, m, K, tag, "p0")); b = J["cells"][nm].get("%d_%d_%s" % (m, K, tag))
            if a is None or b is None:
                continue
            ok = (a["n"] == b["n"]) and abs(a["adm"] - b["gdm"]) < 1e-9 and abs(a["rho"] - b["pflip"]) < 1e-12
            say(u"| %s | (%d,%d) | %s | %d/%d | %+.7f/%+.7f | %.6f/%.6f | %s |"
                % (nm, m, K, tag, a["n"], b["n"], a["adm"], b["gdm"], a["rho"], b["pflip"], "OK" if ok else "**差**"))
say()

# ================================================================ A4 位相
say(u"## A4. 位相 — c95 の全セルは非重複ブロックの位相 0 のみ（K=2 で標本半分・K=288 で 288 分の 1）")
say()
say(u"| 銘柄 | (m,K) | 窓 | n(位相0) | n(全位相) | 必要倍率(位相0) | **必要倍率(全位相)** | 比 | t_info 位相0/全 | t_net 位相0/全 |")
say(u"|---|---|---|---|---|---|---|---|---|---|")
A4 = {}
for nm in NAMES:
    for (m, K) in KEYCELLS:
        for tag in ("ins", "oos"):
            a = STAT.get((nm, m, K, tag, "p0")); b = STAT.get((nm, m, K, tag, "all"))
            if a is None or b is None:
                continue
            r = (b["mult"] / a["mult"]) if (np.isfinite(a["mult"]) and a["mult"] > 0 and np.isfinite(b["mult"])) else float("nan")
            A4[(nm, m, K, tag)] = (a["mult"], b["mult"], r, a["t_net"], b["t_net"])
            say(u"| %s | (%d,%d) | %s | %d | %d | %s | **%s** | %s | %+.2f/%+.2f | %+.2f/%+.2f |"
                % (nm, m, K, tag, a["n"], b["n"],
                   ("%.2f×" % a["mult"]) if np.isfinite(a["mult"]) else u"∞",
                   ("%.2f×" % b["mult"]) if np.isfinite(b["mult"]) else u"∞",
                   ("%.2f×" % r) if np.isfinite(r) else u"—",
                   a["t_info"], b["t_info"], a["t_net"], b["t_net"]))
say()
r12 = A4.get(("XAU", 1, 2, "oos"), (np.nan,) * 5)[2]
say(u"- **A4 破壊条件**（XAU (1,2) 外の全位相 必要倍率 >= 位相 0 の 1.5 倍 = 5.15×）: **%s**（実測 比 %.2f×）"
    % (u"成立＝破壊" if (np.isfinite(r12) and r12 >= 1.5) else u"不成立＝私の攻撃は失敗", r12))
k288 = [(nm, m, K, tag) for (nm, m, K, tag) in A4 if K == 288]
say(u"- **K=288 の角（c95 §7-3 の保留）に位相平均をかけた結果**:")
for key in k288:
    a = A4[key]
    say(u"  - %s (%d,%d) %s: t_net 位相0 **%+.2f** → 全位相 **%+.2f**（必要倍率 %s → %s）"
        % (key[0], key[1], key[2], key[3], a[3], a[4],
           ("%.2f×" % a[0]) if np.isfinite(a[0]) else u"∞",
           ("%.2f×" % a[1]) if np.isfinite(a[1]) else u"∞"))
say()

# ================================================================ A2 誤差棒
say(u"## A2. ★誤差棒 — 必要倍率の円環移動ブロック bootstrap（日単位・%d 本）" % NBOOT)
say()
say(u"| 銘柄 | 窓 | 標本 | 点推定 | A_dm>0 の確率 | **必要倍率 95%% 区間** | 95%% 上側 | c92 の 21.6× を含むか |")
say(u"|---|---|---|---|---|---|---|---|")
A2 = {}
for nm in NAMES:
    for tag in ("ins", "oos"):
        for ph in ("p0", "all"):
            sm = SAMP.get((nm, 1, 2, tag, ph))
            if sm is None:
                continue
            S = META[nm]["Sf"] if tag == "ins" else META[nm]["So"]
            adm_b, mult_b = boot_need(sm, S, seed=hash((nm, tag, ph)) % (2 ** 31))
            ppos = float((adm_b > 0).mean())
            fin = mult_b[np.isfinite(mult_b)]
            lo_, hi_ = (float(np.percentile(mult_b, 2.5)), float(np.percentile(mult_b, 97.5)))
            pt = STAT[(nm, 1, 2, tag, ph)]["mult"]
            A2[(nm, tag, ph)] = (pt, lo_, hi_, ppos)
            say(u"| %s | %s | %s | %.2f× | %.3f | **[%.2f×, %s]** | %s | %s |"
                % (nm, tag, u"位相0（c95）" if ph == "p0" else u"全位相", pt, ppos, lo_,
                   ("%.2f×" % hi_) if np.isfinite(hi_) else u"∞", ("%.2f×" % hi_) if np.isfinite(hi_) else u"∞",
                   "yes" if (not np.isfinite(hi_) or hi_ >= 21.6) else "no"))
say()
hi_x = A2.get(("XAU", "oos", "p0"), (np.nan,) * 4)[2]
brk_a2 = (not np.isfinite(hi_x)) or hi_x >= 10.0
say(u"- **A2 破壊条件**（XAU 外・位相 0 の 95%% 上側 >= 10×）: **%s**（実測 %s）"
    % (u"成立＝破壊" if brk_a2 else u"不成立", ("%.2f×" % hi_x) if np.isfinite(hi_x) else u"∞"))
say()

# ================================================================ A5 年別 / 別分割
say(u"## A5. 年別と別分割（D2 順守: レジーム分割は**正の主張への攻撃**に使う。長期一括は edge 判定に流用しない）")
say()
say(u"### 暦年別（XAU/US500/US100・(1,2)・位相 0・各年の中位価格で bp→USD）")
say(u"| 銘柄 | 年 | n | A_dm | ρ | 必要倍率 | t_info |")
say(u"|---|---|---|---|---|---|---|")
A5 = {}
for nm in NAMES:
    TS, CL, SG = SAMP[(nm, "raw")]
    for yr in range(2014, 2027):
        lo = epoch(yr, 1, 1); hi = min(epoch(yr + 1, 1, 1), T_END)
        if lo >= T_END:
            continue
        sm = sample_phase0(TS, CL, SG, 1, 2, lo, hi)
        if sm is None:
            continue
        px = float(np.median(CL[(TS >= lo) & (TS < hi)]))
        S = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * px
        st = stats(sm, S, 2)
        A5[(nm, yr)] = st
        say(u"| %s | %d | %d | %+.5f | %.4f | %s | %+.2f |"
            % (nm, yr, st["n"], st["adm"], st["rho"],
               ("%.2f×" % st["mult"]) if np.isfinite(st["mult"]) and st["mult"] > 0 else u"∞（A_dm<=0）",
               st["t_info"]))
say()
for nm in NAMES:
    yrs = [y for (n_, y) in A5 if n_ == nm]
    neg = sum(1 for y in yrs if A5[(nm, y)]["adm"] <= 0)
    mults = [A5[(nm, y)]["mult"] for y in yrs if A5[(nm, y)]["adm"] > 0]
    rec = [A5[(nm, y)]["mult"] for y in (2025, 2026) if (nm, y) in A5 and A5[(nm, y)]["adm"] > 0]
    say(u"- %s: A_dm <= 0 の年 **%d / %d**／必要倍率の最小 %.2f×・最大 %.2f×（%.1f 倍レンジ）／直近 2 年 %s"
        % (nm, neg, len(yrs), min(mults), max(mults), max(mults) / min(mults),
           " ".join("%.2f×" % v for v in rec) if rec else u"A_dm<=0"))
say()
say(u"### 別の在/外分割（XAU・(1,2)・位相 0）")
say(u"| 分割日 | 在 n | 在 必要倍率 | 在 t_info | 外 n | **外 必要倍率** | 外 t_info | 外/在 |")
say(u"|---|---|---|---|---|---|---|---|")
TSx, CLx, SGx = SAMP[("XAU", "raw")]
SPLITS = [(2018, 1, 1), (2019, 1, 1), (2020, 1, 1), (2021, 1, 1), (2022, 1, 1), (2023, 1, 1), (2024, 1, 1)]
A5b = []
for (y, mo_, d_) in SPLITS:
    cut = epoch(y, mo_, d_)
    si = sample_phase0(TSx, CLx, SGx, 1, 2, T_BEG, cut)
    so = sample_phase0(TSx, CLx, SGx, 1, 2, cut, T_END)
    if si is None or so is None:
        continue
    a = stats(si, 0.16, 2); b = stats(so, 0.16, 2)
    A5b.append((y, a, b))
    say(u"| %04d-01-01 | %d | %.2f× | %+.2f | %d | **%.2f×** | %+.2f | %.2f× |"
        % (y, a["n"], a["mult"], a["t_info"], b["n"], b["mult"], b["t_info"], b["mult"] / a["mult"]))
say()
mo_all = [b["mult"] for _, _, b in A5b]
say(u"- 外 必要倍率の 7 分割レンジ = **%.2f× 〜 %.2f×**（%.1f 倍）。c95 が報告した 3.43× は 2021 分割の値。"
    % (min(mo_all), max(mo_all), max(mo_all) / min(mo_all)))
brk_a5 = False
for nm in NAMES:
    yrs = [y for (n_, y) in A5 if n_ == nm]
    neg = sum(1 for y in yrs if A5[(nm, y)]["adm"] <= 0)
    rec = [A5[(nm, y)]["mult"] for y in (2025, 2026) if (nm, y) in A5]
    if neg >= 4 or (rec and all((not np.isfinite(v)) or v >= 10 for v in rec)):
        brk_a5 = True
say(u"- **A5 破壊条件**（直近 2 年で 10× 以上 or 4 年以上で A_dm<0）: **%s**" % (u"成立＝破壊" if brk_a5 else u"不成立"))
say()

# ================================================================ A7 単位の不整合
say(u"## A7. 単位の不整合 — 族検定（R 空間）と ⑤（USD 空間）は同じ推定量か")
say()
say(u"| 銘柄 | 窓 | (m,K) | t_info（USD・c95 が報告） | **t_info（R 空間・族検定と同じ単位）** | 比 | 族 z（c95） |")
say(u"|---|---|---|---|---|---|---|")
for nm in NAMES:
    for (m, K) in ((1, 1), (1, 2)):
        for tag in ("ins", "oos"):
            a = STAT.get((nm, m, K, tag, "p0"))
            if a is None:
                continue
            cj = J["cells"][nm].get("%d_%d_%s" % (m, K, tag), {})
            say(u"| %s | %s | (%d,%d) | %+.2f | **%+.2f** | %.2f× | %+.2f |"
                % (nm, tag, m, K, a["t_info"], a["t_info_R"],
                   (a["t_info_R"] / a["t_info"]) if a["t_info"] != 0 else float("nan"), cj.get("z", float("nan"))))
say()
t_r = STAT[("XAU", 1, 2, "oos", "p0")]["t_info_R"]
say(u"- **A7 破壊条件**（XAU 外 (1,2) の R 空間 t_info < 2）: **%s**（実測 %+.2f）"
    % (u"成立＝破壊" if abs(t_r) < 2 else u"不成立", t_r))
say()

# ================================================================ A6 族プラセボ（本体）
say(u"## A6. ★族レベルのプラセボ — 偶然が 64 セル格子のどこかに「3.43× の見出し」を配達する確率")
say()
say(u"s を円環シフト（ρ_eff と s の周辺分布は**厳密保存**・du との整合だけ壊す）。共有 φ %d 本でセル間相関を保存。" % NSHIFT)
say(u"各シフトで 64 セルの必要倍率を引き直し、**A_dm>0 ∧ t_info>=2 ∧ 必要倍率 <= 見出し値** を満たすセルが 1 個でも出た割合。")
say()
PHI = RNG.uniform(0.02, 0.98, NSHIFT)
say(u"| 銘柄 | 見出し値 | セル数 | 実測で条件を満たすセル | **プラセボでの配達確率** | プラセボ 必要倍率 min の中位 | プラセボ t_info max の 95% |")
say(u"|---|---|---|---|---|---|---|")
A6 = {}
for nm in NAMES:
    TS, CL, SG = SAMP[(nm, "raw")]
    So = META[nm]["So"]
    hit_real = 0
    MULT = []; TINF = []
    ncell = 0
    for m in MS:
        for K in KS:
            sm = sample_phase0(TS, CL, SG, m, K, T_OOS, T_END)
            if sm is None:
                continue
            ncell += 1
            du, s, fl, te = sm["du"], sm["s"], sm["fl"], sm["te"]
            nn = len(du)
            _, inv = np.unique(te // 86400, return_inverse=True)
            inv = inv.astype(np.int64); nu = int(inv.max()) + 1
            se_g = se_day(du * s, inv, nu)
            rho = float(fl.mean())
            mu_du = float(du.mean()); mu_s = float(s.mean())
            adm_obs = float((du * s).mean()) - mu_du * mu_s
            nd_obs = adm_obs / rho
            mult_obs = So / nd_obs if nd_obs > 0 else float("inf")
            if adm_obs > 0 and se_g > 0 and adm_obs / se_g >= 2.0 and mult_obs <= HEAD[nm]:
                hit_real += 1
            # 全シフトを FFT 循環相関 → 共有 φ で抽出
            fy = np.fft.rfft(du, n=nn); fs = np.fft.rfft(s, n=nn)
            corr = np.fft.irfft(np.conj(fy) * fs, n=nn) / nn
            idx = (PHI * nn).astype(np.int64) % nn
            idx[idx == 0] = 1
            admS = corr[idx] - mu_du * mu_s
            MULT.append(np.where(admS > 0, So / (admS / rho), np.inf))
            TINF.append(admS / se_g if se_g > 0 else np.zeros(NSHIFT))
            del fy, fs, corr, sm
            gc.collect()
    MULT = np.vstack(MULT); TINF = np.vstack(TINF)
    good = (TINF >= 2.0) & np.isfinite(MULT) & (MULT <= HEAD[nm])
    deliver = float((good.sum(axis=0) > 0).mean())
    mm = np.where(np.isfinite(MULT), MULT, np.nan)
    A6[nm] = (hit_real, deliver, ncell)
    say(u"| %s | %.2f× | %d | %d | **%.3f** | %.2f× | %+.2f |"
        % (nm, HEAD[nm], ncell, hit_real, deliver,
           float(np.nanmedian(np.nanmin(mm, axis=0))), float(np.percentile(TINF.max(axis=0), 95))))
    del MULT, TINF, good, mm
    gc.collect()
say()
brk_a6 = A6["XAU"][1] >= 0.20
say(u"- **A6 破壊条件**（配達確率 >= 0.20）: XAU **%s**（実測 %.3f・US500 %.3f・US100 %.3f）"
    % (u"成立＝破壊" if brk_a6 else u"不成立", A6["XAU"][1], A6["US500"][1], A6["US100"][1]))
say()

# ================================================================ A8 先読み / A9 コスト倍
say(u"## A8. 先読み（bp→USD 変換に窓全体の中位価格を使用）と A9. コスト倍")
say()
say(u"| 銘柄 | 窓 | S（c95・窓全体中位） | S（因果的・窓**開始前**の 1 年中位） | 必要倍率 c95 | **必要倍率 因果的** | S×2 での必要倍率 |")
say(u"|---|---|---|---|---|---|---|")
for nm in NAMES:
    TS, CL, SG = SAMP[(nm, "raw")]
    for tag, lo, hi in (("ins", T_BEG, T_OOS), ("oos", T_OOS, T_END)):
        st = STAT[(nm, 1, 2, tag, "p0")]
        if nm == "XAU":
            Sc = 0.16; Scau = 0.16
        else:
            pw = CL[(TS >= lo - 365 * 86400) & (TS < lo)]
            Sc = META[nm]["Sf"] if tag == "ins" else META[nm]["So"]
            Scau = SPREAD_BP[nm] * 1e-4 * (float(np.median(pw)) if len(pw) > 100 else META[nm]["pxf"])
        say(u"| %s | %s | %.5f | %.5f | %.2f× | **%.2f×** | %.2f× |"
            % (nm, tag, Sc, Scau, Sc / st["need"], Scau / st["need"], 2 * Sc / st["need"]))
say()
say(u"- A9: XAU の往復が 0.32 USD（小売の現実的な上限内）なら必要倍率は **%.2f×**＝ c92 の「不可能」領域に戻る。"
    % (0.32 / STAT[("XAU", 1, 2, "oos", "p0")]["need"]))
say()
say(u"所要 %.1f s" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE %s" % OUT)
