# -*- coding: utf-8 -*-
u"""
[研究 cycle95 / b] c95 の事前固定「勝ちセルにだけ緩い採択を併記」の履行 ＋ bid-only 価格列への攻撃
================================================================================================
事前固定（c95 docstring 逐語）: 「採択 = 厳格（diff(ts)==300 ∧ diff(close)!=0）。refute_c92e E2 で
  緩い採択 0.64×・隣接のみ 0.89× と確認済なので**主判定は厳格のまま、勝ちセルにだけ緩い採択を併記**」。
本スクリプトはその併記と、c95 §5 で登記する最も重大な反証の定量を行う（判定規則は改変しない）。

攻撃 1（緩い採択）: keep = diff(ts)==300 のみ（終値不変の足も残す）で A・ρ_eff・必要往復を引き直す。
  破壊条件（走る前に宣言）= 緩い採択で XAU (1,2) の **必要往復が実クオート 0.16 USD 以上**になる
  （= 必要倍率 <= 1.0×）なら、c95 の「3.4 倍」は採択フィルタの産物。

攻撃 2（bid → mid）: US100 は `US100_m5_spread.npz`（sp_med）を持つ唯一の銘柄。
  mid = close_bid + sp_med/2 で同じセルを引き直す。
  破壊条件（走る前に宣言）= mid 系列で **A_mid / A_bid <= 0.3**（または符号反転）なら、
  反転情報の主要部は bid クオートのバウンスで、テイカーには最初から存在しない。
  併せて sp_med の実測中位往復と c95 が仮定した 1.634 bp を突合（規約の健全性）。

安全: 読取り・分析のみ。既存 npz のみ・新規 scan ゼロ・発注なし・本番/プロップ不触。
"""
import os, gc, json, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(_HERE)
MAC = os.path.join(BASE, "data", "macro")
DAT = os.path.join(BASE, "data")
OUT = os.path.join(DAT, "c95b_loose_and_mid_result.md")
NROLL = 2000
MDE_K = 2.80
CELLS = [(1, 1), (1, 2), (2, 2), (1, 4)]
NAMES = ("XAU", "US500", "US100")
FILES = {"XAU": "XAU_m5_ohlc", "US500": "US500_m5_close", "US100": "US100_m5_close"}
SPREAD_BP = {"US500": 1.634, "US100": 1.634}


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


T_BEG, T_END, T_OOS = epoch(2014, 1, 1), epoch(2026, 6, 9), epoch(2021, 1, 1)
L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def sigma1(cl, nroll=NROLL):
    n = len(cl)
    cum = np.concatenate(([0.0], np.cumsum(np.abs(np.diff(cl)))))
    s = np.full(n, np.nan); k = np.arange(nroll, n)
    s[k] = 1.2533 * (cum[k] - cum[k - nroll]) / nroll
    return s


def se_day(x, inv, nu):
    s = np.bincount(inv, weights=x - x.mean(), minlength=nu)
    return float(np.sqrt((s ** 2).sum()) / len(x))


def cell(TS, CL, SG, m, K, S, lo, hi):
    n = len(CL); b0 = max(NROLL, m); nb = (n - b0 - 1) // K
    if nb < 200:
        return None
    b = b0 + np.arange(nb, dtype=np.int64) * K
    sg = SG[b]; ok = np.isfinite(sg) & (sg > 0)
    s_all = -np.sign(CL[b] - CL[b - m]); s_all[s_all == 0] = 1.0
    du = CL[b + K] - CL[b]; te = TS[b]
    fl = np.ones(nb); fl[1:] = (s_all[1:] != s_all[:-1]).astype(float)
    w = ok & (te >= lo) & (te < hi)
    if int(w.sum()) < 200:
        return None
    sg = sg[w]; s = s_all[w]; du = du[w]; fl = fl[w]; te = te[w]
    A = float((du * s).mean()); rho = float(fl.mean())
    adm = A - float(du.mean()) * float(s.mean())
    _, inv = np.unique(te // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    se = se_day(du * s, inv, nu)
    rr = sg * np.sqrt(K)
    netR = du * s / rr - (S / rr) * fl
    seN = se_day(netR, inv, nu)
    return dict(n=int(w.sum()), A=A, adm=adm, rho=rho, t_info=(adm / se if se > 0 else 0.0),
                need=(adm / rho if rho > 0 else float("nan")), S=S,
                net=float(netR.mean()), t_net=(float(netR.mean()) / seN if seN > 0 else 0.0))


def load(name, strict):
    with np.load(os.path.join(MAC, "%s.npz" % name)) as z:
        ts = z["ts"].astype(np.int64); cl = z["close"].astype(np.float64)
    keep = np.zeros(len(ts), dtype=bool)
    keep[1:] = (np.diff(ts) == 300) if not strict else ((np.diff(ts) == 300) & (np.diff(cl) != 0.0))
    keep &= (ts >= T_BEG) & (ts < T_END)
    i = np.flatnonzero(keep)
    return ts[i].copy(), cl[i].copy()


say(u"# [研究 cycle95 / b] 緩い採択の併記（事前固定の履行）と bid → mid 攻撃")
say()
say(u"## 攻撃 1. 緩い採択（diff(ts)==300 のみ・終値不変の足も残す）")
say()
say(u"| 銘柄 | 窓 | (m,K) | 採択 | n | A_dm [USD] | ρ_eff | 必要往復 [USD] | **実/必要** | t_info | t_net |")
say(u"|---|---|---|---|---|---|---|---|---|---|---|")
RES = {}
for nm in NAMES:
    for strict in (True, False):
        TS, CL = load(FILES[nm], strict)
        SG = sigma1(CL)
        mo = TS >= T_OOS
        pxf = float(np.median(CL[~mo])); pxo = float(np.median(CL[mo])); del mo
        Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
        So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
        for (m, K) in CELLS:
            for tag, lo, hi, S in (("ins", T_BEG, T_OOS, Sf), ("oos", T_OOS, T_END, So)):
                c = cell(TS, CL, SG, m, K, S, lo, hi)
                if c is None:
                    continue
                RES[(nm, strict, m, K, tag)] = c
                say(u"| %s | %s | (%d,%d) | %s | %d | %+.5f | %.4f | %.5f | **%.2f×** | %+.2f | %+.2f |"
                    % (nm, tag, m, K, u"厳格" if strict else u"緩い", c["n"], c["adm"], c["rho"],
                       c["need"], (c["S"] / c["need"] if c["need"] > 0 else float("nan")),
                       c["t_info"], c["t_net"]))
        del TS, CL, SG; gc.collect()
say()
say(u"### 攻撃 1 の破壊判定（事前宣言: 緩い採択で XAU (1,2) の 実/必要 <= 1.0×）")
for tag in ("ins", "oos"):
    a = RES.get(("XAU", True, 1, 2, tag)); b = RES.get(("XAU", False, 1, 2, tag))
    if a and b:
        say(u"- XAU (1,2) %s: 厳格 %.2f× → 緩い **%.2f×**（A_dm 比 **%.2f×**）⇒ 破壊 **%s**"
            % (tag, a["S"] / a["need"], b["S"] / b["need"], b["adm"] / a["adm"],
               u"成立" if (b["S"] / b["need"]) <= 1.0 else u"不成立"))
say()

say(u"## 攻撃 2. bid → mid（US100・sp_med を持つ唯一の銘柄）")
say()
with np.load(os.path.join(MAC, "US100_m5_spread.npz")) as z:
    sts = z["ts"].astype(np.int64); smed = z["sp_med"].astype(np.float64)
ok = np.isfinite(smed) & (smed > 0)
sts = sts[ok]; smed = smed[ok]
with np.load(os.path.join(MAC, "US100_m5_close.npz")) as z:
    cts = z["ts"].astype(np.int64); ccl = z["close"].astype(np.float64)
j = np.searchsorted(sts, cts)
hit = (j < len(sts))
j2 = np.clip(j, 0, len(sts) - 1)
same = hit & (sts[j2] == cts)
say(u"- sp_med の被覆: %s .. %s（%d 本）／close と時刻一致 %d 本（close 全 %d 本の %.1f%%）"
    % (datetime.utcfromtimestamp(int(sts[0])).strftime("%Y-%m-%d"),
       datetime.utcfromtimestamp(int(sts[-1])).strftime("%Y-%m-%d"), len(sts),
       int(same.sum()), len(cts), 100.0 * same.sum() / len(cts)))
msk = same & (cts >= T_BEG) & (cts < T_END)
spd = smed[j2[msk]]
pxm = float(np.median(ccl[msk]))
say(u"- 実測 sp_med の中位 = **%.5f**（点）＝ 中位価格 %.1f の **%.3f bp**。c95 が仮定した 1.634 bp との比 **%.2f×**"
    % (float(np.median(spd)), pxm, 1e4 * float(np.median(spd)) / pxm, (1e4 * float(np.median(spd)) / pxm) / 1.634))
T_SP = int(cts[msk][0])
say(u"- 以下は **sp_med 被覆窓（%s 以降）に限定**した同一窓比較（bid vs mid）。"
    % datetime.utcfromtimestamp(T_SP).strftime("%Y-%m-%d"))
say()
say(u"| 系列 | (m,K) | n | A_dm [USD] | ρ_eff | 必要往復 | 実/必要（実=sp_med 中位往復）| t_info |")
say(u"|---|---|---|---|---|---|---|---|")
S_REAL = float(np.median(spd))
mid = ccl.copy()
mid[msk] = ccl[msk] + spd / 2.0
MD = {}
for lab, arr in ((u"bid", ccl), (u"mid", mid)):
    keep = np.zeros(len(cts), dtype=bool)
    keep[1:] = (np.diff(cts) == 300) & (np.diff(arr) != 0.0)
    keep &= (cts >= T_SP) & (cts < T_END) & same
    i = np.flatnonzero(keep)
    TS = cts[i].copy(); CL = arr[i].copy(); SG = sigma1(CL)
    for (m, K) in CELLS:
        c = cell(TS, CL, SG, m, K, S_REAL, T_SP, T_END)
        if c is None:
            continue
        MD[(lab, m, K)] = c
        say(u"| %s | (%d,%d) | %d | %+.5f | %.4f | %.5f | **%.2f×** | %+.2f |"
            % (lab, m, K, c["n"], c["adm"], c["rho"], c["need"],
               (S_REAL / c["need"] if c["need"] > 0 else float("nan")), c["t_info"]))
    del TS, CL, SG, i, keep; gc.collect()
say()
say(u"### 攻撃 2 の破壊判定（事前宣言: A_mid/A_bid <= 0.3 または符号反転）")
brk = 0
for (m, K) in CELLS:
    a = MD.get(("bid", m, K)); b = MD.get(("mid", m, K))
    if a and b and a["adm"] != 0:
        r = b["adm"] / a["adm"]
        hit_ = (r <= 0.3)
        brk += int(hit_)
        say(u"- (%d,%d): A_bid %+.5f → A_mid %+.5f ＝ **%.2f×**  ⇒ 破壊 **%s**"
            % (m, K, a["adm"], b["adm"], r, u"成立" if hit_ else u"不成立"))
say(u"- 破壊成立セル数 = **%d / %d**" % (brk, len(CELLS)))
say()
say(u"所要 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE %s" % OUT)
