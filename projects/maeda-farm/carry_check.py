# 金利どり(carry)の仕分け。読取専用。会長GO 2026-12-18。
# 系統2 = 本体を import せずゼロから書き直した再計算。系統1(帳簿)と1脚ずつ突合する。
# つまみ(VIXの弁25・上下2本・荒さ63日)を動かして、後出しで決めた値かどうかを見る。
import json, os, io, math, bisect, datetime, statistics as st

DATA = r"C:\Users\user\AssetEmpire\empire\data"
CIRC = os.path.join(DATA, "circulation")
VIX_FILE = os.path.join(DATA, "blood", "fred_VIXCLS.csv")
CCY = {"AUD": ("AUDUSD", False), "NZD": ("NZDUSD", False), "CAD": ("USDCAD", True),
       "CHF": ("USDCHF", True), "JPY": ("USDJPY", True)}
RANK = list(CCY) + ["USD"]
TD = 252
rows = json.load(io.open(os.path.join(CIRC, "cost_table.json"), encoding="utf-8"))["rows"]


def bars(s):
    out = {}
    with io.open(os.path.join(DATA, f"bars_{s}.csv"), encoding="utf-8") as f:
        h = f.readline().strip().split(","); di = h.index("date"); ci = h.index("close")
        for line in f:
            a = line.strip().split(",")
            if len(a) > max(di, ci):
                try:
                    v = float(a[ci])
                except ValueError:
                    continue
                if v > 0: out[a[di]] = v
    return out


def twocol(path):
    out = []
    with io.open(path, encoding="utf-8") as f:
        f.readline()
        for line in f:
            a = line.strip().split(",")
            if len(a) >= 2:
                try: out.append((a[0], float(a[1])))
                except ValueError: pass
    out.sort(); return out


RATES = {c: twocol(os.path.join(DATA, f"policy_rates_{c}.csv")) for c in RANK}
VIX = twocol(VIX_FILE)
VIXD = [d for d, _ in VIX]
print("[金利ファイル] " + "  ".join(f"{c}:{RATES[c][0][0]}〜{RATES[c][-1][0]}({len(RATES[c])}行)" for c in RANK))
print(f"[VIX] {VIX[0][0]}〜{VIX[-1][0]} {len(VIX)}行")

PX = {}
for c, (sym, inv) in CCY.items():
    d = bars(sym)
    PX[c] = {k: (1.0 / v if inv else v) for k, v in d.items()}
common = None
for c in PX:
    s = set(PX[c])
    common = s if common is None else (common & s)
DATES = sorted(common)
RET = {c: [0.0] for c in PX}
for i in range(1, len(DATES)):
    for c in PX:
        RET[c].append(PX[c][DATES[i]] / PX[c][DATES[i - 1]] - 1.0)


def prev_month(d, k=1):
    y, m = int(d[:4]), int(d[5:7]) - k
    while m <= 0: m += 12; y -= 1
    return f"{y:04d}-{m:02d}"


def rate_known(c, d):
    ym = prev_month(d)
    val = None
    for m, r in RATES[c]:
        if m <= ym: val = r
        else: break
    return val


def vix_before(d):
    i = bisect.bisect_left(VIXD, d)
    return VIX[i - 1][1] if i > 0 else None


def start_date():
    firsts = [RATES[c][0][0] + "-01" for c in RANK] + [VIX[0][0]]
    s = max(firsts)
    y, m = int(s[:4]), int(s[5:7]) + 1
    if m > 12: m -= 12; y += 1
    s = f"{y:04d}-{m:02d}-01"
    for d in DATES:
        if d >= s: return d
    return None


COST = {c: float(rows[CCY[c][0]]["one_way_bps"]) for c in CCY}


def run(vix_cap=25.0, topn=2, vol_lb=63, equal_weight=False, carry_haircut=0.0, no_carry=False):
    start = start_date()
    w = {c: 0.0 for c in CCY}
    legs = {c: [] for c in CCY}
    used, last_valve = [], None
    closed = rebal = 0
    cost_paid = 0.0
    gros = []
    for i, d in enumerate(DATES):
        if d < start: continue
        ct = {c: 0.0 for c in CCY}
        if i == 0 or DATES[i][:7] != DATES[i - 1][:7]:
            rr = {c: rate_known(c, d) for c in RANK}
            if all(v is not None for v in rr.values()):
                order = sorted(RANK, key=lambda c: (-rr[c], c))
                lg, sh = order[:topn], order[-topn:]
                raw = {}
                for c in CCY:
                    if c in lg or c in sh:
                        hist = RET[c][max(1, i - vol_lb):i]
                        if len(hist) < 20: continue
                        mu = sum(hist) / len(hist)
                        vol = math.sqrt(sum((x - mu) ** 2 for x in hist) / max(1, len(hist) - 1))
                        if vol <= 0: continue
                        sgn = 1.0 if c in lg else -1.0
                        raw[c] = sgn * (1.0 if equal_weight else 1.0 / vol)
                g = sum(abs(v) for v in raw.values())
                nw = {c: (raw.get(c, 0.0) / g if g > 0 else 0.0) for c in CCY}
                if sum(abs(nw[c] - w[c]) for c in CCY) > 1e-12:
                    for c in CCY:
                        ct[c] = abs(nw[c] - w[c]) * COST[c] / 1e4
                        cost_paid += ct[c]
                    rebal += 1
                w = nw
        v = vix_before(d)
        op = True if v is None else (v <= vix_cap)
        if last_valve is not None and last_valve != op:
            for c in CCY:
                ct[c] += abs(w[c]) * COST[c] / 1e4
                cost_paid += abs(w[c]) * COST[c] / 1e4
        if not op: closed += 1
        last_valve = op
        ru = rate_known("USD", d)
        gros.append(sum(abs(x) for x in w.values()) if op else 0.0)
        for c in CCY:
            p = 0.0
            if op and w[c] != 0.0:
                rc = rate_known(c, d)
                cd = 0.0
                if not no_carry and rc is not None and ru is not None:
                    cd = (rc - ru) / 100.0 / TD
                    if carry_haircut:
                        cd -= abs(w[c]) / max(abs(w[c]), 1e-9) * 0.0   # 置き換えは下で gross 一括
                p = w[c] * (RET[c][i] + cd)
            legs[c].append(p - ct[c])
        used.append(d)
    port = [sum(legs[c][k] for c in CCY) for k in range(len(used))]
    if carry_haircut:
        port = [p - carry_haircut / TD * gros[k] for k, p in enumerate(port)]
    y = (datetime.date.fromisoformat(used[-1]) - datetime.date.fromisoformat(used[0])).days / 365.25
    n = len(port); tot = sum(port); mu = tot / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in port) / (n - 1)); vol = sd * math.sqrt(n / y)
    eq = pk = dd = 0.0
    for x in port:
        eq += x; pk = max(pk, eq); dd = min(dd, eq - pk)
    return dict(legs=legs, dates=used, port=port, y=y, tot=tot, py=tot / y, vol=vol,
                sh=(tot / y) / vol if vol else 0, dd=dd, closed=closed, rebal=rebal, cost=cost_paid)


R = run()
print(f"\n[系統2 自作] 窓 {R['dates'][0]} 〜 {R['dates'][-1]}  日数{len(R['dates'])}  入替{R['rebal']}  弁が閉じた日{R['closed']}  費用{R['cost']:.6f}")
print(f"  年{R['py']*100:+.2f}%  揺れ{R['vol']*100:.2f}%  安定度{R['sh']:.2f}  最大落ち幅{R['dd']*100:.2f}%")

book = json.load(io.open(os.path.join(CIRC, "carry_book.json"), encoding="utf-8"))
bl = book["trades"]
L = max(len(v) for v in bl.values())
p1 = [sum(v[i] for v in bl.values()) for i in range(L)]
print(f"\n[系統1 帳簿] 脚{len(bl)} 日数{L}")
if L == len(R["dates"]):
    y = R["y"]; n = L; tot = sum(p1); mu = tot / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in p1) / (n - 1)); vol = sd * math.sqrt(n / y)
    print(f"  年{tot/y*100:+.2f}%  揺れ{vol*100:.2f}%  安定度{(tot/y)/vol:.2f}")
bad = []
for c in CCY:
    b = bl.get(f"{c}.carry")
    a = R["legs"][c]
    if b is None or len(a) != len(b):
        bad.append((c, f"長さ {len(a)} vs {len(b) if b else None}")); continue
    nd = sum(1 for x, yy in zip(a, b) if abs(x - yy) > 1e-7)
    if nd: bad.append((c, f"ずれ{nd}日 最大{max(abs(x-yy) for x,yy in zip(a,b)):.2e}"))
print(f"[突合] 1脚ずつ: 不一致 {len(bad)}/5  {bad}")

print("\n[後出しの検査] つまみを動かす（今の設定: 弁25・上下2本・荒さ63日・逆ボラ）")
print(f"{'つまみ':26} {'年':>8} {'揺れ':>7} {'安定度':>7} {'落ち幅':>8}")
def show(lbl, **kw):
    r = run(**kw)
    print(f"{lbl:26} {r['py']*100:+7.2f}% {r['vol']*100:6.2f}% {r['sh']:7.2f} {r['dd']*100:7.2f}%")
    return r
show("弁なし(VIX無視)", vix_cap=1e9)
for v in (15, 20, 25, 30, 35, 40):
    show(f"弁 VIX>{v}", vix_cap=float(v))
for t in (1, 2, 3):
    show(f"上下{t}本", topn=t)
for vl in (21, 42, 63, 126, 252):
    show(f"荒さ{vl}日", vol_lb=vl)
show("等分(逆ボラをやめる)", equal_weight=True)
show("金利差を入れない(値動きだけ)", no_carry=True)

print("\n[値付け] 金利差ではなく業者が実際に払う額で測る（業者の上乗せを年で引く）")
for h in (0.0, 0.004, 0.0068, 0.010, 0.015):
    r = run(carry_haircut=h)
    print(f"  上乗せ {h*100:.2f}%/年 → 年{r['py']*100:+.2f}%  安定度{r['sh']:.2f}")

print("\n[年代別]")
by = {}
for i, d in enumerate(R["dates"]): by.setdefault(d[:4], []).append(i)
for yr_ in sorted(by):
    ii = by[yr_]
    print(f"  {yr_} {sum(R['port'][i] for i in ii)*100:+7.2f}%")
for k, lbl in ((252, "直近1年"), (756, "直近3年"), (1260, "直近5年")):
    p = R["port"][-k:]; d = R["dates"][-k:]
    yy = (datetime.date.fromisoformat(d[-1]) - datetime.date.fromisoformat(d[0])).days / 365.25
    print(f"  {lbl}: 年{sum(p)/yy*100:+.2f}%")

print("\n[収入の内訳] 値動きで稼いだ分 と 金利差で稼いだ分")
a = run(); b = run(no_carry=True)
print(f"  全部 年{a['py']*100:+.2f}%  /  値動きだけ 年{b['py']*100:+.2f}%  → 金利差ぶん 年{(a['py']-b['py'])*100:+.2f}%")
