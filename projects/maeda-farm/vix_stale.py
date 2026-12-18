# 金利どりの弁が読んでいるVIXが2026-09-07で止まっている件の影響を測る。読取専用。
import io, os, json, math, datetime
DATA = r"C:\Users\user\AssetEmpire\empire\data"
def two(p):
    out=[]
    with io.open(p,encoding="utf-8") as f:
        f.readline()
        for l in f:
            a=l.strip().split(",")
            if len(a)>=2:
                try: out.append((a[0],float(a[1])))
                except ValueError: pass
    return sorted(out)
def barsclose(p):
    out=[]
    with io.open(p,encoding="utf-8") as f:
        h=f.readline().strip().split(","); ci=h.index("close")
        for l in f:
            a=l.strip().split(",")
            if len(a)>ci:
                try: out.append((a[0],float(a[ci])))
                except ValueError: pass
    return sorted(out)
fred = two(os.path.join(DATA,"blood","fred_VIXCLS.csv"))
bar  = barsclose(os.path.join(DATA,"bars_VIX.csv"))
print(f"弁が読んでいる方(fred): {fred[0][0]}〜{fred[-1][0]}  {len(fred)}行")
print(f"家にあるもう一方(bars): {bar[0][0]}〜{bar[-1][0]}  {len(bar)}行")
df, db = dict(fred), dict(bar)
ov = sorted(set(df)&set(db))
d = [abs(df[k]-db[k]) for k in ov]
print(f"重なり {len(ov)}日  差の中央{sorted(d)[len(d)//2]:.3f}  最大{max(d):.3f}  差>0.5の日{sum(1 for x in d if x>0.5)}日")
late = [k for k in sorted(db) if k > fred[-1][0]]
print(f"\n弁が見られていない期間: {late[0]}〜{late[-1]}  {len(late)}営業日")
print(f"  そのうちVIX>25（弁を閉じるべき日）: {sum(1 for k in late if db[k]>25)}日")
print(f"  最高{max(db[k] for k in late):.2f}  固まったまま使われている値 {fred[-1][1]}")
