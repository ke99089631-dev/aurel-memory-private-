# -*- coding: utf-8 -*-
"""
[rf142b] rf142a RF1 の精度確定 — 自分の攻撃の弱点を自分で潰す。

rf142a の直接推定 P(6/6 同符号 | 両レーン |T1|>=obs) = 0.4783 は
条件付け後の標本が **23/20000** しかなく MC 誤差 ±0.104。B1 の閾値 0.50 との
比較が雑音の中にある ⇒ 結論の根拠にできない。

帰無のもとで 2 レーンは独立・各レーンの符号は |T1| と独立に対称なので
  P(6/6) = P(M5 の 2 層同符号 | M5 条件) x P(M15 の 2 層同符号 | M15 条件) x 0.5
と**厳密に分解できる**（右の 0.5 = レーン間符号一致・これだけが本物の情報）。
分解推定（各因子は n=900/470 で推定）と B を 10 倍にした直接推定を突き合わせる。

読取のみ・新規 scan ゼロ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, DATA, LANES

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

FREEZE = "2026-12-24 12:30:00"
RF_SEED = 20261227
B = 200000                      # rf142a の 10 倍
T0 = time.time()
OUT = {"freeze": FREEZE, "seed": RF_SEED, "B": B, "prereg": "data/rf142_prereg.md",
       "purpose": "rf142a RF1 の MC 誤差を潰す（自己反証）"}


def center_within(vals, groups, min_n=2):
    c = np.zeros(len(vals))
    for g in groups:
        if len(g) >= min_n:
            r = rankdata(vals[g])
            c[g] = r - r.mean()
    return c


def stat_of(cX, cY, idx=None):
    if idx is not None:
        cX, cY = cX[idx], cY[idx]
    den = math.sqrt(float((cX * cX).sum()) * float((cY * cY).sum()))
    return float((cX * cY).sum() / den) if den > 0 else np.nan


def perm_day_numerators(cX, cY, groups, rng, B, chunk=4000, min_n=2):
    K = len(groups)
    bl = {}
    for j, g in enumerate(groups):
        if len(g) >= min_n:
            bl.setdefault(len(g), []).append((j, g))
    blocks = [(L, np.array([j for j, _ in it], int), np.stack([g for _, g in it]))
              for L, it in bl.items()]
    out = np.zeros((B, K), dtype=np.float32)
    done = 0
    while done < B:
        c = min(chunk, B - done)
        acc = np.zeros((c, K))
        for L, ids, idx in blocks:
            GX = cX[idx]; GY = cY[idx]
            P = rng.permuted(np.broadcast_to(GY, (c, GY.shape[0], L)), axis=2)
            acc[:, ids] = np.einsum("ml,cml->cm", GX, P)
            del P
        out[done:done + c] = acc.astype(np.float32)
        done += c
    return out


print("=" * 78)
print("[rf142b] RF1 の精度確定（B=200000・分解 + 直接）")
store = {}
for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    R = o["R"][ok]; DAY = o["DAY"][ok]; ORD = o["ORD"][ok].astype(float)
    days_sorted = sorted(set(DAY.tolist()))
    groups = [np.where(DAY == d)[0] for d in days_sorted]
    K = len(groups)
    cO = center_within(ORD, groups); cR = center_within(R, groups)
    obs_full = stat_of(cO, cR)

    nd = np.array([len(g) for g in groups], float)
    med = float(np.median(nd))
    cut = (K + 1) // 2
    isd = set(days_sorted[:cut])
    is_day = np.array([d in isd for d in days_sorted])
    masks = {"A2_short": nd <= med, "A2_long": nd > med,
             "P2_IS": is_day, "P2_OOS": ~is_day}

    rng = np.random.default_rng(RF_SEED + 11)
    nums = perm_day_numerators(cO, cR, groups, rng, B)

    den_f = math.sqrt(float((cO ** 2).sum()) * float((cR ** 2).sum()))
    full_null = nums.sum(axis=1) / den_f
    cond = np.abs(full_null) >= abs(obs_full)

    sgn = {}
    for nm, dm in masks.items():
        idx = np.concatenate([groups[j] for j in range(K) if dm[j]])
        den = math.sqrt(float((cO[idx] ** 2).sum()) * float((cR[idx] ** 2).sum()))
        sgn[nm] = np.sign(nums[:, dm].sum(axis=1) / den)
    sgn["FULL"] = np.sign(full_null)

    nA = int(cond.sum())
    a2 = float(np.mean(sgn["A2_short"][cond] == sgn["A2_long"][cond]))
    p2 = float(np.mean(sgn["P2_IS"][cond] == sgn["P2_OOS"][cond]))
    # 3 セル（2 層 + FULL）が全部同符号
    m3 = np.vstack([sgn["A2_short"][cond], sgn["A2_long"][cond], sgn["FULL"][cond]])
    a3 = float(np.mean(np.all(m3 > 0, axis=0) | np.all(m3 < 0, axis=0)))
    store[tag] = dict(obs_full=obs_full, K=K, n=int(len(R)),
                      p_cond=float(cond.mean()), n_cond=nA,
                      A2_pair_agree=a2, A2_pair_se=float(math.sqrt(a2 * (1 - a2) / nA)),
                      P2_pair_agree=p2, P2_pair_se=float(math.sqrt(p2 * (1 - p2) / nA)),
                      three_cell_agree=a3,
                      cond_sign_full=sgn["FULL"][cond], cond_mask=cond,
                      sgn=sgn)
    print(f"  {tag}: obs={obs_full:+.4f} K={K} n_cond={nA}/{B} ({cond.mean():.4f})")
    print(f"        P(A2 の 2 層が同符号 | |T1|>=obs) = {a2:.4f} +- {store[tag]['A2_pair_se']:.4f}")
    print(f"        P(在外 2 ブロックが同符号 | |T1|>=obs) = {p2:.4f} +- {store[tag]['P2_pair_se']:.4f}")
    print(f"        P(A2 2 層 + FULL の 3 セルが同符号 | ...) = {a3:.4f}")

# ---------- 分解（厳密）: レーン独立 + 符号対称
m5, m15 = store["M5"], store["M15"]
fac6 = m5["three_cell_agree"] * m15["three_cell_agree"] * 0.5
fac4 = m5["A2_pair_agree"] * m15["A2_pair_agree"] * 0.5
fac_p2 = m5["P2_pair_agree"] * m15["P2_pair_agree"] * 0.5

# ---------- 直接（B=200000・両レーンの条件を同時に課す）
cboth = m5["cond_mask"] & m15["cond_mask"]
nboth = int(cboth.sum())
cols6 = [m5["sgn"][k][cboth] for k in ("A2_short", "A2_long", "FULL")] + \
        [m15["sgn"][k][cboth] for k in ("A2_short", "A2_long", "FULL")]
M6 = np.vstack(cols6)
direct6 = float(np.mean(np.all(M6 > 0, axis=0) | np.all(M6 < 0, axis=0)))
se6 = math.sqrt(direct6 * (1 - direct6) / nboth) if nboth else np.nan

cols10 = [m5["sgn"][k][cboth] for k in ("A2_short", "A2_long", "P2_IS", "P2_OOS", "FULL")] + \
         [m15["sgn"][k][cboth] for k in ("A2_short", "A2_long", "P2_IS", "P2_OOS", "FULL")]
M10 = np.vstack(cols10)
direct10 = float(np.mean(np.all(M10 > 0, axis=0) | np.all(M10 < 0, axis=0)))

# レーン間符号一致（無条件・本物の 1 bit）
lane_agree = float(np.mean(m5["sgn"]["FULL"] == m15["sgn"]["FULL"]))

print("\n" + "-" * 78)
print(f"  6 セル（A2 2 層 x 2 レーン + レーン 2 つ）:")
print(f"    分解推定 = {m5['three_cell_agree']:.4f} x {m15['three_cell_agree']:.4f} x 0.5 "
      f"= {fac6:.4f}")
print(f"    直接推定 = {direct6:.4f} +- {se6:.4f}  (n_cond_both={nboth})")
print(f"    素朴な 2^-(6-1) = {2.0**-5:.4f}  ⇒ 誇張倍率 = {fac6/(2.0**-5):.1f}x（分解）")
print(f"  在外 4 セル: 分解 = {fac_p2:.4f}（素朴 0.125 ⇒ {fac_p2/0.125:.1f}x）")
print(f"  10 セル全部: 直接 = {direct10:.4f}（素朴 {2.0**-9:.5f} ⇒ {direct10/(2.0**-9):.0f}x）")
print(f"  P(M5 と M15 の符号一致 | 帰無・無条件) = {lane_agree:.4f} ← 本物の 1 bit")

# ---------- 情報量（bit）での会計
def bits(p):
    return float(-math.log2(p)) if p > 0 else float("inf")


acc = dict(
    naive_6cell_bits=bits(2.0 ** -5),
    actual_6cell_bits=bits(fac6),
    naive_4cell_isoos_bits=bits(0.125),
    actual_4cell_isoos_bits=bits(fac_p2),
    lane_agreement_bits=bits(lane_agree),
)
print(f"\n  情報量: 6 セル 素朴 {acc['naive_6cell_bits']:.2f} bit -> 実際 "
      f"{acc['actual_6cell_bits']:.2f} bit / 在外 4 セル 素朴 "
      f"{acc['naive_4cell_isoos_bits']:.2f} bit -> 実際 {acc['actual_4cell_isoos_bits']:.2f} bit"
      f" / レーン一致 {acc['lane_agreement_bits']:.2f} bit")

B1_factored = bool(fac6 >= 0.50)
B1_direct = bool(direct6 >= 0.50)
OUT.update(dict(
    per_lane={t: {k: v for k, v in store[t].items()
                  if k not in ("cond_sign_full", "cond_mask", "sgn")} for t in store},
    factored_6cell=fac6, direct_6cell=direct6, direct_6cell_se=se6, n_cond_both=nboth,
    factored_4cell_A2=fac4, factored_4cell_isoos=fac_p2, direct_10cell=direct10,
    lane_sign_agree=lane_agree, bits=acc,
    naive_6cell=2.0 ** -5, overstatement_factored=float(fac6 / (2.0 ** -5)),
    B1_factored=B1_factored, B1_direct=B1_direct,
    rf142a_direct_was=0.4783, rf142a_n_cond_was=23,
))
print(f"\n  B1（>=0.50）: 分解={B1_factored} / 直接={B1_direct}  "
      f"（rf142a の 0.4783 は n=23 で ±0.104 ⇒ 採用しない）")

OUT["elapsed_s"] = round(time.time() - T0, 1)
p = os.path.join(DATA, "rf142b_rf1_precision.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
