# -*- coding: utf-8 -*-
"""
[c136] 2026-12-23 cycle136 — H170: 自分の取引記録は取引単位で交換可能か（日次共通因子と実効標本数）
事前固定: data/c136_prereg.md（コードを書く前に保存済み）。
台帳のみ・新規 scan ゼロ・MT5 非接続・R は自分の記録のみ・発注ゼロ・本番ファイル無改変（読取のみ）。
出力: data/c136_icc.md / data/c136_icc.json
"""
import os, sys, json, time, datetime
import numpy as np

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
LIVE = os.path.dirname(ROOT)   # .../discretionary/live
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

RES = {}
SEED = 20261223
B_A, B_C = 2000, 500
LANES = {"m5": "setup_ledger.jsonl", "m15": "setup_ledger_15m.jsonl",
         "tf": "tf_ledger.jsonl", "pin": "pinbar_ledger.jsonl"}


# ---------------- 読込（事前固定 §2 の規約どおり） ----------------
def load_lane(fn):
    """target ごとに logged_at 最終の closed 行で 1 本に畳む。chase 配下は使わない。"""
    best = {}
    with open(os.path.join(LIVE, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("kind") != "update":
                continue
            if d.get("R") is None or not d.get("exit_reason"):
                continue
            tid = d.get("target")
            if tid is None:
                continue
            la = d.get("logged_at") or ""
            if tid not in best or la >= best[tid][0]:
                best[tid] = (la, d)
    rows = []
    for tid, (la, d) in best.items():
        et = d.get("exit_time")
        if not isinstance(et, (int, float)):
            continue
        rows.append(dict(
            id=tid, R=float(d["R"]),
            mfe=(float(d["mfe_R"]) if isinstance(d.get("mfe_R"), (int, float)) else np.nan),
            mae=(float(d["mae_R"]) if isinstance(d.get("mae_R"), (int, float)) else np.nan),
            hold=(float(d["hold_bars"]) if isinstance(d.get("hold_bars"), (int, float)) else np.nan),
            side=(d.get("side") or d.get("dir") or "?"),
            exit_reason=d.get("exit_reason"),
            exit_time=int(et),
            day=datetime.datetime.fromtimestamp(int(et), datetime.timezone.utc).strftime("%Y-%m-%d"),
        ))
    rows.sort(key=lambda r: r["exit_time"])
    return rows


# ---------------- ICC（事前固定 §3 の式をそのまま） ----------------
def icc(y, g):
    """1 元配置変量効果 ICC。y=値, g=整数クラスタ id（0..k-1）。n_i=1 の日も残す。"""
    y = np.asarray(y, float); g = np.asarray(g, int)
    k = g.max() + 1; N = len(y)
    if k < 2 or N <= k:
        return np.nan, np.nan, np.nan
    n = np.bincount(g, minlength=k).astype(float)
    s = np.bincount(g, weights=y, minlength=k)
    mi = s / n
    gm = y.mean()
    MSB = float((n * (mi - gm) ** 2).sum() / (k - 1))
    MSW = float(((y - mi[g]) ** 2).sum() / (N - k))
    m0 = float((N - (n ** 2).sum() / N) / (k - 1))
    den = MSB + (m0 - 1.0) * MSW
    val = np.nan if den == 0 else (MSB - MSW) / den
    return val, m0, MSW


def n_eff(N, m0, ic):
    if not np.isfinite(ic):
        return np.nan
    return N / (1.0 + (m0 - 1.0) * ic)


# 固定整数 seed のみ（hash() 由来 seed は禁止＝ rf133 衛生指摘・方法論）
SEED_TAG = {"在_R": 1, "在_mfe": 2, "在_mae": 3, "在_hold": 4,
            "外_R": 5, "外_mfe": 6, "外_mae": 7, "外_hold": 8,
            "全_R": 9, "全_mfe": 10, "全_mae": 11, "全_hold": 12,
            "R": 21, "mfe": 22, "mae": 23, "hold": 24}


def perm_sizes(y, g, B, rng):
    """日サイズ n_i を保つ ⇒ y を全体シャッフルして同じ g に割り当てる。"""
    out = np.empty(B)
    for b in range(B):
        out[b] = icc(rng.permutation(y), g)[0]
    return out


def perm_local(y, g, dayidx, B, rng, half=5):
    """C-C: ±half 日の窓内でのみ再配置（日サイズ保持）。
    実装: 各クラスタ位置 i について、|d_i - d_j| <= half を満たす j の集合内で値を交換する
    ランダム近傍スワップを十分回数行う（サイズは g が固定なので自動的に保持）。"""
    out = np.empty(B)
    N = len(y)
    order = np.argsort(dayidx, kind="stable")
    dpos = dayidx[order]
    for b in range(B):
        yy = y[order].copy()
        # 近傍内ランダムスワップ: 各要素について窓内の相手と 1 回交換（N 回）
        for _ in range(N):
            i = rng.integers(N)
            lo = np.searchsorted(dpos, dpos[i] - half, side="left")
            hi = np.searchsorted(dpos, dpos[i] + half, side="right")
            if hi - lo < 2:
                continue
            j = lo + rng.integers(hi - lo)
            yy[i], yy[j] = yy[j], yy[i]
        inv = np.empty(N, int); inv[order] = np.arange(N)
        out[b] = icc(yy[inv], g)[0]
    return out


def cell(rows, metric):
    v = np.array([r[metric] for r in rows], float)
    ok = np.isfinite(v)
    days = np.array([r["day"] for r in rows])[ok]
    u, g = np.unique(days, return_inverse=True)
    return v[ok], g, u


def detrend_day(y, g, k, half=10):
    """C-B: 日平均の中心化移動中央値（±half 日・稼働日ベース）を各取引から引く。"""
    n = np.bincount(g, minlength=k).astype(float)
    s = np.bincount(g, weights=y, minlength=k)
    mi = s / np.maximum(n, 1)
    sm = np.empty(k)
    for i in range(k):
        lo, hi = max(0, i - half), min(k, i + half + 1)
        sm[i] = np.median(mi[lo:hi])
    return y - sm[g]


# ---------------- 実行 ----------------
say("# [c136] H170 — 自分の取引記録は取引単位で交換可能か（日次共通因子と実効標本数）")
say("")
say("事前固定: `data/c136_prereg.md`（コードを書く前に保存）。**台帳のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・読取のみ。**")
say("")

LD = {k: load_lane(v) for k, v in LANES.items()}
rng = np.random.default_rng(SEED)

# ---- §7 走る前に印字する検算量 ----
say("## §7 検算（事前固定どおり・結果ではない）")
say("")
say("| 車線 | 決着本 N | 稼働日 k | m0 | max n_i | 期間(UTC) | 欠損 mfe/mae/hold |")
say("|---|---|---|---|---|---|---|")
pre = {}
for lane, rows in LD.items():
    if not rows:
        continue
    y, g, u = cell(rows, "R")
    ic, m0, _ = icc(y, g)
    nmiss = [sum(1 for r in rows if not np.isfinite(r[m])) for m in ("mfe", "mae", "hold")]
    mx = int(np.bincount(g).max())
    say(f"| {lane} | {len(y)} | {len(u)} | {m0:.3f} | {mx} | {u[0]}..{u[-1]} | {nmiss[0]}/{nmiss[1]}/{nmiss[2]} |")
    pre[lane] = dict(N=int(len(y)), k=int(len(u)), m0=round(m0, 4), max_ni=mx,
                     first=u[0], last=u[-1], miss=nmiss)
    assert 1.0 <= m0 <= mx + 1e-9, f"m0 out of range for {lane}: {m0}"
RES["precheck"] = pre
say("")
say("※ `m0` は全車線で `1 <= m0 <= max n_i` を満たした（assert 通過）＝ 実装バグではない。")
say("")

# ---- 在/外の境界（事前固定 §2） ----
SPLIT = {"m5": 40, "m15": 24}


def split_cells(rows, nIS):
    days = sorted({r["day"] for r in rows})
    isd = set(days[:nIS]); osd = set(days[nIS:])
    return ([r for r in rows if r["day"] in isd], [r for r in rows if r["day"] in osd],
            days[nIS - 1], days[nIS])


# ---- P1/P2/P3: M5 車線 ----
say("## P1 / P2 / P3 — M5 車線の ICC（metric 別・在/外）")
say("")
m5 = LD["m5"]
IS, OS, b1, b2 = split_cells(m5, SPLIT["m5"])
say(f"在 = 稼働日 1..40（..{b1}）・外 = 41..79（{b2}..）。在 {len(IS)} 本 / 外 {len(OS)} 本。")
say("")
say("| cell | metric | n | k | m0 | **ICC** | プラセボ中央値 | プラセボ 95% | 帯の外 | n_eff / N |")
say("|---|---|---|---|---|---|---|---|---|---|")
M5R = {}
for cname, rows in (("在", IS), ("外", OS), ("全", m5)):
    for metric in ("R", "mfe", "mae", "hold"):
        y, g, u = cell(rows, metric)
        ic, m0, _ = icc(y, g)
        pl = perm_sizes(y, g, B_A, np.random.default_rng(SEED + SEED_TAG[f"{cname}_{metric}"]))
        p50, p95 = float(np.nanmedian(pl)), float(np.nanpercentile(pl, 95))
        ne = n_eff(len(y), m0, ic)
        out = "**yes**" if ic > p95 else "no"
        say(f"| {cname} | `{metric}` | {len(y)} | {len(u)} | {m0:.2f} | **{ic:+.4f}** | {p50:+.4f} | {p95:+.4f} | {out} | {ne/len(y):.3f} |")
        M5R[f"{cname}_{metric}"] = dict(n=int(len(y)), k=int(len(u)), m0=round(m0, 4),
                                        icc=round(float(ic), 6), pl50=round(p50, 6),
                                        pl95=round(p95, 6), beats=bool(ic > p95),
                                        n_eff=round(float(ne), 2), n_eff_frac=round(float(ne/len(y)), 4))
RES["m5_icc"] = M5R
say("")

# 判定
p1 = M5R["在_R"]["beats"]
p2 = M5R["外_R"]["beats"] and (np.sign(M5R["外_R"]["icc"]) == np.sign(M5R["在_R"]["icc"]))
p3 = all(M5R[f"{c}_{m}"]["icc"] > M5R[f"{c}_R"]["icc"] for c in ("在", "外") for m in ("mfe", "hold"))
p4 = M5R["全_R"]["n_eff_frac"] <= 0.80
say(f"**P1** (在・R がプラセボ 95% 超) = **{'HIT' if p1 else 'MISS'}**  ／  "
    f"**P2** (外・同符号かつ 95% 超) = **{'HIT' if p2 else 'MISS'}**")
say(f"**P3** (mfe・hold がともに R を在外両方で上回る) = **{'HIT' if p3 else 'MISS'}**  ／  "
    f"**P4** (全期間 n_eff ≤ 0.80N) = **{'HIT' if p4 else 'MISS'}** "
    f"（n_eff/N = {M5R['全_R']['n_eff_frac']:.3f}）")
say("")

# ---- 順位変換版（事前固定 §6-4・併記のみ） ----
say("### 併記（判定に使わない）— 順位変換版 ICC（裾支配のチェック・事前固定 §6-4）")
say("")
say("| cell | metric | ICC(生) | ICC(順位) |")
say("|---|---|---|---|")
RK = {}
for cname, rows in (("在", IS), ("外", OS), ("全", m5)):
    for metric in ("R", "mfe", "hold"):
        y, g, u = cell(rows, metric)
        r = np.argsort(np.argsort(y)).astype(float)
        a = icc(y, g)[0]; b = icc(r, g)[0]
        say(f"| {cname} | `{metric}` | {a:+.4f} | {b:+.4f} |")
        RK[f"{cname}_{metric}"] = dict(raw=round(float(a), 6), rank=round(float(b), 6))
RES["m5_rank"] = RK
say("")

# ---- C-B / C-C ----
say("## C-B / C-C — 日次因子か、1 日より遅いドリフトか（反証・補遺 C）")
say("")
say("| metric | ICC(観測・全) | C-B トレンド除去後 | C-C 局所±5日 中央値 | C-C 95% | 読み |")
say("|---|---|---|---|---|---|")
CBC = {}
for metric in ("R", "mfe", "hold"):
    y, g, u = cell(m5, metric)
    k = len(u)
    ic = icc(y, g)[0]
    yb = detrend_day(y, g, k, half=10)
    icb = icc(yb, g)[0]
    dayidx = g.copy()
    pl = perm_local(y, g, dayidx, B_C, np.random.default_rng(SEED + 1700 + SEED_TAG[metric]), half=5)
    c50, c95 = float(np.nanmedian(pl)), float(np.nanpercentile(pl, 95))
    if ic > c95:
        read = "**その日に固有**"
    elif abs(ic - c50) < 0.25 * max(abs(ic), 1e-9) or ic <= c95:
        read = "1 日超スケール/判定不能"
    else:
        read = "?"
    say(f"| `{metric}` | {ic:+.4f} | {icb:+.4f} | {c50:+.4f} | {c95:+.4f} | {read} |")
    CBC[metric] = dict(icc=round(float(ic), 6), icc_detrend=round(float(icb), 6),
                       local50=round(c50, 6), local95=round(c95, 6), beats_local=bool(ic > c95))
RES["CB_CC"] = CBC
say("")

# ---- C-D 方向ベータ ----
say("## C-D — 本命の対立仮説「日次因子＝その日の金の方向」（反証・補遺 C）")
say("")
sides = sorted({r["side"] for r in m5})
say(f"side のラベル実測 = {sides}")
bykey = {}
for r in m5:
    bykey.setdefault((r["day"], r["side"]), []).append(r["R"])
days_both = sorted({d for (d, s) in bykey} )
pairs = []
for d in days_both:
    ks = [s for s in sides if (d, s) in bykey]
    if len(ks) == 2:
        pairs.append((np.mean(bykey[(d, ks[0])]), np.mean(bykey[(d, ks[1])]), ks))
if pairs:
    a = np.array([p[0] for p in pairs]); b = np.array([p[1] for p in pairs])
    rr = float(np.corrcoef(a, b)[0, 1])
    rs = float(np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1])
    se = 1.0 / np.sqrt(max(len(pairs) - 3, 1))
    say("")
    say(f"両側が建った日 = **{len(pairs)} 日** / 79。`corr(R̄_side1, R̄_side2)` = **{rr:+.4f}**"
        f"（Spearman {rs:+.4f}・SE(z) ≈ {se:.3f} ⇒ MDE|r| ≈ {1.645*se:.2f}）")
    RES["CD_dir"] = dict(n_days=len(pairs), pearson=round(rr, 6), spearman=round(rs, 6),
                         mde=round(float(1.645 * se), 4))
say("")
say("| side | n | k | ICC(R) | n_eff/N |")
say("|---|---|---|---|---|")
SD = {}
for s in sides:
    rows = [r for r in m5 if r["side"] == s]
    if len(rows) < 30:
        continue
    y, g, u = cell(rows, "R")
    ic, m0, _ = icc(y, g)
    ne = n_eff(len(y), m0, ic)
    say(f"| {s} | {len(y)} | {len(u)} | {ic:+.4f} | {ne/len(y):.3f} |")
    SD[s] = dict(n=int(len(y)), k=int(len(u)), icc=round(float(ic), 6),
                 n_eff_frac=round(float(ne / len(y)), 4))
RES["CD_side_icc"] = SD
say("")

# ---- P5 レーン横断 ----
say("## P5 — レーン横断の日次共通因子（検出力は事前固定どおり弱い）")
say("")


def daymean(rows):
    d = {}
    for r in rows:
        d.setdefault(r["day"], []).append(r["R"])
    return {k: float(np.mean(v)) for k, v in d.items()}, {k: len(v) for k, v in d.items()}


DM = {k: daymean(v)[0] for k, v in LD.items() if v}
say("| ペア | 共通日 | corr(日平均 R) | Spearman | シャッフル 90% 帯 | 帯の外 | MDE\\|r\\| |")
say("|---|---|---|---|---|---|---|")
CR = {}
keys = ["m5", "m15", "tf", "pin"]
for i in range(len(keys)):
    for j in range(i + 1, len(keys)):
        A, B = DM.get(keys[i], {}), DM.get(keys[j], {})
        com = sorted(set(A) & set(B))
        if len(com) < 8:
            continue
        a = np.array([A[d] for d in com]); b = np.array([B[d] for d in com])
        rr = float(np.corrcoef(a, b)[0, 1])
        rs = float(np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1])
        r2 = np.random.default_rng(SEED + 101 + i * 10 + j)
        nul = np.array([np.corrcoef(a, r2.permutation(b))[0, 1] for _ in range(2000)])
        lo, hi = float(np.percentile(nul, 5)), float(np.percentile(nul, 95))
        se = 1.0 / np.sqrt(max(len(com) - 3, 1))
        out = "**yes**" if (rr < lo or rr > hi) else "no"
        say(f"| {keys[i]}~{keys[j]} | {len(com)} | **{rr:+.4f}** | {rs:+.4f} | [{lo:+.3f}, {hi:+.3f}] | {out} | {1.645*se:.2f} |")
        CR[f"{keys[i]}~{keys[j]}"] = dict(n_days=len(com), pearson=round(rr, 6), spearman=round(rs, 6),
                                          lo=round(lo, 6), hi=round(hi, 6), outside=bool(out.startswith("**")),
                                          mde=round(float(1.645 * se), 4))
RES["P5_cross"] = CR
p5 = CR.get("m5~m15", {}).get("outside", False)
say("")
say(f"**P5** (m5~m15 が日シャッフル 90% 帯の外) = **{'HIT' if p5 else 'MISS'}**")
say("")

# ---- M15 車線（第 2 セル） ----
say("## 第 2 セル — M15 車線（`hold` は M15 足単位なので R / mfe のみ）")
say("")
m15 = LD["m15"]
IS2, OS2, c1, c2 = split_cells(m15, SPLIT["m15"])
say("| cell | metric | n | k | ICC | プラセボ 95% | 帯の外 | n_eff/N |")
say("|---|---|---|---|---|---|---|---|")
M15R = {}
for cname, rows in (("在", IS2), ("外", OS2), ("全", m15)):
    for metric in ("R", "mfe"):
        y, g, u = cell(rows, metric)
        ic, m0, _ = icc(y, g)
        pl = perm_sizes(y, g, B_A, np.random.default_rng(SEED + 3100 + SEED_TAG[f"{cname}_{metric}"]))
        p95 = float(np.nanpercentile(pl, 95))
        ne = n_eff(len(y), m0, ic)
        say(f"| {cname} | `{metric}` | {len(y)} | {len(u)} | **{ic:+.4f}** | {p95:+.4f} | "
            f"{'**yes**' if ic > p95 else 'no'} | {ne/len(y):.3f} |")
        M15R[f"{cname}_{metric}"] = dict(n=int(len(y)), icc=round(float(ic), 6), pl95=round(p95, 6),
                                         beats=bool(ic > p95), n_eff_frac=round(float(ne / len(y)), 4))
RES["m15_icc"] = M15R
say("")

RES["verdict"] = dict(P1=bool(p1), P2=bool(p2), P3=bool(p3), P4=bool(p4), P5=bool(p5),
                      hits=int(p1) + int(p2) + int(p3) + int(p4) + int(p5))
say(f"## 事前固定 5 判定の集計 = **HIT {RES['verdict']['hits']}/5**"
    f"（P1 {'H' if p1 else 'M'} / P2 {'H' if p2 else 'M'} / P3 {'H' if p3 else 'M'} / "
    f"P4 {'H' if p4 else 'M'} / P5 {'H' if p5 else 'M'}）")
say("")
say(f"---\n経過 {time.time()-T0:.1f}s ／ 発注ゼロ・MT5 非接続・新規 scan ゼロ・台帳読取のみ・本番ファイル無改変。")

open(os.path.join(DATA, "c136_icc.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(RES, open(os.path.join(DATA, "c136_icc.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"\n[written] data/c136_icc.md / .json", flush=True)
