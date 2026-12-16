# -*- coding: utf-8 -*-
"""
[cycle115 研究レーン・純探索／市場横断] 2026-12-16
閉場（非取引時間）の分散収縮は金に固有か、市場一般か。そして閉場中に溜まる分散は「公共的」か。
事前固定 = data/c115_prereg.md（本スクリプトを書く前に保存済み）。
既存キャッシュのみ: data/macro/{XAU_m5_ohlc,US500_m5_close,US100_m5_close}.npz
新規 scan なし・MT5 非接続・外部通信なし・発注なし。R 不使用（補遺 D2）。
出力: data/c115a_closure_crossasset_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c115a_closure_crossasset_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}

say(f"# [cycle115a] 閉場の分散収縮は市場一般か／閉場の分散は公共的か — {time.strftime('%Y-%m-%d %H:%M')}")
say("事前固定: `data/c115_prereg.md`（実行前に保存）。使用データ = 既存キャッシュの読みのみ。")

FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
ASSETS = ["XAU", "US500", "US100"]
WIN = {"IS": (dt.datetime(2014,1,1,tzinfo=dt.timezone.utc).timestamp(),
              dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp()),
       "OOS": (dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp(),
               dt.datetime(2026,6,10,tzinfo=dt.timezone.utc).timestamp())}

D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    wd = ((ts // 86400) + 3) % 7
    # (S2) 曜日変換の assert（供.C 350）
    for k in (0, len(ts)//3, len(ts)//2, len(ts)-1):
        assert dt.datetime.fromtimestamp(int(ts[k]), dt.timezone.utc).weekday() == int(wd[k]), f"weekday broken {a}"
    D[a] = dict(ts=ts, cl=cl, wd=wd, n=len(ts))
    say(f"- `{f}`: {len(ts):,} 本 / "
        f"{dt.datetime.fromtimestamp(int(ts[0]),dt.timezone.utc):%Y-%m-%d}〜"
        f"{dt.datetime.fromtimestamp(int(ts[-1]),dt.timezone.utc):%Y-%m-%d}・曜日 assert PASS")
say(f"- 窓: IS 2014-01-01〜2019-12-31 / OOS 2020-01-01〜2026-06-09（3 資産共通・US500 キャッシュ終端に合わせた）")

# ---------------- (S5) 年ごとの被覆 ----------------
say("\n## (S5) 年ごとの被覆（足数 / 全年中央値）— ρ を見る前に印字")
say("| 資産 | " + " | ".join(str(y) for y in range(2014, 2027)) + " |")
say("|---|" + "---|" * 13)
COV = {}
for a in ASSETS:
    ts = D[a]["ts"]
    yrs = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in ts[::144]])
    cnt = collections.Counter(yrs.tolist())
    full = [cnt.get(y, 0) for y in range(2014, 2026)]
    med = float(np.median([c for c in full if c > 0]))
    COV[a] = {y: (cnt.get(y, 0) / med) for y in range(2014, 2027)}
    say(f"| {a} | " + " | ".join(f"{COV[a][y]:.2f}" for y in range(2014, 2027)) + " |")
flagged = {a: [y for y in range(2014, 2026) if COV[a][y] < 0.80] for a in ASSETS}
say(f"\n- **被覆 80% 未満の flag 年**: " + " / ".join(f"{a}: {flagged[a]}" for a in ASSETS)
    + "（2026 は半年なので判定対象外）")
R["coverage"] = {a: {str(y): round(v, 3) for y, v in COV[a].items()} for a in ASSETS}
R["flagged_years"] = flagged

# ---------------- 閉場区間の同定 ----------------
def closures(a):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    chg = np.flatnonzero(np.diff(cl) != 0.0)
    run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
    sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
    ridx = np.unique(np.searchsorted(run_s, sat12, side="right") - 1)
    ridx = ridx[run_e[ridx] + 1 < n]
    i_f = run_s[ridx]; i_o = run_e[ridx] + 1
    satday = ts[i_f] // 86400                       # 識別子は後で土曜日付に直す
    # 土曜 12:00 を含む run の種になった土曜の日付（週末の ID）
    sid = np.searchsorted(run_s, sat12, side="right") - 1
    m = {}
    for s_, sat_ in zip(sid, sat12):
        m.setdefault(s_, ts[sat_] // 86400)
    wid = np.array([m[r] for r in ridx], dtype=np.int64)
    # カレンダー版 P_o（対照・(S3)）: 日曜 23:00 UTC 以降の最初の足
    sun23 = (wid + 1) * 86400 + 23 * 3600
    j = np.searchsorted(ts, sun23, side="left"); j = np.minimum(j, n - 1)
    return dict(wid=wid, P_f=cl[i_f], P_o=cl[i_o], P_o_cal=cl[j],
                ts_f=ts[i_f], ts_o=ts[i_o], H=(ts[i_o] - ts[i_f]) / 3600.0,
                h_open=(ts[i_o] % 86400) // 3600)

CL = {a: closures(a) for a in ASSETS}

say("\n## (S1) 検出器の健全性（カレンダー上の土曜数との突合）— ρ を見る前に印字")
say("| 資産 | 窓 | 検出週末 n | 暦の土曜数 | 比 | 判定 | r_w==0 率 (S6) | 再開足 UTC 時 最頻 |")
say("|---|---|---|---|---|---|---|---|")
S1 = {}
for a in ASSETS:
    c = CL[a]
    for w, (t0_, t1_) in WIN.items():
        sel = (c["ts_f"] >= t0_) & (c["ts_f"] < t1_)
        nn = int(sel.sum())
        # 暦の土曜数
        d0 = int(t0_ // 86400); d1 = int(t1_ // 86400)
        days = np.arange(d0, d1); nsat = int((((days + 3) % 7) == 5).sum())
        ratio = nn / nsat if nsat else 0.0
        ok = 0.95 <= ratio <= 1.05
        rw = np.log(c["P_o"][sel] / c["P_f"][sel])
        z0 = float(np.mean(rw == 0.0))
        hq = collections.Counter(c["h_open"][sel].tolist()).most_common(2)
        say(f"| {a} | {w} | {nn} | {nsat} | {ratio:.3f} | {'OK' if ok else '**BROKEN**'} | "
            f"{z0:.3f} | {hq} |")
        S1[(a, w)] = dict(n=nn, nsat=nsat, ratio=ratio, ok=ok, zero_rate=z0, sel=sel)
R["S1"] = {f"{a}|{w}": {k: (v if not isinstance(v, np.ndarray) else None)
                        for k, v in S1[(a, w)].items() if k != "sel"} for a in ASSETS for w in WIN}

# ---------------- 平日 1 時間分散 ----------------
def sigma2_1h(a, t0_, t1_, drop_flat=False):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    cs_we = np.concatenate(([0], np.cumsum(wd >= 5)))
    i = np.arange(0, n - 12, 12)
    i = i[(ts[i] >= t0_) & (ts[i] < t1_)]
    good = (ts[i + 12] - ts[i] == 3600) & ((cs_we[i + 12] - cs_we[i]) == 0)
    i = i[good]
    r = np.log(cl[i + 12] / cl[i])
    if drop_flat:
        keep = np.array([not np.all(cl[k:k+13] == cl[k]) for k in i])
        r = r[keep]
    return float(np.var(r, ddof=1)), len(r)

# ---------------- 対照窓（同じ暦長・平日のみ・非重複） ----------------
def control_windows(a, t0_, t1_, Lbars):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    cs_we = np.concatenate(([0], np.cumsum(wd >= 5)))
    i = np.arange(0, n - Lbars - 1)
    i = i[(ts[i] >= t0_) & (ts[i] < t1_) & (wd[i] <= 3)]
    ok = (ts[i + Lbars] - ts[i] == Lbars * 300) & ((cs_we[i + Lbars] - cs_we[i]) == 0)
    i = i[ok]
    out = []; last = -10**9
    for k in i:
        if k >= last + Lbars:
            out.append(k); last = k
    idx = np.array(out, dtype=np.int64)
    return idx, np.log(cl[idx + Lbars] / cl[idx])

def exkurt(x):
    x = np.asarray(x, float); m = x.mean(); s = x.std(ddof=0)
    return float(np.mean((x - m) ** 4) / s ** 4 - 3.0) if s > 0 else float("nan")

# ---------------- P1 / P2 / (S3) / (S4) ----------------
say("\n## P1・ρ（閉場分散 / 暦時間どおりの期待分散）")
say("| 資産 | 窓 | n | median H (h) | Var(r_w) | σ²_1h | **ρ** | 取引時間換算 (h) | 版(ii) ρ | (S3) run/cal 比 |")
say("|---|---|---|---|---|---|---|---|---|---|")
RHO = {}
for a in ASSETS:
    c = CL[a]
    for w, (t0_, t1_) in WIN.items():
        sel = S1[(a, w)]["sel"]
        rw = np.log(c["P_o"][sel] / c["P_f"][sel])
        rw_cal = np.log(c["P_o_cal"][sel] / c["P_f"][sel])
        Hm = float(np.median(c["H"][sel]))
        s2, ns = sigma2_1h(a, t0_, t1_, False)
        s2b, _ = sigma2_1h(a, t0_, t1_, True)
        v = float(np.var(rw, ddof=1)); vcal = float(np.var(rw_cal, ddof=1))
        rho = v / (s2 * Hm); rho2 = v / (s2b * Hm)
        s3 = max(v, vcal) / min(v, vcal)
        RHO[(a, w)] = dict(rho=rho, rho_ii=rho2, var=v, s2=s2, H=Hm, n=int(sel.sum()),
                           s3=s3, n1h=ns, rw=rw)
        say(f"| {a} | {w} | {int(sel.sum())} | {Hm:.2f} | {v:.3e} | {s2:.3e} | **{rho:.4f}** | "
            f"{rho*Hm:.2f} | {rho2:.4f} | {s3:.3f}{' **≥1.30 ⇒ INCONCLUSIVE**' if s3>=1.30 else ''} |")
R["rho"] = {f"{a}|{w}": {k: round(v, 6) for k, v in RHO[(a, w)].items() if k != "rw"}
            for a in ASSETS for w in WIN}

p1_cells = [(a, w) for a in ("US500", "US100") for w in WIN]
p1 = all(RHO[c]["rho"] < 0.5 for c in p1_cells)
say(f"\n- **P1（US500/US100 の 4 セルすべてで ρ < 0.5）= {'HIT' if p1 else 'MISS'}**"
    f"（値 { {f'{a}|{w}': round(RHO[(a,w)]['rho'],4) for a,w in p1_cells} }）")
f1 = [f"{a}|{w}" for a in ASSETS for w in WIN if RHO[(a, w)]["rho"] > 1.0]
say(f"- 反証条項 (F1)（ρ > 1.0）: {'**発火** ' + str(f1) if f1 else '不発（全セル ρ < 1）'}")

A = {w: max(RHO[(a, w)]["rho"] for a in ASSETS) / min(RHO[(a, w)]["rho"] for a in ASSETS) for w in WIN}
T = {a: max(RHO[(a, "IS")]["rho"], RHO[(a, "OOS")]["rho"]) / min(RHO[(a, "IS")]["rho"], RHO[(a, "OOS")]["rho"])
     for a in ASSETS}
Amed = float(np.median(list(A.values()))); Tmed = float(np.median(list(T.values())))
p2 = Amed < Tmed
say(f"\n- **P2（資産間スプレッド < 時代スプレッド）**: A = { {w: round(v,2) for w,v in A.items()} } "
    f"中央値 **{Amed:.2f}×** / T = { {a: round(v,2) for a,v in T.items()} } 中央値 **{Tmed:.2f}×** "
    f"⇒ **{'HIT' if p2 else 'MISS'}**")
s4 = [a for a in ASSETS if T[a] >= 2.0]
say(f"- **(S4)**（時代比 ≥ 2× ⇒ 単一 ρ を引用しない）: {s4 if s4 else 'なし'}")
R["P1"] = bool(p1); R["P2"] = bool(p2); R["A"] = {w: round(v,3) for w,v in A.items()}
R["T"] = {a: round(v,3) for a,v in T.items()}; R["F1"] = f1; R["S4_fired"] = s4

# 年次 ρ（(S4) 対応・rf113 §1-3）
say("\n### 年次 ρ（2 点要約が隠すもの・rf113 §1-3）")
say("| 資産 | " + " | ".join(str(y) for y in range(2014, 2027)) + " | max/min |")
say("|---|" + "---|" * 14)
YR = {}
for a in ASSETS:
    c = CL[a]; row = []
    for y in range(2014, 2027):
        ta = dt.datetime(y,1,1,tzinfo=dt.timezone.utc).timestamp()
        tb = dt.datetime(y+1,1,1,tzinfo=dt.timezone.utc).timestamp() if y < 2026 else WIN["OOS"][1]
        sel = (c["ts_f"] >= ta) & (c["ts_f"] < tb)
        if sel.sum() < 20: row.append(float("nan")); continue
        rw = np.log(c["P_o"][sel] / c["P_f"][sel]); Hm = float(np.median(c["H"][sel]))
        s2, _ = sigma2_1h(a, ta, tb, False)
        row.append(float(np.var(rw, ddof=1)) / (s2 * Hm) if s2 > 0 else float("nan"))
    v = np.array(row); fin = v[np.isfinite(v) & (v > 0)]
    YR[a] = row
    say(f"| {a} | " + " | ".join("—" if not np.isfinite(x) else f"{x:.4f}" for x in row)
        + f" | **{(fin.max()/fin.min() if len(fin) else float('nan')):.1f}×** |")
R["rho_by_year"] = {a: [None if not np.isfinite(x) else round(x, 5) for x in YR[a]] for a in ASSETS}

# ---------------- P3 裾（対照 = 同じ長さの平日窓） ----------------
say("\n## P3・裾（超過尖度）: 閉場 vs 同じ暦長の平日窓（供.C 356）")
say("| 資産 | 窓 | n(閉場) | 超過尖度(閉場) | n(対照) | 超過尖度(対照) | 比 | \\|z\\|>3 閉場 | \\|z\\|>3 対照 | 上位1%の分散寄与 閉場/対照 |")
say("|---|---|---|---|---|---|---|---|---|---|")
P3cells = []
CTRL = {}
for a in ASSETS:
    for w, (t0_, t1_) in WIN.items():
        Hm = RHO[(a, w)]["H"]; Lb = int(round(Hm * 12))
        idx, rc = control_windows(a, t0_, t1_, Lb)
        CTRL[(a, w)] = dict(idx=idx, r=rc, Lb=Lb)
        rw = RHO[(a, w)]["rw"]
        k1, k2 = exkurt(rw), exkurt(rc)
        def top1(x):
            x = np.asarray(x, float); m = x.mean(); d = (x - m) ** 2
            k = max(1, int(round(0.01 * len(x))))
            return float(np.sort(d)[-k:].sum() / d.sum())
        z1 = float(np.mean(np.abs((rw - rw.mean()) / rw.std(ddof=1)) > 3))
        z2 = float(np.mean(np.abs((rc - rc.mean()) / rc.std(ddof=1)) > 3))
        ratio = k1 / k2 if k2 > 0 else float("inf")
        hit = (k1 > 2 * k2)
        P3cells.append(hit)
        say(f"| {a} | {w} | {len(rw)} | **{k1:+.2f}** | {len(rc)} | {k2:+.2f} | {ratio:.2f}× | "
            f"{z1:.3f} | {z2:.3f} | {top1(rw):.3f} / {top1(rc):.3f} |"
            f"{' ←(F3) n<100' if len(rc) < 100 else ''}")
p3 = sum(P3cells) >= 5
say(f"\n- **P3（超過尖度 閉場 > 2× 対照 が 6 セル中 5 以上）= {'HIT' if p3 else 'MISS'}**"
    f"（{sum(P3cells)}/6）")
R["P3"] = bool(p3); R["P3_cells"] = int(sum(P3cells))

# ---------------- P4 資産間相関（H115-b 本体） ----------------
say("\n## P4・閉場リターンの資産間相関 vs 同じ暦長の平日窓（H115-b）")
# 共通週末
wmap = {a: dict(zip(CL[a]["wid"].tolist(),
                    np.log(CL[a]["P_o"] / CL[a]["P_f"]).tolist())) for a in ASSETS}
tmap = {a: dict(zip(CL[a]["wid"].tolist(), CL[a]["ts_f"].tolist())) for a in ASSETS}
common = sorted(set(wmap["XAU"]) & set(wmap["US500"]) & set(wmap["US100"]))
say(f"- 3 資産すべてで `r_w` が取れた週末 = **{len(common)}** 本（共通標本）")

# 共通対照窓（XAU の格子を基準に、3 資産で同一 ts・同一長が揃うものだけ）
def common_control(t0_, t1_, Lb):
    ts0, cl0 = D["XAU"]["ts"], D["XAU"]["cl"]
    idx, _ = control_windows("XAU", t0_, t1_, Lb)
    rows = []
    for k in idx:
        ta, tb = int(ts0[k]), int(ts0[k]) + Lb * 300
        rr = []
        for a in ASSETS:
            ts, cl = D[a]["ts"], D[a]["cl"]
            ia = np.searchsorted(ts, ta); ib = np.searchsorted(ts, tb)
            if ia >= len(ts) or ib >= len(ts) or ts[ia] != ta or ts[ib] != tb:
                rr = None; break
            rr.append(np.log(cl[ib] / cl[ia]))
        if rr: rows.append(rr)
    return np.array(rows) if rows else np.zeros((0, 3))

def pear(x, y):
    return float(np.corrcoef(x, y)[0, 1])
def spear(x, y):
    rx = np.argsort(np.argsort(x)).astype(float); ry = np.argsort(np.argsort(y)).astype(float)
    return pear(rx, ry)

PAIRS = [("US500", "US100"), ("XAU", "US500")]
say("\n| ペア | 窓 | n(閉場) | corr(閉場) | n(対照) | corr(対照) | \\|比\\| | Spearman 閉場/対照 | 判定 |")
say("|---|---|---|---|---|---|---|---|---|")
P4cells = []
for w, (t0_, t1_) in WIN.items():
    ids = [i for i in common if t0_ <= tmap["XAU"][i] < t1_]
    Lb = int(round(np.median([RHO[(a, w)]["H"] for a in ASSETS]) * 12))
    cc = common_control(t0_, t1_, Lb)
    for p, q in PAIRS:
        x = np.array([wmap[p][i] for i in ids]); y = np.array([wmap[q][i] for i in ids])
        ip, iq = ASSETS.index(p), ASSETS.index(q)
        cp = pear(x, y); cc_ = pear(cc[:, ip], cc[:, iq]) if len(cc) > 2 else float("nan")
        hit = abs(cp) > abs(cc_)
        P4cells.append(hit)
        say(f"| {p}–{q} | {w} | {len(ids)} | **{cp:+.4f}** | {len(cc)} | {cc_:+.4f} | "
            f"{abs(cp)/abs(cc_):.2f}× | {spear(x,y):+.3f} / {spear(cc[:,ip],cc[:,iq]):+.3f} | "
            f"{'HIT' if hit else 'miss'}{' ←(F3) n<100' if len(cc) < 100 else ''} |")
p4 = sum(P4cells) >= 3
say(f"\n- **P4（\\|corr(閉場)\\| > \\|corr(対照)\\| が 4 セル中 3 以上）= {'HIT' if p4 else 'MISS'}**"
    f"（{sum(P4cells)}/4）")
f2 = (4 - sum(P4cells)) >= 3
say(f"- 反証条項 (F2)（3 セル以上で逆向き ⇒ H115-b を棄却）: {'**発火 ⇒ H115-b 棄却**' if f2 else '不発'}")
R["P4"] = bool(p4); R["P4_cells"] = int(sum(P4cells)); R["F2"] = bool(f2)

# ---------------- 反証 §8: ベンダー同期の診断 ----------------
say("\n## ★ 事前登記した最重大反証（同一ベンダー・前値埋め）への診断")
say("| 資産 | 再開足 UTC 時 分布（上位3） | 停止開始 UTC 時（上位3） | r_w==0 率 IS/OOS |")
say("|---|---|---|---|")
for a in ASSETS:
    c = CL[a]
    ho = collections.Counter(c["h_open"].tolist()).most_common(3)
    hf = collections.Counter(((c["ts_f"] % 86400) // 3600).tolist()).most_common(3)
    say(f"| {a} | {ho} | {hf} | {S1[(a,'IS')]['zero_rate']:.3f} / {S1[(a,'OOS')]['zero_rate']:.3f} |")

# (S5) 感度: flag 年を除く
say("\n### (S5) 感度 — 被覆 80% 未満の年を除いた ρ")
say("| 資産 | 窓 | ρ(全年) | ρ(flag 年除外) | 除外年 | n |")
say("|---|---|---|---|---|---|")
for a in ASSETS:
    if not flagged[a]:
        say(f"| {a} | — | — | — | なし | — |"); continue
    c = CL[a]
    for w, (t0_, t1_) in WIN.items():
        sel = S1[(a, w)]["sel"].copy()
        yrf = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in c["ts_f"]])
        sel2 = sel & ~np.isin(yrf, flagged[a])
        if sel2.sum() < 20:
            say(f"| {a} | {w} | {RHO[(a,w)]['rho']:.4f} | n<20 | {flagged[a]} | {int(sel2.sum())} |"); continue
        rw = np.log(c["P_o"][sel2] / c["P_f"][sel2]); Hm = float(np.median(c["H"][sel2]))
        # 分母も同じ年を除く
        s2s = []; ws = []
        for y in range(int(dt.datetime.fromtimestamp(t0_,dt.timezone.utc).year),
                        int(dt.datetime.fromtimestamp(t1_-1,dt.timezone.utc).year) + 1):
            if y in flagged[a]: continue
            ta = max(t0_, dt.datetime(y,1,1,tzinfo=dt.timezone.utc).timestamp())
            tb = min(t1_, dt.datetime(y+1,1,1,tzinfo=dt.timezone.utc).timestamp()) if y < 2026 else t1_
            s2y, ny = sigma2_1h(a, ta, tb, False)
            if ny > 50: s2s.append(s2y); ws.append(ny)
        s2 = float(np.average(s2s, weights=ws)) if s2s else RHO[(a, w)]["s2"]
        say(f"| {a} | {w} | {RHO[(a,w)]['rho']:.4f} | **{float(np.var(rw,ddof=1))/(s2*Hm):.4f}** | "
            f"{flagged[a]} | {int(sel2.sum())} |")

# ---------------- まとめ ----------------
say("\n## 事前固定の判定")
say("| 予測 | 内容 | 結果 | 判定 |")
say("|---|---|---|---|")
say(f"| P1 | US500/US100 の ρ < 0.5（4 セル） | " +
    ", ".join(f"{a}|{w}={RHO[(a,w)]['rho']:.3f}" for a, w in p1_cells) + f" | **{'HIT' if p1 else 'MISS'}** |")
say(f"| P2 | 資産間スプレッド < 時代スプレッド | A {Amed:.2f}× vs T {Tmed:.2f}× | **{'HIT' if p2 else 'MISS'}** |")
say(f"| P3 | 閉場の裾 > 2× 対照（5/6） | {sum(P3cells)}/6 | **{'HIT' if p3 else 'MISS'}** |")
say(f"| P4 | \\|corr(閉場)\\| > \\|corr(対照)\\|（3/4） | {sum(P4cells)}/4 | **{'HIT' if p4 else 'MISS'}** |")
say(f"\n- 自己拘束: (S1) " + ", ".join(f"{a}|{w}:{'OK' if S1[(a,w)]['ok'] else 'BROKEN'}" for a in ASSETS for w in WIN))
say(f"- (S3) run/cal 比: " + ", ".join(f"{a}|{w}={RHO[(a,w)]['s3']:.3f}" for a in ASSETS for w in WIN))
say(f"- (S4) 発火資産: {s4 if s4 else 'なし'} / (F1) {f1 if f1 else '不発'} / (F2) {'発火' if f2 else '不発'}")
say(f"\n**実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・新規 scan なし・MT5 非接続・外部通信なし・発注なし・R 不使用。**")

open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=str)
print("\nwrote", OUT)
