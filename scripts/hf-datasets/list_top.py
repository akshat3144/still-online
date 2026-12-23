import json,re,time; from hfget import *
t=time.time(); rows=[]; u="https://huggingface.co/api/datasets?sort=downloads&direction=-1&limit=1000&"+"&".join("expand="+k for k in ("downloads","likes","createdAt","lastModified","tags","gated"))
while u and len(rows)<10000 and time.time()-t<50:
    r=get(u,raw=True)
    if r is None or not r.ok: print("stopped",r and r.status_code); break
    rows+=r.json(); u=r.links.get("next",{}).get("url")
json.dump(rows,open("top_list.json","w",encoding="utf-8")); no=[i for i,x in enumerate(rows) if not any(t.startswith("library:") for t in x.get("tags",[]))]
print(len(rows),"listed in",round(time.time()-t),"s | total 30-day downloads",f"{sum(x['downloads'] for x in rows):,}"); print("without a viewer/library tag, by rank band:",{f"{a+1}-{a+1000}":sum(a<=i<a+1000 for i in no) for a in range(0,len(rows),1000)})
