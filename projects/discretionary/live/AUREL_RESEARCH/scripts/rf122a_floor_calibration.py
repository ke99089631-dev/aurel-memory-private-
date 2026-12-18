# -*- coding: utf-8 -*-
"""
[rf122 反証レーン] 2026-12-18 — cycle122 が「採択」した道具 `se(k)=k*sqrt(2/(W-1))` を壊しにいく

事前固定 = data/rf122_prereg.md（数字を見る前に保存済み）
本ファイル = P1(尖度) / P2(系列依存) / P3(ブロック長の階段) / P4(W 外挿の直接測定) / P5(看板の再判定)

窓の作り方は c122b の build() を逐語で再利用（セッション内・非重複・非零 bar のみ）。
読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf122a_floor_calibration_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
ASSETS = ["XAU", "US500", "US100"]
SPLIT = calendar.timegm((2020, 1, 1, 0, 0, 0, 0, 0, 0))   # c119-c121 の看板と同じ分割


def build(sym, n=128, gap=12):
    """c122b/c121 と逐語で同じ窓生成。戻り値 = (窓先頭ts, up_fraction)"""
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; Wn = len(sel) // n
    dd = d[sel].reshape(Wn, n)
    up = (dd > 0).sum(axis=1) / n
    return td[sel].reshape(Wn, n)[:, 0], up


def kappa(u, n=128):
    return float(np.var(u, ddof=1) / (0.25 / n))


def se_analytic(u, n=128):
    """c122 が採択した床（1 シグマ）"""
    W = len(u)
    return kappa(u, n) * np.sqrt(2.0 / (W - 1))


say(f"# [rf122a] 採択された床の公式 `se(k)=k*sqrt(2/(W-1))` の較正を壊しにいく — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("対象 = c122 §9「新規・採択（道具）」。較正根拠は B2 の 1 点のみ（比 0.900・W≈250・6 か月窓）。")
say("本ファイルは **その式を、c122 自身が適用した W=2104〜5210 の場で直接較正し直す**。")
say("")

# ============================================================
# データ
# ============================================================
U = {}
for s in ASSETS:
    t, u = build(s)
    U[s] = (t, u)
say("## 0. 窓（c122b の build() 逐語再現・N=128・GAP=12）")
say("")
say("| 資産 | 全窓 | IS(<2020) | OOS(>=2020) | k_IS | k_OOS | dk | c122d の W_IS/W_OOS |")
say("|---|---|---|---|---|---|---|---|")
C122D = {"XAU": (5210, 3290, 0.7368, 0.9101, 0.1733, 0.0439),
         "US500": (2104, 3074, 0.7777, 0.9307, 0.1530, 0.0555),
         "US100": (2490, 3273, 0.7816, 0.9501, 0.1685, 0.0531)}
ERA = {}
for s in ASSETS:
    t, u = U[s]
    mi = t < SPLIT; mo = ~mi
    ERA[s] = {"IS": u[mi], "OOS": u[mo]}
    ki, ko = kappa(u[mi]), kappa(u[mo])
    say(f"| {s} | {len(u)} | {int(mi.sum())} | {int(mo.sum())} | {ki:.4f} | {ko:.4f} | **{ko-ki:+.4f}** | "
        f"{C122D[s][0]}/{C122D[s][1]} |")
say("")
OUT["rebuild"] = {s: dict(W=len(U[s][1]), W_is=int(len(ERA[s]['IS'])), W_oos=int(len(ERA[s]['OOS'])),
                          k_is=kappa(ERA[s]['IS']), k_oos=kappa(ERA[s]['OOS'])) for s in ASSETS}

# ============================================================
# P1: 尖度補正
# ============================================================
say("## P1. 尖度補正 — `se(k)/k = sqrt((2+g2)/W)` の g2 を実測（合格ライン: r_kurt <= 1.15）")
say("")
say("c122 の式は **i.i.d. 正規**の s² の式（g2=0）。up_fraction が正規でなければ係数 2 が狂う。")
say("")
say("| 資産 | 時代 | W | 超過尖度 g2 | r_kurt = sqrt(1+g2/2) |")
say("|---|---|---|---|---|")
P1 = {}
def excess_kurt(x):
    x = np.asarray(x, float); m = x.mean(); d = x - m
    m2 = (d ** 2).mean(); m4 = (d ** 4).mean()
    return float(m4 / m2 ** 2 - 3.0)
for s in ASSETS:
    for era in ("IS", "OOS"):
        u = ERA[s][era]; g2 = excess_kurt(u); rk = float(np.sqrt(max(1e-9, 1 + g2 / 2)))
        P1[f"{s}_{era}"] = dict(W=len(u), g2=g2, r_kurt=rk)
        say(f"| {s} | {era} | {len(u)} | {g2:+.4f} | **{rk:.4f}** |")
say("")
r_kurt_max = max(v["r_kurt"] for v in P1.values())
say(f"**最大 r_kurt = {r_kurt_max:.4f}** → P1 = **{'合格（T1 生存）' if r_kurt_max <= 1.15 else '不合格（係数 2 が狂っている）'}**")
say("")
OUT["P1"] = dict(table=P1, r_kurt_max=r_kurt_max, pass_=bool(r_kurt_max <= 1.15))

# ============================================================
# P2: 系列依存補正（Newey-West on z=(u-ubar)^2）
# ============================================================
say("## P2. 系列依存補正 — `z_i=(u_i-ubar)^2` の自己相関（合格ライン: r_dep <= 1.15・両 L）")
say("")
say("W 窓が独立でなければ、Var(mean(z)) は Newey-West で膨らむ。`r_dep = sqrt(1 + 2*sum (1-k/(L+1)) rho_k)`。")
say("")
say("| 資産 | 時代 | rho_1 | rho_2 | rho_5 | r_dep(L=50) | r_dep(L=200) |")
say("|---|---|---|---|---|---|---|")
P2 = {}
def nw_ratio(u, Lmax):
    z = (u - u.mean()) ** 2; z = z - z.mean(); W = len(z)
    v0 = float((z * z).sum() / W)
    acc = 0.0
    for k in range(1, min(Lmax, W - 2) + 1):
        gk = float((z[k:] * z[:-k]).sum() / W)
        acc += (1 - k / (Lmax + 1)) * gk / v0
    return float(np.sqrt(max(1e-9, 1 + 2 * acc))), acc
def rho(u, k):
    z = (u - u.mean()) ** 2; z = z - z.mean()
    return float((z[k:] * z[:-k]).sum() / (z * z).sum())
for s in ASSETS:
    for era in ("IS", "OOS"):
        u = ERA[s][era]
        r50, a50 = nw_ratio(u, 50); r200, a200 = nw_ratio(u, 200)
        P2[f"{s}_{era}"] = dict(rho1=rho(u, 1), rho2=rho(u, 2), rho5=rho(u, 5),
                                r_dep_L50=r50, r_dep_L200=r200)
        say(f"| {s} | {era} | {rho(u,1):+.4f} | {rho(u,2):+.4f} | {rho(u,5):+.4f} | **{r50:.4f}** | **{r200:.4f}** |")
say("")
r_dep_max = max(max(v["r_dep_L50"], v["r_dep_L200"]) for v in P2.values())
say(f"**最大 r_dep = {r_dep_max:.4f}** → P2 = **{'合格（T1 生存）' if r_dep_max <= 1.15 else '不合格（窓は独立でない）'}**")
say("")
OUT["P2"] = dict(table=P2, r_dep_max=r_dep_max, pass_=bool(r_dep_max <= 1.15))

# ============================================================
# P3: ブロック長の階段（主判定）
# ============================================================
say("## P3. ★主判定 — ブロック長の階段（c122 の較正は「1 セッション」でしか成立しないのでは）")
say("")
say("c122 の B2 が較正に使ったのは**セッション・ブロック ブート**。だがイベント窓ではセッションのほぼ全部が 2 窓なので、")
say("それは実質 **i.i.d. 窓ブート**＝解析式と同じ仮定。**同じ仮定を 2 回使えば 0.900 は必ず出る。**")
say("ここではブロック長を伸ばし、se(k) が止まるかを見る。")
say("")
rng = np.random.default_rng(122122)
B = 1000
def mbb_se(u, b, B=1000, n=128):
    """移動ブロック ブート（循環）で se(kappa) を実測"""
    W = len(u); nb = int(np.ceil(W / b))
    st = rng.integers(0, W, size=(B, nb))
    off = np.arange(b)
    out = np.empty(B)
    for i in range(B):
        idx = (st[i][:, None] + off[None, :]).ravel()[:W] % W
        x = u[idx]
        out[i] = np.var(x, ddof=1) / (0.25 / n)
    return float(out.std(ddof=1))

# 窓/暦日を実測してブロック長を暦に対応づける
WPD = {}
for s in ASSETS:
    t, u = U[s]
    days = np.unique(t // 86400)
    WPD[s] = len(u) / len(days)
say("| 資産 | 窓/営業日(実測) |")
say("|---|---|")
for s in ASSETS:
    say(f"| {s} | {WPD[s]:.2f} |")
say("")
DAYS = [0, 1, 5, 21, 63, 252]
P3 = {}
say("| 資産 | 時代 | 解析 se | " + " | ".join(
    ("1窓" if d == 0 else f"{d}日") for d in DAYS) + " |")
say("|---|---|---|" + "---|" * len(DAYS))
for s in ASSETS:
    for era in ("IS", "OOS"):
        u = ERA[s][era]; sa = se_analytic(u)
        row = []
        rec = {}
        for d in DAYS:
            b = 1 if d == 0 else max(1, int(round(WPD[s] * d)))
            b = min(b, max(1, len(u) // 4))      # ブロックは系列の 1/4 まで
            se = mbb_se(u, b, B)
            rec[str(d)] = dict(block_windows=int(b), se=se, ratio=se / sa)
            row.append(f"{se/sa:.2f}x (b={b})")
        P3[f"{s}_{era}"] = dict(se_analytic=sa, by_days=rec)
        say(f"| {s} | {era} | {sa:.4f} | " + " | ".join(row) + " |")
say("")
r252 = [P3[k]["by_days"]["252"]["ratio"] for k in P3]
r252_max = max(r252); r252_med = float(np.median(r252))
say(f"**ブロック長 252 日の比: 中央 {r252_med:.3f} / 最大 {r252_max:.3f}**")
if r252_max >= 1.5:
    p3v = "**T1 = BROKEN（床は下限の下限）**"
elif r252_med <= 1.25:
    p3v = "**T1 生存（長ブロックでも床は動かない）**"
else:
    p3v = "**灰色（1.25 < 比 < 1.5）**"
say(f"P3 判定 = {p3v}")
say("")
OUT["P3"] = dict(windows_per_day=WPD, table=P3, ratio_252_max=r252_max, ratio_252_median=r252_med)

# ============================================================
# P4: W 外挿の直接測定（互いに素な連続ブロック間の sd）
# ============================================================
say("## P4. W 外挿の検査 — 互いに素な連続 W 窓ブロック間の κ の sd（実データ vs 同じ u のランダム並べ替え）")
say("")
say("c122 は W≈250 で較正した式を W=2104〜5210 に外挿した。比が W でドリフトすれば外挿は無効。")
say("並べ替え列（permuted）は依存と遅い変動だけを壊し、分布（尖度）は保存する ⇒ 差分が依存の寄与。")
say("")
say("| 資産 | 時代 | W | ブロック数 | 実測 sd | 解析 se | 比(実測) | 比(並べ替え) |")
say("|---|---|---|---|---|---|---|---|")
P4 = {}
for s in ASSETS:
    for era in ("IS", "OOS"):
        u = ERA[s][era]
        up = rng.permutation(u)
        for Wb in (64, 128, 256, 512, 1024):
            nb = len(u) // Wb
            if nb < 5:
                continue
            ks = np.array([kappa(u[i * Wb:(i + 1) * Wb]) for i in range(nb)])
            kp = np.array([kappa(up[i * Wb:(i + 1) * Wb]) for i in range(nb)])
            # 解析 se は各ブロックの κ の平均を使う（公平）
            sa = float(np.mean(ks) * np.sqrt(2.0 / (Wb - 1)))
            sd_r = float(ks.std(ddof=1)); sd_p = float(kp.std(ddof=1))
            P4[f"{s}_{era}_{Wb}"] = dict(nblocks=nb, sd_real=sd_r, sd_perm=sd_p,
                                         se_analytic=sa, ratio_real=sd_r / sa, ratio_perm=sd_p / sa)
            say(f"| {s} | {era} | {Wb} | {nb} | {sd_r:.4f} | {sa:.4f} | **{sd_r/sa:.2f}x** | {sd_p/sa:.2f}x |")
say("")
rr = {}
for k, v in P4.items():
    Wb = int(k.rsplit("_", 1)[1]); rr.setdefault(Wb, []).append(v["ratio_real"])
say("| W | 比(実測) の中央 | n セル |")
say("|---|---|---|")
for Wb in sorted(rr):
    say(f"| {Wb} | **{np.median(rr[Wb]):.2f}x** | {len(rr[Wb])} |")
drift = (max(np.median(rr[w]) for w in rr) / min(np.median(rr[w]) for w in rr)) if rr else float("nan")
say("")
say(f"**W に沿ったドリフト = {drift:.2f}x** → P4 = **{'BROKEN（外挿無効）' if drift >= 1.5 else '生存'}**")
say("")
OUT["P4"] = dict(table=P4, median_by_W={str(k): float(np.median(v)) for k, v in rr.items()}, drift=float(drift))

# ============================================================
# P5: 看板（時代勾配）の再判定
# ============================================================
say("## P5. 看板の再判定 — c122d「床の 2.8〜3.9 倍」を、実測した補正係数で引き直す")
say("")
cands = {"r_kurt(P1)": r_kurt_max, "r_dep(P2)": r_dep_max,
         "r_block252(P3)": r252_max, "r_driftW(P4)": max(np.median(rr[w]) for w in rr) if rr else 1.0}
r_max = max(cands.values())
say("| 由来 | 係数 |")
say("|---|---|")
for k, v in cands.items():
    say(f"| {k} | {v:.3f} |")
say(f"| **採用 r_max** | **{r_max:.3f}** |")
say("")
say("| 資産 | dk | c122d の床 | c122d の倍率 | **補正後の床** | **補正後の倍率** | z 相当 |")
say("|---|---|---|---|---|---|---|")
P5 = {}
for s in ASSETS:
    Wi, Wo, ki, ko, dk, fl = C122D[s]
    fl2 = fl * r_max
    P5[s] = dict(dk=dk, floor_c122=fl, mult_c122=dk / fl, floor_rf122=fl2,
                 mult_rf122=dk / fl2, z=dk / (fl / 1.645 * r_max))
    say(f"| {s} | {dk:+.4f} | {fl:.4f} | {dk/fl:.1f}x | **{fl2:.4f}** | **{dk/fl2:.1f}x** | {dk/(fl/1.645*r_max):.2f} |")
say("")
mn = min(P5[s]["mult_rf122"] for s in ASSETS)
if mn < 1.0:
    p5v = "**T2 = BROKEN（看板は補正後の床を越えない）**"
elif mn < 2.0:
    p5v = "**T2 = 弱化（倍率 < 2.0 の資産あり）**"
else:
    p5v = "**T2 生存（3 資産とも補正後も 2.0x 以上）**"
say(f"P5 判定 = {p5v}（最小倍率 {mn:.2f}x）")
say("")
OUT["P5"] = dict(correction_candidates=cands, r_max=r_max, table=P5, min_mult=mn)

say(f"経過 {time.time()-t0:.1f}s")
say("")
say("**安全**: 読取りと分析のみ・既存 npz のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無変更。")

open(os.path.join(DATA, "rf122a_floor_calibration_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf122a_floor_calibration.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
