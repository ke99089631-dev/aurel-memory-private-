# -*- coding: utf-8 -*-
"""
[REFUTE c72 b 走] 2026-11-30 — a 走で残った +6.00 pp（在）/+4.56 pp（外）を自分で殺しにいく
                              ＋ C4（新規性＝ソースコードの言い換えか）の決着

a 走の結果: 正しい帰無（窓レンジ内一様点）で超過は 22.76 → **+6.00 pp**（在・t 14.0）に縮んだが消えてはいない。
本走はその残りを 3 方向から攻める。全部ソースコードから出てくる予測である。

★ setup_engine.py:379-391 の読み（c72 は分解していない）:
    kind == "mid"  : pool = up − mid (UP) → **tp = mid + pool = up**（＝反対側の外壁そのもの）
                     pool = mid − dn (DOWN) → **tp = dn**
    kind == "outer": pool = pool_width(dn,mid,up) → **tp = wall ± pool**（＝壁の先への測定移動・構造的水準ではない）
    sl            : wall ∓ pool·SL_PAD_FR(0.33) を **MIN_SL_W = 3.0 USD で床止め**
  ⇒ 予測 (1): 「目標壁」という名前は **outer 13478 本 (69.5%) では誤り**（T は壁ではない）。
     一致の超過は **mid 5926 本に集中**するはずで、mid では T = up/dn ＝ wallbox が
     「直近 48 本の帯に入る最高レジ／最安サポ」として選んだ水準＝**定義上ほぼ窓の極値**。
     ⇒ その場合 c72 の「同定」は発見ではなく wallbox.py の言い換え（C4 BROKEN）。
  ⇒ 予測 (2): S の「逆一致」は **MIN_SL_W = 3.0 USD のパッド**。S は壁から約 3 USD 離れるので
     δ=0.89 USD の帯から構造的に外れる。risk==3.0（床が効いている本）で逆一致が強いはず。
  ⇒ 予測 (3): walls.py:16-21 の _swings は `h[i] >= max(h[i-3:i+4])` なので
     **窓の最大値は必ずスイング高に含まれる**。_cluster は近傍スイングの**平均**を壁価格にする（walls.py:42）。
     ⇒ 壁は極値の「近く」だが「等しくない」＝a 走の δ→0 崩壊（27%→5%）の機構はこれ。
     ⇒ 正しい帰無は「エンジン自身が検出した壁集合からの一様抽出」。これが真と同率なら同定の情報量はゼロ。

事前固定（走る前）:
  B1 wall_kind 分解: outer / mid 別に 真・一様点帰無・超過。
     **C4 BROKEN ⇔ mid の超過が outer の 2 倍以上 かつ outer の超過が 3 pp 未満**（在/外 両方）。
  B2 帯制限帰無: 一様点を「窓レンジ」ではなく **直近 48 本レンジ ±45%（wallbox の候補帯）** から引く。
     **a 走の残差 BROKEN ⇔ 超過が 在 < 3 pp に落ちる。**
  B3 エンジン自身の壁集合からの一様抽出帰無（production walls.find_walls を**読取で呼ぶだけ**・
     層化部分標本 3000 本）。**C4 BROKEN ⇔ 壁集合帰無の率が 真の率の 0.8 倍以上。**
  B4 S と MIN_SL_W: |S − 最近極値| の USD 分位・risk==3.0 vs risk>3.0 の逆一致。
     **S の『極値を避ける』= 構造 BROKEN ⇔ risk==3.0 群の逆一致が risk>3.0 群より強く、
       かつ |S−極値| の最頻が 3 USD 近傍。**

読取専用・発注なし・本番ファイル非編集（production は import して純関数を呼ぶだけ）。seed 20261130。
"""
import json, os, sys, time
import numpy as np, pandas as pd

t0 = time.time()
SEED = 20261130
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); LIVE = os.path.dirname(ROOT)
OUT = os.path.join(DATA, "refute_c72_wall_is_extreme_b.md")
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; HI = z["high"]; LO = z["low"]; CL = z["close"]
te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te); assert (ts[ix] == te).all()
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)
P1 = np.where(s > 0, LO[ix] + tr["mae_bar0"].values * risk, HI[ix] - tr["mae_bar0"].values * risk)
P2 = np.where(s > 0, HI[ix] - tr["mfe_bar0"].values * risk, LO[ix] + tr["mfe_bar0"].values * risk)
P = 0.5 * (P1 + P2); T = P + s * b * risk; S = P - s * risk
day = te // 86400; yr = tr["year"].values; kind = tr["wall_kind"].values
W = {"在 2010-2020": (yr >= 2010) & (yr <= 2020), "外 2021-26H1": (yr >= 2021), "近年 2024-26H1": (yr >= 2024)}
dv = 0.25 * risk
rng = np.random.default_rng(SEED)
DRAW = 20

def clus_mean(y, cl, msk):
    yy = y[msk].astype(float); cc = cl[msk]; n = len(yy)
    if n < 30: return np.nan, np.nan, 0
    m = yy.mean(); _, inv = np.unique(cc, return_inverse=True)
    h = np.bincount(inv, weights=yy - m)
    return m, np.sqrt((h ** 2).sum()) / n, len(h)

sh = pd.Series(HI); sl = pd.Series(LO)
r72h = sh.rolling(72).max().to_numpy(); r72l = sl.rolling(72).min().to_numpy()
Hx = r72h[ix - 1]; Lx = r72l[ix - 1]
ok = np.isfinite(Hx) & np.isfinite(Lx)

def hit(lv):
    return ((np.minimum(np.abs(lv - Hx), np.abs(lv - Lx)) <= dv) & ok).astype(float)

truT = hit(T); truS = hit(S)
# 窓レンジ内 一様点（a 走と同じ帰無）
uni = np.zeros(len(tr))
for _ in range(DRAW):
    u = rng.random(len(tr)); uni += hit(Lx + u * (Hx - Lx))
uni /= DRAW

say(f"# [REFUTE c72 b 走] 残差 +6.00 pp を殺す ＋ C4 決着 — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"n={len(tr)}（outer {int((kind=='outer').sum())}／mid {int((kind=='mid').sum())}）、seed={SEED}")

# ================= B1 wall_kind 分解 =================
say("")
say("## B1 wall_kind 分解 — 「目標壁」は 69.5% の本では壁ではない（setup_engine.py:379-391）")
say("mid: tp = mid ± pool = **反対側の外壁そのもの**／outer: tp = wall ± pool = **測定移動の射影（構造的水準でない）**")
say("")
say("| 窓 | kind | n | 真 一致率 | 一様点帰無 | 超過 (pp) | t | nd |")
say("|---|---|---|---|---|---|---|---|")
exc = {}
for wn, wm in W.items():
    for kn in ("outer", "mid"):
        m = wm & ok & (kind == kn)
        mm, se, nd = clus_mean(truT - uni, day, m)
        exc[(wn, kn)] = 100 * mm
        say(f"| {wn} | {kn} | {int(m.sum())} | {100*truT[m].mean():.2f}% | {100*uni[m].mean():.2f}% | "
            f"**{100*mm:+.2f}** | {mm/se:+.1f} | {nd} |")
c4a = all(exc[(w, "mid")] >= 2.0 * exc[(w, "outer")] and exc[(w, "outer")] < 3.0
          for w in ("在 2010-2020", "外 2021-26H1"))
say("")
say(f"- 在: mid {exc[('在 2010-2020','mid')]:+.2f} vs outer {exc[('在 2010-2020','outer')]:+.2f} pp"
    f"／外: mid {exc[('外 2021-26H1','mid')]:+.2f} vs outer {exc[('外 2021-26H1','outer')]:+.2f} pp")
say(f"- **B1 の事前固定判定 = {'C4 BROKEN（超過は mid に集中＝ソースの言い換え）' if c4a else 'survived'}**")

# ================= B2 帯制限帰無 =================
say("")
say("## B2 帯制限帰無 — wallbox の候補帯（直近 48 本レンジ ±45%）から一様抽出")
r48h = sh.rolling(48).max().to_numpy(); r48l = sl.rolling(48).min().to_numpy()
rb_hi = r48h[ix - 1]; rb_lo = r48l[ix - 1]
span = np.where(rb_hi > rb_lo, rb_hi - rb_lo, 1.0)
pad = 0.45 * span
blo = rb_lo - pad; bhi = rb_hi + pad
uni_b = np.zeros(len(tr))
for _ in range(DRAW):
    u = rng.random(len(tr)); uni_b += hit(blo + u * (bhi - blo))
uni_b /= DRAW
say("| 窓 | kind | 真 | 帯制限 一様帰無 | 超過 (pp) | t |")
say("|---|---|---|---|---|---|")
e_b2 = {}
for wn, wm in W.items():
    for kn in ("all", "outer", "mid"):
        m = wm & ok & (np.ones(len(tr), bool) if kn == "all" else (kind == kn))
        mm, se, nd = clus_mean(truT - uni_b, day, m)
        if kn == "all": e_b2[wn] = 100 * mm
        say(f"| {wn} | {kn} | {100*truT[m].mean():.2f}% | {100*uni_b[m].mean():.2f}% | **{100*mm:+.2f}** | {mm/se:+.1f} |")
say("")
say(f"- 在 全体 超過 = **{e_b2['在 2010-2020']:+.2f} pp**（事前固定: < 3 pp なら a 走の残差は BROKEN）")
say(f"- **B2 判定 = {'BROKEN' if e_b2['在 2010-2020'] < 3.0 else 'survived'}**")

# ================= B3 エンジン自身の壁集合からの帰無 =================
say("")
say("## B3 エンジン自身の壁集合からの一様抽出帰無（production walls.find_walls を読取で呼ぶ）")
sys.path.insert(0, LIVE)
import walls as WMOD  # 純 numpy・I/O なし・副作用なし（読取のみ）
WALL_WIN, BAND_WIN, BAND_PAD_FR = 200, 48, 0.45
cand_sub = np.where(ok & (ix >= WALL_WIN + 1))[0]
rs = np.random.default_rng(SEED + 1)
SUB = 3000
sub = np.sort(rs.choice(cand_sub, size=min(SUB, len(cand_sub)), replace=False))
say(f"層化なし一様部分標本 {len(sub)} 本（計算量のため・ix>={WALL_WIN+1}）。窓 = [ix-200, ix-1]（setup_engine.py:342 と同一）")
rec = []
for q in sub:
    i = int(ix[q])
    h_ = HI[i - WALL_WIN:i]; l_ = LO[i - WALL_WIN:i]; c_ = CL[i - WALL_WIN:i]
    atr = float(np.mean(h_[-14:] - l_[-14:]))
    ws = WMOD.find_walls(h_, l_, c_, atr)
    if not ws:
        continue
    strong = [x for x in ws if x["touches"] >= 2] or ws
    rb_h = float(np.max(h_[-BAND_WIN:])); rb_l = float(np.min(l_[-BAND_WIN:]))
    sp = rb_h - rb_l if rb_h > rb_l else max(atr * 3, 1.0)
    pd_ = BAND_PAD_FR * sp
    cnd = [x for x in strong if rb_l - pd_ <= x["price"] <= rb_h + pd_] or strong
    pr = np.array([x["price"] for x in cnd])
    res = [x["price"] for x in cnd if x["kind"] == "res"]
    sup = [x["price"] for x in cnd if x["kind"] == "sup"]
    up_p = max(res) if res else float(pr.max()); dn_p = min(sup) if sup else float(pr.min())
    rec.append((q, pr, up_p, dn_p, float(np.max(h_[-72:])), float(np.min(l_[-72:]))))
say(f"壁検出できた本: {len(rec)}／{len(sub)}（{time.time()-t0:.1f} s 経過）")

qs = np.array([r[0] for r in rec])
# (i) エンジンの up/dn 壁 自体が直近 72 本極値か
dup = np.array([abs(r[2] - r[4]) for r in rec]); ddn = np.array([abs(r[3] - r[5]) for r in rec])
say("")
say("### (i) エンジンの外壁 up/dn は直近 72 本の極値そのものか（walls.py:16-21 の予測）")
say(f"- |up 壁 − 直近 72 本 高| USD 分位 p10/25/50/75/90 = {np.percentile(dup,[10,25,50,75,90]).round(3)}"
    f"／δ=0.25·risk 以内の割合 **{100*np.mean(dup <= dv[qs]):.1f}%**")
say(f"- |dn 壁 − 直近 72 本 安| USD 分位 = {np.percentile(ddn,[10,25,50,75,90]).round(3)}"
    f"／δ 以内の割合 **{100*np.mean(ddn <= dv[qs]):.1f}%**")
say(f"- 壁候補数 中位 = {np.median([len(r[1]) for r in rec]):.0f} 本")
say("→ 外壁は極値の **近傍だが等しくない**（_cluster がスイング群の平均を取る・walls.py:42）＝a 走の δ→0 崩壊の機構。")

# (ii) 壁集合からの一様抽出帰無
say("")
say("### (ii) 「エンジンの壁集合から一様に 1 本引く」帰無 vs 真の T")
acc_w = np.zeros(len(rec))
for k, r in enumerate(rec):
    pr = r[1]; q = r[0]
    pick = rs.choice(pr, size=DRAW, replace=True)
    acc_w[k] = np.mean(np.minimum(np.abs(pick - Hx[q]), np.abs(pick - Lx[q])) <= dv[q])
say("| 窓 | kind | n | 真 T | 壁集合帰無 | 比 (帰無/真) |")
say("|---|---|---|---|---|---|")
b3 = {}
for wn, wm in W.items():
    for kn in ("all", "outer", "mid"):
        sel = wm[qs] & (np.ones(len(qs), bool) if kn == "all" else (kind[qs] == kn))
        if sel.sum() < 30: continue
        rt = 100 * truT[qs][sel].mean(); rw = 100 * acc_w[sel].mean()
        if kn == "all": b3[wn] = rw / rt if rt > 0 else np.nan
        say(f"| {wn} | {kn} | {int(sel.sum())} | {rt:.2f}% | {rw:.2f}% | **{rw/rt:.2f}** |")
c4b = all(b3.get(w, 0) >= 0.8 for w in ("在 2010-2020", "外 2021-26H1"))
say("")
say(f"- 事前固定: 壁集合帰無 / 真 ≥ 0.8 なら **同定の情報量はゼロ（C4 BROKEN）**")
say(f"- 実測比 = 在 {b3.get('在 2010-2020', float('nan')):.2f}／外 {b3.get('外 2021-26H1', float('nan')):.2f}"
    f" → **{'C4 BROKEN' if c4b else 'survived'}**")

# ================= B4 S と MIN_SL_W =================
say("")
say("## B4 S の『極値を避ける』は MIN_SL_W=3.0 USD のパッドか（c72 §7 の未分離を決着）")
dS = np.minimum(np.abs(S - Hx), np.abs(S - Lx))
dT = np.minimum(np.abs(T - Hx), np.abs(T - Lx))
say(f"- |S − 最近極値| USD 分位 p10/25/50/75/90 = {np.percentile(dS[ok],[10,25,50,75,90]).round(3)}")
say(f"- |T − 最近極値| USD 分位 = {np.percentile(dT[ok],[10,25,50,75,90]).round(3)}")
say(f"- risk == 3.0（MIN_SL_W の床が効いている）の割合 = **{100*np.mean(risk <= 3.0001):.1f}%**")
say("")
say("| 窓 | 群 | n | S 真 | 一様点帰無 | 逆一致 (pp) | t | |S−極値| 中位 |")
say("|---|---|---|---|---|---|---|---|")
flo = risk <= 3.0001
for wn, wm in W.items():
    for gn, gm in (("risk==3.0（床）", flo), ("risk>3.0（pool パッド）", ~flo)):
        m = wm & ok & gm
        if m.sum() < 30: continue
        mm, se, nd = clus_mean(truS - uni, day, m)
        say(f"| {wn} | {gn} | {int(m.sum())} | {100*truS[m].mean():.2f}% | {100*uni[m].mean():.2f}% | "
            f"**{100*mm:+.2f}** | {mm/se:+.1f} | {np.median(dS[m]):.3f} |")
say("")
hh, ee = np.histogram(dS[ok & flo], bins=[0, 1, 2, 2.5, 3, 3.5, 4, 6, 10, 1e9])
say(f"- risk==3.0 群の |S−極値| ヒストグラム（USD 区切り {list(ee[:-1])}）= {list(hh)}")
say(f"  → 3.0 USD 近傍（2.5〜3.5）に {100*hh[3]/max(1,hh.sum()):.1f}% ・ピーク位置が MIN_SL_W と一致するかを読む")

say("")
say("## b 走 事前固定の集計")
say(f"- B1（超過は mid に集中＝C4）= **{'BROKEN' if c4a else 'survived'}**")
say(f"- B2（帯制限帰無で残差 < 3 pp）= **{'BROKEN' if e_b2['在 2010-2020'] < 3.0 else 'survived'}**")
say(f"- B3（壁集合帰無 / 真 ≥ 0.8）= **{'C4 BROKEN' if c4b else 'survived'}**")
say(f"総時間 {time.time()-t0:.1f} s")
