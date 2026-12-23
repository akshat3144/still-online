# Pilot for "how fast are they repaired": in a random sample of popular datasets created before mid-2024 that load today, which once had a loading script, and when was it removed?
import json,random,re,time,collections,concurrent.futures as cf; from hfget import *
L=json.load(open("top_list.json",encoding="utf-8")); st={r["id"]:r.get("state2",r["state"]) for r in json.load(open("census2.json",encoding="utf-8"))}
P=[x for x in L if x["createdAt"]<"2024-07" and st.get(x["id"],"none")=="none" and not x.get("gated")]; random.seed(3); Q=random.sample(P,min(400,len(P))); print("old, open datasets that load today:",len(P),"| sampled",len(Q))
PAT=re.compile(r"(?i)(delete|remove|drop|deleted|removed).{0,25}(loading script|dataset script|script|\.py)|convert dataset to parquet|to parquet")
def one(x):
    c=get(f"https://huggingface.co/api/datasets/{x['id']}/commits/main?limit=100")
    if not isinstance(c,list): return dict(id=x["id"],ok=False)
    h=[(k["date"][:10],k["title"][:80]) for k in c if PAT.search(k.get("title",""))]; own=x["id"].split("/")[-1]+".py"; d=[z for z in h if re.search(r"(?i)delete|remove|drop",z[1])] 
    return dict(id=x["id"],ok=True,n=len(c),hits=h,removed=min((z[0] for z in d),default=None),langs=[t[9:] for t in x["tags"] if t.startswith("language:")])
with cf.ThreadPoolExecutor(6) as p: R=list(p.map(one,Q))
json.dump(R,open("repair.json","w",encoding="utf-8")); ok=[r for r in R if r["ok"]]; f=[r for r in ok if r["removed"]]
print("read",len(ok),"histories | removal of a script visible in",len(f)); print("when:",dict(sorted(collections.Counter(r["removed"][:4]+("H1" if r["removed"][5:7]<"07" else "H2") for r in f).items()))); print("after the change was released (July 2025 on):",sum(r["removed"]>="2025-07" for r in f)); print([ (r["id"],r["removed"]) for r in f[:12]]); print("DONE")
