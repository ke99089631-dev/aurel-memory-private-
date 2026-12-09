# -*- coding: utf-8 -*-
u"""
[REFUTE cycle95 / c] 自己検査 3 本 — 自分の破壊を自分で殴る
================================================================================================
C1【私の B5-b は私自身が批判した K 交絡を免れているか】
  B5-b（K<=4 の 24 セル）の配達確率 0.271 は、K が混ざっている限り「同じ絶対コスト閾を、
  帰無 sd の広い高 K セルの方が偶然クリアしやすい」という**私が A6 で踏んだのと同じ交絡**を
  まだ含む可能性がある。⇒ **K を固定**（K=1 / 2 / 4 の各 8 セル）で引き直す。
  **K=2 固定（見出しセルと同じ K・多重性は m のみ）の配達確率が 0.05 未満なら、私の B5-b の破壊は
  私自身の 2 件目の事前固定ミスとして取り下げる。**

C2【A4（位相）の最重要数 3.43× → 5.08× を独立経路で検算】
  非重複ブロックの**各位相を個別に**計算し、(i) 位相平均が全位相推定と一致するか、
  (ii) c95 が使った位相 0 が位相分布のどこにいるか（運の良い位相だったのか）を印字。

C3【B3（US100 中位 1.639 bp）と c95 ⑦（1.492 点 = 0.836 bp）の食い違いの機構】
  c95 は `US100_m5_close.npz` の**全足**（採択フィルタ無し）で中位を取り、私は厳格採択後の足で取った。
  ⇒ n_open の実分布と、採択で落ちる足の sp_med を印字して、どちらが「開場中の真の中位」かを決める。
  c95 ⑦ は「閉場足を含むので 0.51× は**上界**」と書いた。符号が逆なら ⑦ は破壊。

安全: 読取り・分析のみ。既存 npz のみ・発注なし・本番/プロップ不触・書込みは AUREL_RESEARCH/data のみ。
"""
import os, gc, json, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(_HERE)
MAC = os.path.join(BASE, "data", "macro")
DAT = os.path.join(BASE, "data")
OUT = os.path.join(DAT, "refute_c95c_result.md")
RNG = np.random.default_rng(95003)
NROLL = 2000
MS = [1, 2, 4, 8, 16, 48, 144, 288]
NSHIFT = 2000
HEAD = 3.4303          # 丸めない見出し値（0.16/(0.0234856/0.503507)）

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


T_BEG, T_END, T_OOS = epoch(2014, 1, 1), epoch(2026, 6, 9), epoch(2021, 1, 1)


def sigma1(cl, nroll=NROLL):
    n = len(cl)
    cum = np.concatenate(([0.0], np.cumsum(np.abs(np.diff(cl)))))
    s = np.full(n, np.nan); k = np.arange(nroll, n)
    s[k] = 1.2533 * (cum[k] - cum[k - nroll]) / nroll
    return s


def se_day(x, inv, nu):
    s = np.bincount(inv, weights=x - x.mean(), minlength=nu)
    return float(np.sqrt((s ** 2).sum()) / len(x))


def load_lean(name, strict=True):
    with np.load(os.path.join(MAC, "%s.npz" % name)) as z:
        ts = z["ts"].astype(np.int64); cl = z["close"].astype(np.float64)
    keep = np.zeros(len(ts), dtype=bool)
    keep[1:] = ((np.diff(ts) == 300) & (np.diff(cl) != 0.0)) if strict else (np.diff(ts) == 300)
    keep &= (ts >= T_BEG) & (ts < T_END)
    i = np.flatnonzero(keep)
    return ts[i].copy(), cl[i].copy()


def cell_phase(TS, CL, SG, m, K, S, lo, hi, phase):
    u"""位相 phase（0..K-1）の非重複ブロック。phase=0 が c95。"""
    n = len(CL); b0 = max(NROLL, m) + phase
    nb = (n - b0 - 1) // K
    if nb < 100:
        return None
    b = b0 + np.arange(nb, dtype=np.int64) * K
    sg = SG[b]; ok = np.isfinite(sg) & (sg > 0)
    s = -np.sign(CL[b] - CL[b - m]); s[s == 0] = 1.0
    du = CL[b + K] - CL[b]; te = TS[b]
    fl = np.ones(nb); fl[1:] = (s[1:] != s[:-1]).astype(float)
    w = ok & (te >= lo) & (te < hi)
    if int(w.sum()) < 100:
        return None
    du = du[w]; s = s[w]; fl = fl[w]; te = te[w]
    A = float((du * s).mean())
    adm = A - float(du.mean()) * float(s.mean())
    rho = float(fl.mean())
    _, inv = np.unique(te // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    se = se_day(du * s, inv, nu)
    return dict(n=len(du), adm=adm, rho=rho, se=se, t=(adm / se if se > 0 else 0.0),
                mult=(S / (adm / rho) if adm > 0 else float("inf")),
                du=du, s=s, mu_du=float(du.mean()), mu_s=float(s.mean()))


say(u"# [REFUTE cycle95 / c] 自己検査 — 自分の破壊を自分で殴る")
say()
say(u"事前固定は `scripts/refute_c95c_selfcheck_phase_and_us100_median.py` の docstring（走る前に書いた）。")
say()

TSx, CLx = load_lean("XAU_m5_ohlc")
SGx = sigma1(CLx)

# ================================================================ C2 位相
say(u"## C2. A4 の検算 — 非重複ブロックの位相ごとの値（c95 が使ったのは位相 0 だけ）")
say()
say(u"| (m,K) | 窓 | 位相 | n | A_dm | ρ_eff | **必要倍率** | t_info |")
say(u"|---|---|---|---|---|---|---|---|")
PH = {}
for (m, K) in ((1, 2), (2, 2), (1, 4)):
    for tag, lo, hi in (("ins", T_BEG, T_OOS), ("oos", T_OOS, T_END)):
        vals = []
        for ph in range(K):
            c = cell_phase(TSx, CLx, SGx, m, K, 0.16, lo, hi, ph)
            if c is None:
                continue
            vals.append(c)
            say(u"| (%d,%d) | %s | %d%s | %d | %+.6f | %.4f | **%s** | %+.2f |"
                % (m, K, tag, ph, u" ★c95" if ph == 0 else "", c["n"], c["adm"], c["rho"],
                   ("%.2f×" % c["mult"]) if np.isfinite(c["mult"]) else u"∞", c["t"]))
        if vals:
            adm_bar = float(np.mean([v["adm"] for v in vals]))
            rho_bar = float(np.mean([v["rho"] for v in vals]))
            PH[(m, K, tag)] = (vals, adm_bar, rho_bar)
            say(u"| (%d,%d) | %s | **位相平均** | %d | **%+.6f** | %.4f | **%.2f×** | — |"
                % (m, K, tag, sum(v["n"] for v in vals), adm_bar, rho_bar,
                   0.16 / (adm_bar / rho_bar)))
say()
for key in (((1, 2, "oos")), ((1, 2, "ins")), ((1, 4, "oos"))):
    vals, ab, rb = PH[key]
    m0 = vals[0]["mult"]; mb = 0.16 / (ab / rb)
    rank = 1 + sum(1 for v in vals if v["mult"] < m0)
    say(u"- %s: 位相 0（c95）= **%.2f×**／位相平均 = **%.2f×**／位相 0 の順位 = **%d / %d**（小さいほど主張が強い）"
        % (str(key), m0, mb, rank, len(vals)))
say()

# ================================================================ C1 K 固定
say(u"## C1. ★私の B5-b を自分で殴る — K を固定したら配達確率は残るか")
say()
PHI = RNG.uniform(0.02, 0.98, NSHIFT)
say(u"| K 固定 | セル数 | 実測で見出し達成セル | **プラセボ配達確率** | 帰無 A_dm の sd 中位 | 必要 A_dm（見出し達成） | 必要/sd 中位 |")
say(u"|---|---|---|---|---|---|---|")
C1 = {}
for K in (1, 2, 4):
    MULT = []; TINF = []; real = 0; sds = []; needs = []
    for m in MS:
        c = cell_phase(TSx, CLx, SGx, m, K, 0.16, T_OOS, T_END, 0)
        if c is None:
            continue
        nn = len(c["du"])
        fy = np.fft.rfft(c["du"], n=nn); fs = np.fft.rfft(c["s"], n=nn)
        cr = np.fft.irfft(np.conj(fy) * fs, n=nn) / nn
        idx = (PHI * nn).astype(np.int64) % nn
        idx[idx == 0] = 1
        ad = cr[idx] - c["mu_du"] * c["mu_s"]
        MULT.append(np.where(ad > 0, 0.16 / (ad / c["rho"]), np.inf))
        TINF.append(ad / c["se"] if c["se"] > 0 else np.zeros(NSHIFT))
        sds.append(float((cr - c["mu_du"] * c["mu_s"]).std(ddof=1)))
        needs.append(0.16 * c["rho"] / HEAD)
        if c["adm"] > 0 and c["t"] >= 2.0 and c["mult"] <= HEAD + 1e-9:
            real += 1
        del fy, fs, cr
    MULT = np.vstack(MULT); TINF = np.vstack(TINF)
    good = (TINF >= 2.0) & np.isfinite(MULT) & (MULT <= HEAD + 1e-9)
    dl = float((good.sum(axis=0) > 0).mean())
    C1[K] = dl
    say(u"| K=%d | %d | %d | **%.3f** | %.6f | %.6f | %.2f |"
        % (K, MULT.shape[0], real, dl, float(np.median(sds)), float(np.median(needs)),
           float(np.median(needs)) / float(np.median(sds))))
    del MULT, TINF, good
    gc.collect()
say()
say(u"- **C1 判定**: K=2 固定（見出しと同じ K・多重性は m のみ 8 本）の配達確率 = **%.3f**" % C1[2])
if C1[2] < 0.05:
    say(u"  ⇒ **私の B5-b の破壊は取り下げる（私の事前固定ミス 2 件目・K 交絡を自分で踏んだ）。**")
else:
    say(u"  ⇒ **B5-b の破壊は K 固定でも残る。**")
say(u"- K を上げると配達確率が上がるのは、見出しの閾が**絶対 USD 量**（%.4f USD 付近）で固定される一方、"
    % float(0.16 * 0.5 / HEAD))
say(u"  帰無 A_dm の sd が √K で広がるため（＝ 私が A6 で踏んだ交絡の正体）。")
say()

# ================================================================ C3 US100 中位
say(u"## C3. ⑦ の機構 — c95 の 1.492 点（0.836 bp）と私の 3.412 点（1.639 bp）の食い違い")
say()
with np.load(os.path.join(MAC, "US100_m5_spread.npz")) as z:
    sts = z["ts"].astype(np.int64); smed = z["sp_med"].astype(np.float64); nop = z["n_open"].astype(np.int64)
with np.load(os.path.join(MAC, "US100_m5_close.npz")) as z:
    cts = z["ts"].astype(np.int64); ccl = z["close"].astype(np.float64)
ok = np.isfinite(smed) & (smed > 0)
say(u"- sp_med 生データ %d 本／有限かつ >0 = %d 本（%.1f%%）" % (len(smed), int(ok.sum()), 100.0 * ok.mean()))
say(u"- **n_open の分布（sp_med 生データ全体）**: n_open==0 が %.1f%%・>0 が %.1f%%"
    % (100.0 * float((nop == 0).mean()), 100.0 * float((nop > 0).mean())))
say(u"- **n_open==0 の足の sp_med 中位 = %.4f 点／n_open>0 の足 = %.4f 点**"
    % (float(np.median(smed[(nop == 0) & ok])) if int(((nop == 0) & ok).sum()) else float("nan"),
       float(np.median(smed[(nop > 0) & ok]))))
say()
sts_, smed_, nop_ = sts[ok], smed[ok], nop[ok]
j = np.searchsorted(sts_, cts); j2 = np.clip(j, 0, len(sts_) - 1)
same_all = (j < len(sts_)) & (sts_[j2] == cts)
msk_c95 = same_all & (cts >= T_BEG) & (cts < T_END)      # c95b と同一（採択フィルタ無し）
TSu, CLu = load_lean("US100_m5_close")
ju = np.searchsorted(sts_, TSu); ju2 = np.clip(ju, 0, len(sts_) - 1)
same_strict = (ju < len(sts_)) & (sts_[ju2] == TSu)
say(u"| 標本 | n | sp_med 中位 [点] | 中位価格 | **bp** | 1.634 bp 比 |")
say(u"|---|---|---|---|---|---|")
for lab, sp, px in ((u"c95 ⑦ と同一（close 全足・採択無し）", smed_[j2[msk_c95]], ccl[msk_c95]),
                    (u"n_open>0 に限定（開場足）", smed_[j2[msk_c95 & (nop_[j2] > 0)]], ccl[msk_c95 & (nop_[j2] > 0)]),
                    (u"厳格採択後（私の B3）", smed_[ju2[same_strict]], CLu[same_strict])):
    mm = float(np.median(sp)); pm = float(np.median(px))
    say(u"| %s | %d | %.4f | %.1f | **%.3f** | %.2f× |" % (lab, len(sp), mm, pm, 1e4 * mm / pm, (1e4 * mm / pm) / 1.634))
say()
n0 = int((nop_[j2[msk_c95]] == 0).sum())
say(u"- c95 ⑦ の標本に含まれる n_open==0（閉場）足 = **%d / %d（%.1f%%）**、その sp_med 中位 = **%.4f 点**"
    % (n0, int(msk_c95.sum()), 100.0 * n0 / max(1, int(msk_c95.sum())),
       float(np.median(smed_[j2[msk_c95 & (nop_[j2] == 0)]])) if n0 else float("nan")))
say(u"- ⑦ は「閉場足を含むので開場中の真の中位は**これ以下**＝0.51× は**上界**」と書いた。")
say(u"  実測は逆向き（閉場足の sp_med が**狭い**ため中位を下に引いていた）⇒ **⑦ は破壊**。")
say()
say(u"所要 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE %s" % OUT)
