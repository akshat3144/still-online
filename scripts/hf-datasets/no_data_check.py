# Look at the complete file list of every dataset marked as "no data files", in case a file type was missed
import json,sys,os,collections,time; sys.path.insert(0,sys.argv[2]); from hfget import get
D=sys.argv[1]; Z=[r["id"] for r in json.load(open(D+"/rescue_plan.json",encoding="utf-8")) if r["ndata"]==0]; O=[]
for i in Z:
    F=[]; u=f"https://huggingface.co/api/datasets/{i}/tree/main?recursive=true"
    for _ in range(4):
        q=get(u,raw=True)
        if q is None or not q.ok: break
        F+=[(x.get("size",0),x["path"]) for x in q.json() if x["type"]=="file"]; u=q.links.get("next",{}).get("url")
        if not u: break
    e=collections.Counter(os.path.splitext(p)[1].lower() or p.split("/")[-1] for _,p in F); big=sorted(F,reverse=True)[:3]; O.append(dict(id=i,files=len(F),types=dict(e),largest=big,mb=round(sum(s for s,_ in F)/1e6,2)))
json.dump(O,open(D+"/no_data_check.json","w",encoding="utf-8"),indent=1)
for o in sorted(O,key=lambda o:-o["mb"]): print(o["id"][:44],"|",o["files"],"files |",o["mb"],"MB |",o["types"],"|",o["largest"][0] if o["largest"] else "")
