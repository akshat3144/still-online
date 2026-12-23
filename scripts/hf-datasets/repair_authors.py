# Who repaired the repaired datasets, and when? Reads the public change history of each one again and keeps the account that made the repair.
import json,re,sys,time,collections; sys.path.insert(0,sys.argv[2]); from hfget import get
D=sys.argv[1]; H=[r for r in json.load(open(D+"/repair.json",encoding="utf-8")) if r["ok"]]; a=re.compile(r"(?i)(delete|remove|drop)\w*.{0,25}(loading script|dataset script|script|\.py)|convert dataset to parquet"); Q=[r["id"] for r in H if any(a.search(h[1]) for h in r["hits"])]; O=[]; t0=time.time()
for i in Q:
    c=get(f"https://huggingface.co/api/datasets/{i}/commits/main?limit=100"); own=i.split("/")[-1]+".py"
    for k in (c if isinstance(c,list) else []):
        if a.search(k.get("title","")): O.append(dict(id=i,date=k["date"][:10],title=k["title"][:90],by=[u.get("user") for u in k.get("authors",[])]))
    if not any(o["id"]==i for o in O): O.append(dict(id=i,date=None,title=None,by=None))
json.dump(O,open(D+"/repair_authors.json","w",encoding="utf-8")); f={}
for o in sorted((o for o in O if o["date"]),key=lambda o:o["date"]): f.setdefault(o["id"],o)
print("repaired",len(Q),"read",len(f),"in",round(time.time()-t0),"s"); print("accounts:",collections.Counter(u for o in f.values() for u in o["by"][:1]).most_common(12)); print("dates:",collections.Counter(o["date"] for o in f.values()).most_common(12)); print("owner repaired it themselves:",sum((o["by"] or [""])[0]==o["id"].split("/")[0] for o in f.values()))
