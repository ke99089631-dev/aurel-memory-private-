import json, os, sys, collections
P="data/c1_reaccel_paths_2010_2026.json"
print("size MB", round(os.path.getsize(P)/1e6,2))
d=json.load(open(P,encoding="utf-8"))
print("top type", type(d))
if isinstance(d,dict):
    print("top keys", list(d.keys())[:20])
    for k,v in d.items():
        print(" ",k,type(v), (len(v) if hasattr(v,'__len__') else v) if not isinstance(v,(int,float,str)) else v)
    for k,v in d.items():
        if isinstance(v,list) and v and isinstance(v[0],dict):
            print("SAMPLE",k,json.dumps(v[0],ensure_ascii=False)[:1200]); break
else:
    print("n",len(d)); print("SAMPLE", json.dumps(d[0],ensure_ascii=False)[:1500])
