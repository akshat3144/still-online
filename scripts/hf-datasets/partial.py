# Are the automatic Parquet copies complete? Hugging Face names a split folder "partial-..." when only part of the data was converted.
import json,collections,concurrent.futures as cf; from hfget import *
S=[r for r in json.load(open("stranded.json",encoding="utf-8")) if r["parquet_copy"]]
def one(r):
    P=[]; u=f"https://huggingface.co/api/datasets/{r['id']}/tree/refs%2Fconvert%2Fparquet?recursive=true"
    for _ in range(4):
        q=get(u,raw=True)
        if q is None or not q.ok: return dict(id=r["id"],ok=bool(P))
        P+=[(x["path"],x.get("size",0)) for x in q.json() if x["path"].endswith(".parquet")]; u=q.links.get("next",{}).get("url")
        if not u: break
    return dict(id=r["id"],ok=True,files=len(P),configs=len({p.split("/")[0] for p,_ in P}),gb=round(sum(s for _,s in P)/1e9,2),partial=any("/partial-" in "/"+p for p,_ in P),more=bool(u),langs=len(r["langs"]))
with cf.ThreadPoolExecutor(5) as p: R=list(p.map(one,S))
json.dump(R,open("partial.json","w")); k=[r for r in R if r["ok"]]; print("copies read:",len(k),"of",len(S),"| empty:",sum(r["files"]==0 for r in k),"| only partial:",sum(r["partial"] for r in k),"| complete by name:",sum(r["files"]>0 and not r["partial"] for r in k)); print("partial examples:",[r["id"] for r in k if r["partial"]][:12]); print("DONE")
