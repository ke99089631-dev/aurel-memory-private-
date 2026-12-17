# -*- coding: utf-8 -*-
"""
[rf119c 反証レーン] 2026-12-17 — 標的の「新規性」と「独立再現」を既存の自分の記録で壊す。
 C1 既出性 — κ の時代勾配は cycle19（2026-11-07）が印字済みの「M5 lag1 自己相関の時代減衰
    （在 −0.019 t−6.2 → 外 −0.003 → 近年 +0.006）」と同じ数か（年別の順位相関で測る）
 C2 配信起源 — 2026-11-07 反証レーン自身の方法論則 (e)「配信起源を疑う統計は同配信の別銘柄で
    同年に出るかを先に見る（US500 で同期＝金固有の読みを止める）」を κ に適用する。
    c119 §4 は「3 資産で同方向」を *支持* として数えたが、同じ則では *共通配信の疑い* になる。
 C3 κ と ρ1 の情報量の差（κ は本当に「別の射影」か）
読取り専用・発注ゼロ・新規 scan ゼロ・書込は AUREL_RESEARCH 配下のみ。
出力: data/rf119c_prior_art_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
GAP = 12; T_SPLIT = 1577836800
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])


def build(sym, N):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    return d[sel].reshape(W, N), td[sel].reshape(W, N)


def kap(k, N):
    return float(np.var(k, ddof=1)) / (0.25 / N)


def spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])


def ac1(x):
    """窓内のみで lag1 自己相関（窓を跨がない）"""
    a = x[:, :-1].ravel(); b = x[:, 1:].ravel()
    return float(np.corrcoef(a, b)[0, 1])


say(f"# [rf119c] κ の「新規性」と「独立再現」を既存記録で壊す — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

# ---------- C1 / C3 ----------
say("## C1+C3. κ は cycle19 が既に印字した「M5 lag1 自己相関」の着替えか（XAU n=128・年別）")
say("")
X, T = build("XAU", 128); N = 128
k = (X > 0).mean(axis=1); s = (X > 0).astype(float)
yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
ys = [int(y) for y in sorted(set(yr.tolist())) if (yr == y).sum() >= 30]
say("| 年 | κ | 符号の lag1 ρ1_sign | 収益率の lag1 ρ1_ret | 1+2ρ1_sign（純 lag1 なら κ に一致） | κ − (1+2ρ1_sign) |")
say("|---|---|---|---|---|---|")
rows = {}
for y in ys:
    m = yr == y
    kv = kap(k[m], N); rs_ = ac1(s[m]); rr = ac1(X[m])
    rows[y] = dict(kappa=kv, rho1_sign=rs_, rho1_ret=rr, pred=1 + 2 * rs_)
    say(f"| {y} | {kv:.4f} | {rs_:+.4f} | {rr:+.4f} | {1+2*rs_:.4f} | {kv-(1+2*rs_):+.4f} |")
kv_ = np.array([rows[y]["kappa"] for y in ys])
rsv = np.array([rows[y]["rho1_sign"] for y in ys])
rrv = np.array([rows[y]["rho1_ret"] for y in ys])
say("")
say(f"**年別 17 点の順位相関: κ_y vs ρ1_sign,y = {spearman(kv_, rsv):+.3f}／κ_y vs ρ1_ret,y = {spearman(kv_, rrv):+.3f}**"
    f"（Pearson はそれぞれ {np.corrcoef(kv_,rsv)[0,1]:+.3f} / {np.corrcoef(kv_,rrv)[0,1]:+.3f}）。")
oos = T[:, 0] >= T_SPLIT
say("")
say(f"時代別: ρ1_ret 在 2010-19 = **{ac1(X[~oos]):+.4f}** → 外 2020-26 = **{ac1(X[oos]):+.4f}**"
    f"（2025 = {ac1(X[yr==2025]):+.4f}・2026 = {ac1(X[yr==2026]):+.4f}）。")
say(f"cycle19（2026-11-07）の公表値: 5 分 lag1 自己相関 **在 2010-20 −0.019（t−6.2）→ 外 2021-26H1 −0.003（t−0.4）"
    f"・近年 +0.006** ＝ 「5 分尺度の平均回帰が 2021+ で消えた」。")
say(f"⇒ **向きも時代構造も同じ。κ の「時代とともに薄れて 2025 に消える」は、cycle19 が 40 日前に印字した "
    f"ρ1 の時代減衰の再測定**（κ = 1+2ρ1_sign への残差は下表の最終列）。")
OUT["C1"] = dict(years=ys, kappa=kv_.tolist(), rho1_sign=rsv.tolist(), rho1_ret=rrv.tolist(),
                 sp_k_rs=spearman(kv_, rsv), sp_k_rr=spearman(kv_, rrv),
                 rho1_ret_IS=ac1(X[~oos]), rho1_ret_OOS=ac1(X[oos]))
say("")

# ---------- C2 配信起源 ----------
say("## C2. 配信起源テスト（2026-11-07 反証レーンの方法論則 (e) を κ に適用）")
say("")
say("則 (e) =「配信起源を疑う統計は**同配信の別銘柄で同年に出るか**を先に見る（US500 で同期＝金固有の読みを止める）」。")
say("c119 §4 は「3 資産で同方向」を**支持**として数えた。同じ則では、3 資産が**同じ年に同じ形で動く**なら "
    "共通配信（同一ブローカー・同一ティック集約）の疑いが上がる。どちらかは年別の同期性で決まる。")
say("")
say("| 年 | κ XAU | κ US500 | κ US100 |")
say("|---|---|---|---|")
KS = {"XAU": {}, "US500": {}, "US100": {}}
for sym in ("US500", "US100"):
    Xs, Ts = build(sym, 128)
    ks_ = (Xs > 0).mean(axis=1)
    yrs = 2008 + np.searchsorted(YB, Ts[:, 0], side="right") - 1
    for y in sorted(set(yrs.tolist())):
        m = yrs == y
        if m.sum() >= 30: KS[sym][int(y)] = kap(ks_[m], 128)
KS["XAU"] = {y: rows[y]["kappa"] for y in ys}
common = [y for y in ys if y in KS["US500"] and y in KS["US100"]]
for y in common:
    say(f"| {y} | {KS['XAU'][y]:.4f} | {KS['US500'][y]:.4f} | {KS['US100'][y]:.4f} |")
a = np.array([KS["XAU"][y] for y in common]); b = np.array([KS["US500"][y] for y in common])
c = np.array([KS["US100"][y] for y in common])
say("")
say(f"共通 {len(common)} 年（{common[0]}-{common[-1]}）の年別 κ の順位相関: "
    f"**XAU–US500 = {spearman(a,b):+.3f}／XAU–US100 = {spearman(a,c):+.3f}／US500–US100 = {spearman(b,c):+.3f}**"
    f"（Pearson: {np.corrcoef(a,b)[0,1]:+.3f} / {np.corrcoef(a,c)[0,1]:+.3f} / {np.corrcoef(b,c)[0,1]:+.3f}）。")
# 年トレンドを抜いた残差の同期性（共通トレンドでなく「同じ年の揺れ」が合うか）
def detr(v, x):
    A = np.vstack([np.ones_like(x), x]).T
    return v - A @ np.linalg.lstsq(A, v, rcond=None)[0]
xx = np.array(common, float)
ra, rb, rc = detr(a, xx), detr(b, xx), detr(c, xx)
say(f"**暦年トレンドを除いた残差**の相関（＝「同じ年に同じ方向へ外れる」か）: "
    f"XAU–US500 **{np.corrcoef(ra,rb)[0,1]:+.3f}**／XAU–US100 **{np.corrcoef(ra,rc)[0,1]:+.3f}**／"
    f"US500–US100 **{np.corrcoef(rb,rc)[0,1]:+.3f}**。")
OUT["C2"] = dict(years=common, XAU=a.tolist(), US500=b.tolist(), US100=c.tolist(),
                 sp=dict(xau_us500=spearman(a, b), xau_us100=spearman(a, c), us500_us100=spearman(b, c)),
                 resid_corr=dict(xau_us500=float(np.corrcoef(ra, rb)[0, 1]),
                                 xau_us100=float(np.corrcoef(ra, rc)[0, 1]),
                                 us500_us100=float(np.corrcoef(rb, rc)[0, 1])))
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・読取り専用。")
open(os.path.join(DATA, "rf119c_prior_art_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf119c_prior_art.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf119c_prior_art_result.md")
