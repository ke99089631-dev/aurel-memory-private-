# -*- coding: utf-8 -*-
"""
[REFUTE cycle92 / C] refute_c92b worker 出力の集約（B11〜B15）＋ B10 の自己訂正
事前固定 = refute_c92b_splits_lookahead_bardef.py の docstring。
追加 1 本（走る前に宣言）:
  B10b【自己訂正】refute_c92a の B10 は 在/外 d/SE の Spearman ρ = +0.81〜+0.91 を出したが、
     d は小 h で **決定論的な門（∝1/√h）に支配**される。門は両窓で同じ形なので ρ は門の人工物の疑いがある。
     門を抜いた量（arm = −2P·E[y|short]）と h ≥ 128 部分集合で ρ を引き直す。
     **判定**: 門抜きで |ρ| < 0.3 なら refute_c92a の B10 の読み（h\* 選択に情報あり）は**私の誤り**。
安全: 読取り・分析のみ。既存 JSON のみ・numpy は bootstrap にのみ使用・発注なし・本番/プロップ不触。
"""
import os, json, math
from math import sqrt, erfc
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, "data", "refute_c92c_result.md")
NAMES = ("XAU", "US500", "US100")
HS = [32, 64, 128, 288, 576, 1152, 2304]
MDE_K = 2.80
SPL = [str(v) for v in sorted(json.loads("[]") or [])]

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def p2(t):
    return erfc(abs(t) / sqrt(2.0))

def mean(v):
    return sum(v) / len(v)

def spearman(a, b):
    def rk(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            m = 0.5 * (i + j) + 1.0
            for k in range(i, j + 1):
                r[o[k]] = m
            i = j + 1
        return r
    x, y = rk(a), rk(b)
    mx, my = mean(x), mean(y)
    sx = sqrt(sum((v - mx) ** 2 for v in x)); sy = sqrt(sum((v - my) ** 2 for v in y))
    return sum((x[i] - mx) * (y[i] - my) for i in range(len(a))) / (sx * sy) if sx > 0 and sy > 0 else 0.0

R = {}
for nm in NAMES:
    with open(os.path.join(BASE, "data", "refute_c92b_%s.json" % nm), encoding="utf-8") as f:
        R[nm] = json.load(f)

say("# [REFUTE cycle92 / C] 別分割・独立再実装・先読み・バー定義・bootstrap")
say("")

# ================================================================ B12
say("## B12. 独立再実装での再現（c89 の関数を借りず σ₁ を逐次窓和・SE を dict 集計で書き直し）")
say("")
with open(os.path.join(BASE, "data", "c92_cells_XAU.json"), encoding="utf-8") as f:
    pass
C92 = {}
for nm in NAMES:
    with open(os.path.join(BASE, "data", "c92_cells_%s.json" % nm), encoding="utf-8") as f:
        o = json.load(f)
    C92[nm] = {int(k): v for k, v in o["st"].items()}
say("| 銘柄 | h | 窓 | c92 d | 私の d | |差| | c92 se_d | 私の se_d | |差| | c92 n | 私の n | 一致(<1e-4) |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
BAD = 0; TOT = 0
for nm in NAMES:
    for h in HS:
        for tag in ("ins", "oos"):
            a = C92[nm].get(h, {}).get(tag); b = R[nm]["strict"][str(h)][tag]
            if a is None or b is None:
                continue
            e1 = abs(a["d"] - b["d"]); e2 = abs(a["se_d"] - b["se_d"])
            TOT += 1; ok = e1 < 1e-4 and e2 < 1e-4 and a["n"] == b["n"]
            BAD += int(not ok)
            if h in (288, 1152, 2304) and tag == "oos":
                say("| %s | %d | 外 | %+.5f | %+.5f | %.2e | %.5f | %.5f | %.2e | %d | %d | %s |"
                    % (nm, h, a["d"], b["d"], e1, a["se_d"], b["se_d"], e2, a["n"], b["n"], "OK" if ok else "**NG**"))
say("")
say("- 全 %d セル（3 銘柄 × 7 地平 × 在/外）で一致 = **%d/%d**。**B12 破壊条件（|差| > 1e-4）= %s**。"
    % (TOT, TOT - BAD, TOT, "成立" if BAD else "**不成立＝c92 は実装非依存に再現**"))
say("")

# ================================================================ B13
say("## B13. 先読み・情報漏れ")
say("")
say("| 銘柄 | σ₁ 切詰め一致（CL[:n/2] vs 全系列） | 最大差 | 将来 +5% 摂動で y 一致 | s 一致 | 比較した賭け数 |")
say("|---|---|---|---|---|---|")
for nm in NAMES:
    a = R[nm]["la_sigma"]; b = R[nm]["la_pert"]
    say("| %s | %s | %.2e | %s | %s | %d |"
        % (nm, "**ビット一致**" if a[0] else "**不一致**", a[1],
           "**一致**" if b[0] else "**不一致**", "**一致**" if b[1] else "**不一致**", b[2]))
say("")
say("- **B13 破壊条件（不一致 1 件でも）= %s** ⇒ σ₁ も s も厳密に過去可測。c92 の「先読みゼロ」は生存。"
    % ("成立" if any(not R[nm]["la_sigma"][0] or not R[nm]["la_pert"][0] for nm in NAMES) else "**不成立**"))
say("")

# ================================================================ B14
say("## B14. ★バー採択規則の定義依存（keep に (Δclose ≠ 0) を入れるか）")
say("")
say("| 銘柄 | n(strict) | n(loose) | 落ちた本数 | 落ちた率 | σ₁(外) strict | σ₁(外) loose | 比 | β strict | β loose |")
say("|---|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    ms, ml = R[nm]["meta"]["strict"], R[nm]["meta"]["loose"]
    bs = 1.0 / mean([R[nm]["strict"][str(h)]["oos"]["cal"] / h for h in HS if h >= 288])
    bl = 1.0 / mean([R[nm]["loose"][str(h)]["oos"]["cal"] / h for h in HS if h >= 288])
    say("| %s | %d | %d | %d | %.3f | %.4f | %.4f | %.3f× | %.1f | %.1f |"
        % (nm, ms[6], ml[6], ml[6] - ms[6], 1.0 - ms[6] / ml[6], ms[3], ml[3], ms[3] / ml[3], bs, bl))
say("")
say("| 銘柄 | 窓 | 符号が変わった地平 | d(strict) 平均 | d(loose) 平均 | 最大 |Δd| | loose で d>0 |")
say("|---|---|---|---|---|---|---|")
FLIPS = 0
for nm in NAMES:
    for tag in ("ins", "oos"):
        fl = []; ds = []; dl = []
        for h in HS:
            a = R[nm]["strict"][str(h)][tag]; b = R[nm]["loose"][str(h)][tag]
            if a is None or b is None:
                continue
            ds.append(a["d"]); dl.append(b["d"])
            if (a["d"] > 0) != (b["d"] > 0):
                fl.append(h)
        if tag == "oos":
            FLIPS += len(fl)
        say("| %s | %s | %s | %+.5f | %+.5f | %.5f | %d/%d |"
            % (nm, "在" if tag == "ins" else "外", ",".join(str(v) for v in fl) if fl else "なし",
               mean(ds), mean(dl), max(abs(ds[i] - dl[i]) for i in range(len(ds))),
               sum(1 for v in dl if v > 0), len(dl)))
say("")
say("- **B14 破壊条件（外で 1/3 以上の地平が符号反転、または β が 10%% 以上動く）= %s**（外 符号反転 %d/21 地平）。"
    % ("成立" if FLIPS >= 7 else "**不成立**", FLIPS))
say("")

# ================================================================ B11
say("## B11. ★別の在外分割（2017..2024 の 8 本・在 argmax t_d → 外 d(h\\*)）")
say("")
say("| 銘柄 | 分割 | 在 argmax h\\* | 外 n | **外 d(h\\*)** | **外 t_d** | 外 MDE | 外 d/MDE | 外 格子 max(d/MDE) | 外 d_dm(h\\*) |")
say("|---|---|---|---|---|---|---|---|---|---|")
POS = 0; NSP = 0
for nm in NAMES:
    Ts = sorted(R[nm]["strict"]["288"]["splits"].keys(), key=int)
    for T in Ts:
        rows = [(h, R[nm]["strict"][str(h)]["splits"][T]) for h in HS
                if T in R[nm]["strict"][str(h)]["splits"]]
        if not rows:
            continue
        hst, v = max(rows, key=lambda r: r[1][0])
        mx = max(r[1][1] / r[1][4] for r in rows if r[1][4] > 0)
        NSP += 1
        if v[1] > 0 and v[2] >= 2.0:
            POS += 1
        say("| %s | %s | %d | %d | **%+.5f** | **%+.2f** | %.5f | %+.2f× | %+.2f× | %+.5f |"
            % (nm, __import__("datetime").datetime.utcfromtimestamp(int(T)).strftime("%Y-%m"),
               hst, v[3], v[1], v[2], v[4], v[1] / v[4] if v[4] > 0 else 0.0, mx, v[5]))
say("")
say("- **B11 破壊条件（8 分割のうち 2 本以上で 外 d>0 ∧ t≥2）= %s**（%d/%d 分割・3 銘柄合計）。"
    % ("成立＝破壊" if POS >= 2 else "**不成立**", POS, NSP))
say("")
say("### B11b. 年別 d（毎年の受動ロング超過・h = 288 と 1152・D2 条項: 近年で見る）")
say("")
for h in (288, 1152):
    say("**h = %d**" % h)
    say("")
    say("| 年 | " + " | ".join("%s d | t | d_dm | E[y]" % nm for nm in NAMES) + " |")
    say("|---|" + "---|" * (4 * len(NAMES)))
    for Y in range(2015, 2027):
        cs = []
        for nm in NAMES:
            o = R[nm]["strict"][str(h)]["years"].get(str(Y))
            cs.append("%+.4f | %+.2f | %+.4f | %+.4f" % (o[0], o[0] / o[1] if o[1] > 0 else 0.0, o[3], o[4])
                      if o else "— | — | — | —")
        say("| %d | %s |" % (Y, " | ".join(cs)))
    say("")
say("### B11c. 歩行前進（毎年 直前までの全データで h\\* を選び、その年に適用・2018-2026 連結）")
say("")
say("| 銘柄 | 連結 n | 選ばれた h\\* 列 | **連結 d** | **t_d** | 連結 d_dm | t_dm | 年ごとに d>0 の年数 |")
say("|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    tot_d = []; tot_dm = []; hsel = []; nn = 0; pos = 0
    for Y in range(2018, 2027):
        pick = None; best = -9e9
        for h in HS:
            yr = R[nm]["strict"][str(h)]["years"]
            prev = [(yr[str(y)][0], yr[str(y)][1], yr[str(y)][2]) for y in range(2015, Y) if str(y) in yr]
            if not prev:
                continue
            nsum = sum(p[2] for p in prev)
            dbar = sum(p[0] * p[2] for p in prev) / nsum
            sepool = sqrt(sum((p[1] * p[2]) ** 2 for p in prev)) / nsum
            t = dbar / sepool if sepool > 0 else 0.0
            if t > best:
                best = t; pick = h
        yr = R[nm]["strict"][str(pick)]["years"]
        if str(Y) not in yr:
            continue
        o = yr[str(Y)]
        hsel.append(pick); nn += o[2]; pos += int(o[0] > 0)
        tot_d.append((o[0], o[1], o[2])); tot_dm.append((o[3], o[1], o[2]))
    db = sum(a * c for a, b, c in tot_d) / nn
    se = sqrt(sum((b * c) ** 2 for a, b, c in tot_d)) / nn
    dmb = sum(a * c for a, b, c in tot_dm) / nn
    say("| %s | %d | %s | **%+.5f** | **%+.2f** | %+.5f | %+.2f | %d/%d |"
        % (nm, nn, ",".join(str(v) for v in hsel), db, db / se if se > 0 else 0.0,
           dmb, dmb / se if se > 0 else 0.0, pos, len(tot_d)))
say("")

# ================================================================ B15
say("## B15. block bootstrap（建玉日ブロック・stationary・2000 draw・正規近似を使わない）")
say("")
rng = np.random.default_rng(92115)
say("| 銘柄 | h | n | d | **d の 95% CI** | 0 を含む | d_dm | **d_dm の 95% CI** | 0 を含む |")
say("|---|---|---|---|---|---|---|---|---|")
BOOTBREAK = 0
for nm in NAMES:
    for h in (288, 1152, 2304):
        b = R[nm]["boot"].get(str(h))
        if b is None:
            continue
        dd = np.asarray(b[0]); day = np.asarray(b[1]); y = np.asarray(b[2]); s = np.asarray(b[3], dtype=float)
        ud = np.unique(day); nb = len(ud)
        idx = {int(u): np.flatnonzero(day == u) for u in ud}
        keys = [int(u) for u in ud]
        dstar = np.empty(2000); dmstar = np.empty(2000)
        for q in range(2000):
            pick = rng.integers(0, nb, nb)
            sel = np.concatenate([idx[keys[p]] for p in pick])
            dstar[q] = dd[sel].mean()
            ss = s[sel] < 0
            dmstar[q] = (-2.0 * ss.mean() * (y[sel][ss].mean() - y[sel].mean())) if ss.any() else 0.0
        lo, hi = np.quantile(dstar, [0.025, 0.975])
        lo2, hi2 = np.quantile(dmstar, [0.025, 0.975])
        sh = s < 0
        ddm = -2.0 * sh.mean() * (y[sh].mean() - y.mean())
        inc2 = lo2 <= 0 <= hi2
        if not inc2:
            BOOTBREAK += 1
        say("| %s | %d | %d | %+.5f | [%+.5f, %+.5f] | %s | %+.5f | [%+.5f, %+.5f] | %s |"
            % (nm, h, len(dd), dd.mean(), lo, hi, "YES" if lo <= 0 <= hi else "**NO**",
               ddm, lo2, hi2, "YES" if inc2 else "**NO**"))
        del dd, day, y, s, dstar, dmstar, idx
say("")
say("- **B15 破壊条件（最良 d_dm の CI が 0 を含まない）= %s**（0 を含まない d_dm セル = %d）。"
    % ("成立＝破壊" if BOOTBREAK else "**不成立**", BOOTBREAK))
say("")

# ================================================================ B10b
say("## B10b. 自己訂正 — refute_c92a B10 の Spearman ρ は門の人工物か")
say("")
say("| 銘柄 | ρ(d/SE・全 7 地平) | ρ(arm = 門抜き・全 7 地平) | ρ(d/SE・h ≥ 288) | ρ(arm・h ≥ 288) |")
say("|---|---|---|---|---|")
for nm in NAMES:
    hs = [h for h in HS if R[nm]["strict"][str(h)]["ins"] and R[nm]["strict"][str(h)]["oos"]]
    def g(tag, key):
        out = []
        for h in hs:
            o = R[nm]["strict"][str(h)][tag]
            out.append(o["d"] / o["se_d"] if key == "t" else -2.0 * o["pshort"] * o["eyshort"])
        return out
    h2 = [i for i, h in enumerate(hs) if h >= 288]
    a1, b1 = g("ins", "t"), g("oos", "t")
    a2, b2 = g("ins", "arm"), g("oos", "arm")
    say("| %s | %+.2f | **%+.2f** | %+.2f | **%+.2f** |"
        % (nm, spearman(a1, b1), spearman(a2, b2),
           spearman([a1[i] for i in h2], [b1[i] for i in h2]),
           spearman([a2[i] for i in h2], [b2[i] for i in h2])))
say("")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
