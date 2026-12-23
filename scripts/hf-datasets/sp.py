import json,urllib.request,time,collections,re
def get(u):
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"research-script/1.0"}),timeout=12))
        except urllib.error.HTTPError as e: return {"_err":e.code}
        except Exception: time.sleep(1.5)
    return {"_err":"net"}
T=time.time()
l=get("https://huggingface.co/api/spaces?sort=likes&direction=-1&limit=1000&full=true")
print(len(l), l[0].keys())
tag=[x for x in l if any(t.startswith("arxiv:") for t in x.get("tags",[]))]
print("with arxiv tag",len(tag))
import random; random.seed(1); s=random.sample(l,min(80,len(l)))
c=collections.Counter()
for x in s:
    if time.time()-T>75: break
    r=get("https://huggingface.co/api/spaces/"+x["id"]); c[(r.get("runtime") or {}).get("stage",r.get("_err"))]+=1; time.sleep(0.15)
print(c)
