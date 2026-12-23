import json,urllib.request,time,sys
def get(u):
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"research-script/1.0"}),timeout=12))
        except urllib.error.HTTPError as e: return {"_err":e.code}
        except Exception as e: time.sleep(1.5)
    return {"_err":"net"}
T=time.time()
def run(label,u,cap):
    ids=[x["id"] for x in get(u)][:cap]; res=[]
    for i in ids:
        if time.time()-T>float(sys.argv[1]): break
        x=get("https://huggingface.co/api/datasets/"+i)
        if "_err" in x: res.append((i,x["_err"],None)); continue
        s=any(f["rfilename"]==i.split("/")[-1]+".py" for f in x.get("siblings",[]))
        v=None
        if s: v=get("https://datasets-server.huggingface.co/is-valid?dataset="+i).get("preview")
        res.append((i,s,v)); time.sleep(0.15)
    sc=[r for r in res if r[1] is True]
    print(label,"checked",len(res),"script",len(sc),"script&no-preview",sum(1 for r in sc if r[2] is False),"errors",sum(1 for r in res if r[1] not in(True,False)),flush=True)
    print("  ",[r[0] for r in sc][:12]); json.dump(res,open(f"probe_{label}.json","w"))


run("all_likes","https://huggingface.co/api/datasets?sort=likes&direction=-1&limit=100",100)
