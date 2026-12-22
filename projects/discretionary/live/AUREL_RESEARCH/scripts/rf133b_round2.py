# -*- coding: utf-8 -*-
"""
[rf133b] 2026-12-23 反証レーン 第2ラウンド。
rf133a の本命（A1 トレンド保存帰無）は**空振り**した。より鋭い攻撃に替える。
  B0: A5 の自己不整合の修理（ブロック内でも iid でなくトレンド保存帰無を使う）
  B1: トレンドの柔軟性を上げる（deg 1/2/3/5 + 13か月移動平均）★事後拡張・判定には deg1 のみ使用
  B2: ACF の形（AR(1) なら ac(k)=phi^k・緩いドリフトならもっと平ら）
  B3: 構成の交絡（月あたり窓数・セッション内位置の混合・logボラ）を月次で統制
  B4: 頑健性（順位AC・トリム・月ジャックナイフ・外れ月）
  B5: 厳密な前向き分割での1期先予測（AR(1) vs 12か月移動平均 vs 期間平均）
  B6: 分散分解（月平均の推定誤差 vs 月間の真の分散）
出力: data/rf133b_round2.md / .json
"""
import os, json, time, numpy as np
import rf133_common as C

t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}
B_PERM = 40

say("# [rf133b] T1 第2ラウンド — rf133a が空振りしたので攻撃を替える — " + time.strftime("%Y-%m-%d %H:%M"))
say("")

DD = {a: C.load(a) for a in C.ASSETS}
CELL = {}
for a in C.ASSETS:
    w = C.windows(DD[a], 128)
    dr = C.draws(w, B_PERM, seed=hash((a, 128)) % (2**31))
    nobs = C.Ntot(w["X"]); nperm = dr.mean(axis=1)
    CELL[a] = dict(w=w, delta=nobs - nperm, nperm=nperm,
                   lv=np.log(np.median(np.abs(w["X"]), axis=1) + 1e-12),
                   mo=C.month_key(w["t0"]), yr=C.year_key(w["t0"]))
say(f"窓構築 {time.time()-t0:.1f}s")
say("")

KEY = [("XAU", "IS 2010-2019"), ("XAU", "OOS 2020-2026H1"),
       ("US500", "OOS' 2023-2026H1"), ("US100", "OOS' 2023-2026H1")]


def series(a, era, vals=None):
    cc = CELL[a]
    for nm, m in C.eras_for(a, cc["w"]["t0"]):
        if nm == era:
            v = cc["delta"] if vals is None else vals
            s, k = C.monthly(v, cc["mo"], m, 20, "mean")
            cnt = np.array([int((m & (cc["mo"] == kk)).sum()) for kk in k])
            return s, k, m, cnt
    return None, None, None, None


def ma_detrend(s, win=13):
    k = np.ones(win) / win
    pad = np.concatenate([np.full(win // 2, s[0]), s, np.full(win // 2, s[-1])])
    return np.convolve(pad, k, mode="valid")[:len(s)]


# ---------------------------------------------------------------- B0 + B1
say("## B0/B1. トレンドの柔軟性を上げる（★deg1 のみ事前固定・deg2 は副・deg3/5/MA13 は事後拡張）")
say("")
say("| 資産 | 窓 | obs ac1 | deg1 帯 | 外? | deg2 帯 | 外? | deg3 帯 | 外? | deg5 帯 | 外? | **MA13 帯** | **外?** |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
B1 = {}
for a, era in KEY:
    s, k, m, cnt = series(a, era)
    o = C.ac1(s); row = [f"| {a} | {era} | **{o:+.3f}**"]; rec = dict(ac1=o)
    for deg in (1, 2, 3, 5):
        nl, tr, res = C.null_trend(s, 2000, deg, seed=500 + deg); bb = C.band(nl)
        out = o < bb[0] or o > bb[1]
        rec[f"deg{deg}"] = dict(band=bb, outside=bool(out), p=C.p_right(o, nl))
        row.append(f"[{bb[0]:+.3f},{bb[1]:+.3f}] | {'YES' if out else 'no'}")
    tr = ma_detrend(s, 13); res = s - tr
    rg = np.random.default_rng(9090)
    nl = np.array([C.ac1(tr + rg.permutation(res)) for _ in range(2000)]); bb = C.band(nl)
    out = o < bb[0] or o > bb[1]
    rec["ma13"] = dict(band=bb, outside=bool(out), p=C.p_right(o, nl))
    row.append(f"**[{bb[0]:+.3f},{bb[1]:+.3f}]** | **{'YES' if out else 'no'}**")
    B1[f"{a}|{era}"] = rec
    say(" | ".join(row) + " |")
RES["B1"] = B1
say("")

say("### B0. A5 の修理 — ブロック内でも**トレンド保存**帰無で測り直す（rf133a A5 は iid 帰無のままだった）")
say("")
say("| 資産 | ブロック | 月数 | ac1 | deg1 帯 | 外? | MA13 帯 | 外? |")
say("|---|---|---|---|---|---|---|---|")
B0 = {}
for a in C.ASSETS:
    cc = CELL[a]; ys = np.unique(cc["yr"]); rows = []
    for b0 in range(int(ys.min()), int(ys.max()) + 1, 3):
        m = (cc["yr"] >= b0) & (cc["yr"] < b0 + 3)
        if m.sum() < 50: continue
        s, _ = C.monthly(cc["delta"], cc["mo"], m, 20, "mean")
        if len(s) < 12: continue
        o = C.ac1(s)
        nl1, _, _ = C.null_trend(s, 1500, 1, seed=b0); b1 = C.band(nl1)
        tr = ma_detrend(s, 13); res = s - tr
        rg = np.random.default_rng(b0 + 7)
        nlm = np.array([C.ac1(tr + rg.permutation(res)) for _ in range(1500)]); bm = C.band(nlm)
        o1 = o < b1[0] or o > b1[1]; om = o < bm[0] or o > bm[1]
        rows.append(dict(blk=f"{b0}-{b0+2}", n=len(s), ac1=o, out_deg1=bool(o1), out_ma13=bool(om)))
        say(f"| {a} | {b0}-{b0+2} | {len(s)} | {o:+.3f} | [{b1[0]:+.3f},{b1[1]:+.3f}] | {'YES' if o1 else 'no'} | "
            f"[{bm[0]:+.3f},{bm[1]:+.3f}] | {'YES' if om else 'no'} |")
    B0[a] = rows
RES["B0"] = B0
say("")
for a, rows in B0.items():
    if rows:
        say(f"- **{a}**: {len(rows)} ブロック中 deg1 帯の外 **{sum(r['out_deg1'] for r in rows)}** / "
            f"MA13 帯の外 **{sum(r['out_ma13'] for r in rows)}**")
say("")

# ---------------------------------------------------------------- B2 ACF の形
say("## B2. ACF の形 — AR(1)（状態）なら `ac(k)=phi^k`、緩いドリフト（水準）ならもっと平ら")
say("")
say("| 資産 | 窓 | ac1 | ac2 | ac3 | ac6 | ac12 | AR(1)予測 ac2=ac1² | **ac2 − ac1²** | ac6 の AR(1)予測 | **ac6 − ac1⁶** |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
B2 = {}
def ack(v, k):
    v = np.asarray(v, float)
    if len(v) <= k + 4: return np.nan
    a, b = v[:-k], v[k:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))
for a, era in KEY:
    s, k, m, cnt = series(a, era)
    acs = {kk: ack(s, kk) for kk in (1, 2, 3, 6, 12)}
    p = acs[1]
    B2[f"{a}|{era}"] = dict(acs=acs, d2=acs[2] - p**2, d6=acs[6] - p**6)
    say(f"| {a} | {era} | {acs[1]:+.3f} | {acs[2]:+.3f} | {acs[3]:+.3f} | {acs[6]:+.3f} | {acs[12]:+.3f} | "
        f"{p**2:+.3f} | **{acs[2]-p**2:+.3f}** | {p**6:+.3f} | **{acs[6]-p**6:+.3f}** |")
RES["B2"] = B2
say("")

# ---------------------------------------------------------------- B3 構成の交絡
say("## B3. 構成の交絡 — 月あたり窓数・位置の混合・logボラ を月次で統制した残差の ac1")
say("")
say("| 資産 | 窓 | ac1 生 | corr(δ, 月窓数) | 平均位置 | corr(δ, 平均位置) | **統制後 ac1** | 帯 | 外? |")
say("|---|---|---|---|---|---|---|---|---|")
B3 = {}
for a, era in KEY:
    cc = CELL[a]
    s, k, m, cnt = series(a, era)
    s_v, _, _, _ = series(a, era, cc["lv"])
    s_p, _, _, _ = series(a, era, cc["w"]["pos"].astype(float))
    o = C.ac1(s)
    X = np.column_stack([np.ones(len(s)), np.log(cnt), s_v, s_p])
    beta, *_ = np.linalg.lstsq(X, s, rcond=None)
    r = s - X @ beta
    orr = C.ac1(r)
    nl, _, _ = C.null_trend(r, 2000, 1, seed=321); bb = C.band(nl)
    out = orr < bb[0] or orr > bb[1]
    cc1 = float(np.corrcoef(s, cnt)[0, 1]); cc2 = float(np.corrcoef(s, s_p)[0, 1])
    B3[f"{a}|{era}"] = dict(raw=o, corr_cnt=cc1, corr_pos=cc2, resid=orr, band=bb, outside=bool(out))
    say(f"| {a} | {era} | {o:+.3f} | {cc1:+.3f} | {s_p.mean():.2f} | {cc2:+.3f} | **{orr:+.3f}** | "
        f"[{bb[0]:+.3f},{bb[1]:+.3f}] | {'YES' if out else 'no'} |")
RES["B3"] = B3
say("")

# ---------------------------------------------------------------- B4 頑健性
say("## B4. 頑健性 — 順位AC・5%トリム・月ジャックナイフ・外れ月の寄与")
say("")
say("| 資産 | 窓 | ac1 | **順位(Spearman)ac1** | トリム後 ac1 | ジャックナイフ最小 | 最大 | 最も効いた月 |")
say("|---|---|---|---|---|---|---|---|")
B4 = {}
for a, era in KEY:
    s, k, m, cnt = series(a, era)
    o = C.ac1(s)
    rk = np.argsort(np.argsort(s)).astype(float)
    orank = C.ac1(rk)
    lo, hi = np.percentile(s, [5, 95]); st = np.clip(s, lo, hi); otr = C.ac1(st)
    jk = np.array([C.ac1(np.delete(s, i)) for i in range(len(s))])
    i_worst = int(np.argmin(np.abs(jk - o) * -1))
    mk = np.asarray(k, dtype="datetime64[M]")
    B4[f"{a}|{era}"] = dict(ac1=o, rank=orank, trim=otr, jk_min=float(jk.min()),
                            jk_max=float(jk.max()), worst_month=str(mk[int(np.argmin(jk))]))
    say(f"| {a} | {era} | {o:+.3f} | **{orank:+.3f}** | {otr:+.3f} | {jk.min():+.3f} | {jk.max():+.3f} | "
        f"{str(mk[int(np.argmin(jk))])} |")
RES["B4"] = B4
say("")

# ---------------------------------------------------------------- B5 前向き予測
say("## B5. 厳密な前向き分割での 1 期先予測（係数は過去だけで推定・先読みゼロ）")
say("")
say("| 資産 | 窓 | 評価月数 | MSE 期間平均 | MSE 12か月移動平均 | **MSE AR(1)** | AR(1) の改善率 vs 平均 | **vs 移動平均** |")
say("|---|---|---|---|---|---|---|---|")
B5 = {}
for a, era in KEY:
    s, k, m, cnt = series(a, era)
    T = len(s); warm = max(24, T // 3)
    if T - warm < 10:
        say(f"| {a} | {era} | — | 検出力不足 | | | | |"); continue
    e_c, e_r, e_a = [], [], []
    for t in range(warm, T):
        past = s[:t]
        e_c.append(s[t] - past.mean())
        e_r.append(s[t] - past[-12:].mean())
        x, y = past[:-1], past[1:]
        ph = float(((x - x.mean()) * (y - y.mean())).sum() / max(((x - x.mean()) ** 2).sum(), 1e-12))
        ph = float(np.clip(ph, -0.99, 0.99)); mu = past.mean()
        e_a.append(s[t] - (mu + ph * (s[t - 1] - mu)))
    mc, mr, ma = np.mean(np.square(e_c)), np.mean(np.square(e_r)), np.mean(np.square(e_a))
    B5[f"{a}|{era}"] = dict(n=len(e_c), mse_const=float(mc), mse_roll=float(mr), mse_ar=float(ma),
                            gain_vs_const=float(1 - ma / mc), gain_vs_roll=float(1 - ma / mr))
    say(f"| {a} | {era} | {len(e_c)} | {mc:.4f} | {mr:.4f} | **{ma:.4f}** | {1-ma/mc:+.1%} | "
        f"**{1-ma/mr:+.1%}** |")
RES["B5"] = B5
say("")

# ---------------------------------------------------------------- B6 分散分解
say("## B6. 分散分解 — 月平均の推定誤差 vs 月間の“真の”分散（ac1 が噂どおりの大きさか）")
say("")
say("| 資産 | 窓 | 月数 | 窓あたり δ sd | 月あたり窓数 中央値 | 月平均の SE | 月系列 sd | **真の月間 sd（SE 控除後）** | 信号/雑音 |")
say("|---|---|---|---|---|---|---|---|---|")
B6 = {}
for a, era in KEY:
    cc = CELL[a]
    s, k, m, cnt = series(a, era)
    dsd = float(cc["delta"][m].std()); nmed = float(np.median(cnt))
    se = dsd / np.sqrt(nmed); tot = float(s.std())
    true = float(np.sqrt(max(tot ** 2 - se ** 2, 0.0)))
    B6[f"{a}|{era}"] = dict(delta_sd=dsd, n_med=nmed, se=float(se), month_sd=tot, true_sd=true,
                            snr=float(true / se) if se else np.nan)
    say(f"| {a} | {era} | {len(s)} | {dsd:.3f} | {nmed:.0f} | {se:.3f} | {tot:.3f} | **{true:.3f}** | "
        f"{true/se:.2f} |")
RES["B6"] = B6
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz のみ・R 不使用。")
open(os.path.join(C.DATA, "rf133b_round2.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(C.DATA, "rf133b_round2.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
