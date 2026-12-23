# After the census: (1) settle gated datasets through the public file list, (2) for every script-based dataset, is there an automatic Parquet copy, and how many models declare it?
import json,sys,time,collections,concurrent.futures as cf
sys.path.insert(0,"."); from hfget import *; import hfget
R=json.load(open("census.json",encoding="utf-8")); t0=time.time(); used=[0,time.time()]
def batch(f,items,n=430):
    out=[]
    for a in range(0,len(items),n):
        if used[0]+len(items[a:a+n])>470: w=max(0,303-(time.time()-used[1])); print("waiting",round(w),"s for the rate limit"); time.sleep(w); used[0]=0; used[1]=time.time()
        with cf.ThreadPoolExecutor(6) as p: out+=list(p.map(f,items[a:a+n])); used[0]+=len(items[a:a+n])
    return out
g=[r for r in R if r["state"] not in ("script","none")]; print("to settle through the file list:",len(g),collections.Counter(r["state"] for r in g))
def fl(r):
    d=get("https://huggingface.co/api/datasets/"+r["id"]); s=d.get("siblings"); return None if s is None else any(k["rfilename"]==r["id"].split("/")[-1]+".py" for k in s)
for r,v in zip(g,batch(fl,g)): r["state2"]="unknown" if v is None else ("script" if v else "none")
S=[r for r in R if r.get("state2",r["state"])=="script"]; print("script-based:",len(S)); json.dump(R,open("census2.json","w",encoding="utf-8"))
def refs(r): d=get(f"https://huggingface.co/api/datasets/{r['id']}/refs"); return None if "http" in d or "error" in d else any(c["name"]=="parquet" for c in d.get("converts",[]))
for r,v in zip(S,batch(refs,S)): r["parquet_copy"]=v
def mods(r): d=get(f"https://huggingface.co/api/models?filter=dataset:{r['id']}&limit=1000&expand=downloads"); return [len(d),sum(m.get("downloads",0) or 0 for m in d)] if isinstance(d,list) else None
for r,v in zip(S,batch(mods,S)): r["models"]=v
json.dump(S,open("stranded.json","w",encoding="utf-8")); print("DONE",round(time.time()-t0),"s | parquet copy:",collections.Counter(str(r["parquet_copy"]) for r in S))
