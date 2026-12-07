# -*- coding: utf-8 -*-
"""
REFUTE cycle90（第 3 便）— 第 1/2 便で出た「予定外の 2 本」を潰す
================================================================
refute_c90b で予定外に 2 つ出た。どちらも c90 の文言の**射程**に効くので、追加で事前固定して測る。
既存キャッシュのみ・新規 scan ゼロ・読取り/分析のみ。

  (a) R12: 門ゼロ残余の赤字は **BUY に全部ある**（BUY −0.0516 t −4.65 / SELL +0.0035 t +0.29）。
      同じく jh 下 1/3 −0.0674 (t −5.06) / jh 中 1/3 +0.0201 (t +1.44)。
      c90 ⑨ は「この族は負ける」と族レベルで書いたが、片側だけなら射程が違う。
  (b) R11: 24 統計 max-t FWER で生き残ったのは **近年 dec9 +0.2022 (t +2.72・FWER p 0.085)**。
      c90 は dec9 を「在で 0 ＝ ㊶ 型」として捨てたが、補遺 D2 は「優位は近年に宿る」と言う。
      「在で 0・近年で強い」は D2 の下では**失格条件ではなく期待される署名**。

■ 事前固定（走る前に書く）

  R14 近年 dec9 の経済と部族性（c90 §7.4 が未実施と書いた H90-G をここで実行）:
      ①近年 dec9 の net2（= 門を払った後の実額）と 本/週 を印字。
      ②hold の年内 3 分位で**層化**して risk 上下対差を取り直す（c90 は b 層化のみ実施）。
      ③b と hold を同時に層化した中で dec9 の正が残るか。
      【判定】近年 dec9 の net2 が ≤ 0 または |t| < 2 なら「FWER を通っても経済はゼロ」＝
      昇格候補にならない（弱信号のまま）。hold 層化で消えるなら c90 の「部族」説が正しい。

  R15 門ゼロ残余の射程（族レベルか BUY だけか）:
      ①窓 × side の残余表（在/外/近年 × BUY/SELL）。
      ②side 対差の日クラスタ t を窓ごとに。**在と外の両方で |t|>2 なら射程の破壊**
        （＝ c90 ⑨「この族は負ける」は「この族の BUY が負ける」へ縮める必要がある）。
      ③交絡の候補: side 別の b / risk / hold / SL率 / 両抜け率 / 期間中の金の方向 を印字。
      ④BUY の赤字が「金が上がった 16 年に BUY が負ける」＝ path 構造の話なのかを
        年別 BUY 残余 × その年の金のリターンで見る（記述のみ・検定しない）。
      【判定】在と外で side 対差が同符号 |t|>2 → **射程の破壊（族レベルの閉鎖は言えない）**。

■ 安全: 読取りのみ。発注なし。執行機/サーバ/schtask 不触。本番ファイル・プロップ未読。秘密非参照。
"""
import json, sys, time, math
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
T0 = time.time()
BASE = r"C:\Users\user\.aurel\memory\projects\discretionary\live\AUREL_RESEARCH"
SPREAD, FEEDTOL = 0.16, 0.10

d = json.load(open(BASE + r"\data\refute_c4_scan_paths_2010_2026.json", encoding="utf-8"))
tr = d["trades"]
g = lambda k, t=float: np.array([x[k] for x in tr], dtype=t)
ent = g("entry_time", np.int64); year = g("year", np.int64); jh = g("jh", np.int64)
risk = g("risk"); b = g("b"); R = g("R"); hold = g("hold"); atr = g("atr")
mfe0 = g("mfe0"); mae0 = g("mae0")
exit_ = np.array([x["exit"] for x in tr]); side = np.array([x["side"] for x in tr])
z = np.load(BASE + r"\data\macro\XAU_m5_close.npz")
ts, cl = z["ts"].astype(np.int64), z["close"].astype(float)
price = cl[np.clip(np.searchsorted(ts, ent), 0, len(ts) - 1)]
day = ent // 86400
ft_R = FEEDTOL / risk
c3 = 0.03 * price * (hold * 300.0 / (365.25 * 86400.0)) / risk
spread_R = SPREAD / risk
net2 = R - spread_R - c3
resid = R + ft_R - c3
sl = exit_ == "SL"; amb = sl & (mfe0 >= b)
W = {"在 2010-2020": (year <= 2020), "外 2021-26H1": (year >= 2021), "近年 2024-26H1": (year >= 2024)}

def cl_mean_se(x, gg):
    x = np.asarray(x, float); n = len(x)
    if n == 0: return np.nan, np.nan, 0
    m = x.mean(); u = x - m
    gi, inv = np.unique(gg, return_inverse=True)
    s = np.bincount(inv, weights=u, minlength=len(gi)); G = len(gi)
    return m, math.sqrt(max((s ** 2).sum() / n ** 2 * (G / max(G - 1, 1)), 0.0)), G

def cl_diff(x, ma, mb, gg):
    na, nb = int(ma.sum()), int(mb.sum())
    if na < 5 or nb < 5: return np.nan, np.nan, na, nb
    aa, bb_ = x[ma].mean(), x[mb].mean()
    ct = np.zeros(len(x)); ct[ma] = (x[ma] - aa) / na; ct[mb] = -(x[mb] - bb_) / nb
    sel = ma | mb
    gi, inv = np.unique(gg[sel], return_inverse=True)
    s = np.bincount(inv, weights=ct[sel], minlength=len(gi)); G = len(gi)
    return aa - bb_, math.sqrt(max((s ** 2).sum() * (G / max(G - 1, 1)), 0.0)), na, nb

def wyq(v, yr, k):
    out = np.full(len(v), -1, dtype=int)
    for y in np.unique(yr):
        m = yr == y
        r = np.argsort(np.argsort(v[m]))
        out[np.where(m)[0]] = np.minimum((r * k) // m.sum(), k - 1)
    return out

q10r = wyq(risk, year, 10); q3r = wyq(risk, year, 3)
q3h = wyq(hold, year, 3); q3b = wyq(b, year, 3)

# ---------------------------------------------------------------- R14
print("=" * 100)
print("R14 近年 dec9（24 統計 max-t を p 0.085 で通った唯一のセル）の経済と部族性")
print("=" * 100)
m = W["近年 2024-26H1"]
d9 = m & (q10r == 9); lo3 = m & np.isin(q10r, [0, 1, 2])
wks = (ent[m].max() - ent[m].min()) / (7 * 86400)
for lab, k in (("近年 dec9", d9), ("近年 dec0-2", lo3), ("近年 全本", m)):
    mR, sR, _ = cl_mean_se(R[k], day[k])
    mN, sN, _ = cl_mean_se(net2[k], day[k])
    mX, sX, _ = cl_mean_se(resid[k], day[k])
    print(f" {lab:12s} n {k.sum():5d} ({k.sum()/wks:4.1f} 本/週) | R {mR:+.4f} ± {sR:.4f} (t {mR/sR:+.2f}) | "
          f"net2 {mN:+.4f} ± {sN:.4f} (t {mN/sN:+.2f}) | 門ゼロ残余 {mX:+.4f} (t {mX/sX:+.2f}) | "
          f"総 net2 {net2[k].sum():+.1f}R ({net2[k].sum()/wks*4.33:+.2f}R/月)")
print(f" profile: dec9  risk med {np.median(risk[d9]):.2f}  b med {np.median(b[d9]):.3f}  hold med {np.median(hold[d9]):.0f}  "
      f"OH_R {( (SPREAD+FEEDTOL)/risk)[d9].mean():.4f}  TP率 {100*(exit_[d9]=='TP').mean():.1f}%")
print(f" profile: dec0-2 risk med {np.median(risk[lo3]):.2f}  b med {np.median(b[lo3]):.3f}  hold med {np.median(hold[lo3]):.0f}  "
      f"OH_R {((SPREAD+FEEDTOL)/risk)[lo3].mean():.4f}  TP率 {100*(exit_[lo3]=='TP').mean():.1f}%")
mN9, sN9, _ = cl_mean_se(net2[d9], day[d9])
print(f" 【判定①経済】近年 dec9 の net2 = {mN9:+.4f} ± {sN9:.4f} (t {mN9/sN9:+.2f}) → "
      f"{'昇格候補にならない（門を払うと 0 と区別できない / 負）' if (mN9 <= 0 or mN9/sN9 < 2) else '経済も正（要・前向き登記）'}")

print("\n H90-G（c90 §7.4 が未実施と書いた hold 層化）: hold 年内 3 分位の層内で risk 上−下")
for nm, mm_ in W.items():
    parts = []; num = den = var = 0.0
    for s in range(3):
        hi = mm_ & (q3r == 2) & (q3h == s); lo = mm_ & (q3r == 0) & (q3h == s)
        dd, se, na, nb = cl_diff(R, hi, lo, day)
        parts.append(f"hold層{s}: {dd:+.4f}±{se:.4f}(n {na}/{nb})")
        if np.isfinite(dd):
            w = min(na, nb); num += w * dd; den += w; var += (w * se) ** 2
    pooled = num / den; pse = math.sqrt(var) / den
    raw, rse, _, _ = cl_diff(R, mm_ & (q3r == 2), mm_ & (q3r == 0), day)
    print(f" {nm}: " + " | ".join(parts))
    print(f"   → hold 層内プール {pooled:+.4f} ± {pse:.4f} (t {pooled/pse:+.2f})  vs 層化なし {raw:+.4f} (t {raw/rse:+.2f})")
print(" dec9 を b×hold の両層内で（近年・セルが薄いので記述のみ）:")
for s in range(3):
    for u in range(3):
        k = m & (q10r == 9) & (q3b == s) & (q3h == u)
        if k.sum() < 8: continue
        print(f"   b層{s} hold層{u}: n {k.sum():3d}  R 平均 {R[k].mean():+.4f}  net2 平均 {net2[k].mean():+.4f}")

# ---------------------------------------------------------------- R15
print("\n" + "=" * 100)
print("R15 門ゼロ残余の射程 — 族レベルの閉鎖か、BUY だけの閉鎖か")
print("=" * 100)
print(" 窓 | BUY 残余 | SELL 残余 | side 対差 (BUY−SELL) | BUY n / SELL n")
for nm, mm_ in W.items():
    bu = mm_ & (side == "BUY"); se_ = mm_ & (side == "SELL")
    a = cl_mean_se(resid[bu], day[bu]); c = cl_mean_se(resid[se_], day[se_])
    dd, sed, na, nb = cl_diff(resid, bu, se_, day)
    print(f" {nm} | {a[0]:+.4f} ± {a[1]:.4f} (t {a[0]/a[1]:+.2f}) | {c[0]:+.4f} ± {c[1]:.4f} (t {c[0]/c[1]:+.2f}) "
          f"| **{dd:+.4f} ± {sed:.4f} (t {dd/sed:+.2f})** | {na}/{nb}")
print("\n side 別プロファイル（交絡の候補）:")
print(f" {'':5s} | b med | risk med | hold med | SL率 | TP率 | 両抜け率 | OH_R | mae0 med | mfe0 med")
for s in ("BUY", "SELL"):
    k = side == s
    print(f" {s:5s} | {np.median(b[k]):5.3f} | {np.median(risk[k]):8.2f} | {np.median(hold[k]):8.0f} | "
          f"{100*sl[k].mean():4.1f} | {100*(exit_[k]=='TP').mean():4.1f} | {100*amb[k].mean():7.2f}% | "
          f"{((SPREAD+FEEDTOL)/risk)[k].mean():.4f} | {np.median(mae0[k]):8.3f} | {np.median(mfe0[k]):8.3f}")
# b 層内で side 対差（b が交絡かの検査）
print("\n b の年内 3 分位の層内で side 対差（b 交絡の除去）:")
for nm, mm_ in W.items():
    parts = []; num = den = var = 0.0
    for s in range(3):
        bu = mm_ & (side == "BUY") & (q3b == s); sv = mm_ & (side == "SELL") & (q3b == s)
        dd, sed, na, nb = cl_diff(resid, bu, sv, day)
        parts.append(f"b層{s}: {dd:+.4f}±{sed:.4f}")
        if np.isfinite(dd):
            w = min(na, nb); num += w * dd; den += w; var += (w * sed) ** 2
    pooled = num / den; pse = math.sqrt(var) / den
    print(f" {nm}: " + " | ".join(parts) + f"  → プール {pooled:+.4f} ± {pse:.4f} (t {pooled/pse:+.2f})")
print("\n 年別 BUY 残余 × その年の金の方向（記述のみ・検定しない）:")
print("  年 | BUY n | BUY 残余 | SELL n | SELL 残余 | 金の年内リターン(終/始−1)")
for y in np.unique(year):
    k = year == y
    bu = k & (side == "BUY"); sv = k & (side == "SELL")
    pk = (ts >= ent[k].min()) & (ts <= ent[k].max())
    ret = cl[pk][-1] / cl[pk][0] - 1.0 if pk.sum() > 2 else np.nan
    print(f" {y} | {bu.sum():5d} | {resid[bu].mean():+.4f} | {sv.sum():5d} | {resid[sv].mean():+.4f} | {100*ret:+6.1f}%")
dd_i, se_i, _, _ = cl_diff(resid, W["在 2010-2020"] & (side == "BUY"), W["在 2010-2020"] & (side == "SELL"), day)
dd_o, se_o, _, _ = cl_diff(resid, W["外 2021-26H1"] & (side == "BUY"), W["外 2021-26H1"] & (side == "SELL"), day)
print(f"\n 【判定②射程】side 対差 在 t {dd_i/se_i:+.2f} / 外 t {dd_o/se_o:+.2f} → "
      f"{'**射程の破壊（両窓で同符号 |t|>2 ＝ 族レベルではなく BUY の閉鎖）**' if (dd_i<0 and dd_o<0 and abs(dd_i/se_i)>2 and abs(dd_o/se_o)>2) else '族レベルの閉鎖として読める（side 対差は窓をまたいで安定しない）'}")
print(f"\n[完了] {time.time()-T0:.1f} s")
