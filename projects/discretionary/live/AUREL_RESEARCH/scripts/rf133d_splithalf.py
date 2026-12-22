# -*- coding: utf-8 -*-
"""
[rf133d] 2026-12-23 反証レーン — rf133c B6' が出した**矛盾**の決着。
B6' は「雑音込み ac1 の上限」を US500 外' 0.23 / US100 外' 0.13 と出したが、観測 ac1 は +0.268 / +0.279 で
**上限を超えている**。月平均の推定誤差が月を跨いで独立なら数学的に起こり得ない ⇒ どこかが間違っている。
分散分解の仮定（月内の窓が iid）を**一切使わない**方法で決着させる: **月内スプリットハーフ**。
  各月の窓をランダムに2分 → mA(t), mB(t)
  R = corr(mA, mB)              … 月平均の信頼性（真の信号の分け前。仮定ゼロ）
  Spearman-Brown: 全月平均の信号分率 = 2R/(1+R)
  cross-lag = corr(mA(t), mB(t+1)) … **共有推定誤差を一切含まない**月間持続
出力: data/rf133d_splithalf.md / .json
"""
import os, json, time, numpy as np
import rf133_common as C

t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}
B_PERM = 40; NREP = 50

say("# [rf133d] スプリットハーフ — B6' の矛盾を仮定ゼロで決着 — " + time.strftime("%Y-%m-%d %H:%M"))
say("")
say("| 資産 | 窓 | 月数 | 観測 ac1 | **信頼性 R** | **信号分率 2R/(1+R)** | B6' の上限 | "
    "**交差ラグ ac1（共有雑音ゼロ）** | 置換帯 | 外? | 希薄化補正 ac1 |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
OUT = {}
for a in C.ASSETS:
    w = C.windows(C.load(a), 128)
    dr = C.draws(w, B_PERM, seed=hash((a, "d")) % (2**31))
    delta = C.Ntot(w["X"]) - dr.mean(axis=1)
    mo = C.month_key(w["t0"])
    for nm, m in C.eras_for(a, w["t0"]):
        if m.sum() < 50: continue
        keys = [k for k in np.unique(mo[m]) if (m & (mo == k)).sum() >= 20]
        if len(keys) < 8: continue
        ser = np.array([delta[m & (mo == k)].mean() for k in keys])
        obs = C.ac1(ser)
        Rs, Xs, Dis = [], [], []
        for rep in range(NREP):
            rg = np.random.default_rng(7000 + rep)
            A, B = [], []
            for k in keys:
                v = delta[m & (mo == k)]
                p = rg.permutation(len(v)); h = len(v) // 2
                A.append(v[p[:h]].mean()); B.append(v[p[h:2 * h]].mean())
            A, B = np.asarray(A), np.asarray(B)
            r = float(np.corrcoef(A, B)[0, 1]); Rs.append(r)
            # 交差ラグ: 片方の半分の t と、もう片方の半分の t+1（共有する推定誤差はゼロ）
            def xl(u, v):
                x, y = u[:-1], v[1:]
                if x.std() == 0 or y.std() == 0: return np.nan
                return float(((x - x.mean()) * (y - y.mean())).mean() / (x.std() * y.std()))
            Xs.append(np.nanmean([xl(A, B), xl(B, A)]))
            sb = 2 * r / (1 + r) if r > -1 else np.nan
            Dis.append(obs / sb if sb and sb > 0 else np.nan)
        R = float(np.nanmean(Rs)); XL = float(np.nanmean(Xs))
        sb = 2 * R / (1 + R) if R > -1 else np.nan
        dis = float(np.nanmean(Dis))
        # 交差ラグの帰無: 月の順序を置換してから同じ手順
        nl = []
        rgn = np.random.default_rng(99)
        for _ in range(500):
            pm = rgn.permutation(len(keys))
            rg = np.random.default_rng(int(rgn.integers(1 << 30)))
            A, B = [], []
            for k in [keys[i] for i in pm]:
                v = delta[m & (mo == k)]
                p = rg.permutation(len(v)); h = len(v) // 2
                A.append(v[p[:h]].mean()); B.append(v[p[h:2 * h]].mean())
            A, B = np.asarray(A), np.asarray(B)
            x, y = A[:-1], B[1:]
            if x.std() and y.std():
                nl.append(float(((x - x.mean()) * (y - y.mean())).mean() / (x.std() * y.std())))
        bb = C.band(nl); out = XL < bb[0] or XL > bb[1]
        OUT[f"{a}|{nm}"] = dict(months=len(keys), ac1=obs, R=R, signal_frac=float(sb),
                                cross_lag=XL, band=bb, outside=bool(out), disattenuated=dis)
        say(f"| {a} | {nm} | {len(keys)} | {obs:+.3f} | **{R:+.3f}** | **{sb:.2f}** | — | "
            f"**{XL:+.3f}** | [{bb[0]:+.3f},{bb[1]:+.3f}] | {'YES' if out else 'no'} | {dis:+.3f} |")
RES["splithalf"] = OUT
say("")
say("**読み方**: `R` は「同じ月を2回独立に測ったときの一致度」＝ **月平均に本物の信号がどれだけ乗っているか**。"
    "分散分解と違い、月内の窓が独立かどうかに**依存しない**。")
say("`交差ラグ` は t 月の半分 A と t+1 月の半分 B の相関 ＝ **同じ窓を2度使っていない**ので、"
    "推定誤差が作る見かけの持続は構成上ゼロ。これが帯の外なら持続は本物。")
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz のみ・R 不使用。")
open(os.path.join(C.DATA, "rf133d_splithalf.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(C.DATA, "rf133d_splithalf.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
