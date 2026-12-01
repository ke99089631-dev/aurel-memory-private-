"""[反証レーン 2026-12-01 / F] **自分の E2 を反証する**。
E2 は「2010-15 局在」の窓選択補正を **年ラベルの日単位ランダム置換** で帰無にした（p 0.0220 → survived）。
しかしランダム置換は**時系列依存を壊す**: 実際の窓は「連続した時間のブロック」であり、置換帰無の
「窓」は 17 年に散らばったランダムな日の集合になる。near 率・R6・risk には**遅い drift** がある
（c75 事実 1: near 率 21.5% → 12.5%・risk 3.38 → 4.83 USD）ので、置換帰無は真の帰無より**狭い**
＝ **p が小さく出る（反保守）**はず。私の「survived」は自分の帰無の人工物かもしれない。

正しい帰無 = **巡回シフト（circular shift）**。日を時間順に並べ、年ラベルのベクトルを k 日ぶん回す。
  yd_rot[i] = yd[(i + k) mod n_days]
これで ① 各「年」は依然として**連続した日のブロック**（窓は連続ブロックのまま）② 日内の x の構造は無傷
③ 年あたりの日数も保存 ④ しかし x の遅い drift と年ラベルの対応だけが壊れる。
＝ 時系列依存を保ったまま「どの時代に濃いか」の帰無を作る（block bootstrap / shift test の標準形）。

== 事前固定（破断条件・この docstring を書いてから数字を見る） ==
G1: **私の E2「survived」を取り下げる条件 = 巡回シフト帰無での選択補正 p > 0.05**
    （＝ 2011-2014 の max|t| 3.93 は、時系列依存を保った帰無では珍しくない）。
G2: 併記 = 置換帰無と巡回シフト帰無の max|t| 分布を同じ表で比べ、**どちらが広いか**を実測する。
    予測: シフト帰無の方が広い（95% が 3.69 より大きい）。もしシフト帰無の方が**狭い**なら私の
    「置換は反保守」という読みが外れ、E2 の p 0.0220 は**むしろ保守的**だったと記録する。
G3: 4 era 家族（c75/T4 の p 0.0210）も同じシフト帰無で再計算して併記する。
データ = A 走キャッシュ data/refute_c75_twins.npz のみ。発注なし・本番非編集・M5 scan なし。
書込は data/refute_c75_window_shift.md のみ。
"""
import os, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
OUT = os.path.join(DATA, "refute_c75_window_shift.md")
SEED = 20261201
L_ = []
def say(s=""):
    print(s); L_.append(s)
def flush():
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
x = z["x_tw"].astype(float); near = z["near"].astype(bool)
yr = z["yr_tw"].astype(np.int64); day = z["day_tw"].astype(np.int64)
u = z["u"].astype(float)
BASE = z["dec_tw"].astype(bool) & z["ok"].astype(bool)

say("# [REFUTE c75 / F] 自分の E2 を反証する — 巡回シフト帰無（時系列依存を保つ）— 2026-12-01")
say("(scripts/refute_c75_window_shift_f.py・事前固定は docstring が正本・A 走キャッシュ・seed 20261201)")
say("")

def deciles(vals, msk, nq=10):
    e = np.nanquantile(vals[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(vals), -1, np.int64); fin = np.isfinite(vals)
    Q[fin] = np.clip(np.searchsorted(e, vals[fin], side="right") - 1, 0, nq - 1)
    return Q
Q10 = deciles(u, BASE, 10); Q1 = np.zeros(len(u), np.int64)

def day_cell_table(msk, strat, nq):
    idx = np.flatnonzero(msk & (strat >= 0))
    ud, inv = np.unique(day[idx], return_inverse=True)
    nd = len(ud); lin = inv * nq + strat[idx]
    n1 = np.bincount(lin, weights=near[idx].astype(float), minlength=nd*nq).reshape(nd, nq)
    nt = np.bincount(lin, minlength=nd*nq).reshape(nd, nq); n0 = nt - n1
    s1 = np.bincount(lin, weights=x[idx]*near[idx], minlength=nd*nq).reshape(nd, nq)
    st = np.bincount(lin, weights=x[idx], minlength=nd*nq).reshape(nd, nq); s0 = st - s1
    yd = np.zeros(nd, np.int64); yd[inv] = yr[idx]
    ordr = np.argsort(ud)          # 日を時間順に（巡回シフトのため必須）
    return n1[ordr], n0[ordr], s1[ordr], s0[ordr], yd[ordr], ud[ordr]

def est(n1, n0, s1, s0, dsel, strat, min_cell=10):
    A1=n1[dsel]; A0=n0[dsel]; B1=s1[dsel]; B0=s0[dsel]
    N1=A1.sum(0); N0=A0.sum(0); S1=B1.sum(0); S0=B0.sum(0)
    if not strat:
        t1=N1.sum(); t0=N0.sum()
        if t1<10 or t0<10: return np.nan, np.nan
        m1=S1.sum()/t1; m0=S0.sum()/t0
        agg=(B1.sum(1)-A1.sum(1)*m1)/t1-(B0.sum(1)-A0.sum(1)*m0)/t0
        return m1-m0, np.sqrt((agg**2).sum())
    ok=(N1>=min_cell)&(N0>=min_cell)
    if not ok.any(): return np.nan, np.nan
    nq_=(N1+N0)*ok; w=nq_/nq_.sum()
    m1=np.where(ok,S1/np.maximum(N1,1),0.0); m0=np.where(ok,S0/np.maximum(N0,1),0.0)
    d=float((w*(m1-m0)).sum())
    c1=np.where(ok,w/np.maximum(N1,1),0.0); c0=np.where(ok,w/np.maximum(N0,1),0.0)
    agg=((B1-A1*m1)*c1).sum(1)-((B0-A0*m0)*c0).sum(1)
    return d, float(np.sqrt((agg**2).sum()))

TA = day_cell_table(BASE, Q1, 1); TB = day_cell_table(BASE, Q10, 10)
assert np.array_equal(TA[5], TB[5])
yd = TA[4]; nday = len(yd)
TAB = [(False, TA[:4]), (True, TB[:4])]

YS = np.arange(2010, 2027)
CAND = [(a, b) for i, a in enumerate(YS) for b in YS[i:] if (b - a + 1) >= 4]
ERA4 = [(2010, 2015), (2016, 2020), (2021, 2023), (2024, 2026)]

def all_t(ydv, wins):
    out = []
    for (a, b) in wins:
        ds = (ydv >= a) & (ydv <= b)
        for st, tb in TAB:
            d, se = est(tb[0], tb[1], tb[2], tb[3], ds, st)
            out.append(np.nan if (not np.isfinite(d) or not np.isfinite(se) or se <= 0) else d/se)
    return np.array(out, float)

obs_all = all_t(yd, CAND); obs_e4 = all_t(yd, ERA4)
o_all = np.nanmax(np.abs(obs_all)); o_e4 = np.nanmax(np.abs(obs_e4))
am = int(np.nanargmax(np.abs(obs_all)))
say(f"日数 {nday}・検定数 連続窓 {len(CAND)} ×2 推定子 = {len(obs_all)}")
say(f"観測 max|t| = **{o_all:.2f}**（窓 {CAND[am//2][0]}-{CAND[am//2][1]}・{'u 層化' if am%2 else 'naive'}）"
    f"／4 era 家族 **{o_e4:.2f}**")

rng = np.random.default_rng(SEED + 7)
B = 1000
ks = rng.integers(1, nday, size=B)
mx_s = np.empty(B); mx_s4 = np.empty(B)
for i, k in enumerate(ks):
    ydr = np.roll(yd, int(k))
    mx_s[i] = np.nanmax(np.abs(all_t(ydr, CAND)))
    mx_s4[i] = np.nanmax(np.abs(all_t(ydr, ERA4)))
p_s = float((mx_s >= o_all).mean()); p_s4 = float((mx_s4 >= o_e4).mean())

say("")
say("| 帰無 | 家族 | 観測 max\\|t\\| | 帰無 中央値 | 90% | 95% | 最大 | **選択補正 p** |")
say("|---|---|---|---|---|---|---|---|")
say(f"| **巡回シフト（新・F・時系列依存を保つ）** | 全連続窓 ×2 = {len(obs_all)} | **{o_all:.2f}** | "
    f"{np.median(mx_s):.2f} | {np.quantile(mx_s,0.90):.2f} | {np.quantile(mx_s,0.95):.2f} | {mx_s.max():.2f} | **{p_s:.4f}** |")
say(f"| 日単位ランダム置換（E2） | 全連続窓 ×2 = {len(obs_all)} | **{o_all:.2f}** | 2.79 | 3.46 | 3.69 | 4.89 | **0.0220** |")
say(f"| **巡回シフト** | 4 era ×2 = 8 | **{o_e4:.2f}** | {np.median(mx_s4):.2f} | {np.quantile(mx_s4,0.90):.2f} | "
    f"{np.quantile(mx_s4,0.95):.2f} | {mx_s4.max():.2f} | **{p_s4:.4f}** |")
say(f"| 日単位ランダム置換（E2/T4） | 4 era ×2 = 8 | **{o_e4:.2f}** | 2.13 | 2.89 | 3.13 | 4.14 | **0.0210** |")
say("")
wider = np.quantile(mx_s, 0.95) > 3.69
say(f"- G2: シフト帰無の 95% = **{np.quantile(mx_s,0.95):.2f}** vs 置換帰無 3.69 → "
    f"シフト帰無の方が **{'広い（＝置換は反保守だった・私の読みが当たり）' if wider else '狭い／同等（＝置換は反保守ではなかった・私の読みが外れ）'}**")
say("")
say("## 判定（事前固定の破断条件）")
say("")
say(f"- **G1**: 巡回シフト帰無での選択補正 p = **{p_s:.4f}** → 私の E2「survived」は "
    f"**{'取り下げ（broken・時系列依存を保った帰無では珍しくない）' if p_s > 0.05 else '維持（survived・時系列依存を保った帰無でも生き残る）'}**")
say(f"- **G3**: 4 era 家族のシフト帰無 p = **{p_s4:.4f}**（c75/T4 の置換 p 0.0210 との比較）")
flush()
print(f"\n書込: {OUT}")
