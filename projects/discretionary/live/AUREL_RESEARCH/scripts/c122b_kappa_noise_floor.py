# -*- coding: utf-8 -*-
"""
[cycle122 研究レーン・追補 B] 2026-12-18 — c122a が inconclusive になった「理由」を機械的に特定する

c122a: DiD(IS) = +0.0412 だが プラセボ |DiD| の中央が 0.1033・sd 0.1202・経験 p 0.8788。
⇒ 仮説 B: **プラセボ分布は暦のレジームではなく κ そのものの標本雑音でちょうど説明される。**
もし本当なら「6 か月窓で κ を比べる」という設計は原理的に不可能であり、
rf121d の ±0.24 も c122a の ±0.236 も**同じ床**に当たっていたことになる（機構の是非とは無関係）。

検定（追補・この追補の閾値も走らせる前に固定する）:
 B1 純雑音シミュレーション: 各セルを κ=1 の i.i.d. Bernoulli(0.5) 窓で生成し、同じ W で DiD を 2000 回 ⇒ sd_noise。
     合格ライン = プラセボ sd / sd_noise が [0.8, 1.25] に入れば「プラセボ = 雑音のみ」。
 B2 解析式 se(κ) ≈ κ·sqrt(2/(W-1)) を実データのブロック ブート半幅と突き合わせる（比 0.7〜1.4 で一致とみなす）。
 B3 必要標本: Δκ = 0.05/0.10/0.15 を 両側α=0.10・検出力 90% で検出するのに要る W/セル と暦月数。
 B4 A8(hour L1 = 1.20) が DST の人工物かを検査（post を +1h ずらして L1 が落ちるか）。

読取りと分析のみ。既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/c122b_kappa_noise_floor_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}

A = json.load(open(os.path.join(DATA, "c122a_spread_event_did.json"), encoding="utf-8"))
ASSETS = ["US100", "XAU", "US500"]

def ms(y, m):
    y += (m - 1) // 12; m = (m - 1) % 12 + 1
    return calendar.timegm((y, m, 1, 0, 0, 0, 0, 0, 0))

say(f"# [c122b] κ の分解能の床 — c122a が inconclusive になった理由の機械的特定 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

# ---------- B1: 純雑音シミュレーション ----------
W = {s: (A["IS"]["per_asset"][s]["w_pre"], A["IS"]["per_asset"][s]["w_post"]) for s in ASSETS}
N = 128
rng = np.random.default_rng(1221)
B = 2000
def kap_sim(w):
    u = rng.binomial(N, 0.5, size=w) / N
    return np.var(u, ddof=1) / (0.25 / N)

sim = np.empty(B)
for b in range(B):
    dk = {s: kap_sim(W[s][1]) - kap_sim(W[s][0]) for s in ASSETS}
    sim[b] = dk["US100"] - np.mean([dk["XAU"], dk["US500"]])
sd_noise = float(sim.std(ddof=1))
pl = np.array(list(A["A3_placebo"]["values"].values()))
sd_pl = float(pl.std(ddof=1))
ratio = sd_pl / sd_noise
b1 = 0.8 <= ratio <= 1.25

say("## B1. プラセボ分布は「κ の標本雑音」だけで説明されるか")
say("")
say(f"各セルを **κ=1 の i.i.d. Bernoulli(0.5)**（＝市場構造ゼロ）で生成し、c122a と同じ窓数 "
    f"(US100 {W['US100']}, XAU {W['XAU']}, US500 {W['US500']}) で DiD を {B} 回。")
say("")
say("| 量 | 値 |")
say("|---|---|")
say(f"| 純雑音 DiD の sd | **{sd_noise:.4f}** |")
say(f"| 純雑音 DiD の 90%区間 | [{np.percentile(sim,5):+.4f}, {np.percentile(sim,95):+.4f}] |")
say(f"| **実データ プラセボ 33 本の sd** | **{sd_pl:.4f}** |")
say(f"| 比（実測 / 純雑音） | **{ratio:.3f}** |")
say(f"| c122a のブロック ブート 90%CI 半幅 | {A['IS']['half_width']:.4f} |")
say(f"| 純雑音の 90%区間 半幅 | {(np.percentile(sim,95)-np.percentile(sim,5))/2:.4f} |")
say("")
say(f"**事前固定 B1（比が [0.80, 1.25] なら「プラセボ = 雑音のみ」）= {'合格 ⇒ 暦の構造はゼロ' if b1 else '不合格 ⇒ 雑音以外の成分あり'}**")
say("")
OUT["B1"] = dict(sd_noise=sd_noise, sd_placebo=sd_pl, ratio=ratio, pass_=bool(b1),
                 noise_ci=[float(np.percentile(sim, 5)), float(np.percentile(sim, 95))])

# ---------- B2: 解析式との突き合わせ ----------
say("## B2. 解析式 se(κ) ≈ κ·√(2/(W−1)) との一致")
say("")
say("| 資産 | W(pre) | W(post) | se(κ_pre) | se(κ_post) | se(Δκ) |")
say("|---|---|---|---|---|---|")
se_asset = {}
for s in ASSETS:
    wp, wq = W[s]
    kp = A["IS"]["per_asset"][s]["k_pre"]; kq = A["IS"]["per_asset"][s]["k_post"]
    sp = kp * np.sqrt(2 / (wp - 1)); sq = kq * np.sqrt(2 / (wq - 1))
    se_asset[s] = float(np.hypot(sp, sq))
    say(f"| {s} | {wp} | {wq} | {sp:.4f} | {sq:.4f} | {se_asset[s]:.4f} |")
se_did = float(np.sqrt(se_asset["US100"] ** 2 + 0.25 * se_asset["XAU"] ** 2 + 0.25 * se_asset["US500"] ** 2))
half_an = 1.645 * se_did
b2r = A["IS"]["half_width"] / half_an
b2 = 0.7 <= b2r <= 1.4
say("")
say(f"**解析 se(DiD) = {se_did:.4f}** ⇒ 90%CI 半幅 **{half_an:.4f}**。"
    f"実測ブロック ブート半幅 {A['IS']['half_width']:.4f} ⇒ 比 **{b2r:.3f}**。")
say(f"**事前固定 B2（比 0.7〜1.4 で一致）= {'合格' if b2 else '不合格'}**")
say("")
OUT["B2"] = dict(se_did_analytic=se_did, half_analytic=half_an, half_observed=A["IS"]["half_width"],
                 ratio=b2r, pass_=bool(b2), se_per_asset=se_asset)

# ---------- B3: 必要標本 ----------
say("## B3. 必要標本（この設計で Δκ を検出するのに要る窓数・暦月数）")
say("")
wmonth = (W["US100"][0] + W["US100"][1]) / 12.0
say(f"US100 の窓産出 = **{wmonth:.1f} 窓/月**（N=128・GAP=12・非零 bar のみ）")
say("")
say("| 検出したい Δκ | 必要 se(DiD) | DiD 設計で必要な W/セル | = 暦月/セル | 単独資産前後差なら W/セル | = 暦月/セル |")
say("|---|---|---|---|---|---|")
z = 1.645 + 1.2816  # 両側α=0.10・検出力90%
B3 = {}
for target in (0.05, 0.10, 0.15):
    need_se = target / z
    # se(DiD)^2 = 1.5 * [ k^2*2/W *2cells ] 近似: 各資産 se(Δκ)^2 = 2*k^2*2/W = 4/W (k≈1)
    # DiD: se^2 = (1+0.25+0.25)*4/W = 6/W  ⇒ W = 6/se^2
    w_did = 6.0 / need_se ** 2
    w_one = 4.0 / need_se ** 2
    B3[target] = dict(need_se=need_se, W_did=w_did, months_did=w_did / wmonth,
                      W_single=w_one, months_single=w_one / wmonth)
    say(f"| {target:.2f} | {need_se:.4f} | **{w_did:,.0f}** | **{w_did/wmonth:,.0f} か月** | {w_one:,.0f} | {w_one/wmonth:,.0f} か月 |")
say("")
say("（κ≈1 として se(κ)²=2/W、se(Δκ)²=4/W、se(DiD)²=1.5·4/W=6/W。両側 α=0.10・検出力 90% ⇒ z=2.93）")
say("")
OUT["B3"] = dict(windows_per_month=wmonth, table={str(k): v for k, v in B3.items()})

# ---------- B4: A8 の hour L1 は DST か ----------
say("## B4. A8（hour 構成 L1 = 1.20）は DST の人工物か")
say("")
_RAW = {}
def build(sym, n=128, gap=12):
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
    return td[sel].reshape(Wn, n)[:, 0]

IS_PRE, IS_POST = (ms(2025, 3), ms(2025, 9)), (ms(2025, 9), ms(2026, 3))
say("| 資産 | L1（素） | L1（post を +1h ずらす） | L1（post を −1h） | 最良シフト |")
say("|---|---|---|---|---|")
B4 = {}
for s in ASSETS:
    t = build(s)
    mp = (t >= IS_PRE[0]) & (t < IS_PRE[1]); mq = (t >= IS_POST[0]) & (t < IS_POST[1])
    hp = np.bincount((t[mp] // 3600) % 24, minlength=24).astype(float); hp /= hp.sum()
    hq = np.bincount((t[mq] // 3600) % 24, minlength=24).astype(float); hq /= hq.sum()
    l1s = {k: float(np.abs(hp - np.roll(hq, k)).sum()) for k in (-2, -1, 0, 1, 2)}
    best = min(l1s, key=l1s.get)
    B4[s] = dict(l1=l1s, best_shift=best, l1_best=l1s[best])
    say(f"| {s} | {l1s[0]:.4f} | {l1s[1]:.4f} | {l1s[-1]:.4f} | **{best:+d}h ⇒ {l1s[best]:.4f}** |")
say("")
say("pre = 2025-03..08（北半球 夏時間）・post = 2025-09..2026-02（冬時間を含む）。"
    "**最良シフトが 0 以外で L1 が大きく落ちるなら、A8 の NG は DST の時計ずれであって窓母集団の違いではない。**")
say("")
OUT["B4_dst"] = B4

# ---------- 総括 ----------
say("## 追補 B の採点")
say("")
say("| ID | 合格ライン | 結果 | 判定 |")
say("|---|---|---|---|")
say(f"| B1 プラセボ = 雑音のみ | 比 ∈ [0.80, 1.25] | {ratio:.3f} | **{'合格' if b1 else '不合格'}** |")
say(f"| B2 解析式の一致 | 比 ∈ [0.70, 1.40] | {b2r:.3f} | **{'合格' if b2 else '不合格'}** |")
say(f"| B3 必要標本 | — | Δκ=0.05 に **{B3[0.05]['months_did']:,.0f} か月/セル** | 情報 |")
say(f"| B4 DST | 最良シフト ≠ 0 | " + " / ".join(f"{s} {B4[s]['best_shift']:+d}h" for s in ASSETS) + " | 情報 |")
say("")
say(f"経過 {time.time()-t0:.1f}s")
say("")
say("**安全**: 読取りと分析のみ・既存キャッシュのみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無変更。")

open(os.path.join(DATA, "c122b_kappa_noise_floor_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c122b_kappa_noise_floor.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
