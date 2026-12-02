"""
c79c — c79b 攻撃 B で唯一生き残った割れ目を潰す（同サイクル内・補遺 C の 3 本目）
AURELIAN 研究レーン cycle79 / 2026-12-02

c79b B の結果: Z_C 暦 の ΔG 優位は **class 2（08:30 ET 発表日の 08:30–12:30）に 100% 局在**
  （class 2 を落とすと 外 ΔG +0.0016 t +0.65）。class 2 内の per-bar ΔG は
  外 +0.2566 (t 2.61)／近年 +0.3480 (t 2.05)＝近年の 95% 上限 0.679 bp は近年の門 0.520 bp を**跨ぐ**。
  → ここだけ「閉じた」と言えない。

★致命的な交絡（事前に宣言）: class 2 は「発表日」∧「08:30–12:30 ET」の**積**である。
  ベースライン（自己のみ）の符号表は**全時刻で共通**なので、「今は 08:30–12:30 ET である」
  という**時刻情報だけ**でも同じ ΔG が出得る（＝暦の情報ではない）。
  決着させる対照 = **非発表日の同じ時刻窓**（時刻一致プラセボ・c32/c33 の双子と同じ発想）。

事前固定:
  H79c-1: class 2 の ΔG が「暦固有」なら、非発表日の同時刻窓 ΔG は有意に小さい（差 t ≥ 2）。
  H79c-0（帰無・既定）: 両者は区別できない＝c79b の割れ目は**時刻の再分割**であって暦ではない。
  主統計 = 窓内 per-bar ΔG（在で符号表固定 → 外/近年）と**絶対水準 G1**（門と比べるべき量）、
    および per-bet（窓内で在 |t| ≥ 2 の状態だけ）。se = 日クラスタ。
  絶対水準の判定: 窓内 per-bet G の 95% 下限 > 門 なら PASS（＝門を超える腕が実在）。
データ = 既存 npz/csv のみ。seed 792。
"""
import os, time
import numpy as np
import pandas as pd

t_start = time.time()
np.random.seed(792)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
MAC = os.path.join(OUT, "macro")
LN2 = np.log(2.0)
COST_USD = 0.16
NY = "America/New_York"
LINES = []


def P(s=""):
    print(s)
    LINES.append(s)


def clus_se(v, day):
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    return float(np.sqrt((ds ** 2).sum()) / len(v))


z = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
ts = z["ts"].astype(np.int64)
close = z["close"].astype(np.float64)
lc = np.log(close)
r = np.zeros(len(lc))
r[1:] = np.diff(lc)
contig = np.zeros(len(ts), bool)
contig[1:] = (np.diff(ts) == 300)
valid = contig & (r != 0.0)
a = 1.0 - np.exp(-LN2 / 288.0)
absr = np.abs(r)
sc = np.empty(len(r))
cur = np.nan
for i in range(len(r)):
    sc[i] = cur
    if valid[i]:
        cur = absr[i] if not np.isfinite(cur) else cur + a * (absr[i] - cur)
zr = np.where(valid & np.isfinite(sc) & (sc > 0), r / np.where(sc > 0, sc, 1.0), np.nan)
valid = valid & np.isfinite(zr)
year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020)
OS = (year >= 2021)
RE = (year >= 2024)
CUT = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
bin3 = np.full(len(r), -1, np.int64)
bin3[valid] = np.digitize(zr[valid], CUT)
cost = {"out": COST_USD / float(np.median(close[valid & OS])) * 1e4,
        "recent": COST_USD / float(np.median(close[valid & RE])) * 1e4}

def nfp_dates_v2(y0=2009, y1=2026):
    out = []
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            d12 = pd.Timestamp(year=y, month=m, day=12)
            sat = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7)
            rel = sat + pd.Timedelta(days=20)
            if rel.month == 1 and rel.day == 1:
                rel += pd.Timedelta(days=7)
            if rel.month == 7 and rel.day == 4:
                rel -= pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)

cpi = pd.DatetimeIndex(pd.read_csv(os.path.join(MAC, "CPI_dates.csv"))["date"].map(pd.Timestamp))
nfp = nfp_dates_v2()
et = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
et_day = pd.DatetimeIndex(et.date)
et_min = np.asarray(et.hour * 60 + et.minute, dtype=np.int64)
wd = np.asarray(et.weekday, dtype=np.int64)
d830 = pd.DatetimeIndex(sorted(set(nfp.normalize()) | set(cpi.normalize())))
is830 = np.isin(et_day.values.astype("datetime64[D]"), d830.values.astype("datetime64[D]"))
inwin = (et_min >= 510) & (et_min < 750)     # 08:30-12:30 ET

csum = np.concatenate([[0.0], np.cumsum(r)])
cv = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])
K, H = 3, 1
t = np.arange(K - 1, len(valid) - H, dtype=np.int64)
ok = (cv[t + H + 1] - cv[t - K + 1]) == (H + K)
t = t[ok]
yr = csum[t + H + 1] - csum[t + 1]
t = t[yr != 0.0]
yr = csum[t + H + 1] - csum[t + 1]
x0 = bin3[t] + 3 * bin3[t - 1] + 9 * bin3[t - 2]
day = ts[t] // 86400
EV = is830[t]
WIN = inwin[t]
WD = wd[t]
IN, OUT_, REC = IS[t], OS[t], RE[t]

P("# c79c — 発表窓の ΔG は「暦」か「時刻」か（時刻一致プラセボ）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 792")
P("")
P(f"- 母数 {len(t)} 本・外 {int(OUT_.sum())}・近年 {int(REC.sum())}・門 外 {cost['out']:.3f} / 近年 {cost['recent']:.3f} bp")
P(f"- 08:30 ET 発表日 {len(d830)} 日・窓 08:30–12:30 ET 内の本 {int(WIN.sum())}"
  f"（うち発表日 {int((WIN&EV).sum())}・非発表日 {int((WIN&~EV).sum())}）")
P("")

# 在で 2 つの符号表（自己のみ / 自己 × 2 値の窓ラベル）を作る
sg0 = np.sign(np.bincount(x0[IN], weights=yr[IN], minlength=27))


def arm(label_in, label_all, L):
    """label: 0..L-1 の腕ラベル（在で符号表 → 窓別に評価）"""
    x1i = x0[IN] + 27 * label_in
    sg1 = np.sign(np.bincount(x1i, weights=yr[IN], minlength=27 * L))
    cnt = np.bincount(x1i, minlength=27 * L)
    tv = np.zeros(27 * L)
    mu = np.zeros(27 * L)
    for xx in np.where(cnt >= 200)[0]:
        sel = x1i == xx
        v = yr[IN][sel] * 1e4
        se = clus_se(v, day[IN][sel])
        mu[xx] = v.mean()
        tv[xx] = v.mean() / se if se > 0 else 0.0
    return sg1, tv, mu


# 腕 A: 暦（発表日 ∧ 窓）  腕 B: 時刻のみ（窓・発表日かどうかを無視）
labA = (EV & WIN).astype(np.int64)
labB = WIN.astype(np.int64)
sgA, tvA, muA = arm(labA[IN], labA, 2)
sgB, tvB, muB = arm(labB[IN], labB, 2)

P("## 1. 窓内の per-bar ΔG（自己のみ → 自己 × ラベル）と**絶対水準 G1**")
P("")
P("| 評価する部分集合 | 窓 | n | ΔG [bp] | se | t | G1 絶対 [bp] | se | t | 門 | G1 95% 上限 ÷ 門 |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
rows = {}
for wl, wm in [("out", OUT_), ("recent", REC)]:
    for sl, sm, sg, lab in [
        ("発表日 ∧ 窓（c79b の割れ目）", EV & WIN, sgA, labA),
        ("非発表日 ∧ 窓（★時刻一致プラセボ）", (~EV) & WIN, sgB, labB),
        ("窓（発表/非発表 を区別しない・腕 B）", WIN, sgB, labB),
    ]:
        m = wm & sm
        if m.sum() < 100:
            continue
        x1 = x0[m] + 27 * lab[m]
        g1 = yr[m] * sg[x1] * 1e4
        g0 = yr[m] * sg0[x0[m]] * 1e4
        d = g1 - g0
        se_d = clus_se(d, day[m])
        se_1 = clus_se(g1, day[m])
        c = cost[wl]
        P(f"| {sl} | {wl} | {int(m.sum())} | {d.mean():+.4f} | {se_d:.4f} | {d.mean()/se_d:+.2f} | "
          f"{g1.mean():+.4f} | {se_1:.4f} | {g1.mean()/se_1:+.2f} | {c:.3f} | "
          f"{(g1.mean()+1.96*se_1)/c:.3f} |")
        rows[(wl, sl)] = (d.mean(), se_d, g1.mean(), se_1, int(m.sum()))
P("")

P("## 2. ★暦 vs 時刻の差（H79c-1 の主統計）")
P("")
for wl in ["out", "recent"]:
    a_ = rows.get((wl, "発表日 ∧ 窓（c79b の割れ目）"))
    b_ = rows.get((wl, "非発表日 ∧ 窓（★時刻一致プラセボ）"))
    if not a_ or not b_:
        continue
    diff = a_[0] - b_[0]
    se = np.sqrt(a_[1] ** 2 + b_[1] ** 2)
    P(f"- {wl}: 発表日 ΔG {a_[0]:+.4f} ± {a_[1]:.4f} vs 非発表日 同時刻 {b_[0]:+.4f} ± {b_[1]:.4f}"
      f" → **差 {diff:+.4f} ± {se:.4f} (t {diff/se:+.2f})** → "
      f"{'暦固有（H79c-1 支持）' if abs(diff/se) >= 2 else '**区別不能 ＝ 暦でなく時刻の再分割（H79c-0）**'}")
P("")

P("## 3. per-bet（窓内で 在 |t| ≥ 2 の状態だけに賭ける）— 門と比べるべき絶対水準")
P("")
P("| 腕 | 窓 | 部分集合 | 張った本 | f（窓内） | per-bet G [bp] | se | 95% 下限 | 95% 上限 | 門 | 下限 > 門 |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
pass_any = False
for wl, wm in [("out", OUT_), ("recent", REC)]:
    for nm, sm, tv, mu, lab in [("A 暦", EV & WIN, tvA, muA, labA),
                                ("B 時刻", WIN, tvB, muB, labB)]:
        m = wm & sm
        x1 = x0[m] + 27 * lab[m]
        pick = (np.abs(tv) >= 2.0)[x1]
        if pick.sum() < 100:
            P(f"| {nm} | {wl} | — | {int(pick.sum())} | — | n<100 | | | | {cost[wl]:.3f} | — |")
            continue
        v = yr[m][pick] * np.sign(mu[x1[pick]]) * 1e4
        se = clus_se(v, day[m][pick])
        lo, hi = v.mean() - 1.96 * se, v.mean() + 1.96 * se
        if lo > cost[wl]:
            pass_any = True
        P(f"| {nm} | {wl} | 窓 | {int(pick.sum())} | {100*pick.mean():.1f}% | {v.mean():+.4f} | {se:.4f} | "
          f"{lo:+.4f} | {hi:+.4f} | {cost[wl]:.3f} | {'★YES' if lo > cost[wl] else 'no'} |")
P("")
P(f"- 経済的 PASS（窓内 per-bet の 95% 下限 > 門）: **{'YES' if pass_any else 'NO'}**")
P("")

P("## 4. 曜日交絡の確認（NFP は金曜に偏る・CPI は火〜木）")
P("")
for wl, wm in [("out", OUT_), ("recent", REC)]:
    m = wm & WIN & EV
    comp = " ".join(f"{d}:{100*np.mean(WD[m]==d):.0f}%" for d in range(5))
    m2 = wm & WIN & (~EV)
    comp2 = " ".join(f"{d}:{100*np.mean(WD[m2]==d):.0f}%" for d in range(5))
    P(f"- {wl} 発表日 曜日組成（月=0）: {comp} ／ 非発表日: {comp2}")
P("")
P(f"所要 {time.time()-t_start:.1f} s")

with open(os.path.join(OUT, "c79c_announce_window_vs_timeofday.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/c79c_announce_window_vs_timeofday.md")
