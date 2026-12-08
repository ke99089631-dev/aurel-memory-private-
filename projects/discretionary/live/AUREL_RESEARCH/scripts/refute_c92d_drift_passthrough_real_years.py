# -*- coding: utf-8 -*-
"""
[REFUTE cycle92 / D] 「閉鎖はドリフトの通過か」を**実在する暦年**で測る（反事実を使わない）
=====================================================================================
c92 §5 は自分の最重大反証を「ドリフト中立版は**反事実**（ドリフトの無い市場は取引できない）」として退けた。
refute_c92a B7 で、その量が実は「回転率と門を揃えた実在のコイン規則との差」であることを恒等式で示した。
本スクリプトは**反事実を一切使わず**、暦年という実在のレジーム単位で同じ問いを測る。

■ 走る前に固定（破壊条件）
  D1【ドリフト通過の傾き】恒等式 d = −2·E[y·1{s=−1}] − 門 の偏差項がゼロなら
       d ≈ −2·P(short)·E[y] − 門 ⇒ **暦年断面の回帰 d ~ a + b·E[y] の傾き b は −2·P̄(short) に一致**し R² は高い。
     測るもの: 36 セル（3 銘柄 × 12 年）× h∈{288,1152} の OLS 傾き・R²・置換検定 p（年を銘柄内で並べ替え 5000 回）。
     **破壊条件（c92 の射程語がまだ弱いことの証明）**: |b − (−2P̄)| / |2P̄| < 0.25 かつ R² ≥ 0.5 ⇒
       「閉鎖」は規則の性質ではなく**ドリフトの決定論的通過**であり、c92 の判定ラベル R2 CLOSED は
       「正ドリフト窓では受動に負ける」という同語反復に近い。
  D2【実在の負ドリフト年】E[y] < 0 の年（銘柄 × 年）で d > 0 になる率。
     **破壊条件**: E[y] < 0 の年で d > 0 が 2/3 以上かつ二項検定 p ≤ 0.05
       ⇒ 閉鎖は「ドリフト条件つき」であり無条件の CLOSED は誤ラベル。
  D3【ただし換金可能性は別】D2 が成立しても **同時期の E[y] を建玉前に知る方法は無い**（look-ahead）。
     前年の E[y] で条件づけた**実行可能**版も必ず併記する。**こちらが破壊条件の本体ではない**ことを明示。

安全: 読取り・分析のみ。入力 = refute_c92b worker の JSON のみ（npz 読込ゼロ・numpy 不使用）。
"""
import os, json, math, random
from math import sqrt, erfc

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, "data", "refute_c92d_result.md")
NAMES = ("XAU", "US500", "US100")
L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def p2(t):
    return erfc(abs(t) / sqrt(2.0))

def ols(x, y):
    n = len(x); mx = sum(x) / n; my = sum(y) / n
    sxx = sum((v - mx) ** 2 for v in x)
    sxy = sum((x[i] - mx) * (y[i] - my) for i in range(n))
    b = sxy / sxx if sxx > 0 else 0.0
    a = my - b * mx
    ss = sum((y[i] - a - b * x[i]) ** 2 for i in range(n))
    st = sum((v - my) ** 2 for v in y)
    return a, b, (1.0 - ss / st) if st > 0 else 0.0

def binom_p2(k, n):
    c = [math.comb(n, i) for i in range(n + 1)]
    tot = float(sum(c)); lo = min(k, n - k)
    return min(1.0, (sum(c[:lo + 1]) + sum(c[n - lo:])) / tot)

R = {}
for nm in NAMES:
    with open(os.path.join(BASE, "data", "refute_c92b_%s.json" % nm), encoding="utf-8") as f:
        R[nm] = json.load(f)
# years[Y] = [d, se_d, n, ddm, ey]；pshort は格子 oos から
PS = {nm: {h: R[nm]["strict"][str(h)]["oos"]["pshort"] for h in (288, 1152)} for nm in NAMES}

say("# [REFUTE cycle92 / D] 閉鎖はドリフトの決定論的通過か — 実在する暦年で測る（反事実なし）")
say("")

for h in (288, 1152):
    say("## h = %d" % h)
    say("")
    X, Y, TAG, DM, SE, NN = [], [], [], [], [], []
    for nm in NAMES:
        for yr, v in sorted(R[nm]["strict"][str(h)]["years"].items(), key=lambda kv: int(kv[0])):
            X.append(v[4]); Y.append(v[0]); DM.append(v[3]); SE.append(v[1]); NN.append(v[2])
            TAG.append("%s %s" % (nm, yr))
    a, b, r2 = ols(X, Y)
    pbar = sum(PS[nm][h] for nm in NAMES) / 3.0
    pred = -2.0 * pbar
    # 置換検定: 銘柄内で年を並べ替え（ドリフトと d の対応を壊す）
    random.seed(9204)
    k = len(X) // 3
    cnt = 0
    for _ in range(5000):
        Xs = []
        for g in range(3):
            seg = X[g * k:(g + 1) * k][:]
            random.shuffle(seg); Xs += seg
        if len(Xs) < len(X):
            Xs += X[len(Xs):]
        _, bb, _ = ols(Xs, Y)
        if bb <= b:
            cnt += 1
    say("### D1. 暦年断面の回帰 d ~ a + b·E[y]（%d セル = 3 銘柄 × 年）" % len(X))
    say("")
    say("| 量 | 値 |")
    say("|---|---|")
    say("| 傾き b | **%+.4f** |" % b)
    say("| 恒等式の予測 −2·P̄(short)（P̄ = %.3f） | **%+.4f** |" % (pbar, pred))
    say("| |b − 予測| / |予測| | **%.3f** |" % (abs(b - pred) / abs(pred)))
    say("| 切片 a | %+.4f（参考: 平均 定額門 = %.4f） |"
        % (a, sum(R[nm]["strict"][str(h)]["oos"]["gf"] for nm in NAMES) / 3.0))
    say("| **R²** | **%.3f** |" % r2)
    say("| 置換検定 p（銘柄内で年を並べ替え 5000 回・b がこれ以下） | **%.4f** |" % (cnt / 5000.0))
    say("")
    ok = abs(b - pred) / abs(pred) < 0.25 and r2 >= 0.5
    say("- **D1 破壊条件（|b−予測|/|予測| < 0.25 かつ R² ≥ 0.5）= %s**。"
        % ("**成立＝ d はドリフトの決定論的通過**" if ok else "不成立"))
    say("")
    # D2
    neg = [i for i in range(len(X)) if X[i] < 0]
    kpos = sum(1 for i in neg if Y[i] > 0)
    pos = [i for i in range(len(X)) if X[i] >= 0]
    kpos2 = sum(1 for i in pos if Y[i] > 0)
    say("### D2. 実在の負ドリフト年（E[y] < 0）での d の符号")
    say("")
    say("| 区分 | 年×銘柄 セル数 | d > 0 | 率 | 二項 p（両側） |")
    say("|---|---|---|---|---|")
    say("| **E[y] < 0（実在の負ドリフト）** | %d | **%d** | **%.3f** | %.4f |" % (len(neg), kpos, kpos / len(neg), binom_p2(kpos, len(neg))))
    say("| E[y] ≥ 0 | %d | %d | %.3f | %.4f |" % (len(pos), kpos2, kpos2 / len(pos), binom_p2(kpos2, len(pos))))
    say("")
    say("負ドリフト年の明細:")
    say("")
    say("| 銘柄 年 | n | E[y] | **d** | t_d | d_dm |")
    say("|---|---|---|---|---|---|")
    for i in sorted(neg, key=lambda j: -Y[j]):
        say("| %s | %d | %+.4f | **%+.4f** | %+.2f | %+.4f |"
            % (TAG[i], NN[i], X[i], Y[i], Y[i] / SE[i] if SE[i] > 0 else 0.0, DM[i]))
    say("")
    d2 = (kpos / len(neg) >= 2.0 / 3.0) and binom_p2(kpos, len(neg)) <= 0.05
    say("- **D2 破壊条件（d>0 が 2/3 以上 ∧ 二項 p ≤ 0.05）= %s**（%d/%d・p %.4f）。"
        % ("**成立＝無条件 CLOSED は誤ラベル**" if d2 else "不成立", kpos, len(neg), binom_p2(kpos, len(neg))))
    say("")
    # D3 実行可能版（前年の E[y] で条件づけ）
    say("### D3. 実行可能版（**前年**の E[y] < 0 で条件づけ・同時期の E[y] は建玉前に知れない）")
    say("")
    rows = []
    for nm in NAMES:
        yr = R[nm]["strict"][str(h)]["years"]
        ks = sorted(int(v) for v in yr)
        for Y2 in ks:
            if str(Y2 - 1) in yr and yr[str(Y2 - 1)][4] < 0:
                v = yr[str(Y2)]
                rows.append((nm, Y2, v[0], v[1], v[2], v[4]))
    say("| 銘柄 | 年 | 前年 E[y] | n | d | t_d | 当年 E[y] |")
    say("|---|---|---|---|---|---|---|")
    for nm, Y2, d, se, n, ey in rows:
        say("| %s | %d | %+.4f | %d | %+.4f | %+.2f | %+.4f |"
            % (nm, Y2, R[nm]["strict"][str(h)]["years"][str(Y2 - 1)][4], n, d, d / se if se > 0 else 0.0, ey))
    if rows:
        nn = sum(r[4] for r in rows)
        db = sum(r[2] * r[4] for r in rows) / nn
        se = sqrt(sum((r[3] * r[4]) ** 2 for r in rows)) / nn
        say("")
        say("- 連結: n %d・**d %+.5f (t %+.2f)**・d>0 の年 %d/%d ⇒ **前年の符号では取れない**（D3 は破壊条件ではない）。"
            % (nn, db, db / se if se > 0 else 0.0, sum(1 for r in rows if r[2] > 0), len(rows)))
    say("")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
