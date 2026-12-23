import json,sys,time,random,collections,concurrent.futures as cf
sys.path.insert(0,"."); sys.stdout.reconfigure(line_buffering=True); from headcheck import script
L=json.load(open("top_list.json",encoding="utf-8")); tg=lambda x:any(t.startswith("library:") for t in x.get("tags",[])); random.seed(5)
Q=[(i,x,"untagged") for i,x in enumerate(L) if not tg(x)]; Q+=[(i,x,"tagged") for i,x in random.sample([(i,x) for i,x in enumerate(L) if tg(x)],600)]; t=time.time(); out=[]
def one(q): i,x,k=q; return dict(id=x["id"],rank=i+1,kind=k,downloads=x["downloads"],likes=x["likes"],created=x["createdAt"][:10],modified=x["lastModified"][:10],gated=x.get("gated"),langs=[a[9:] for a in x["tags"] if a.startswith("language:")],tasks=[a[16:] for a in x["tags"] if a.startswith("task_categories:")],state=script(x["id"]))
with cf.ThreadPoolExecutor(12) as p:
    for n,r in enumerate(p.map(one,Q),1):
        out.append(r)
        if n%1000==0: print(n,"checked",round(time.time()-t),"s",dict(collections.Counter(a["state"] for a in out)))
json.dump(out,open("census.json","w",encoding="utf-8")); print("DONE",len(out),round(time.time()-t),"s"); [print(k,dict(collections.Counter(a["state"] for a in out if a["kind"]==k))) for k in ("untagged","tagged")]
