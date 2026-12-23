# -*- coding: utf-8 -*-
"""
[rf135d] **自分の反証に対する反証**（補遺 C の「最も重大な反証を 1 つ」）。
rf135c(b) が示したこと: 真の AR-φ ステップでは「被覆ダミーが線形に勝つ」のは 0〜21% しか起きない。
ところが実データでは勝つ（0.1242 < 0.1693）。⇒ 実データの跳ねは**ステップより鋭い** ＝ 私が c135 を壊すのに使った
対立仮説（2020 レジーム・ステップ）も、それ自体はよく当てはまっていない可能性。
ここでは: 跳ねが何か月に由来するかを**窓が新しく取り込む月**で特定し、少数月への依存度を測る。
全て**事後**（選択コスト未払い・方法論 434）。主判定には使わない。
既存キャッシュのみ・新規 scan ゼロ・MT5 非接続・R 不使用・発注ゼロ。
出力: data/rf135d_selfattack.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
MA = 13; M_WIN = 78; STEP = 3; MIN_W = 20
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}

def ac(v, k=1):
    v = np.asarray(v, float)
    if len(v) < k + 8: return np.nan
    a, b = v[:-k], v[k:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))

def trend_ma(ser, w=MA):
    n = len(ser); h = w // 2; out = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - h), min(n, i + h + 1)
        out[i] = ser[lo:hi].mean()
    return out

def stat_resid_ac1(ser):
    return ac(ser - trend_ma(ser), 1)

def monthly(delta, t0, min_w=MIN_W):
    mo = np.asarray(t0, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    um = np.unique(mo); ser = []; keys = []
    for k in um:
        s = (mo == k); nw = int(s.sum())
        if nw >= min_w:
            ser.append(float(delta[s].mean())); keys.append(int(k))
    return np.asarray(ser), np.asarray(keys)

say("# [rf135d] 自分の反証に対する反証 — 実データの跳ねは「2020 ステップ」でも説明できていない — " + time.strftime("%Y-%m-%d %H:%M"))
say("")
Z = np.load(os.path.join(DATA, "c134_delta_cache.npz"))
sx, keys = monthly(Z["XAU_delta"], Z["XAU_t0"])
st = np.arange(0, len(sx) - M_WIN + 1, STEP)
A = np.array([stat_resid_ac1(sx[s:s + M_WIN]) for s in st])

say("## 1. 跳ねの位置と、その窓が新しく取り込んだ月")
say("")
d = np.diff(A); j = int(np.argmax(np.abs(d)))
say(f"- `A` の最大の 1 ステップ変化は **窓 {j}→{j+1}**（開始 {np.datetime64(int(keys[st[j]]),'M')} → {np.datetime64(int(keys[st[j+1]]),'M')}）で **{A[j]:+.4f} → {A[j+1]:+.4f}（Δ {d[j]:+.4f}）**")
newly = [int(keys[st[j + 1]]) + M_WIN - STEP + i for i in range(STEP)]
dropped = [int(keys[st[j]]) + i for i in range(STEP)]
say(f"- この 1 ステップで **新しく入った月** = " + " / ".join(str(np.datetime64(m, 'M')) for m in newly))
say(f"- **抜けた月** = " + " / ".join(str(np.datetime64(m, 'M')) for m in dropped))
say(f"- 2 番目以降の |Δ|: " + " / ".join(f"{x:+.4f}" for x in np.sort(np.abs(d))[::-1][1:5]))
say("")
RES["jump"] = dict(idx=j, A_before=float(A[j]), A_after=float(A[j + 1]), delta=float(d[j]),
                   newly=[str(np.datetime64(m, 'M')) for m in newly],
                   dropped=[str(np.datetime64(m, 'M')) for m in dropped],
                   next_abs_deltas=[float(x) for x in np.sort(np.abs(d))[::-1][1:5]])

say("## 2. 少数月への依存 — 1 か月ずつ中央値に置き換えて `A` の時間傾きがどれだけ消えるか")
say("")
def rho_sp(x, y):
    def rk(v):
        o = np.argsort(v, kind="mergesort"); r = np.empty(len(v), float); r[o] = np.arange(1, len(v) + 1.0); return r
    rx, ry = rk(np.asarray(x, float)), rk(np.asarray(y, float))
    return float(((rx - rx.mean()) * (ry - ry.mean())).mean() / (rx.std() * ry.std()))

rho0 = rho_sp(st.astype(float), A)
med = float(np.median(sx))
infl = []
for i in range(len(sx)):
    s2 = sx.copy(); s2[i] = med
    A2 = np.array([stat_resid_ac1(s2[s:s + M_WIN]) for s in st])
    infl.append(rho0 - rho_sp(st.astype(float), A2))
infl = np.asarray(infl)
order = np.argsort(np.abs(infl))[::-1][:8]
say(f"- 元の ρ = **{rho0:+.4f}**。各月を中央値に置換したときの ρ の低下量（上位 8 か月）:")
say("")
say("| 月 | ρ の低下 | 置換後 ρ |")
say("|---|---|---|")
for i in order:
    say(f"| {np.datetime64(int(keys[i]),'M')} | **{infl[i]:+.4f}** | {rho0-infl[i]:+.4f} |")
top3 = float(np.sort(infl)[::-1][:3].sum())
say("")
say(f"- 上位 3 か月を同時に落とすと ρ は最大で約 **{rho0-top3:+.3f}** まで下がりうる（加法近似・上限の目安）")
say(f"- 1 か月の置換で ρ が 0.05 以上動く月の数 = **{int((np.abs(infl)>=0.05).sum())} / {len(sx)}**")
say("")
RES["influence"] = dict(rho0=rho0, top=[dict(month=str(np.datetime64(int(keys[i]), 'M')), drop=float(infl[i])) for i in order],
                        n_months_over_005=int((np.abs(infl) >= 0.05).sum()))

say("## 3. 結論（事後・主判定に使わない）")
say("")
say("- 実データの `A` プロファイルは、**1 ステップの鋭い跳ね**を含む。鋭いステップは、月 T の*過程*の変化が")
say(f"  窓開始ラベルに作る**なだらかなランプ**とは形が違う（rf135c(b): 真のステップで被覆ダミーが勝つのは 0〜21%）。")
say("- ⇒ **私が c135 を壊すのに使った「2020 レジーム・ステップ」も、実データのよい記述ではない。**")
say("  正しい結論は「2020 ステップが正しい」ではなく「**この推定量ではどの形も判定できない**」。")
say("- c135 §9 が `A` の時間変化を「保留（判定不能として凍結）」にしたのは**正しい**。誤っているのは")
say("  その隣の「**棄却**: `A` の 2020 ステップ（形として否定・§5-1）」という 1 行だけ。")
say("")
say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュのみ・新規 scan ゼロ・R 不使用（補遺 D2）。")
open(os.path.join(DATA, "rf135d_selfattack.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "rf135d_selfattack.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
