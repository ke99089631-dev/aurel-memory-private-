# -*- coding: utf-8 -*-
"""
[rf137c] RF3 多重検定補正 / RF3b 「2 車線で再現」は独立な再現か / RF6 プラセボと選別規則の校正
事前固定: data/rf137_prereg.md  読取のみ。出力: data/rf137c_multiplicity.md / .json
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import (DATA, LANES, load_lane, build, day_clock_arrays, daybase,
                          spearman, partial, rankdata, pearson, clockbins, pct)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

SEED = 20261224
FREEZE = "2026-12-24 00:33:00"
B = 5000; NSPLIT = 500
RES = {"freeze": FREEZE, "seed": SEED, "B": B}

say("# [rf137c] RF3 多重検定 / RF3b 車線の独立性 / RF6 プラセボ・選別規則の校正")
say("")

# ================= RF3: 族 12 セルの補正 =================
CELLS = []     # (lane, xname, yname, rho, n)
DRAW = {}      # (lane, xname, yname) -> null draws
LANEDATA = {}
for lname, fn in LANES:
    rows, byday = load_lane(fn, FREEZE)
    D = build(rows, byday)
    LANEDATA[lname] = (rows, byday, D)
    Xs = [("その日これまでの平均 atr14", D["A"]), ("gap 直前検出からの経過秒", D["GAP"]),
          ("自分の atr14", D["OWN"])]
    Ys = [("hold", D["HOLD"]), ("R", D["R"]), ("mae_R(プラセボ)", D["MAE"])]
    for yn, Y in Ys:
        base = np.isfinite(Y)
        b = clockbins(D["CLK"], 8)
        gs = [np.where(base & (b == bb))[0] for bb in np.unique(b)]
        rr = np.random.default_rng(SEED + hash(lname + yn) % 100000)
        draws = {xn: np.empty(B) for xn, _ in Xs}
        for i in range(B):
            YY = Y.copy()
            for idx in gs:
                if len(idx) >= 2:
                    YY[idx] = Y[rr.permutation(idx)]
            for xn, X in Xs:
                m = np.isfinite(X) & base
                draws[xn][i] = spearman(X[m], YY[m])
        for xn, X in Xs:
            m = np.isfinite(X) & np.isfinite(Y)
            rho = spearman(X[m], Y[m])
            CELLS.append(dict(lane=lname, x=xn, y=yn, rho=rho, n=int(m.sum())))
            DRAW[(lname, xn, yn)] = draws[xn]

# 片側 p（c137d の「帯の外」は両側 90% 帯なので両側 p も出す）
for c in CELLS:
    d = DRAW[(c["lane"], c["x"], c["y"])]
    c["p_one"] = float((d >= c["rho"]).mean()) if c["rho"] >= np.median(d) else float((d <= c["rho"]).mean())
    c["p_two"] = min(1.0, 2.0 * c["p_one"])
    c["null_med"] = float(np.median(d))

# 主張の族 = c137d が実際に報告した 12 セル（mae_R はプラセボなので族の外）
FAM = [c for c in CELLS if c["y"] in ("hold", "R")]
say("## RF3 — 多重検定補正（c137d は「探索のため補正なし」と明記して 12 セルを報告した）")
say("")
say("族 = 状態量 3 × 被説明 2 × 車線 2 = **12 セル**。帰無は c137d と同じ N1（3 時間ビン内シャッフル・B=%d）。" % B)
say("片側 p は帰無中央値から遠い側で取る（**帰無中央値が 0 でない**ため・方法論 456）。")
say("")
# BH-FDR
ps = sorted([(c["p_two"], i) for i, c in enumerate(FAM)])
mfam = len(FAM); bh_thr = {}
crit = None
for rank, (p, i) in enumerate(ps, start=1):
    bh_thr[i] = 0.10 * rank / mfam
    if p <= 0.10 * rank / mfam:
        crit = rank
bh_pass = set()
if crit:
    for rank, (p, i) in enumerate(ps, start=1):
        if rank <= crit:
            bh_pass.add(i)

# maxT（車線内で同一リサンプルを共有＝セル間の依存を保存）
maxT = {}
for lname, _ in LANES:
    idxs = [i for i, c in enumerate(FAM) if c["lane"] == lname]
    M = np.vstack([np.abs(DRAW[(FAM[i]["lane"], FAM[i]["x"], FAM[i]["y"])]) for i in idxs])
    maxT[lname] = float(np.percentile(M.max(axis=0), 90))
# 12 セル同時（車線は独立と仮定＝RF3b で楽観性を検査する）
Mall = np.vstack([np.abs(DRAW[(c["lane"], c["x"], c["y"])]) for c in FAM])
maxT["12セル同時"] = float(np.percentile(Mall.max(axis=0), 90))

say("| 車線 | 状態量 | 被説明 | n | ρ | 帰無中央 | 両側 p (無補正) | Bonferroni(12) 0.10 | BH q=0.10 | 車線内 maxT 10%% 閾値 |ρ|> |")
say("|---|---|---|---|---|---|---|---|---|---|")
for i, c in enumerate(FAM):
    bonf = "通過" if c["p_two"] <= 0.10 / mfam else "不通過"
    bh = "**通過**" if i in bh_pass else "不通過"
    mt = "**通過**" if abs(c["rho"]) > maxT[c["lane"]] else "不通過"
    say("| %s | %s | `%s` | %d | **%+.4f** | %+.4f | %.4f | %s | %s | %s (閾値 %.4f) |"
        % (c["lane"], c["x"], c["y"], c["n"], c["rho"], c["null_med"], c["p_two"], bonf, bh, mt, maxT[c["lane"]]))
say("")
say("12 セル同時 maxT(10%%) 閾値 = **%.4f**。" % maxT["12セル同時"])
gap5 = [c for c in FAM if c["lane"] == "M5" and c["x"].startswith("gap") and c["y"] == "hold"][0]
gap15 = [c for c in FAM if c["lane"] == "M15" and c["x"].startswith("gap") and c["y"] == "hold"][0]
say("- **M5 `gap`→`hold`**: |ρ|=%.4f vs 12 セル閾値 %.4f ⇒ **%s**" %
    (abs(gap5["rho"]), maxT["12セル同時"], "通過" if abs(gap5["rho"]) > maxT["12セル同時"] else "**不通過 ⇒ BROKEN**"))
say("- **M15 `gap`→`hold`**: |ρ|=%.4f vs 12 セル閾値 %.4f ⇒ **%s**" %
    (abs(gap15["rho"]), maxT["12セル同時"], "通過" if abs(gap15["rho"]) > maxT["12セル同時"] else "**不通過**"))
say("")
RES["cells"] = FAM; RES["maxT"] = maxT

# ================= RF3b: 「2 車線で再現」は独立な再現か =================
say("## RF3b — ★事前固定の外（反証中に必要になった）: 「M15 は独立車線 OOS」は本当か")
say("")
say("c137 は `gap` を **2 車線で同方向**だから候補に残した。両車線は**同じ金・同じ時間帯・同じ検出器系**である。")
say("")
r5, b5, D5 = LANEDATA["M5"]; r15, b15, D15 = LANEDATA["M15"]
d5c = {d: len(v) for d, v in b5.items()}; d15c = {d: len(v) for d, v in b15.items()}
common = sorted(set(d5c) & set(d15c))
cc = spearman(np.array([d5c[d] for d in common], float), np.array([d15c[d] for d in common], float))
# 日次平均 hold / gap
def daymean(D, key):
    out = {}
    for d in set(D["DAY"].tolist()):
        s = (D["DAY"] == d) & np.isfinite(D[key])
        if s.sum():
            out[d] = float(np.mean(D[key][s]))
    return out
h5, h15 = daymean(D5, "HOLD"), daymean(D15, "HOLD")
g5d, g15d = daymean(D5, "GAP"), daymean(D15, "GAP")
ch = sorted(set(h5) & set(h15)); cg = sorted(set(g5d) & set(g15d))
rho_h = spearman(np.array([h5[d] for d in ch]), np.array([h15[d] for d in ch]))
rho_g = spearman(np.array([g5d[d] for d in cg]), np.array([g15d[d] for d in cg]))
# 時間的同時性: 各 M15 建玉の break に最も近い M5 検出までの秒
bt5 = np.array(sorted(bt for v in b5.values() for bt, _ in v), float)
near = []
for r in r15:
    k = np.searchsorted(bt5, r["bt"])
    cand = [abs(r["bt"] - bt5[j]) for j in (k - 1, k) if 0 <= j < len(bt5)]
    near.append(min(cand) if cand else np.nan)
near = np.array(near, float)
say("| 独立性の指標 | 値 |")
say("|---|---|")
say("| 共通日数 | %d 日（M5 %d 日 / M15 %d 日） |" % (len(common), len(d5c), len(d15c)))
say("| 日次**検出本数**の順位相関 M5↔M15 | **%+.4f** |" % cc)
say("| 日次**平均 hold** の順位相関 M5↔M15（共通 %d 日） | **%+.4f** |" % (len(ch), rho_h))
say("| 日次**平均 gap** の順位相関 M5↔M15（共通 %d 日） | **%+.4f** |" % (len(cg), rho_g))
say("| M15 建玉の break に最も近い M5 検出までの秒（中央値） | **%.0f 秒** |" % np.nanmedian(near))
say("| 同 15 分以内 / 1 時間以内 の割合 | **%.1f%% / %.1f%%** |"
    % (100 * np.nanmean(near <= 900), 100 * np.nanmean(near <= 3600)))
say("")
RES["lane_dependence"] = dict(n_common_days=len(common), rho_daily_count=cc,
                              rho_daily_hold=rho_h, rho_daily_gap=rho_g,
                              near_median_sec=float(np.nanmedian(near)),
                              frac_15m=float(np.nanmean(near <= 900)),
                              frac_1h=float(np.nanmean(near <= 3600)))

# ================= RF6 プラセボ & 選別規則の校正 =================
say("## RF6 — プラセボと「在/外 同符号」という選別規則の校正")
say("")
say("### (a) プラセボ被説明変数 `mae_R`（日次テンポ説が何も予測しない量）")
say("")
say("| 車線 | 状態量 | n | ρ(·, `mae_R`) | N1 90% 帯 | 判定 |")
say("|---|---|---|---|---|---|")
pl = {}
for c in CELLS:
    if c["y"] != "mae_R(プラセボ)":
        continue
    d = DRAW[(c["lane"], c["x"], c["y"])]
    lo, md, hi = pct(d)
    fire = c["rho"] < lo or c["rho"] > hi
    pl["%s|%s" % (c["lane"], c["x"])] = dict(rho=c["rho"], lo=lo, hi=hi, fire=bool(fire), n=c["n"])
    say("| %s | %s | %d | %+.4f | [%+.4f, %+.4f] | %s |"
        % (c["lane"], c["x"], c["n"], c["rho"], lo, hi, "**発火**" if fire else "沈黙"))
RES["placebo_mae"] = pl
say("")
say("### (b) 「在/外で符号一致」は選別規則としてどれだけ絞るか（ランダム日分割 %d 本）" % NSPLIT)
say("")
say("| 車線 | 対象 | 実データでの符号一致率 | **帰無（y をビン内シャッフル）での一致率** |")
say("|---|---|---|---|")
rng = np.random.default_rng(SEED + 99)
split_res = {}
for lname, _ in LANES:
    rows, byday, D = LANEDATA[lname]
    X, Y, DAY, CLK = D["GAP"], D["HOLD"], D["DAY"], D["CLK"]
    m = np.isfinite(X) & np.isfinite(Y)
    days = sorted(set(DAY[m].tolist()))
    b = clockbins(CLK, 8)
    base = np.isfinite(Y)
    gs = [np.where(base & (b == bb))[0] for bb in np.unique(b)]
    def agree(Yv):
        pick = rng.permutation(len(days)); half = set(np.array(days)[pick[:len(days) // 2]].tolist())
        a = np.array([d in half for d in DAY]) & m
        bm = (~np.array([d in half for d in DAY])) & m
        if a.sum() < 30 or bm.sum() < 30:
            return None
        r1, r2 = spearman(X[a], Yv[a]), spearman(X[bm], Yv[bm])
        return (r1 > 0) == (r2 > 0)
    real = [agree(Y) for _ in range(NSPLIT)]
    real = [v for v in real if v is not None]
    nullv = []
    for _ in range(NSPLIT):
        YY = Y.copy()
        for idx in gs:
            if len(idx) >= 2:
                YY[idx] = Y[rng.permutation(idx)]
        v = agree(YY)
        if v is not None:
            nullv.append(v)
    split_res[lname] = dict(real=float(np.mean(real)), null=float(np.mean(nullv)), n=len(real))
    say("| %s | `gap`→`hold` | **%.3f** | **%.3f** |" % (lname, np.mean(real), np.mean(nullv)))
RES["split_agree"] = split_res
say("")
RES["elapsed_sec"] = round(time.time() - T0, 1)
say("---")
say("実行 %.1f 秒 ・ seed %d ・ 読取のみ ・ 発注ゼロ ・ MT5 非接続" % (RES["elapsed_sec"], SEED))
with open(os.path.join(DATA, "rf137c_multiplicity.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf137c_multiplicity.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf137c_multiplicity.md / .json")
