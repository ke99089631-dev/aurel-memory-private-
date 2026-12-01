"""[反証レーン 2026-12-01 / G] **サバイバーシップ／脱落（attrition）** — c75 も A〜D 走も踏んでいない 1 点。
c75 は「決着率 94.78%」と母数に書くだけで、**未決着 5.2% を near × era で分解していない**。
x（TP 先着か）は**決着した双子にしか定義されない**ので、BASE = 決着 ∧ u 有効 で条件づけた Δx は
**結果の可用性による選択**を含む。near 群（壁がレンジ端＝近い）と far 群で決着確率が違えば、
near−far 対比は「どちらが先に当たるか」ではなく「**どちらが決着しやすいか**」を測っている可能性がある。

== 走る前に書いた私の核心仮説 ==
H1: **near と far で決着率が違う**（near は T が近いので決着しやすいはず）。差が era でも動けば
    事実 4 の「2010-15 局在」は脱落の時代差で作れる。
H2: **5.2% の脱落は −1.83 pp を説明できる大きさ**。脱落者の x を最悪に埋める Manski 境界
    （near 側全員 TP / far 側全員 SL、および逆）で 2010-15 の Δx の区間を出すと **0 を含むはず**。

== 事前固定（破断条件） ==
G1: 決着率を near × era で印字。**破断の材料 = near と far の決着率差が era 間で 1 pp 以上動く**。
G2: **破断 = Manski 最悪境界（脱落者を最も不利に埋める）が 0 を跨ぐ** かつ その幅が |Δx| より広い。
    併記 = 中立埋め（脱落者全員 x=0.5）での Δx と t。
G3: 較正 = 脱落者の near 率 と 決着者の near 率 を比べる（選択が群に非対称か）。
データ = A 走キャッシュのみ。発注なし・本番非編集・M5 scan なし。書込は data/refute_c75_attrition.md のみ。
"""
import os, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
OUT = os.path.join(DATA, "refute_c75_attrition.md")
L_ = []
def say(s=""):
    print(s); L_.append(s)
def flush():
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
x = z["x_tw"].astype(float); near = z["near"].astype(bool)
yr = z["yr_tw"].astype(np.int64); day = z["day_tw"].astype(np.int64)
dec = z["dec_tw"].astype(bool); ok = z["ok"].astype(bool)
POP = ok                      # u 有効な全双子（決着で条件づけ **ない**）

say("# [REFUTE c75 / G] サバイバーシップ／脱落 — 未決着 5.2% は「2010-15 局在」を作れるか — 2026-12-01")
say("(scripts/refute_c75_attrition_g.py・事前固定は docstring が正本・A 走キャッシュ)")
say("")
say(f"u 有効な全双子 {int(POP.sum())}・うち決着 {int((POP&dec).sum())}（{100*dec[POP].mean():.2f}%）"
    f"・未決着 {int((POP&~dec).sum())}（{100*(~dec[POP]).mean():.2f}%）")

ERAS = [("在 2010-2020", (yr <= 2020)), ("外 2021-26H1", (yr >= 2021)),
        ("2010-15", (yr <= 2015)), ("2016-20", (yr >= 2016) & (yr <= 2020)),
        ("2021-23", (yr >= 2021) & (yr <= 2023)), ("2024-26H1", (yr >= 2024))]

def se_day(h, cl):
    use = np.flatnonzero(h != 0)
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    return float(np.sqrt((np.bincount(inv, weights=h[use])**2).sum()))

def diff_t(y, msk):
    g1 = msk & near; g0 = msk & ~near
    n1 = int(g1.sum()); n0 = int(g0.sum())
    m1 = y[g1].mean(); m0 = y[g0].mean()
    h = np.zeros(len(y)); h[g1] = (y[g1]-m1)/n1; h[g0] = -(y[g0]-m0)/n0
    se = se_day(h, day)
    return m1-m0, se, (m1-m0)/se if se > 0 else np.nan

say("")
say("## G1 — 決着率を near × era で分解（c75 が出していない表）")
say("")
say("| era | n(全) | 決着率 near % | 決着率 far % | **差 pp** | 脱落者の near 率 % | 決着者の near 率 % |")
say("|---|---|---|---|---|---|---|")
G1 = {}
for nm, m in ERAS:
    P = POP & m
    dn = 100*dec[P & near].mean(); df = 100*dec[P & ~near].mean()
    G1[nm] = dn - df
    say(f"| {nm} | {int(P.sum())} | {dn:.2f} | {df:.2f} | **{dn-df:+.2f}** | "
        f"{100*near[P & ~dec].mean():.2f} | {100*near[P & dec].mean():.2f} |")
spread = max(G1[k] for k in ("2010-15","2016-20","2021-23","2024-26H1")) - \
         min(G1[k] for k in ("2010-15","2016-20","2021-23","2024-26H1"))
say("")
say(f"- 決着率差（near − far）の era 間の振れ幅 = **{spread:.2f} pp**（G1 の破断材料は 1 pp 以上）")

say("")
say("## G2 — Manski 最悪境界（脱落者の x を最も不利／有利に埋める）＋ 中立埋め")
say("")
say("| era | 決着のみ Δx pp (t) | 中立埋め x=0.5 Δx pp (t) | **Manski 下限 pp** | **Manski 上限 pp** | 幅 pp | 0 を跨ぐ |")
say("|---|---|---|---|---|---|---|")
for nm, m in ERAS:
    P = POP & m
    d_dec, se_dec, t_dec = diff_t(x, P & dec)
    xn = np.where(dec, x, 0.5)
    d_neu, se_neu, t_neu = diff_t(xn, P)
    # Manski: 未決着の near を 0（SL）/ far を 1（TP）→ 下限、逆 → 上限
    xlo = x.copy(); xlo[~dec & near] = 0.0; xlo[~dec & ~near] = 1.0
    xhi = x.copy(); xhi[~dec & near] = 1.0; xhi[~dec & ~near] = 0.0
    d_lo, _, _ = diff_t(xlo, P); d_hi, _, _ = diff_t(xhi, P)
    cross = (d_lo < 0) != (d_hi < 0)
    say(f"| {nm} | {100*d_dec:+.2f} ({t_dec:+.2f}) | {100*d_neu:+.2f} ({t_neu:+.2f}) | "
        f"**{100*d_lo:+.2f}** | **{100*d_hi:+.2f}** | {100*(d_hi-d_lo):.2f} | **{cross}** |")

say("")
say("## 判定（事前固定の破断条件）")
say("")
P15 = POP & (yr <= 2015)
d_dec, _, t_dec = diff_t(x, P15 & dec)
xn = np.where(dec, x, 0.5); d_neu, _, t_neu = diff_t(xn, P15)
say(f"- **G1**: 決着率差の era 振れ幅 **{spread:.2f} pp** → "
    f"{'**脱落の時代差あり（破断材料）**' if spread >= 1.0 else '**脱落の時代差は 1 pp 未満＝事実 4 を作れない**'}")
xlo = x.copy(); xlo[~dec & near] = 0.0; xlo[~dec & ~near] = 1.0
xhi = x.copy(); xhi[~dec & near] = 1.0; xhi[~dec & ~near] = 0.0
d_lo, _, _ = diff_t(xlo, P15); d_hi, _, _ = diff_t(xhi, P15)
say(f"- **G2**: 2010-15 の Manski 区間 [{100*d_lo:+.2f}, {100*d_hi:+.2f}] pp → "
    f"{'**0 を跨ぐ（最悪ケースでは説明できてしまう）**' if (d_lo<0)!=(d_hi<0) else '**0 を跨がない＝符号は脱落で反転しない**'}"
    f"／中立埋め {100*d_neu:+.2f} pp (t {t_neu:+.2f}) vs 決着のみ {100*d_dec:+.2f} pp (t {t_dec:+.2f})")
flush()
print(f"\n書込: {OUT}")
