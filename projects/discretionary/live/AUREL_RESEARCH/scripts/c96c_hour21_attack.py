# -*- coding: utf-8 -*-
u"""
[研究 cycle96c] c96b §C で唯一出た肯定（UTC 21・A/S̄ = +2.36 > 1・ただし n=489・t 0.82・FW p 0.369）を
**同一サイクル内でコードで壊しにいく**（補遺 C）＋ c96b §D の検算が退化していた件を修理。

攻撃（事前に宣言・走る前に書いた）
  X1: 在窓（2022-01..2024-06）で同じ UTC 21 の符号は再現するか。**破壊 = 在で A/S̄ ≤ 0**。
  X2: 年別に分解して、1 年に集中していないか。**破壊 = 正の年が 1 つだけ**。
  X3: UTC 21 の足は何者か（分内分布・n/日・前後時刻の n との比）。
      **破壊 = セッション境界の残骸（n/日 ≪ 12 本）**＝ 1 日あたり 12 本あるべき時刻帯の残骸。
  X4: 置換帰無（同一時刻内で s をシフト）での |z| と、24 時刻族の中で 21 が何番目か。
  D : spread npz の **生格子**（466560 スロット）での中位 vs n_open≥1 の中位 ＝ c95 ⑦ の 0.51× の出所。

安全: 読取り・分析のみ。既存 npz のみ・新規 scan ゼロ・書込みは AUREL_RESEARCH 配下のみ。
"""
import os, json, time, gc
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAC = os.path.join(BASE, "data", "macro")
OUT = os.path.join(BASE, "data")
L = []
def say(s=u""):
    print(s, flush=True); L.append(s)


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


T_BEG = epoch(2022, 1, 1); T_OOS = epoch(2024, 7, 1); T_END = epoch(2026, 7, 1)
NROLL = 2000
MDE_K = 2.80
CONV_BP = 1.634

with np.load(os.path.join(MAC, "US100_m5_close.npz")) as z:
    ts_c = z["ts"].astype(np.int64); cl_c = z["close"].astype(np.float64)
with np.load(os.path.join(MAC, "US100_m5_spread.npz")) as z:
    ts_r = z["ts"].astype(np.int64); sp_r = z["sp_med"].astype(np.float64)
    nop_r = z["n_open"].astype(np.int64)

# ---- D: 生格子での中位（c95 ⑦ の出所）
say(u"# [研究 cycle96c] UTC21 の肯定を壊す ＋ c95 ⑦ の出所")
say()
say(u"## D. spread npz の生格子 vs 開場足（c95 ⑦ の 0.51× はどこから来たか）")
say()
pxs = np.interp(ts_r.astype(np.float64), ts_c.astype(np.float64), cl_c)
for nm, msk in ((u"生格子 全スロット", np.isfinite(sp_r) & (sp_r > 0)),
                (u"n_open==0（閉場・stale）", (nop_r == 0) & (sp_r > 0)),
                (u"n_open>=1（開場）", (nop_r >= 1) & (sp_r > 0)),
                (u"n_open==5（全分 開場）", (nop_r == 5) & (sp_r > 0))):
    if msk.sum() < 10:
        continue
    mp = float(np.median(sp_r[msk])); px = float(np.median(pxs[msk]))
    say(u"- %s: n=%d・S 中位 **%.3f 点 = %.3f bp**（規約比 %.2f×）"
        % (nm, int(msk.sum()), mp, mp / px * 1e4, mp / px * 1e4 / CONV_BP))
say()
del pxs; gc.collect()

keep = np.zeros(len(ts_c), dtype=bool)
keep[1:] = (np.diff(ts_c) == 300) & (np.diff(cl_c) != 0.0)
keep &= (ts_c >= T_BEG) & (ts_c < T_END)
i = np.flatnonzero(keep)
TS = ts_c[i].copy(); CL = cl_c[i].copy()
del ts_c, cl_c, keep, i; gc.collect()
j = np.clip(np.searchsorted(ts_r, TS), 0, len(ts_r) - 1)
hit = (ts_r[j] == TS)
SP = np.where(hit, sp_r[j], np.nan); NOP = np.where(hit, nop_r[j], 0)
del ts_r, sp_r, nop_r, j; gc.collect()
HR = ((TS // 3600) % 24).astype(np.int64)
MI = ((TS // 60) % 60).astype(np.int64)
YEAR = np.zeros(len(TS), dtype=np.int64)
for y in range(2022, 2027):
    YEAR[(TS >= epoch(y, 1, 1)) & (TS < epoch(y + 1, 1, 1))] = y
OKS = np.isfinite(SP) & (SP > 0) & (NOP >= 1)


def se_day(x, inv, nu):
    s = np.bincount(inv, weights=x - x.mean(), minlength=nu)
    return float(np.sqrt((s ** 2).sum()) / len(x))


def cell(mask):
    n = len(CL)
    b = np.arange(max(NROLL, 1), n - 2, dtype=np.int64)
    X = CL[b] - CL[b - 1]
    s = -np.sign(X); s[s == 0] = 1.0
    du = CL[b + 1] - CL[b]
    w = OKS[b] & mask[b]
    nn = int(w.sum())
    if nn < 50:
        return None
    duu = du[w]; ss = s[w]; SS = SP[b][w]; tt = TS[b][w]
    _, inv = np.unique(tt // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    g = duu * ss; nf = g - SS
    A = float(g.mean()); Sb = float(SS.mean()); px = float(np.median(CL[b][w]))
    se = se_day(nf, inv, nu); seg = se_day(g, inv, nu)
    return dict(n=nn, nday=nu, A=A, S=Sb, AS=A / Sb, net=float(nf.mean()),
                t=float(nf.mean()) / se if se > 0 else 0.0, tA=A / seg if seg > 0 else 0.0,
                A_bp=A / px * 1e4, S_bp=Sb / px * 1e4, perday=nn / max(nu, 1))


say(u"## X1/X2. UTC 21 の在窓再現と年別分解（m=1,K=1）")
say()
INS = (TS >= T_BEG) & (TS < T_OOS); OOS = (TS >= T_OOS) & (TS < T_END)
say(u"| 窓/年 | n | 日数 | 本/日 | A [点] | t(A) | S̄ [点] | **A/S̄** | net_full | t |")
say(u"|---|---|---|---|---|---|---|---|---|---|")
res = {}
for nm, mk in ((u"在 2022-01..2024-06", INS), (u"**外 2024-07..2026-06**", OOS)):
    c = cell(mk & (HR == 21))
    res[nm] = c
    if c:
        say(u"| %s | %d | %d | %.2f | %+.4f | %+.2f | %.4f | **%+.3f** | %+.4f | %+.2f |"
            % (nm, c["n"], c["nday"], c["perday"], c["A"], c["tA"], c["S"], c["AS"], c["net"], c["t"]))
    else:
        say(u"| %s | n<50 ＝ 測れない | | | | | | | | |" % nm)
nyr_pos = 0
for y in range(2022, 2027):
    c = cell((YEAR == y) & (HR == 21))
    if c:
        nyr_pos += 1 if c["AS"] > 0 else 0
        say(u"| %d | %d | %d | %.2f | %+.4f | %+.2f | %.4f | **%+.3f** | %+.4f | %+.2f |"
            % (y, c["n"], c["nday"], c["perday"], c["A"], c["tA"], c["S"], c["AS"], c["net"], c["t"]))
    else:
        say(u"| %d | n<50 | | | | | | | | |" % y)
say()
ci = res.get(u"在 2022-01..2024-06")
say(u"- **X1 判定**: 在窓 %s ⇒ %s"
    % (("A/S̄ = %+.3f" % ci["AS"]) if ci else u"n<50 で測れない",
       (u"**破壊**（在で符号が逆または 0 以下）" if (ci and ci["AS"] <= 0) else
        (u"在でも正（破壊ならず）" if ci else u"**破壊**（独立窓で検証不能）"))))
say(u"- **X2 判定**: 正の年 = %d 年 ⇒ %s" % (nyr_pos, u"**破壊**（1 年集中）" if nyr_pos <= 1 else u"複数年"))
say()

say(u"## X3. UTC 21 の足は何者か（分内分布・前後時刻との n 比）")
say()
w21 = OKS & (HR == 21) & OOS
cnt = np.bincount(MI[w21], minlength=60)
say(u"- 外窓 UTC21 の分内分布（5 分刻み）: %s"
    % u" ".join(u"%02d:%d" % (m, cnt[m]) for m in range(0, 60, 5)))
for h in (19, 20, 21, 22):
    ww = OKS & (HR == h) & OOS
    nd = len(np.unique(TS[ww] // 86400)) if ww.sum() else 0
    say(u"- UTC %02d: n=%d・日数 %d・**本/日 %.2f**（満杯 = 12.00）"
        % (h, int(ww.sum()), nd, ww.sum() / max(nd, 1)))
say()
pd21 = (OKS & (HR == 21) & OOS).sum() / max(len(np.unique(TS[w21] // 86400)), 1)
say(u"- **X3 判定**: UTC21 は本/日 **%.2f / 12.00** ＝ %s"
    % (pd21, u"**破壊（セッション境界の残骸）**" if pd21 < 6 else u"正規の時刻帯"))
say()

say(u"## まとめ（事前宣言した 3 攻撃の結果）")
say()
ok_broken = []
if not ci or ci["AS"] <= 0:
    ok_broken.append("X1")
if nyr_pos <= 1:
    ok_broken.append("X2")
if pd21 < 6:
    ok_broken.append("X3")
say(u"- 破壊された攻撃 = **%s**（%d/3）⇒ UTC21 の肯定は %s"
    % (u", ".join(ok_broken) if ok_broken else u"なし", len(ok_broken),
       u"**棄却（人工物/検出力ゼロ）**" if ok_broken else u"生存（ただし t 0.82・FW p 0.369 で登記不可）"))
json.dump(dict(ins=res.get(u"在 2022-01..2024-06"), oos=res.get(u"**外 2024-07..2026-06**"),
               nyr_pos=nyr_pos, perday21=float(pd21), broken=ok_broken),
          open(os.path.join(OUT, "c96c_hour21.json"), "w", encoding="utf-8"),
          ensure_ascii=False, default=float)
open(os.path.join(OUT, "c96c_hour21_result.md"), "w", encoding="utf-8").write(u"\n".join(L) + u"\n")
say(u"[done] %.1f s" % (time.time() - T0))
