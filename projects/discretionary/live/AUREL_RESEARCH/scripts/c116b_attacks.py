# -*- coding: utf-8 -*-
"""
[cycle116b 同サイクル内の自己破壊] 2026-12-16
破壊基準 = data/c116_prereg_b.md（B1〜B8 を B の数字を見る前に固定）。
既存キャッシュのみ・新規 scan なし・MT5 非接続・外部通信なし・発注なし。R 不使用（S8）。
出力: data/c116b_attacks_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c116b_attacks_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
rng = np.random.default_rng(1162)

say(f"# [cycle116b] 自己破壊 B1〜B8 — {time.strftime('%Y-%m-%d %H:%M')}")
say("破壊基準: `data/c116_prereg_b.md`（B の数字を見る前に保存）。")

FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
ASSETS = ["XAU", "US500", "US100"]
WIN = {"IS": (dt.datetime(2014,1,1,tzinfo=dt.timezone.utc).timestamp(),
              dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp()),
       "OOS": (dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp(),
               dt.datetime(2026,6,10,tzinfo=dt.timezone.utc).timestamp())}
D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    D[a] = dict(ts=z["ts"].astype(np.int64), cl=z["close"].astype(float))
    D[a]["wd"] = ((D[a]["ts"] // 86400) + 3) % 7
    D[a]["n"] = len(D[a]["ts"])

def pear(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 8: return float("nan"), int(m.sum())
    return float(np.corrcoef(x[m], y[m])[0,1]), int(m.sum())
def fz(r): return np.arctanh(np.clip(r, -0.999999, 0.999999))

def closures(a):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    chg = np.flatnonzero(np.diff(cl) != 0.0)
    run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
    sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
    ridx = np.unique(np.searchsorted(run_s, sat12, side="right") - 1)
    ridx = ridx[run_e[ridx] + 1 < n]
    i_f = run_s[ridx]; i_o = run_e[ridx] + 1
    sid = np.searchsorted(run_s, sat12, side="right") - 1
    m = {}
    for s_, sat_ in zip(sid, sat12): m.setdefault(s_, ts[sat_] // 86400)
    wid = np.array([m[r] for r in ridx], dtype=np.int64)
    return dict(wid=wid, i_f=i_f, i_o=i_o, ts_f=ts[i_f], ts_o=ts[i_o])
CL = {a: closures(a) for a in ASSETS}

def px_at(a, t):
    ts = D[a]["ts"]; cl = D[a]["cl"]; t = np.asarray(t)
    j = np.searchsorted(ts, t, side="right") - 1
    out = np.where(j >= 0, cl[np.clip(j, 0, len(ts)-1)], np.nan)
    return np.where(t > ts[-1], np.nan, out)

common = np.intersect1d(np.intersect1d(CL["XAU"]["wid"], CL["US500"]["wid"]), CL["US100"]["wid"])
ax = np.searchsorted(CL["XAU"]["wid"], common)
t_f = CL["XAU"]["ts_f"][ax].astype(np.int64); t_o = CL["XAU"]["ts_o"][ax].astype(np.int64)
satts = common * 86400
yr = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in satts])
m_is = (satts >= WIN["IS"][0]) & (satts < WIN["IS"][1])
m_oos = (satts >= WIN["OOS"][0]) & (satts < WIN["OOS"][1])

def seg(a, t1, t2):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.log(px_at(a, t2) / px_at(a, t1))

SEG = {
  "pre_3": (t_f-3*86400, t_f-2*86400), "pre_2": (t_f-2*86400, t_f-86400),
  "pre_1": (t_f-86400, t_f), "clo": (t_f, t_o),
  "post_1": (t_o, t_o+86400), "post_2": (t_o+86400, t_o+2*86400),
  "post_3": (t_o+2*86400, t_o+3*86400),
}
RET = {s: {a: seg(a, *b) for a in ASSETS} for s, b in SEG.items()}

# ===================== B1 = P4 : 時計一致の週中偽閉場 =====================
say("\n## B1（= 事前固定 P4）— 時計一致の週中偽閉場（同じ UTC 時刻・同じ 49 h 長）")
PLAC = {"placebo_same_week (火20→木22)": (t_f-3*86400, t_o-3*86400),
        "placebo_next_week (火20→木22)": (t_f+4*86400, t_o+4*86400)}
say("| 窓 | 暦長 h 中央値 | corr OOS (n) | corr IS (n) | 実物 clo の 90% CI [−0.410,−0.060] の内側? |")
say("|---|---|---|---|---|")
clo_ci = (-0.410, -0.060)
B1 = {}
for k, (a1, a2) in PLAC.items():
    x = seg("XAU", a1, a2); y = seg("US500", a1, a2)
    c_o, n_o = pear(x[m_oos], y[m_oos]); c_i, n_i = pear(x[m_is], y[m_is])
    inside = bool(clo_ci[0] <= c_o <= clo_ci[1])
    B1[k] = {"corr_OOS": round(c_o,4), "n_OOS": n_o, "corr_IS": round(c_i,4), "inside_clo_CI": inside}
    say(f"| {k} | {np.median((a2-a1)/3600.0):.2f} | **{c_o:+.4f}** ({n_o}) | {c_i:+.4f} ({n_i}) | "
        f"{'**YES ⇒ (F2) 発火**' if inside else 'NO'} |")
f2 = any(v["inside_clo_CI"] for v in B1.values())
say(f"\n- **B1 判定 = {'BROKEN（閉場ではなく時計の端）' if f2 else 'SURVIVED（時計の端では説明できない）'}**")
R["B1"] = B1; R["F2_fired"] = bool(f2)

# ===================== B2 : ペア bootstrap で Δz =====================
say("\n## B2 — Δz = z(clo) − z(post_1) の週末ペア bootstrap（同じ週末を両区間で同時抽出・B=2000）")
xc, yc = RET["clo"]["XAU"], RET["clo"]["US500"]
xp, yp = RET["post_1"]["XAU"], RET["post_1"]["US500"]
mm = m_oos & np.isfinite(xc) & np.isfinite(yc) & np.isfinite(xp) & np.isfinite(yp)
XC, YC, XP, YP = xc[mm], yc[mm], xp[mm], yp[mm]
n = len(XC)
dz_obs = fz(np.corrcoef(XC,YC)[0,1]) - fz(np.corrcoef(XP,YP)[0,1])
B = 2000; dzs = np.empty(B)
for b in range(B):
    i = rng.integers(0, n, n)
    dzs[b] = fz(np.corrcoef(XC[i],YC[i])[0,1]) - fz(np.corrcoef(XP[i],YP[i])[0,1])
lo, hi = np.percentile(dzs, [5, 95])
say(f"- n={n}・**Δz 観測 = {dz_obs:+.4f}**・ペア bootstrap 90% CI = **[{lo:+.4f}, {hi:+.4f}]**"
    f"・CI が 0 を含む? **{'YES ⇒ BROKEN' if lo < 0 < hi else 'NO ⇒ SURVIVED'}**")
say(f"- 片側 bootstrap p（Δz ≥ 0 の割合）= {float(np.mean(dzs >= 0)):.4f}")
R["B2"] = {"n": n, "dz_obs": round(float(dz_obs),4), "ci90": [round(float(lo),4), round(float(hi),4)],
           "p_one_sided": round(float(np.mean(dzs >= 0)),4),
           "broken": bool(lo < 0 < hi)}

# ===================== B3 : 1 年落とし jackknife =====================
say("\n## B3 — OOS の 1 年落とし jackknife（corr(clo) と Δz）")
say("| 落とした年 | n | corr(clo) | corr(post_1) | Δz |")
say("|---|---|---|---|---|")
yrs_o = sorted(set(yr[mm].tolist()))
YRS = yr[mm]
B3 = {}
for y in yrs_o:
    k = YRS != y
    cc = np.corrcoef(XC[k], YC[k])[0,1]; cp = np.corrcoef(XP[k], YP[k])[0,1]
    d = fz(cc) - fz(cp); B3[str(y)] = {"n": int(k.sum()), "corr_clo": round(float(cc),4),
                                       "corr_post1": round(float(cp),4), "dz": round(float(d),4)}
    say(f"| −{y} | {int(k.sum())} | {cc:+.4f} | {cp:+.4f} | {d:+.4f} |")
flip = any(v["dz"] >= 0 for v in B3.values()) or any(v["corr_clo"] >= 0 for v in B3.values())
say(f"\n- **B3 判定 = {'BROKEN（1 年依存）' if flip else 'SURVIVED（どの 1 年を落としても符号不変）'}**")
R["B3"] = B3; R["B3_broken"] = bool(flip)

# ===================== B4 : P3 の規約監査（分散シェア） =====================
say("\n## B4 — P3 の規約自体の監査: union 窓における各区間の**分散**シェア")
comp = ["pre_1", "clo", "post_1"]
mu = m_oos.copy()
for c in comp: mu &= np.isfinite(RET[c]["XAU"]) & np.isfinite(RET[c]["US500"])
vx = {c: float(np.var(RET[c]["XAU"][mu], ddof=1)) for c in comp}
vy = {c: float(np.var(RET[c]["US500"][mu], ddof=1)) for c in comp}
xu = sum(RET[c]["XAU"][mu] for c in comp); yu = sum(RET[c]["US500"][mu] for c in comp)
Vxu = float(np.var(xu, ddof=1)); Vyu = float(np.var(yu, ddof=1))
say("| 区間 | Var(XAU) ×1e6 | シェア XAU | Var(US500) ×1e6 | シェア US500 |")
say("|---|---|---|---|---|")
for c in comp:
    say(f"| {c} | {vx[c]*1e6:.2f} | {vx[c]/Vxu*100:5.1f}% | {vy[c]*1e6:.2f} | {vy[c]/Vyu*100:5.1f}% |")
sh_clo = (vx["clo"]/Vxu + vy["clo"]/Vyu) / 2.0
say(f"\n- **clo の分散シェア（2 資産平均）= {sh_clo*100:.1f}%**")
mis = bool(sh_clo < 0.10)
say(f"- **B4 判定**: clo の分散シェアが 10% 未満? **{'YES' if mis else 'NO'}** ⇒ "
    + ("**「共分散シェア ≥50%」という P3 の閾値は構造上達成不能であり、P3 MISS は仮説の棄却ではなく"
       "私の事前固定の設計ミス。ただし (F3) の発火は事後に取り消さない。**" if mis else
       "P3 の閾値は構造上到達可能だった ⇒ MISS は仮説側の問題。"))
# 分散シェアで期待される共分散シェアとの比較（幾何的な下限/基準）
exp_share = np.sqrt(vx["clo"]/Vxu * vy["clo"]/Vyu)
say(f"- 参考: |cov| の上限比（Cauchy–Schwarz 由来）= √(share_x·share_y) = {exp_share:.3f}"
    f" ⇒ clo の対角項が取りうる最大シェアは ±{exp_share*100:.1f}% しかない（観測 −22.8% は"
    f" その {abs(-0.228)/exp_share*100:.0f}%）")
R["B4"] = {"var_share_clo": round(float(sh_clo),4), "cs_upper_share": round(float(exp_share),4),
           "prereg_misspecified": mis,
           "var_shares": {c: {"XAU": round(vx[c]/Vxu,4), "US500": round(vy[c]/Vyu,4)} for c in comp}}

# ===================== B5 : pre_1 の「肩」は本物か =====================
say("\n## B5 — P2 で見えた「金曜側の肩」（pre_1 の落ち込み）は本物か")
say("| 窓 | pre_3 | pre_2 | pre_1 | pre_1 は最小? |")
say("|---|---|---|---|---|")
B5 = {}
for wk, msk in (("IS", m_is), ("OOS", m_oos)):
    v = [pear(RET[f"pre_{k}"]["XAU"][msk], RET[f"pre_{k}"]["US500"][msk])[0] for k in (3,2,1)]
    lowest = bool(v[2] == min(v))
    B5[wk] = {"pre_3": round(v[0],4), "pre_2": round(v[1],4), "pre_1": round(v[2],4), "pre1_lowest": lowest}
    say(f"| {wk} | {v[0]:+.4f} | {v[1]:+.4f} | {v[2]:+.4f} | {'YES' if lowest else 'NO'} |")
# OOS 年別
cnt = 0; tot = 0
say("\n| OOS 年 | n | pre_1 | pre_2 | pre_1 > pre_2 ? |")
say("|---|---|---|---|---|")
for y in yrs_o:
    k = m_oos & (yr == y)
    c1, n1 = pear(RET["pre_1"]["XAU"][k], RET["pre_1"]["US500"][k])
    c2, _ = pear(RET["pre_2"]["XAU"][k], RET["pre_2"]["US500"][k])
    if np.isfinite(c1) and np.isfinite(c2):
        tot += 1; cnt += int(c1 > c2)
        say(f"| {y} | {n1} | {c1:+.4f} | {c2:+.4f} | {'YES' if c1 > c2 else 'NO'} |")
b5_broken = bool((not B5["IS"]["pre1_lowest"]) and (cnt >= 4))
say(f"\n- OOS 年別で pre_1 > pre_2 が **{cnt}/{tot} 年**・IS で pre_1 が最小か = {B5['IS']['pre1_lowest']}")
say(f"- **B5 判定 = {'BROKEN（肩は標本誤差 ⇒ 仮説にも残さない）' if b5_broken else 'SURVIVED（肩は残る）'}**")
R["B5"] = B5; R["B5_year_pre1_gt_pre2"] = [cnt, tot]; R["B5_broken"] = b5_broken

# ===================== B6 : XAU–US100 での一致検査 =====================
say("\n## B6 — XAU–US100 での一致検査（US500 と +0.94 相関の兄弟 ＝ **独立標本ではない**）")
say("| 区間 | corr OOS (n) | corr IS |")
say("|---|---|---|")
B6 = {}
for s in ["pre_1", "clo", "post_1"]:
    c_o, n_o = pear(RET[s]["XAU"][m_oos], RET[s]["US100"][m_oos])
    c_i, _ = pear(RET[s]["XAU"][m_is], RET[s]["US100"][m_is])
    B6[s] = {"corr_OOS": round(c_o,4), "n": n_o, "corr_IS": round(c_i,4)}
    say(f"| {s} | **{c_o:+.4f}** ({n_o}) | {c_i:+.4f} |")
dz6 = fz(B6["clo"]["corr_OOS"]) - fz(B6["post_1"]["corr_OOS"])
b6_broken = bool(dz6 >= 0)
say(f"\n- Δz(US100) = {dz6:+.4f} ⇒ **B6 判定 = {'BROKEN' if b6_broken else 'SURVIVED（段差の符号一致）'}**")
R["B6"] = B6; R["B6_dz"] = round(float(dz6),4); R["B6_broken"] = b6_broken

# ===================== B7 : 端点マイクロストラクチャ（平滑化） =====================
say("\n## B7 — 端点を 60 分平均に平滑化（1 本の端点値付けが段差を作っていないか）")
def px_smooth(a, t, side, k=12):
    """side=-1: t 以前の k 本の終値平均 / side=+1: t 以後の k 本の終値平均"""
    ts = D[a]["ts"]; cl = D[a]["cl"]; t = np.asarray(t)
    j = np.searchsorted(ts, t, side="right") - 1
    out = np.full(len(t), np.nan)
    for q in range(len(t)):
        if j[q] < 0 or t[q] > ts[-1]: continue
        if side < 0: s0, s1 = max(0, j[q]-k+1), j[q]+1
        else:        s0, s1 = j[q], min(len(cl), j[q]+k)
        out[q] = float(np.mean(cl[s0:s1]))
    return out
SM = {}
for a in ("XAU", "US500"):
    pf = px_smooth(a, t_f, -1); po = px_smooth(a, t_o, +1)
    p1 = px_smooth(a, t_o, -1); p2 = px_smooth(a, t_o+86400, +1)  # post_1 も同じ作法で
    with np.errstate(divide="ignore", invalid="ignore"):
        SM[a] = {"clo": np.log(po/pf), "post_1": np.log(p2/po)}
c_clo_s, n_s = pear(SM["XAU"]["clo"][m_oos], SM["US500"]["clo"][m_oos])
c_po_s, _ = pear(SM["XAU"]["post_1"][m_oos], SM["US500"]["post_1"][m_oos])
dz_s = fz(c_clo_s) - fz(c_po_s)
shrink = 1.0 - abs(dz_s)/abs(float(dz_obs))
say(f"- 平滑化後: corr(clo) = **{c_clo_s:+.4f}** (n={n_s}) / corr(post_1) = {c_po_s:+.4f} / "
    f"**Δz = {dz_s:+.4f}**（生 {dz_obs:+.4f}）")
b7_broken = bool(shrink >= 0.50)
say(f"- Δz の縮み = {shrink*100:+.1f}% ⇒ **B7 判定 = "
    f"{'BROKEN（端点の値付けが主因）' if b7_broken else 'SURVIVED（端点平滑化で段差は残る）'}**")
R["B7"] = {"corr_clo_smooth": round(c_clo_s,4), "corr_post1_smooth": round(c_po_s,4),
           "dz_smooth": round(float(dz_s),4), "shrink": round(float(shrink),4), "broken": b7_broken}

# ===================== B8 : 多重検定 =====================
say("\n## B8 — 多重検定（判定に使った検定 = P1・P3・P4・P5 の 4 本）")
z_p1 = float(dz_obs) / float(np.sqrt(1.0/max(n-3,1)*2))
from math import erfc, sqrt
p_p1 = 0.5*erfc(abs(z_p1)/sqrt(2))      # 両側
say(f"- P1 の Fisher z（ペア標本・同一 n={n}）= {z_p1:+.2f} ⇒ 両側 p = {p_p1:.2e}"
    f"・**Bonferroni(4) 後 p = {min(1.0, p_p1*4):.2e}**"
    f" ⇒ {'**生存（p<0.05）**' if p_p1*4 < 0.05 else '非生存'}")
say(f"- B2 のペア bootstrap 片側 p = {float(np.mean(dzs >= 0)):.4f}"
    f"（Bonferroni(4) 後 {min(1.0, float(np.mean(dzs >= 0))*4):.4f}）"
    "— bootstrap p は 1/B の分解能で下限 0.0005。")
R["B8"] = {"z_p1_paired": round(z_p1,3), "p_two_sided": p_p1, "p_bonf4": min(1.0, p_p1*4)}

say(f"\n---\n実行 {time.time()-t0:.1f} 秒。新規 scan なし・MT5 非接続・外部通信なし・発注ゼロ。R 不使用（S8）。台帳未読。")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(f"\n[written] {OUT}")
