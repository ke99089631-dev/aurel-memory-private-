# -*- coding: utf-8 -*-
"""
refute c97 / E — A5（連続窓プラセボ）の自己訂正。

A5 は「3 か月窓の自然な揺れ sd 0.064R」を出して live の d +0.1288 を 98.5〜99.9 分位に置いたが、
これは**比較が不当**だった: 窓の揺れには窓自身の標本誤差（n 中位 381・cache sd 1.24）が入っており、
live の d はさらに大きい自前の標本誤差（sd 2.17・n 549）を持つ。
正しい問いは「窓の揺れのうち、標本誤差を超えるレジーム成分はいくらか」。
"""
import json, os, math
import numpy as np

ROOT = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
RES = os.path.join(ROOT, "AUREL_RESEARCH")
L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
T = cache["trades"]

p("=" * 100)
p("refute c97 / E — 連続窓プラセボの分解（標本誤差 vs レジーム成分）")
p("=" * 100)

def decomp(trades, span_days, label, min_n=120):
    ts = np.array([t["entry_time"] for t in trades], float)
    Rs = np.array([t["R"] for t in trades], float)
    o = np.argsort(ts); ts, Rs = ts[o], Rs[o]
    N = len(Rs); tot = Rs.sum(); V = Rs.var(ddof=1)
    obs, exp = [], []
    for s in np.unique((ts // 86400).astype(int)):
        a = s * 86400.0; b = a + span_days * 86400.0
        m = (ts >= a) & (ts < b)
        k = int(m.sum())
        if k < min_n or N - k < 30:
            continue
        obs.append(Rs[m].sum() / k - (tot - Rs[m].sum()) / (N - k))
        exp.append(V * (1.0 / k + 1.0 / (N - k)))
    obs = np.array(obs); exp_sd = math.sqrt(np.mean(exp))
    reg2 = obs.var(ddof=1) - np.mean(exp)
    p("")
    p(f"- {label}: 窓 {len(obs)} 本")
    p(f"  観測 sd(d_window) = **{obs.std(ddof=1):.4f}R** / iid 標本誤差からの期待 sd = "
      f"**{exp_sd:.4f}R** ⇒ 比 {obs.std(ddof=1)/exp_sd:.3f}")
    p(f"  レジーム成分 = sqrt(観測分散 − 期待分散) = "
      f"{('%.4fR' % math.sqrt(reg2)) if reg2 > 0 else '**0（観測は iid 期待より小さい）**'}")
    return dict(n=len(obs), obs_sd=float(obs.std(ddof=1)), exp_sd=float(exp_sd),
                regime=(float(math.sqrt(reg2)) if reg2 > 0 else 0.0))

c24 = [t for t in T if t["year"] >= 2024]
r24 = decomp(c24, 85.1, "cache2024+ の連続 85 日窓")
r16 = decomp(T, 85.1, "cache16y の連続 85 日窓（構造の帰無母数のみ・D2）")
# 年単位の窓（より長い尺度）
r24y = decomp(c24, 365.0, "cache2024+ の連続 365 日窓", min_n=400)
r16y = decomp(T, 365.0, "cache16y の連続 365 日窓", min_n=400)

p("")
p("**読み（A5 の自己訂正）**:")
p(f"- 3 か月スケールで cache の E[R] は iid 標本誤差を超えて動いていない"
  f"（観測 {r24['obs_sd']:.4f} ≤ 期待 {r24['exp_sd']:.4f}）。"
  f"⇒ **「キャッシュ側の E[R] は 3 か月窓で揺れるから null は情報が無い」という私の A5 の読みは誤り。**")
p(f"- 1 年スケールでも 2024+ は {r24y['obs_sd']:.4f} vs 期待 {r24y['exp_sd']:.4f}、"
  f"16y は {r16y['obs_sd']:.4f} vs 期待 {r16y['exp_sd']:.4f}（レジーム成分 "
  f"{r16y['regime']:.4f}R）。長期窓では年レジームが見えるが、3 か月では見えない。")
p(f"- ⇒ 主判定の SE で正しく膨らませるべきは **live 側のクラスタ（日 1.15 倍・週 1.28 倍）だけ**。"
  f"c97 の MDE 0.265R → 0.30〜0.34R が正しい幅で、桁は変わらない。")

json.dump(dict(span85=dict(c24=r24, c16=r16), span365=dict(c24=r24y, c16=r16y)),
          open(os.path.join(RES, "data", "refute_c97e.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(RES, "data", "refute_c97e_result.md"), "w", encoding="utf-8").write("\n".join(L))
p("")
p("- 書込: data/refute_c97e.json / data/refute_c97e_result.md")
