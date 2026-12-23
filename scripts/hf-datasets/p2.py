import json,urllib.request,time,glob
def get(u):
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"research-script/1.0"}),timeout=12))
        except urllib.error.HTTPError as e: return {"_err":e.code}
        except Exception: time.sleep(1.5)
    return {"_err":"net"}
T=time.time()
ids=[r[0] for f in glob.glob("probe_*.json") for r in json.load(open(f)) if r[1] is True]
for i in ids:
    if time.time()-T>80: break
    r=get(f"https://huggingface.co/api/datasets/{i}/refs"); 
    pq=any(c.get("name")=="parquet" for c in r.get("converts",[]))
    m=get(f"https://huggingface.co/api/models?filter=dataset:{i}&limit=100")
    v=get(f"https://datasets-server.huggingface.co/is-valid?dataset={i}")
    print(i,"parquet_ref=",pq,"viewer=",v.get("preview"),"models_declaring=",len(m) if isinstance(m,list) else m,flush=True); time.sleep(0.2)
