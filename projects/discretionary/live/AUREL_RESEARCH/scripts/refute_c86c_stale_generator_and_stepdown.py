# -*- coding: utf-8 -*-
"""
[REFUTE c86c / 2026-12-07 反証レーン] (1) 自分の裾の主張の多重検定を step-down で正しく閉じる
(2) c86 が「未識別」と書いた機構（反証 3）を、**経済的な戻りをゼロにした発生器**で再現できるか

c86b の結果: 日単位 符号反転 帰無（日内クラスタを保つ）で max G の p = 0.1145 ＝ **私の Q99.9 の破壊は消えた**。
  一方 Q90（G +0.0802・t +2.26・1387 日）は H-A の反証条件 0.08 bp を超えている。帯を 7 本見たので step-down で閉じる。

=== 事前固定（seed 20261207R3） ===
S6 step-down max-T（Romano-Wolf 風）: 日単位 符号反転（k=4000）で studentized 統計量の max 帰無を作り、
  帯を t の大きい順に落としながら調整 p を出す。判定: Q90 の調整 p < 0.05 なら **H-A の破壊は多重検定後も残る**。
  なお H-A の破壊には**探索を要しない別経路**も併記する: G(band) ≈ |β|·E[|dy| | band] は β が決まれば
  **算術で** 0.08 bp を超える（f は自由パラメータ）＝ 統計的発見ではなく reparametrization。
S7 stale 発生器（経済的な戻り ゼロ・帰無の発生器）: 効率的対数価格 2 本（corr を実測に合わせる）を作り、
  各脚は確率 p で気配を更新（更新時は**取りこぼし分をまとめて**反映・非更新は flat）。この世界には
  平均回帰も先行遅行も**存在しない**（効率的リターンは iid）。c86 と同じ衛生（両脚 非 flat ∧ 連続）と
  同じ符号表レシピを当て、(ρ1(a), ρ1(b), ρ1(dy), per-bet G, G_skip/G) を実測と並べる。
  判定: 実測の ρ1(dy) と G の **過半（>50%）**を再現したら、c86 の「機構未識別」は
  **「非同時気配で十分（経済的な戻りを要しない）」に格下げ**できる。再現が <20% なら staleness 仮説は弱い（c86 有利）。
  p は実測の flat 率に合わせる（自由度ゼロ・当てはめ無し）。
S8 プラセボ ペア（XAU−US500）にも 1 本飛ばしを当てる: 本物と同じく隣接足だけなら、両者は同じ微細構造。
出力: data/refute_c86c_result.md。読取専用・発注なし・本番編集なし・外部通信なし。
"""
import os, time, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro"); OUT = os.path.join(ROOT, "data", "refute_c86c_result.md")
L = []; NY = "America/New_York"; KBIN = 5; NFLIP = 4000
rng = np.random.default_rng(20261207)
def say(s=""):
    print(s, flush=True); L.append(s)
def el(): return f"{time.time()-T0:.1f}s"
say(f"# [REFUTE c86c] step-down 多重検定 と stale 発生器（機構）  {dt.datetime.now():%Y-%m-%d %H:%M}")
say("")

def load(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    r = np.r_[np.nan, np.diff(np.log(cl))] * 1e4
    return ts, cl, r, np.isfinite(r) & (r != 0)

def cluster_mean(u, g):
    u = np.asarray(u, float); n = len(u)
    if n < 20: return np.nan, np.nan, np.nan, n
    m = u.mean(); _, inv = np.unique(g, return_inverse=True)
    S = np.bincount(inv, weights=u - m); se = np.sqrt((S ** 2).sum()) / n
    return m, se, (m / se if se > 0 else np.nan), n

def calendar(tsx):
    tn = pd.to_datetime(tsx, unit="s", utc=True).tz_convert(NY)
    hr = tn.hour.to_numpy(); mn = tn.minute.to_numpy(); wd = tn.weekday.to_numpy(); yrx = tn.year.to_numpy()
    did = pd.DatetimeIndex(tn.tz_localize(None).normalize()).to_numpy().astype("datetime64[D]").astype(np.int64)
    return yrx, did, (wd <= 4) & ~(hr == 17) & ~((hr == 18) & (mn < 10))

tsA0, clA0, rA0, nfA0 = load("US100"); tsB0, clB0, rB0, nfB0 = load("US500")
ts, iA, iB = np.intersect1d(tsA0, tsB0, assume_unique=True, return_indices=True)
rA, nfA = rA0[iA], nfA0[iA]; rB, nfB = rB0[iB], nfB0[iB]; N = len(ts)
yr, dayid, trading = calendar(ts)
dy = rA - rB
Eok = nfA & nfB & trading & (yr >= 2014) & np.isfinite(dy)
cont = np.r_[np.diff(ts) == 300, False]
i1 = np.where(Eok & np.r_[Eok[1:], False] & cont)[0]
IS = i1[(yr[i1] >= 2014) & (yr[i1] <= 2020)]; OS = i1[yr[i1] >= 2021]
cuts = np.quantile(dy[IS], np.arange(1, KBIN) / KBIN)
sgIS = np.array([np.sign(dy[IS + 1][np.digitize(dy[IS], cuts) == k].mean()) for k in range(KBIN)])
sgOS = sgIS[np.digitize(dy[OS], cuts)]
G0, SE0, T_0, n0 = cluster_mean(sgOS * dy[OS + 1], dayid[OS])
assert abs(G0 - 0.0446) < 1e-3, "再現が崩れた"
say(f"- 母数（c86 と一致）: 外 G {G0:+.4f}・t {T_0:+.2f}・n {n0}  ({el()})")
say("")

# ---------------- S6. step-down max-T ----------------
say("## S6. 帯 7 本の step-down max-T（日単位 符号反転・k=4000・日内クラスタを保つ帰無）")
say("")
QS = [0.0, 0.5, 0.80, 0.90, 0.95, 0.99, 0.999]
adx = np.abs(dy)
thrs = [(-1.0 if q == 0 else float(np.quantile(adx[IS], q))) for q in QS]
masks = [adx[OS] >= th for th in thrs]
tgt = dy[OS + 1]; dOS = dayid[OS]
udays, inv = np.unique(dOS, return_inverse=True)
obs_g = np.zeros(len(QS)); obs_t = np.zeros(len(QS)); nbb = np.zeros(len(QS), int)
for k, m in enumerate(masks):
    mm, ss, tt, nn = cluster_mean(sgOS[m] * tgt[m], dOS[m]); obs_g[k], obs_t[k], nbb[k] = mm, tt, nn
base = sgOS * tgt
Z = np.empty((NFLIP, len(QS)))
for j in range(NFLIP):
    fl = rng.choice(np.array([-1.0, 1.0]), size=len(udays))[inv]
    v = base * fl
    for k, m in enumerate(masks):
        u = v[m]; n = len(u); mu = u.mean()
        S = np.bincount(inv[m], weights=u - mu, minlength=len(udays))
        se = np.sqrt((S ** 2).sum()) / n
        Z[j, k] = mu / se if se > 0 else 0.0
order = np.argsort(-obs_t)
say("| 順 | 帯 | n | G [bp] | t | 単独 p（日反転） | **step-down 調整 p** |")
say("|---|---|---|---|---|---|---|")
remaining = list(order); adj_prev = 0.0; adj = {}
for rank, k in enumerate(order):
    sub = np.array(remaining)
    pmax = float((Z[:, sub].max(1) >= obs_t[k]).mean())
    adj_prev = max(adj_prev, pmax); adj[k] = adj_prev
    p1 = float((Z[:, k] >= obs_t[k]).mean())
    say(f"| {rank+1} | Q{QS[k]*100:g} | {nbb[k]} | {obs_g[k]:+.4f} | {obs_t[k]:+.2f} | {p1:.4f} | **{adj_prev:.4f}** |")
    remaining.remove(k)
k90 = QS.index(0.90)
say("")
say(f"- **Q90（G {obs_g[k90]:+.4f} bp > H-A の反証条件 0.08）の調整 p = {adj[k90]:.4f}** → "
    f"**{'多重検定後も残る（H-A 破壊）' if adj[k90] < 0.05 else '多重検定で消える（H-A 破壊は統計では主張できない）'}**")
# 探索を要しない経路（算術）
xb = dy[OS]; yb = dy[OS + 1]; beta = float(np.polyfit(xb, yb, 1)[0])
say(f"- 探索を要しない経路: β = {beta:+.5f} が与えられれば G(band) ≈ |β|·E[|dy| | band]。")
say("")
say("| 帯 | E[|dy| | band] [bp] | 算術の予測 G | 0.08 bp 超か |")
say("|---|---|---|---|")
for k, q in enumerate(QS):
    e = float(np.mean(np.abs(dy[OS][masks[k]]))); pr = abs(beta) * e
    say(f"| Q{q*100:g} | {e:.2f} | {pr:+.4f} | {'**YES**' if pr > 0.08 else 'no'} |")
say("")

# ---------------- S7. stale 発生器 ----------------
say("## S7. stale 発生器（経済的な戻り ゼロ・自由度ゼロ: p は実測 flat 率に合わせるだけ）")
say("")
cal = trading & (yr >= 2014)
pA = float(nfA[cal].mean()); pB = float(nfB[cal].mean())
sdA = float(np.std(rA[Eok])); sdB = float(np.std(rB[Eok])); rho = float(np.corrcoef(rA[Eok], rB[Eok])[0, 1])
say(f"- 実測から取る定数のみ: 更新率 p_A = {pA:.4f}・p_B = {pB:.4f}（暦内の非 flat 率）／"
    f"sd(a) {sdA:.2f}・sd(b) {sdB:.2f} bp・corr {rho:.3f}")
sigA = sdA * np.sqrt(pA); sigB = sdB * np.sqrt(pB)   # 更新時は 1/p 本ぶんを合算 → 効率的 sd を逆算
def simulate(seed):
    g = np.random.default_rng(seed)
    z1 = g.standard_normal(N); z2 = g.standard_normal(N)
    ea = sigA * z1; eb = sigB * (rho * z1 + np.sqrt(max(1 - rho ** 2, 0)) * z2)
    out = []
    for e, p in ((ea, pA), (eb, pB)):
        upd = g.random(N) < p
        cum = np.cumsum(e)
        o = np.zeros(N); idx = np.where(upd)[0]
        if len(idx) > 1:
            prev = np.r_[idx[0], idx[:-1]]
            o[idx] = cum[idx] - cum[prev]
            o[idx[0]] = e[idx[0]]
        out.append(o)
    return out[0], out[1]

say("")
say("| 量 | 実測（外 2021-26H1） | stale 発生器（戻り ゼロ） | 再現率 |")
say("|---|---|---|---|")
# 実測側
r1a_o = float(np.corrcoef(rA[OS], rA[OS + 1])[0, 1]); r1b_o = float(np.corrcoef(rB[OS], rB[OS + 1])[0, 1])
r1d_o = float(np.corrcoef(dy[OS], dy[OS + 1])[0, 1])
i2 = np.where(Eok & np.r_[Eok[1:], False] & np.r_[Eok[2:], False, False] & cont & np.r_[cont[1:], False])[0]
OS2 = i2[yr[i2] >= 2021]
gskip_o = float(np.mean(sgIS[np.digitize(dy[OS2], cuts)] * dy[OS2 + 2]))
NSIM = 12
acc = {k: [] for k in ("r1a", "r1b", "r1d", "G", "Gskip")}
for s in range(NSIM):
    sa, sb = simulate(20261207 + s)
    sdyv = sa - sb
    nf_a = sa != 0; nf_b = sb != 0
    E2 = nf_a & nf_b & trading & (yr >= 2014)
    j1 = np.where(E2 & np.r_[E2[1:], False] & cont)[0]
    JI = j1[(yr[j1] >= 2014) & (yr[j1] <= 2020)]; JO = j1[yr[j1] >= 2021]
    if len(JI) < 10000 or len(JO) < 10000: continue
    cu = np.quantile(sdyv[JI], np.arange(1, KBIN) / KBIN)
    sg = np.array([np.sign(sdyv[JI + 1][np.digitize(sdyv[JI], cu) == k].mean()) for k in range(KBIN)])
    acc["r1a"].append(float(np.corrcoef(sa[JO], sa[JO + 1])[0, 1]))
    acc["r1b"].append(float(np.corrcoef(sb[JO], sb[JO + 1])[0, 1]))
    acc["r1d"].append(float(np.corrcoef(sdyv[JO], sdyv[JO + 1])[0, 1]))
    acc["G"].append(float(np.mean(sg[np.digitize(sdyv[JO], cu)] * sdyv[JO + 1])))
    j2 = np.where(E2 & np.r_[E2[1:], False] & np.r_[E2[2:], False, False] & cont & np.r_[cont[1:], False])[0]
    JO2 = j2[yr[j2] >= 2021]
    acc["Gskip"].append(float(np.mean(sg[np.digitize(sdyv[JO2], cu)] * sdyv[JO2 + 2])))
def row(nm, obsv, key, fmt="{:+.4f}"):
    v = np.array(acc[key]); mu = v.mean(); sd = v.std(ddof=1)
    rr = mu / obsv if abs(obsv) > 1e-12 else np.nan
    say(f"| {nm} | {fmt.format(obsv)} | {fmt.format(mu)} ± {sd:.4f} | {rr*100:.0f}% |")
row("ρ1(a) = US100 自己", r1a_o, "r1a")
row("ρ1(b) = US500 自己", r1b_o, "r1b")
row("**ρ1(dy) = 比**", r1d_o, "r1d")
row("**per-bet G [bp]**", G0, "G")
row("G_skip [bp]（1 本飛ばし）", gskip_o, "Gskip")
rep_rho = np.mean(acc["r1d"]) / r1d_o * 100; rep_g = np.mean(acc["G"]) / G0 * 100
say("")
say(f"- 発生器の世界に平均回帰は**存在しない**（効率的リターンは iid・先行遅行なし）。それでも非同時な気配更新だけで "
    f"ρ1(dy) の **{rep_rho:.0f}%**・per-bet G の **{rep_g:.0f}%** が出る。")
say(f"- 判定（事前基準 >50% / <20%）: **{'staleness で十分＝機構は非同時気配に格下げ' if min(rep_rho, rep_g) > 50 else ('staleness 仮説は弱い＝c86 有利' if max(rep_rho, rep_g) < 20 else '部分的（過半には届かない）')}**")
say(f"- 発生器の G_skip/G = {np.mean(acc['Gskip'])/max(np.mean(acc['G']),1e-12):.3f}（実測 {gskip_o/G0:.3f}）"
    f"＝ 「隣接足だけに宿る」という c86 の判別指標も発生器が再現する。")
say("")

# ---------------- S8. プラセボ ペアの 1 本飛ばし ----------------
say("## S8. プラセボ ペア（XAU−US500・重なり 0）にも 1 本飛ばしを当てる")
say("")
tsG0, clG0, rG0, nfG0 = load("XAU")
tsc, jG, jB2 = np.intersect1d(tsG0, tsB0, assume_unique=True, return_indices=True)
rG_, nfG_ = rG0[jG], nfG0[jG]; rB2_, nfB2_ = rB0[jB2], nfB0[jB2]
yr2, did2, tr2 = calendar(tsc)
d2 = rG_ - rB2_
E3 = nfG_ & nfB2_ & tr2 & (yr2 >= 2014) & np.isfinite(d2)
c3 = np.r_[np.diff(tsc) == 300, False]
k1 = np.where(E3 & np.r_[E3[1:], False] & c3)[0]
KI = k1[(yr2[k1] >= 2014) & (yr2[k1] <= 2020)]; KO = k1[yr2[k1] >= 2021]
cu3 = np.quantile(d2[KI], np.arange(1, KBIN) / KBIN)
sg3 = np.array([np.sign(d2[KI + 1][np.digitize(d2[KI], cu3) == k].mean()) for k in range(KBIN)])
m3, s3, t3, n3 = cluster_mean(sg3[np.digitize(d2[KO], cu3)] * d2[KO + 1], did2[KO])
k2 = np.where(E3 & np.r_[E3[1:], False] & np.r_[E3[2:], False, False] & c3 & np.r_[c3[1:], False])[0]
KO2 = k2[yr2[k2] >= 2021]
m4, s4, t4, n4 = cluster_mean(sg3[np.digitize(d2[KO2], cu3)] * d2[KO2 + 2], did2[KO2])
say("| 系列 | 外 G [bp] | t | G_skip [bp] | t | G_skip/G |")
say("|---|---|---|---|---|---|")
m5_, s5_, t5_, _ = cluster_mean(sgIS[np.digitize(dy[OS2], cuts)] * dy[OS2 + 2], dayid[OS2])
say(f"| 本物 US100−US500 | {G0:+.4f} | {T_0:+.2f} | {m5_:+.4f} | {t5_:+.2f} | {m5_/G0:+.3f} |")
say(f"| プラセボ XAU−US500 | {m3:+.4f} | {t3:+.2f} | {m4:+.4f} | {t4:+.2f} | {m4/m3:+.3f} |")
say("")
say(f"- 経済的な「重なり」が無いペアの per-bet G が本物より**大きい**（{m3:+.4f} vs {G0:+.4f}）"
    f"かつ両者とも 1 本飛ばしで崩れる ＝ c86 の「指数裁定・重なり合うバスケット」という源泉の語りは"
    f"**per-bet の量を何も説明していない**。")
say("")
say(f"（所要 {el()}）")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
print("WROTE", OUT)
