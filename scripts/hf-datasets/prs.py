# For every affected dataset: is a ready-made fix (an open pull request converting it to Parquet) already waiting, and for how long?
import json,re,collections,statistics as sx,datetime as dt,concurrent.futures as cf; from hfget import *
S=json.load(open("stranded.json",encoding="utf-8")); T=dt.date(2026,12,22); FIX=re.compile(r"(?i)parquet|remove.{0,20}script|delete.{0,20}script|script-?less|datasets ?(v|>=)? ?4|support.{0,20}datasets"); ASK=re.compile(r"(?i)script|load|datasets ?(v|>=)? ?4")
def one(r):
    L=[]; ok=True
    for p in range(4):
        d=get(f"https://huggingface.co/api/datasets/{r['id']}/discussions?p={p}")
        if not isinstance(d,dict) or "discussions" not in d: ok=p>0; break
        L+=d["discussions"]
        if len(L)>=d.get("count",0) or not d["discussions"]: break
    pr=[x for x in L if x.get("isPullRequest") and FIX.search(x["title"])]; o=[x["createdAt"][:10] for x in pr if x["status"]=="open"]
    r.update(disc_ok=ok,threads=len(L),fix_open=sorted(o),fix_closed=sum(x["status"]!="open" for x in pr),complaints=sum((not x.get("isPullRequest")) and bool(ASK.search(x["title"])) for x in L)); return r
with cf.ThreadPoolExecutor(5) as p: S=list(p.map(one,S))
json.dump(S,open("stranded2.json","w",encoding="utf-8")); k=[r for r in S if r["disc_ok"]]; w=[r for r in k if r["fix_open"]]; d=[(T-dt.date.fromisoformat(r["fix_open"][0])).days for r in w]
print("affected datasets with readable discussions:",len(k),"of",len(S)); print("a ready-made fix is waiting:",len(w),f"({100*len(w)/max(1,len(k)):.0f}%)","| median wait",sx.median(d) if d else None,"days | longest",max(d) if d else None,"| waiting over a year:",sum(x>365 for x in d))
print("opened before the July 2025 release:",sum(r["fix_open"][0]<"2025-07" for r in w)); print("DONE")
