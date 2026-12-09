# -*- coding: utf-8 -*-
u"""
[研究 cycle96b] c96 の **事後**補遺（事後であることを明記する・主判定は c96 のまま不変）

c96 を走らせて判明した自分の設計の穴 3 件に、同一サイクル内でコードで答える。

(A) **H96-B の破壊条件に符号と検出力を入れていなかった（方法論 287 を半分踏んだ）**。
    c96 は「年次 A/S̄ の max/min ≥ 3.0 ⇒ 破壊」と書いたが、実測 3.46 は *正値のみ*（2023 0.0184 →
    2024 0.0637）の比で、2025/2026 は **負**。⇒ 符号つきの問いに置き換えて測り直す:
    「門が 6.17 倍安くなった 2022→2026 で、A/S̄ は 1 に近づいたか（年トレンド > 0 ∧ t ≥ 2）」。
    **事後の判定規則（ここで宣言）= 年次 A/S̄ の OLS 傾き > 0 ∧ |t| ≥ 2 なら「開きつつある」、
    それ以外は「開いていない」。** 併せて A[bp] 単独の年トレンドも出す（分子が死んだのか分母が動いたのか）。

(B) **H96-C の予測子 u が退化していた（私の構成ミス）**。u = logS − 過去 2000 本の中位 は
    US100 の**日内コスト周期**（US 時間 1.0 bp / 夜間 2.5 bp）とほぼ同一で、十分位が時刻帯の代理に
    なっていた。⇒ **時刻で中心化**した u' = logS − (その UTC 時刻の過去 60 日中位) で引き直す。
    事後の判定 = E|du| が u' に単調増加（8/9 以上）なら「スプレッドは次のボラを予測する」。

(C) **CHEAP の優位の機構を測っていない**。c96 は CHEAP の A/S̄ が EXP の 4.1 倍（中位）と出したが、
    分子（A）が大きいのか分母（S）が小さいのかを分解していない。⇒ 時刻別に
    S[bp]・E|Δ|[bp]・無次元コスト cf = S/E|Δ|（c14 の量を 2022-2026 実測スプレッドで更新）・
    A[bp]・A/S̄ を 1 枚に並べ、**時刻選択で届く上限**を 24 時刻の族帰無つきで出す。
    事後の判定 = 外窓で net_full>0 ∧ t ≥ 2 の時刻セルが 1 つでもあり族 FW p ≤ 0.05 なら「時刻選択で届く」。

安全: 読取り・分析のみ。既存 npz のみ・新規 scan ゼロ・書込みは AUREL_RESEARCH 配下のみ。
"""
import os, json, time, gc
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAC = os.path.join(BASE, "data", "macro")
OUT = os.path.join(BASE, "data")
RNG = np.random.default_rng(96196)
NDRAW = 1000
NROLL = 2000
MDE_K = 2.80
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


def shift_null_fft(y, s):
    nb = len(y)
    if nb < 200:
        return None
    fy = np.fft.rfft(y, n=nb); fs = np.fft.rfft(s, n=nb)
    corr = np.fft.irfft(np.conj(fy) * fs, n=nb) / nb
    idx = (PHI * nb).astype(np.int64) % nb
    idx[idx == 0] = 1
    return corr[idx].copy()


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
j = np.clip(np.searchsorted(ts_s, TS), 0, len(ts_s) - 1)
hit = (ts_s[j] == TS)
SP = np.where(hit, sp[j], np.nan); NOP = np.where(hit, nop[j], 0)
del ts_s, sp, nop, j; gc.collect()
HR = ((TS // 3600) % 24).astype(np.int64)
YEAR = np.zeros(len(TS), dtype=np.int64)
for y in range(2022, 2027):
    YEAR[(TS >= epoch(y, 1, 1)) & (TS < epoch(y + 1, 1, 1))] = y
OKS = np.isfinite(SP) & (SP > 0) & (NOP >= 1)

say(u"# [研究 cycle96b] c96 の事後補遺（A: 符号つき年トレンド / B: 時刻中心化 / C: 時刻選択の上限）")
say()
say(u"- 母数 n=%d・突合 %.4f・%.1f s" % (len(TS), float(hit.mean()), time.time() - T0))
say()


def cell(mask, m=1, K=1):
    n = len(CL); b0 = max(NROLL, m)
    nb = (n - b0 - K - 1) // K
    b = b0 + np.arange(nb, dtype=np.int64) * K
    X = CL[b] - CL[b - m]
    s = -np.sign(X); s[s == 0] = 1.0
    du = CL[b + K] - CL[b]
    w = OKS[b] & mask[b]
    if int(w.sum()) < 200:
        return None
    duu = du[w]; ss = s[w]; SS = SP[b][w]; tt = TS[b][w]
    _, inv = np.unique(tt // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    g = duu * ss
    A = float(g.mean()); Sb = float(SS.mean()); px = float(np.median(CL[b][w]))
    nf = g - SS
    se = se_day(nf, inv, nu); seg = se_day(g, inv, nu)
    o = dict(n=int(w.sum()), A=A, S=Sb, AS=A / Sb, px=px,
             A_bp=A / px * 1e4, S_bp=Sb / px * 1e4,
             net=float(nf.mean()), se=se, t=float(nf.mean()) / se if se > 0 else 0.0,
             mde=MDE_K * se, tA=A / seg if seg > 0 else 0.0,
             se_AS=(seg / Sb if Sb > 0 else float("nan")),
             absd=float(np.abs(duu).mean()) / px * 1e4)
    nz = shift_null_fft(duu, ss)
    if nz is not None:
        ctr = float(duu.mean()) * float(ss.mean()); sd = float(nz.std(ddof=1))
        o["z"] = (A - ctr) / sd if sd > 0 else 0.0
        o["zn"] = (nz - ctr) / sd if sd > 0 else np.zeros(NDRAW)
    else:
        o["z"] = 0.0; o["zn"] = None
    return o


# ---------------------------------------------------------------- (A)
say(u"## A. 符号つき年トレンド — 門が 6.17 倍安くなった 5 年で A/S̄ は 1 に近づいたか")
say()
say(u"| 年 | n | A [bp] | t(A) | S̄ [bp] | **A/S̄** | SE(A/S̄) | 必要増幅 |")
say(u"|---|---|---|---|---|---|---|---|")
ys = []; asv = []; ase = []; abp = []; sbp = []
for y in range(2022, 2027):
    c = cell(YEAR == y)
    if c is None:
        continue
    ys.append(y); asv.append(c["AS"]); ase.append(c["se_AS"]); abp.append(c["A_bp"]); sbp.append(c["S_bp"])
    say(u"| %d | %d | %+.4f | %+.2f | %.4f | **%+.4f** | %.4f | %s |"
        % (y, c["n"], c["A_bp"], c["tA"], c["S_bp"], c["AS"], c["se_AS"],
           ("%.1f×" % (1.0 / c["AS"])) if c["AS"] > 0 else u"到達不能(A≤0)"))
ys = np.array(ys, float); asv = np.array(asv); abp = np.array(abp); sbp = np.array(sbp)


def ols_t(x, y, w=None):
    x = x - x.mean()
    bb = float((x * y).sum() / (x * x).sum())
    r = y - bb * x - y.mean()
    s2 = float((r ** 2).sum()) / max(len(y) - 2, 1)
    se = float(np.sqrt(s2 / (x * x).sum()))
    return bb, (bb / se if se > 0 else 0.0)


b_as, t_as = ols_t(ys, asv)
b_a, t_a = ols_t(ys, abp)
b_s, t_s = ols_t(ys, sbp)
say()
say(u"| 量 | 年あたり傾き | t | 判定（事後規則） |")
say(u"|---|---|---|---|")
say(u"| **A/S̄** | %+.5f | %+.2f | %s |" % (b_as, t_as,
    u"**開きつつある**" if (b_as > 0 and abs(t_as) >= 2) else u"開いていない"))
say(u"| A [bp]（分子） | %+.5f | %+.2f | %s |" % (b_a, t_a, u"有意に低下" if (b_a < 0 and abs(t_a) >= 2) else u"傾向のみ"))
say(u"| S̄ [bp]（分母） | %+.5f | %+.2f | %s |" % (b_s, t_s, u"有意に低下" if (b_s < 0 and abs(t_s) >= 2) else u"傾向のみ"))
say()
say(u"- 分子 A[bp] の 2022→2026 比 = **%.3f×**・分母 S̄[bp] の比 = **%.3f×** "
    u"⇒ 門は %.2f 倍安くなったが A は %s"
    % (abp[-1] / abp[0] if abp[0] != 0 else float("nan"), sbp[-1] / sbp[0],
       sbp[0] / sbp[-1], u"符号を失った（%+.4f bp）" % abp[-1]))
say()

# ---------------------------------------------------------------- (B)
say(u"## B. 時刻中心化した予測子 u' = logS − (同一 UTC 時刻の過去 60 日中位)")
say()
lsp = np.where(OKS, np.log(SP), np.nan)
DAY = TS // 86400
up = np.full(len(TS), np.nan)
for h in range(24):
    ih = np.flatnonzero(HR == h)
    if len(ih) < 200:
        continue
    v = lsp[ih]; d = DAY[ih]
    # 過去 60 日の中位（同一時刻のみ・前方情報なし）
    for a in range(0, len(ih), 200):
        bq = min(a + 200, len(ih))
        for k in range(a, bq):
            lo = np.searchsorted(d, d[k] - 60)
            if k - lo >= 20:
                up[ih[k]] = v[k] - np.nanmedian(v[lo:k])
nb = len(CL) - 6
b = np.arange(NROLL, nb)
K = 4
uu = up[b]; good = np.isfinite(uu) & OKS[b]
duK = CL[b + K] - CL[b]
X1 = CL[b] - CL[b - 1]; s1 = -np.sign(X1); s1[s1 == 0] = 1.0
gd = np.flatnonzero(good)
q = np.quantile(uu[gd], np.linspace(0, 1, 11))
say(u"| 十分位 | n | u' 中位 | S 中位 [点] | **E\\|du\\| [点]** | E[du] | t | E[du·s] | t |")
say(u"|---|---|---|---|---|---|---|---|---|")
ab = []
for k in range(10):
    sel = (uu[gd] >= q[k]) & ((uu[gd] <= q[k + 1]) if k == 9 else (uu[gd] < q[k + 1]))
    w = gd[sel]
    if len(w) < 100:
        continue
    dd = duK[w]; tt = TS[b][w]
    _, inv = np.unique(tt // 86400, return_inverse=True); nu = int(inv.max()) + 1
    e_abs = float(np.abs(dd).mean()); e_d = float(dd.mean()); sed = se_day(dd, inv, nu)
    gg = dd * s1[w]; eg = float(gg.mean()); seg = se_day(gg, inv, nu)
    ab.append(e_abs)
    say(u"| %d | %d | %+.3f | %.3f | **%.3f** | %+.4f | %+.2f | %+.4f | %+.2f |"
        % (k + 1, len(w), float(np.median(uu[w])), float(np.median(SP[b][w])), e_abs,
           e_d, e_d / sed if sed > 0 else 0, eg, eg / seg if seg > 0 else 0))
mono = sum(1 for k in range(1, len(ab)) if ab[k] >= ab[k - 1])
say()
say(u"- E\\|du\\| の単調増加 = **%d/%d**・1→10 倍率 **%.2f×** ⇒ %s"
    % (mono, len(ab) - 1, ab[-1] / ab[0] if ab and ab[0] > 0 else float("nan"),
       u"**スプレッドは次のボラを予測する**" if mono >= 8 else u"単調性の予想は外れ"))
say()

# ---------------------------------------------------------------- (C)
say(u"## C. 時刻選択の上限（外窓 2024-07..2026-06・UTC 24 時刻・族帰無つき）")
say()
OOSM = (TS >= T_OOS) & (TS < T_END)
rows = {}
for h in range(24):
    c = cell(OOSM & (HR == h))
    if c is not None:
        rows[h] = c
say(u"| UTC h | n | S [bp] | E\\|Δ\\| [bp] | **cf=S/E\\|Δ\\|** | A [bp] | **A/S̄** | net_full | t | net/MDE | z |")
say(u"|---|---|---|---|---|---|---|---|---|---|---|")
for h in sorted(rows):
    c = rows[h]
    say(u"| %02d | %d | %.3f | %.3f | **%.3f** | %+.4f | %+.4f | %+.4f | %+.2f | %+.3f | %+.2f |"
        % (h, c["n"], c["S_bp"], c["absd"], c["S_bp"] / c["absd"], c["A_bp"], c["AS"],
           c["net"], c["t"], c["net"] / c["mde"] if c["mde"] > 0 else 0, c["z"]))
pos = [h for h in rows if rows[h]["net"] > 0]
posT = [h for h in pos if rows[h]["t"] >= 2]
mz = max(abs(rows[h]["z"]) for h in rows)
zn = np.max(np.vstack([np.abs(rows[h]["zn"]) for h in rows if rows[h]["zn"] is not None]), axis=0)
fwp = float((zn >= mz).mean())
best = max(rows, key=lambda h: rows[h]["AS"])
cfs = [rows[h]["S_bp"] / rows[h]["absd"] for h in rows]
say()
say(u"- 24 時刻で net_full>0 = **%d**・net>0 ∧ t≥2 = **%d**・族 max|z| %.3f・**FW p %.4f**"
    % (len(pos), len(posT), mz, fwp))
say(u"- 最良時刻 = UTC %02d（A/S̄ %+.4f ＝ 必要増幅 %s）・無次元コスト cf の max/min = **%.2f 倍**（c14 の 13 倍と同桁）"
    % (best, rows[best]["AS"],
       ("%.1f×" % (1.0 / rows[best]["AS"])) if rows[best]["AS"] > 0 else u"到達不能",
       max(cfs) / min(cfs)))
say(u"- 事後の判定 = %s" % (u"**時刻選択で届く**" if (len(posT) > 0 and fwp <= 0.05) else u"**届かない（null）**"))
say()

# ---------------------------------------------------------------- 衛生の訂正
say(u"## D. c95 ⑦ の訂正（開場足 vs 全足）")
say()
m_open = float(np.median(SP[OKS])); px = float(np.median(CL[OKS]))
allb = np.isfinite(SP) & (SP > 0)
m_all = float(np.median(SP[allb])); px2 = float(np.median(CL[allb]))
say(u"| 集計 | n | S 中位 [点] | 価格中位 | S 中位 [bp] | 規約 1.634 bp 比 |")
say(u"|---|---|---|---|---|---|")
say(u"| **開場足のみ（n_open≥1）** | %d | %.3f | %.1f | **%.3f** | **%.2f×** |"
    % (int(OKS.sum()), m_open, px, m_open / px * 1e4, m_open / px * 1e4 / CONV_BP))
say(u"| 全足（閉場込み） | %d | %.3f | %.1f | %.3f | %.2f× |"
    % (int(allb.sum()), m_all, px2, m_all / px2 * 1e4, m_all / px2 * 1e4 / CONV_BP))
say()
say(u"- c95 ⑦ は「実測往復中位 1.492 点 = 0.836 bp ＝ 規約の 0.51×（閉場足込みなので上界）」と書いた。"
    u"開場足に限ると **%.3f 点 = %.3f bp = 規約の %.2f×** ＝ **符号が逆**（規約は 2022-2024 で過小課金）。"
    % (m_open, m_open / px * 1e4, m_open / px * 1e4 / CONV_BP))
say()

json.dump(dict(years=dict(ys=[int(v) for v in ys], AS=list(map(float, asv)),
                          A_bp=list(map(float, abp)), S_bp=list(map(float, sbp)),
                          b_as=b_as, t_as=t_as, b_a=b_a, t_a=t_a, b_s=b_s, t_s=t_s),
               hours={str(h): {k: (float(v) if not isinstance(v, np.ndarray) else None)
                               for k, v in rows[h].items() if k != "zn"} for h in rows},
               hour_judge=dict(npos=len(pos), nposT=len(posT), mz=mz, fwp=fwp, best=int(best),
                               cf_range=max(cfs) / min(cfs)),
               mono=mono, hyg=dict(open_bp=m_open / px * 1e4, all_bp=m_all / px2 * 1e4,
                                   conv=CONV_BP)),
          open(os.path.join(OUT, "c96b_cells.json"), "w", encoding="utf-8"),
          ensure_ascii=False, default=float)
open(os.path.join(OUT, "c96b_signed_result.md"), "w", encoding="utf-8").write(u"\n".join(L) + u"\n")
say(u"[done] %.1f s" % (time.time() - T0))
