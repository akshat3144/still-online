# Join the three parts of the repair count, retry the few that failed, and save one file
import json,re,sys,time,gzip; sys.path.insert(0,sys.argv[2]); from hfget import get
D=sys.argv[1]+"/"; J=lambda f:json.load(gzip.open(D+f,"rt",encoding="utf-8") if f.endswith(".gz") else open(D+f,encoding="utf-8")); st={r["id"]:r.get("state2",r["state"]) for r in J("census2.json")}; P=[x["id"] for x in J("top_list.json.gz") if x["createdAt"]<"2024-07" and st.get(x["id"],"none")=="none" and not x.get("gated")]; M={}
for f in ("repair_census.json","census_b.json","census_c.json"):
    for r in J(f):
        if r["id"] not in M or r["ok"]: M[r["id"]]=r
todo=[i for i in P if i not in M or not M[i]["ok"]]; print("population",len(P),"read",len(P)-len(todo),"to retry",len(todo),flush=True); t0=time.time()
for i in todo:
    if time.time()-t0>float(sys.argv[3]): break
    c=get(f"https://huggingface.co/api/datasets/{i}/commits/main?limit=100",tries=4); own=i.split("/")[-1].lower()+".py"
    if not isinstance(c,list): print("still failing",i,str(c)[:80]); M.setdefault(i,dict(id=i,ok=False,n=None,oldest=None,hits=[])); continue
    M[i]=dict(id=i,ok=True,n=len(c),oldest=c[-1]["date"][:10] if c else None,hits=[[k["date"][:10],k.get("title","")[:100],[u.get("user") for u in k.get("authors",[])][:2]] for k in c if re.search(r"(?i)(delete|remove|drop)\w*.{0,25}script|convert dataset to parquet",k.get("title","")) or (own in k.get("title","").lower() and re.search(r"(?i)delete|remove|drop",k.get("title","")))])
json.dump([M[i] for i in P if i in M],open(D+"repair_census.json","w",encoding="utf-8")); print("saved",sum(i in M and M[i]["ok"] for i in P),"of",len(P),"| failed",[i for i in P if i in M and not M[i]["ok"]])
