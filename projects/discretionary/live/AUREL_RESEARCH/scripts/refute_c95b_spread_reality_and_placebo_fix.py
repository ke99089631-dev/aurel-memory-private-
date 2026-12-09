# -*- coding: utf-8 -*-
u"""
[REFUTE cycle95 / b] (1) コスト規約を**実測**で殴る（c95 §7-2 の借金と ⑦ の「2 倍過大課金」）
                     (2) 私自身の refute_c95a A6（族プラセボ）の**事前固定ミス**を訂正して引き直す
================================================================================================
B で殴る対象
  ⑤ 「XAU 必要往復 0.0466 USD vs 実クオート 0.16 USD ＝ 3.43 倍狭い会場が必要」
     → S=0.16 USD は c92 以来の**規約**で、c95 §7-2 が「12.4 年に外挿した借金」と自己登記している。
  ⑦ 「US100 の 1.634 bp は実測（sp_med 中位 0.836 bp）の 2 倍以上 ＝ c89 以来の過大課金・0.51× は上界」
  §1-(a) 「R 単位の平均は固定コストの族で優位を**系統的に**過小評価する（USD/R 係数 1.2〜1.7×）」

★私の事前固定（走る前に書く）

 B1【実測スプレッドの水準】本番 `spread_log.jsonl`（**読取りのみ**・2026-09-24〜2026-12-09・25 秒間隔
    256,586 本・XAU bid と spread_pt）で、加法コストに正しい集計量 = **平均**を測る。
    **破壊条件 = mean(spread) / 0.16 >= 1.10**（＝ c95 の S が 10% 以上甘い）。
    予想 B1: 中位は 0.16 に一致し平均は 1.05〜1.10×（分布が右に裾を持つため）⇒ 境界。

 B2【★反転の瞬間のスプレッド】コストは E[S·1{flip}] = **E[S\\|flip]·P(flip)** であって S_med·ρ ではない。
    反転規則は 1 本足の符号が変わる所で発火し、スプレッド拡大も価格変化の大きい所で起きる。
    log から M5 足を再構成して **E[S\\|flip]/E[S]** を測る。
    **破壊条件 = E[S\\|flip]/E[S] >= 1.15**（＝ 必要倍率が 15% 以上悪化し、⑤ の数字は条件無視の産物）。
    予想 B2: 1.0〜1.2（弱い正の相関を予想）。

 B3【⑦ の「2 倍過大課金」を殴る】`US100_m5_spread.npz` の sp_med を (i) **平均**（加法コストに正しい）、
    (ii) **n_open > 0 の開場足のみ**、(iii) **(1,2) セルの flip 足のみ**、(iv) sp_max（テイカーが
    5 分足終値で成行を出した時の上界）で引き直す。
    **破壊条件 = 「開場足・flip 条件付き・平均」で測った実測往復が 1.634 bp 以上**
    （＝ ⑦ の「2 倍過大課金」は中位という集計量の選択の産物で、過大課金ではない）。
    予想 B3: 開場足に限ると中位は下がる（c95 の予想どおり）が、**平均と flip 条件付けで戻る**。境界。

 B4【同時刻価格でのコスト（先読みの正しい除去）】c95 は bp→USD を**窓全体の中位価格**で行った
    （refute_c95a A8 で US500 8.59→6.13×・US100 9.69→6.35× と判明）。正しいのは同時刻価格
    **E[cost] = bp·E[CL·flip]**。これで必要倍率を引き直す（先読みゼロ・近似ゼロ）。

 B5【★私の A6 の事前固定ミスの訂正】refute_c95a A6 は「必要倍率 <= 見出し値」を 64 セル横断で数えたが、
    **必要倍率は K とともに機械的に小さくなる**（A は K で伸び、門 S·ρ は伸びない）。K=288 では
    位相 0 の必要倍率が 0.03〜0.18× になり、情報が無くても条件を満たす。⇒ A6 の配達確率 0.59 は
    **私の指標の K 交絡**で、c95 を殴る力を持たない。訂正版を 2 本引く:
      B5-a: **(1,2) セル単独**の円環シフト帰無での必要倍率の分位（見出しの 3.43× は偶然のどこか）
      B5-b: **K <= 4 の 24 セル族**（門が実際に効く範囲）に限った配達確率
    **破壊条件 = B5-a の片側 p >= 0.05 または B5-b の配達確率 >= 0.20。**
    予想 B5: B5-a は p < 0.01（情報自体は本物）・B5-b は 0.05〜0.20。

 B6【(a) の「系統的」を殴る】refute_c95a A7 の USD/R 比は 12 組で 0.71〜2.46× と**両方向に振れた**。
    全 384 セルで比を引き、**1 未満の割合**を印字。**破壊条件 = 1 未満が 25% 以上**（＝「系統的に
    過小評価」は誤りで、符号は族と窓で決まる）。

安全: 読取り・分析のみ。`spread_log.jsonl` は**読取りのみ**（本番台帳・編集しない）。
      既存 npz + 既存 JSON のみ・新規 M5 scan ゼロ・発注/デモ発注なし・執行機/ライブサーバ/schtask 不触・
      プロップ(g4_)不読・秘密非参照・外部通信なし。書込みは AUREL_RESEARCH/data 配下のみ。
"""
import os, gc, json, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(_HERE)
MAC = os.path.join(BASE, "data", "macro")
DAT = os.path.join(BASE, "data")
LIVE = os.path.dirname(BASE)                       # discretionary/live（本番・読取りのみ）
OUT = os.path.join(DAT, "refute_c95b_result.md")
RNG = np.random.default_rng(95002)

NROLL = 2000
MS = [1, 2, 4, 8, 16, 48, 144, 288]
KS = [1, 2, 4, 8, 16, 48, 144, 288]
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
NSHIFT = 1000
HEAD_XAU = 3.43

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


def load_lean(name):
    with np.load(os.path.join(MAC, "%s.npz" % name)) as z:
        ts = z["ts"].astype(np.int64); cl = z["close"].astype(np.float64)
    keep = np.zeros(len(ts), dtype=bool)
    keep[1:] = (np.diff(ts) == 300) & (np.diff(cl) != 0.0)
    keep &= (ts >= T_BEG) & (ts < T_END)
    i = np.flatnonzero(keep)
    return ts[i].copy(), cl[i].copy()


def blocks_phase0(TS, CL, m, K, lo, hi, SG):
    n = len(CL); b0 = max(NROLL, m); nb = (n - b0 - 1) // K
    if nb < 200:
        return None
    b = b0 + np.arange(nb, dtype=np.int64) * K
    sg = SG[b]; ok = np.isfinite(sg) & (sg > 0)
    s = -np.sign(CL[b] - CL[b - m]); s[s == 0] = 1.0
    du = CL[b + K] - CL[b]; te = TS[b]
    fl = np.ones(nb); fl[1:] = (s[1:] != s[:-1]).astype(float)
    w = ok & (te >= lo) & (te < hi)
    if int(w.sum()) < 200:
        return None
    return dict(b=b[w], du=du[w], s=s[w], fl=fl[w], te=te[w], px=CL[b][w])


say(u"# [REFUTE cycle95 / b] コスト規約を実測で殴る ＋ 私の A6 の事前固定ミスの訂正")
say()
say(u"事前固定は `scripts/refute_c95b_spread_reality_and_placebo_fix.py` の docstring（走る前に書いた・改変なし）。")
say()

# ================================================================ B1/B2 本番 spread_log（読取りのみ）
say(u"## B1/B2. XAU の実測スプレッド（本番 `spread_log.jsonl` を**読取りのみ**）")
say()
P = os.path.join(LIVE, "spread_log.jsonl")
ts_l = []; sp_l = []; bd_l = []; hr_l = []
with open(P, "r", encoding="utf-8") as f:
    for line in f:
        try:
            d = json.loads(line)
        except Exception:
            continue
        ts_l.append(d["ts"]); sp_l.append(d["spread_pt"]); bd_l.append(d["bid"]); hr_l.append(d["jst_hour"])
TSL = np.asarray(ts_l, dtype=np.int64); SPL = np.asarray(sp_l, dtype=np.float64)
BDL = np.asarray(bd_l, dtype=np.float64); HRL = np.asarray(hr_l, dtype=np.int64)
del ts_l, sp_l, bd_l, hr_l
o = np.argsort(TSL, kind="stable")
TSL, SPL, BDL, HRL = TSL[o], SPL[o], BDL[o], HRL[o]
dow = ((TSL // 86400) + 4) % 7          # 0=Mon .. 6=Sun（1970-01-01 = Thu）
stale = np.zeros(len(BDL), dtype=bool); stale[1:] = (np.diff(BDL) == 0.0)
say(u"- 被覆 %s .. %s ／ %d 本 ／ 中位サンプル間隔 %.0f s"
    % (datetime.fromtimestamp(int(TSL[0]), timezone.utc).strftime("%Y-%m-%d %H:%M"),
       datetime.fromtimestamp(int(TSL[-1]), timezone.utc).strftime("%Y-%m-%d %H:%M"),
       len(TSL), float(np.median(np.diff(TSL)))))
say(u"- bid 不変（stale・休場の可能性）= **%.1f%%**／土日 UTC の本数 = %d（%.1f%%）"
    % (100.0 * stale.mean(), int(((dow == 5) | (dow == 6)).sum()), 100.0 * ((dow == 5) | (dow == 6)).mean()))
live = ~stale
say(u"- 以下は **stale 除去後**（bid が動いた観測のみ・開場の代理）を主とし、全件も併記。")
say()
say(u"| 標本 | n | 中位 | **平均** | p75 | p90 | p99 | 最大 | > 0.16 の割合 | 平均/0.16 |")
say(u"|---|---|---|---|---|---|---|---|---|---|")
for lab, msk in ((u"全件", np.ones(len(SPL), dtype=bool)), (u"stale 除去", live)):
    x = SPL[msk]
    say(u"| %s | %d | %.4f | **%.4f** | %.4f | %.4f | %.4f | %.4f | %.1f%% | **%.3f×** |"
        % (lab, len(x), float(np.median(x)), float(x.mean()), float(np.percentile(x, 75)),
           float(np.percentile(x, 90)), float(np.percentile(x, 99)), float(x.max()),
           100.0 * float((x > 0.16).mean()), float(x.mean()) / 0.16))
say()
say(u"### JST 時間帯別（stale 除去）")
say(u"| JST hour | n | 中位 | 平均 | p90 |")
say(u"|---|---|---|---|---|")
for h in range(24):
    x = SPL[live & (HRL == h)]
    if len(x) < 50:
        continue
    say(u"| %02d | %d | %.4f | %.4f | %.4f |" % (h, len(x), float(np.median(x)), float(x.mean()), float(np.percentile(x, 90))))
say()
mean_live = float(SPL[live].mean())
brk_b1 = (mean_live / 0.16) >= 1.10
say(u"- **B1 破壊条件**（mean/0.16 >= 1.10）: **%s**（実測 %.3f×・全件 %.3f×）"
    % (u"成立＝破壊" if brk_b1 else u"不成立", mean_live / 0.16, float(SPL.mean()) / 0.16))
say()

# -------- B2: log から M5 足を再構成し flip 条件付きスプレッド
say(u"### B2. 反転の瞬間のスプレッド（log から M5 足を再構成）")
say()
bk = TSL // 300
uq, first = np.unique(bk, return_index=True)
last = np.r_[first[1:], len(bk)] - 1
cl5 = BDL[last]; ts5 = uq * 300
sp5 = np.zeros(len(uq))
for i in range(len(uq)):
    sp5[i] = np.median(SPL[first[i]:last[i] + 1])
cont = np.zeros(len(uq), dtype=bool); cont[1:] = (np.diff(ts5) == 300) & (np.diff(cl5) != 0.0)
say(u"- 再構成 M5 足 = %d 本（連続かつ終値変化 = %d 本・%.1f%%）" % (len(uq), int(cont.sum()), 100.0 * cont.mean()))
idx = np.flatnonzero(cont)
C = cl5[idx]; SP = sp5[idx]; TT = ts5[idx]
say()
say(u"| (m,K) | ブロック n | E[S] | **E[S\\|flip]** | **比** | E[S\\|flip=0] | ρ_eff | 必要倍率の悪化係数 |")
say(u"|---|---|---|---|---|---|---|---|")
B2 = {}
for (m, K) in ((1, 1), (1, 2), (2, 2), (1, 4)):
    nb = (len(C) - 1 - 1) // K
    if nb < 50:
        continue
    b = np.arange(nb, dtype=np.int64) * K + max(m, 1)
    b = b[(b + K) < len(C)]
    s = -np.sign(C[b] - C[b - m]); s[s == 0] = 1.0
    fl = np.ones(len(b)); fl[1:] = (s[1:] != s[:-1]).astype(float)
    spb = SP[b]
    e_all = float(spb.mean()); e_fl = float(spb[fl > 0].mean()); e_nf = float(spb[fl == 0].mean())
    B2[(m, K)] = (e_all, e_fl, e_fl / e_all)
    say(u"| (%d,%d) | %d | %.4f | **%.4f** | **%.3f×** | %.4f | %.4f | %.3f× |"
        % (m, K, len(b), e_all, e_fl, e_fl / e_all, e_nf, float(fl.mean()), e_fl / 0.16))
say()
r_fl = B2.get((1, 2), (0, 0, float("nan")))[2]
brk_b2 = np.isfinite(r_fl) and r_fl >= 1.15
say(u"- **B2 破壊条件**（E[S\\|flip]/E[S] >= 1.15）: **%s**（(1,2) 実測 %.3f×）"
    % (u"成立＝破壊" if brk_b2 else u"不成立", r_fl))
corr = B2.get((1, 2), (0.16, 0.16, 1.0))[1] / 0.16
say(u"- **⑤ の必要倍率を実測コストで引き直す**: 3.43× × (E[S\\|flip]/0.16 = **%.3f×**) = **%.2f×**"
    % (corr, 3.43 * corr))
say(u"  ただし log の被覆（2026-09〜12）は c95 の外窓（2021-01〜2026-06）と**重ならない**。")
say(u"  ⇒ 使えるのは**水準比の移送**のみで、外窓の実測ではない（§不確実性に登記）。")
say()
del TSL, SPL, BDL, HRL, bk, uq, first, last, cl5, sp5, cont
gc.collect()

# ================================================================ B3 US100 の ⑦ を殴る
say(u"## B3. ⑦「US100 の 1.634 bp は実測の 2 倍以上」を殴る — 中位は加法コストの集計量ではない")
say()
with np.load(os.path.join(MAC, "US100_m5_spread.npz")) as z:
    sts = z["ts"].astype(np.int64); smed = z["sp_med"].astype(np.float64)
    smax = z["sp_max"].astype(np.float64); nopen = z["n_open"].astype(np.int64)
ok = np.isfinite(smed) & (smed > 0)
sts_, smed_, smax_, nop_ = sts[ok], smed[ok], smax[ok], nopen[ok]
TSu, CLu = load_lean("US100_m5_close")
j = np.searchsorted(sts_, TSu)
j2 = np.clip(j, 0, len(sts_) - 1)
same = (j < len(sts_)) & (sts_[j2] == TSu)
say(u"- sp_med 被覆 %s..%s（%d 本）／close と時刻一致 %d 本"
    % (datetime.fromtimestamp(int(sts_[0]), timezone.utc).strftime("%Y-%m-%d"),
       datetime.fromtimestamp(int(sts_[-1]), timezone.utc).strftime("%Y-%m-%d"), len(sts_), int(same.sum())))
spm = smed_[j2]; spx = smax_[j2]; nop = nop_[j2]
px = CLu
say(u"- n_open の分布: 0 本 = %.1f%%／1〜 = %.1f%%（n_open>0 ＝ 開場足）"
    % (100.0 * float((nop[same] == 0).mean()), 100.0 * float((nop[same] > 0).mean())))
say()
say(u"| 集計 | 標本 | n | sp [点] | **bp** | 1.634 bp との比 |")
say(u"|---|---|---|---|---|---|")
rows = []
for lab, msk, arr, agg in (
        (u"中位（c95 ⑦ が使った量）", same, spm, "med"),
        (u"**平均**（加法コストに正しい）", same, spm, "mean"),
        (u"中位・開場足のみ(n_open>0)", same & (nop > 0), spm, "med"),
        (u"**平均・開場足のみ**", same & (nop > 0), spm, "mean"),
        (u"平均・開場足・sp_max（成行の上界）", same & (nop > 0), spx, "mean")):
    x = arr[msk]; p = px[msk]
    v = float(np.median(x)) if agg == "med" else float(x.mean())
    bp = 1e4 * (float(np.median(x / p)) if agg == "med" else float((x / p).mean()))
    rows.append((lab, bp))
    say(u"| %s | — | %d | %.4f | **%.3f** | %.2f× |" % (lab, int(msk.sum()), v, bp, bp / 1.634))
# flip 条件付き（(1,2) セル・外窓）
SGu = sigma1(CLu)
blk = blocks_phase0(TSu, CLu, 1, 2, T_OOS, T_END, SGu)
bb = blk["b"]
msk_b = same[bb] & (nop[bb] > 0)
sp_b = spm[bb][msk_b] / CLu[bb][msk_b] * 1e4
fl_b = blk["fl"][msk_b]
if msk_b.sum() > 200:
    e_all = float(sp_b.mean()); e_fl = float(sp_b[fl_b > 0].mean())
    say(u"| **平均・開場足・(1,2) の flip 足のみ** | 外窓 | %d | — | **%.3f** | **%.2f×** |"
        % (int((fl_b > 0).sum()), e_fl, e_fl / 1.634))
    say(u"| 平均・開場足・(1,2) の全ブロック | 外窓 | %d | — | %.3f | %.2f× |"
        % (int(msk_b.sum()), e_all, e_all / 1.634))
    rows.append((u"flip 条件付き平均", e_fl))
    brk_b3 = e_fl >= 1.634
else:
    e_fl = float("nan"); brk_b3 = False
say()
say(u"- **B3 破壊条件**（開場足・flip 条件付き・平均 >= 1.634 bp）: **%s**（実測 %.3f bp = %.2f×）"
    % (u"成立＝破壊" if brk_b3 else u"不成立", e_fl, e_fl / 1.634))
say()

# ================================================================ B4 同時刻価格コスト
say(u"## B4. 同時刻価格でのコスト（bp→USD の先読みを完全に除去）")
say()
say(u"c95: E[cost] = bp·median(px_窓)·ρ（窓全体の中位 ＝ 先読み）／正しい: E[cost] = bp·E[px_t·flip_t]")
say()
say(u"| 銘柄 | 窓 | c95 の S·ρ | **同時刻 bp·E[px·flip]** | c95 必要倍率 | **同時刻 必要倍率** | 比 |")
say(u"|---|---|---|---|---|---|---|")
for nm, fn in (("US500", "US500_m5_close"), ("US100", "US100_m5_close")):
    TS, CL = load_lean(fn)
    SG = sigma1(CL)
    mo = TS >= T_OOS
    pxf = float(np.median(CL[~mo])); pxo = float(np.median(CL[mo])); del mo
    for tag, lo, hi, Sc in (("ins", T_BEG, T_OOS, SPREAD_BP[nm] * 1e-4 * pxf),
                            ("oos", T_OOS, T_END, SPREAD_BP[nm] * 1e-4 * pxo)):
        bl = blocks_phase0(TS, CL, 1, 2, lo, hi, SG)
        if bl is None:
            continue
        A = float((bl["du"] * bl["s"]).mean())
        adm = A - float(bl["du"].mean()) * float(bl["s"].mean())
        rho = float(bl["fl"].mean())
        cost_c95 = Sc * rho
        cost_now = SPREAD_BP[nm] * 1e-4 * float((bl["px"] * bl["fl"]).mean())
        say(u"| %s | %s | %.5f | **%.5f** | %.2f× | **%.2f×** | %.3f× |"
            % (nm, tag, cost_c95, cost_now, cost_c95 / adm, cost_now / adm, cost_now / cost_c95))
    del TS, CL, SG
    gc.collect()
say()

# ================================================================ B5 A6 の訂正
say(u"## B5. ★私自身の事前固定ミスの訂正 — refute_c95a A6 は K 交絡で無効だった")
say()
say(u"A6 は「必要倍率 <= 見出し値」を 64 セル横断で数えた。だが **必要倍率 = S·ρ/A_dm は K とともに")
say(u"機械的に小さくなる**（A は K で伸び、門 S·ρ は伸びない）。実測（位相 0・外窓）の K 別中位:")
say()
TSx, CLx = load_lean("XAU_m5_ohlc")
SGx = sigma1(CLx)
say(u"| K | A_dm>0 のセル数 | 必要倍率の中位 | 必要倍率の最小 |")
say(u"|---|---|---|---|")
CELLS = {}
for K in KS:
    ms = []
    for m in MS:
        bl = blocks_phase0(TSx, CLx, m, K, T_OOS, T_END, SGx)
        if bl is None:
            continue
        A = float((bl["du"] * bl["s"]).mean())
        adm = A - float(bl["du"].mean()) * float(bl["s"].mean())
        rho = float(bl["fl"].mean())
        _, inv = np.unique(bl["te"] // 86400, return_inverse=True)
        inv = inv.astype(np.int64); nu = int(inv.max()) + 1
        seg = se_day(bl["du"] * bl["s"], inv, nu)
        CELLS[(m, K)] = dict(adm=adm, rho=rho, se=seg, n=len(bl["du"]),
                             du=bl["du"], s=bl["s"], mu_du=float(bl["du"].mean()),
                             mu_s=float(bl["s"].mean()))
        if adm > 0:
            ms.append(0.16 / (adm / rho))
    if ms:
        say(u"| %d | %d | %.2f× | %.2f× |" % (K, len(ms), float(np.median(ms)), float(np.min(ms))))
say()
say(u"⇒ K=288 では情報が無くても必要倍率が 1 を切る。A6 の配達確率 0.59 は**私の指標の欠陥**で、")
say(u"  c95 を殴る力を持たない（**私の事前固定ミス 1 件目・自分で破壊**）。訂正版 2 本:")
say()
PHI = RNG.uniform(0.02, 0.98, NSHIFT)
# B5-a: (1,2) 単独
c = CELLS[(1, 2)]
nn = len(c["du"])
fy = np.fft.rfft(c["du"], n=nn); fs = np.fft.rfft(c["s"], n=nn)
cr = np.fft.irfft(np.conj(fy) * fs, n=nn) / nn
adm_orb = cr - c["mu_du"] * c["mu_s"]
mult_orb = np.where(adm_orb > 0, 0.16 / (adm_orb / c["rho"]), np.inf)
p_a = float(((adm_orb >= c["adm"]) & (np.arange(nn) != 0)).sum()) / (nn - 1)
reach = float(np.max(np.abs(adm_orb)) / c["se"])
say(u"### B5-a. (1,2) 単独の円環シフト帰無（**全 %d シフトを FFT で全数展開**・標本誤差ゼロ）" % nn)
say(u"| 量 | 値 |")
say(u"|---|---|")
say(u"| 観測 A_dm | %+.6f |" % c["adm"])
say(u"| 帰無 A_dm の sd | %.6f |" % float(adm_orb.std(ddof=1)))
say(u"| **片側 厳密 p（A_dm >= 観測）** | **%.5f** |" % p_a)
say(u"| 軌道で到達可能な max\\|A_dm\\|/SE（refute_c93a の盲目検査） | %.2f |" % reach)
say(u"| 必要倍率 <= 3.43× を満たすシフトの割合 | %.4f |" % float((mult_orb <= HEAD_XAU).mean()))
say()
# B5-b: K<=4 の 24 セル族（共有 φ）
sub = [(m, K) for (m, K) in CELLS if K <= 4]
MULT = []; TINF = []
for key in sub:
    c2 = CELLS[key]
    n2 = len(c2["du"])
    fy = np.fft.rfft(c2["du"], n=n2); fs = np.fft.rfft(c2["s"], n=n2)
    cr = np.fft.irfft(np.conj(fy) * fs, n=n2) / n2
    idx = (PHI * n2).astype(np.int64) % n2
    idx[idx == 0] = 1
    ad = cr[idx] - c2["mu_du"] * c2["mu_s"]
    MULT.append(np.where(ad > 0, 0.16 / (ad / c2["rho"]), np.inf))
    TINF.append(ad / c2["se"] if c2["se"] > 0 else np.zeros(NSHIFT))
    del fy, fs, cr
MULT = np.vstack(MULT); TINF = np.vstack(TINF)
good = (TINF >= 2.0) & np.isfinite(MULT) & (MULT <= HEAD_XAU)
deliver = float((good.sum(axis=0) > 0).mean())
real_hit = sum(1 for key in sub
               if CELLS[key]["adm"] > 0 and CELLS[key]["se"] > 0
               and CELLS[key]["adm"] / CELLS[key]["se"] >= 2.0
               and 0.16 / (CELLS[key]["adm"] / CELLS[key]["rho"]) <= HEAD_XAU)
say(u"### B5-b. K <= 4 の %d セル族（門が実際に効く範囲・共有 φ %d 本）" % (len(sub), NSHIFT))
say(u"| 量 | 値 |")
say(u"|---|---|")
say(u"| 実測で「A_dm>0 ∧ t_info>=2 ∧ 必要倍率<=3.43×」を満たすセル | **%d / %d** |" % (real_hit, len(sub)))
say(u"| **プラセボでの配達確率** | **%.3f** |" % deliver)
say(u"| プラセボ max t_info の 95%% 点 | %+.2f |" % float(np.percentile(TINF.max(axis=0), 95)))
say(u"| プラセボ 必要倍率 min の中位 | %.2f× |" % float(np.nanmedian(np.where(np.isfinite(MULT), MULT, np.nan).min(axis=0))))
say()
brk_b5 = (p_a >= 0.05) or (deliver >= 0.20)
say(u"- **B5 破壊条件**（B5-a の p >= 0.05 または B5-b の配達確率 >= 0.20）: **%s**（p %.5f・配達 %.3f）"
    % (u"成立＝破壊" if brk_b5 else u"不成立＝私の攻撃は失敗（情報は本物）", p_a, deliver))
say()

# ================================================================ B6 (a) の「系統的」
say(u"## B6. §1-(a)「R 単位は**系統的に**過小評価する（USD/R 係数 1.2〜1.7×）」を殴る")
say()
J = json.load(open(os.path.join(DAT, "c95_cells.json"), encoding="utf-8"))
say(u"USD 空間の情報 t（c95 が報告）と R 空間の情報 t の比を全セルで引く。")
say(u"| 銘柄 | 窓 | セル数 | 比の中位 | 比 < 1 の割合 | 比の最小 | 比の最大 |")
say(u"|---|---|---|---|---|---|---|")
tot = []; cnt_lo = 0; cnt = 0
for nm, fn in (("XAU", "XAU_m5_ohlc"), ("US500", "US500_m5_close"), ("US100", "US100_m5_close")):
    TS, CL = load_lean(fn); SG = sigma1(CL)
    mo = TS >= T_OOS
    pxf = float(np.median(CL[~mo])); pxo = float(np.median(CL[mo])); del mo
    for tag, lo, hi, S in (("ins", T_BEG, T_OOS, 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf),
                           ("oos", T_OOS, T_END, 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo)):
        rs = []
        for m in MS:
            for K in KS:
                bl = blocks_phase0(TS, CL, m, K, lo, hi, SG)
                if bl is None:
                    continue
                cj = J["cells"][nm].get("%d_%d_%s" % (m, K, tag))
                if cj is None or abs(cj["t_info"]) < 1e-9:
                    continue
                # R 空間（σ₁√K で割る）
                n0 = len(bl["du"])
                b = bl["b"]
                rr = SG[b] * np.sqrt(K)
                gR = bl["du"] * bl["s"] / rr
                _, inv = np.unique(bl["te"] // 86400, return_inverse=True)
                inv = inv.astype(np.int64); nu = int(inv.max()) + 1
                se = se_day(gR, inv, nu)
                ctr = float((bl["du"] / rr).mean()) * float(bl["s"].mean())
                tR = (float(gR.mean()) - ctr) / se if se > 0 else 0.0
                rs.append(tR / cj["t_info"])
        if rs:
            rs = np.asarray(rs)
            tot.append(rs)
            cnt_lo += int((rs < 1).sum()); cnt += len(rs)
            say(u"| %s | %s | %d | %.2f× | %.1f%% | %.2f× | %.2f× |"
                % (nm, tag, len(rs), float(np.median(rs)), 100.0 * float((rs < 1).mean()),
                   float(rs.min()), float(rs.max())))
    del TS, CL, SG
    gc.collect()
say()
frac_lo = cnt_lo / float(cnt)
say(u"- **B6 破壊条件**（比 < 1 が 25%% 以上）: **%s**（実測 %.1f%% ＝ %d/%d セル）"
    % (u"成立＝破壊" if frac_lo >= 0.25 else u"不成立", 100.0 * frac_lo, cnt_lo, cnt))
say()
say(u"所要 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE %s" % OUT)
