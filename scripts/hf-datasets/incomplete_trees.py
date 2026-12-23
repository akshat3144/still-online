# Own files of the datasets whose converted copy turned out to be incomplete (list in incomplete_copies_ids.json)
import json,requests,time,os,sys,warnings; warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8")
D="data/tests/"; ids=json.load(open(D+"incomplete_copies_ids.json")); out=D+"incomplete_trees.json"; O=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else {}; t0=time.time(); LIM=float(sys.argv[1])
for i in ids:
    if i in O or time.time()-t0>LIM: continue
    F=[]; u=f"https://huggingface.co/api/datasets/{i}/tree/main?recursive=true"; ok=True
    while u and ok and time.time()-t0<LIM+15:
        r=None
        for k in range(14):
            try: r=requests.get(u,timeout=20)
            except requests.RequestException: time.sleep(.5+.3*k); continue
            if r.status_code==429: time.sleep(20); r=None; continue
            break
        if r is None or not r.ok: print(i,r.status_code if r is not None else "no connection"); ok=False; break
        F+=[(x.get("size",0),x["path"]) for x in r.json() if x.get("type")=="file"]; u=r.links.get("next",{}).get("url")
        if len(F)>=12000: break
    if ok: O[i]=F; json.dump(O,open(out,"w",encoding="utf-8")); print(i,"|",len(F),"files",round(sum(a for a,_ in F)/1e6,1),"MB |",[(p,round(a/1e6,2)) for a,p in sorted(F,reverse=True)[:4]])
print(len(O),"of",len(ids))
