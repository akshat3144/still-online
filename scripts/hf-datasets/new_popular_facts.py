# For the labelled popular datasets that were found to need a script: open proposals that remove the script or convert the data, and the number of public models that name the dataset (as for the other popular ones)
import json,sys,time,requests; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); D="data/"; Q=[i for i,v in json.load(open(D+"popular_labelled_checked.json",encoding="utf-8")).items() if v[1]=="script"]; O={}
def get(u):
    for k in range(6):
        try: r=requests.get(u,headers={"User-Agent":"research-pilot"},timeout=30)
        except requests.RequestException: time.sleep(1+k); continue
        if r.status_code==429: time.sleep(int(r.headers.get("Retry-After","20"))+1); continue
        return r.json() if r.ok else None
for i in Q:
    d=get(f"https://huggingface.co/api/datasets/{i}/discussions?status=open&type=pull_request"); m=get(f"https://huggingface.co/api/models?filter=dataset:{i}&limit=1000&expand=downloads"); t=get(f"https://huggingface.co/api/datasets/{i}/tree/main?recursive=true")
    O[i]=dict(proposals=[(p["num"],p["title"],p["createdAt"][:10]) for p in (d or {}).get("discussions",[])],proposals_read=d is not None,models=len(m) if isinstance(m,list) else None,files=[(f["size"],f["path"]) for f in (t or []) if f.get("type")=="file"][:60]); print(i,"| proposals",O[i]["proposals"],"| models",O[i]["models"],"| files",len(O[i]["files"]),O[i]["files"][:7])
json.dump(O,open(D+"popular_new_facts.json","w",encoding="utf-8"),indent=0)
