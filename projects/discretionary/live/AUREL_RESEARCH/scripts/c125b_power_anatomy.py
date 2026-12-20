# -*- coding: utf-8 -*-
"""
[cycle125b 研究レーン] 2026-12-21 — c125 が「不決」で終わった**理由の解剖**（★事後・診断・検定ではない）

c125 本体は HIT 0/6 で、機械適用の判定が「不決（実効 MDE 0.64 > 実測 0.28）」になった。
本スクリプトは**事後**に、その検出力の壁が (a) κ 側の測定誤差 (b) Y 側の標本誤差 (c) セル数 n=66
のどれで出来ているかを分解し、**何四半期あれば決着するか（n_req）**を出す。

**事後であることを明記する（憲章 5 条）。ここで出る数字を仮説の支持/反証に使わない。**
出力: data/c125b_power_anatomy_result.md / .json  （既存キャッシュのみ・新規 scan ゼロ）
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1250125)
N = 128; GAP = 12; MINW = 40; MINT = 30
ALPHA = 0.05 / 6

exec(open(os.path.join(HERE, "c125_kappa_regime_value.py"), encoding="utf-8").read().split("say(f\"# [c125]")[0])

say(f"# [c125b] c125 の「不決」の解剖 — 検出力の壁は誰が作ったか（★事後・診断） — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("**事後（post-hoc）**。c125 本体の事前固定には無い。ここの数字を仮説の支持/反証には使わない。")
say("")

T, u = build("XAU")
q_w, _ = qid_of(T)
kq, wq, tq0, ko, ke = {}, {}, {}, {}, {}
for q in np.unique(q_w):
    m = q_w == q
    if m.sum() < MINW: continue
    uu = u[m]
    kq[int(q)] = kap(uu); wq[int(q)] = int(m.sum()); tq0[int(q)] = int(T[m][0])
    ko[int(q)] = kap(uu[1::2]); ke[int(q)] = kap(uu[0::2])

cache = json.load(open(os.path.join(DATA, "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
tr = cache["trades"]
et = np.array([t["entry_time"] for t in tr], dtype=np.int64)
Rv = np.array([t["R"] for t in tr], dtype=float)
tp = np.array([t["exit_reason"] == "TP" for t in tr], dtype=float)
mx = np.array([(max(t["mfe"]) if t["mfe"] else 0.0) for t in tr], dtype=float)
q_t, _ = qid_of(et)
VARS = {"Y1 平均R": Rv, "Y2 TP率": tp, "Y3 平均max(mfe)": mx}

Yq = {}
for q in np.unique(q_t):
    m = q_t == q
    if m.sum() < MINT: continue
    Yq[int(q)] = m
common = sorted(set(kq) & set(Yq))
K = np.array([kq[q] for q in common])
NT = np.array([int(Yq[q].sum()) for q in common])

# ---------- 1. 両辺の信頼性（半裂・Spearman-Brown） ----------
say("## 1. 両辺の信頼性 — セル値のうち何割が「本物の四半期差」か")
say("")
say("半裂 = 同じ四半期の観測を偶数番/奇数番に二分して別々にセル値を作り、その順位相関を Spearman-Brown で補正。")
say("")
say("| 辺 | セル値 | 半裂 ρ | **r_xx（信頼性）** | 四半期間 sd | 標本誤差 sd（理論） | 真の分散の割合 |")
say("|---|---|---|---|---|---|---|")
REL = {}
rk_half = spearman(np.array([ko[q] for q in common]), np.array([ke[q] for q in common]))
rxx_k = 2 * rk_half / (1 + rk_half)
se_k = float(np.median([kq[q] * np.sqrt(2.0 / (wq[q] - 1)) for q in common]))
sd_k = float(np.std(K, ddof=1))
REL["kappa"] = dict(half=rk_half, r_xx=float(rxx_k), sd_cell=sd_k, se_theory=se_k,
                    true_frac=float(max(0.0, 1 - (se_k / sd_k) ** 2)))
say(f"| 説明変数 | κ_q | {rk_half:+.4f} | **{rxx_k:+.4f}** | {sd_k:.4f} | {se_k:.4f} | {REL['kappa']['true_frac']:.3f} |")
for name, v in VARS.items():
    a = np.array([v[Yq[q]][0::2].mean() for q in common])
    b = np.array([v[Yq[q]][1::2].mean() for q in common])
    h = spearman(a, b); rxx = 2 * h / (1 + h)
    cell = np.array([v[Yq[q]].mean() for q in common])
    se_th = float(np.median([v[Yq[q]].std(ddof=1) / np.sqrt(int(Yq[q].sum())) for q in common]))
    sd_c = float(np.std(cell, ddof=1))
    REL[name] = dict(half=h, r_xx=float(rxx), sd_cell=sd_c, se_theory=se_th,
                     true_frac=float(max(0.0, 1 - (se_th / sd_c) ** 2)))
    say(f"| 被説明変数 | {name} | {h:+.4f} | **{rxx:+.4f}** | {sd_c:.4f} | {se_th:.4f} | {REL[name]['true_frac']:.3f} |")
OUT["reliability"] = REL
say("")

# ---------- 2. 減衰補正と n_req ----------
say("## 2. 減衰補正 ρ_true と、決着に必要な四半期数 n_req")
say("")
say("観測 ρ は両辺の測定誤差で `ρ_obs ≈ ρ_true·√(r_κ·r_Y)` に縮む。下表は c125 本体の ρ_all を補正したもの。")
say("")
say("| 指標 | ρ_obs(all, n=66) | √(r_κ·r_Y) | **ρ_true 推定** | 現 n の MDE | **n_req（ρ_obs を α で検出）** | n_req（ρ_true を真値として） |")
say("|---|---|---|---|---|---|---|")
from math import sqrt, tanh, atanh, erf
def ppf(p):
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if 0.5 * (1 + erf(mid / sqrt(2))) < p: lo = mid
        else: hi = mid
    return (lo + hi) / 2
Z = ppf(1 - ALPHA / 2)
NREQ = {}
for name, v in VARS.items():
    cell = np.array([v[Yq[q]].mean() for q in common])
    r_obs = spearman(K, cell)
    att = sqrt(max(1e-9, rxx_k * REL[name]["r_xx"]))
    r_true = r_obs / att
    n_req_obs = int(np.ceil((Z / atanh(min(0.999, abs(r_obs)))) ** 2 + 3)) if abs(r_obs) > 1e-6 else -1
    n_req_true = int(np.ceil((Z / atanh(min(0.999, abs(r_true)))) ** 2 + 3)) if abs(r_true) > 1e-6 else -1
    NREQ[name] = dict(rho_obs=r_obs, atten=att, rho_true=float(r_true), mde=tanh(Z / sqrt(66 - 3)),
                      n_req_obs=n_req_obs, n_req_true=n_req_true)
    say(f"| {name} | {r_obs:+.4f} | {att:.3f} | **{r_true:+.4f}** | {tanh(Z/sqrt(63)):.3f} | "
        f"**{n_req_obs}** 四半期（≈{n_req_obs/4:.0f} 年） | {n_req_true} 四半期（≈{n_req_true/4:.0f} 年） |")
OUT["nreq"] = NREQ
say("")
say("※ n_req は**同じ効果量が続くと仮定**した所要セル数。16 年で 66 セルしか作れないので、"
    "これを超える数字は「**四半期粒度では原理的に決着不能**」と読む。")
say("")

# ---------- 3. κ 三分位の ΔR̄ に四半期ブロック ブートストラップで帯をつける ----------
say("## 3. κ 三分位の成績差に帯をつける（★事後・四半期ブロック ブートストラップ B=4000）")
say("")
say("c125 §3 の三分位表は点推定だけだった。κ は四半期内で定数なので、**誤差の単位は四半期**（トレード単位では過小評価）。")
say("")
ordk = np.argsort(K); terc = np.array_split(ordk, 3)
lab = np.full(len(K), -1)
for i, g in enumerate(terc): lab[g] = i
say("| 指標 | T1(低κ) | T2 | T3(高κ) | **T3−T1** | 90%帯（四半期ブロック） | 0 を含むか | 単調か |")
say("|---|---|---|---|---|---|---|---|")
TB = {}
for name, v in VARS.items():
    cellv = np.array([v[Yq[q]].mean() for q in common])
    cn = NT.astype(float)
    # 点推定（トレード加重）
    pt = [float((cellv[lab == i] * cn[lab == i]).sum() / cn[lab == i].sum()) for i in range(3)]
    d0 = pt[2] - pt[0]
    boot = np.empty(4000)
    for b in range(4000):
        s = rng.integers(0, len(common), len(common))
        lv, cv, nv = lab[s], cellv[s], cn[s]
        if (lv == 0).sum() == 0 or (lv == 2).sum() == 0:
            boot[b] = np.nan; continue
        lo_ = float((cv[lv == 0] * nv[lv == 0]).sum() / nv[lv == 0].sum())
        hi_ = float((cv[lv == 2] * nv[lv == 2]).sum() / nv[lv == 2].sum())
        boot[b] = hi_ - lo_
    boot = boot[np.isfinite(boot)]
    lo, hi = np.percentile(boot, [5, 95])
    mono = bool(pt[0] < pt[1] < pt[2] or pt[0] > pt[1] > pt[2])
    TB[name] = dict(T1=pt[0], T2=pt[1], T3=pt[2], diff=d0, lo=float(lo), hi=float(hi),
                    contains0=bool(lo <= 0 <= hi), monotone=mono)
    say(f"| {name} | {pt[0]:+.4f} | {pt[1]:+.4f} | {pt[2]:+.4f} | **{d0:+.4f}** | [{lo:+.4f}, {hi:+.4f}] | "
        f"{'**はい**' if TB[name]['contains0'] else 'いいえ'} | {'はい' if mono else 'いいえ'} |")
OUT["terc_boot"] = TB
say("")

# ---------- 4. 同じ帯を era 内でも（トレンド除去版） ----------
say("## 4. §3 を era 内三分位でやり直す（共通トレンド除去・★事後）")
say("")
yrs = np.array([int(str(np.int64(tq0[q]).astype("datetime64[s]"))[:4]) for q in common])
ERA4 = [(2010, 2014), (2014, 2018), (2018, 2022), (2022, 2027)]
eid = np.full(len(common), -1)
for i, (a, b) in enumerate(ERA4): eid[(yrs >= a) & (yrs < b)] = i
lab2 = np.full(len(K), -1)
for i in range(len(ERA4)):
    m = np.flatnonzero(eid == i)
    o = m[np.argsort(K[m])]
    g = np.array_split(o, 3)
    for j in range(3): lab2[g[j]] = j
say("| 指標 | era内T1 | era内T2 | era内T3 | **T3−T1** | 90%帯 | 0 を含むか |")
say("|---|---|---|---|---|---|---|")
TB2 = {}
for name, v in VARS.items():
    cellv = np.array([v[Yq[q]].mean() for q in common]); cn = NT.astype(float)
    pt = [float((cellv[lab2 == i] * cn[lab2 == i]).sum() / cn[lab2 == i].sum()) for i in range(3)]
    boot = np.empty(4000)
    for b in range(4000):
        s = rng.integers(0, len(common), len(common))
        lv, cv, nv = lab2[s], cellv[s], cn[s]
        if (lv == 0).sum() == 0 or (lv == 2).sum() == 0:
            boot[b] = np.nan; continue
        boot[b] = float((cv[lv == 2] * nv[lv == 2]).sum() / nv[lv == 2].sum()) - \
                  float((cv[lv == 0] * nv[lv == 0]).sum() / nv[lv == 0].sum())
    boot = boot[np.isfinite(boot)]
    lo, hi = np.percentile(boot, [5, 95])
    TB2[name] = dict(T1=pt[0], T2=pt[1], T3=pt[2], diff=pt[2] - pt[0], lo=float(lo), hi=float(hi),
                     contains0=bool(lo <= 0 <= hi))
    say(f"| {name} | {pt[0]:+.4f} | {pt[1]:+.4f} | {pt[2]:+.4f} | **{pt[2]-pt[0]:+.4f}** | [{lo:+.4f}, {hi:+.4f}] | "
        f"{'**はい**' if TB2[name]['contains0'] else 'いいえ'} |")
OUT["terc_boot_era"] = TB2
say("")
say(f"所要 {time.time()-t0:.1f}s。読取りと分析のみ・新規 scan ゼロ・発注ゼロ・本番無変更。")

open(os.path.join(DATA, "c125b_power_anatomy_result.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(OUT, open(os.path.join(DATA, "c125b_power_anatomy.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
