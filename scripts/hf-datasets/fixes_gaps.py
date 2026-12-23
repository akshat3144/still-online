# Accepted waiting fixes: does the request lack a numbered file, such as train-00005-of-00121? The complete list of files of every request in fixes_result.json is fetched. Result: tests/fixes_gaps.json
import json,re,collections,sys,time,urllib.request,urllib.parse; from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8"); U="data/tests/"; R=json.load(open(U+"fixes_result.json",encoding="utf-8"))["fixes"]
def web(u):
    for k in range(40):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"python"}),timeout=15))
        except urllib.error.HTTPError as e:
            if e.code==404: return []
            time.sleep(2)
        except Exception: time.sleep(.8)
def go(i):
    n=R[i]["proposal"]; b="https://huggingface.co/api/datasets/"+urllib.parse.quote(i); P=[s["rfilename"] for s in web(f"{b}/revision/refs%2Fpr%2F{n}")["siblings"]]
    if len(P)>=100000:   # this short form stops at 100,000 names: look into every folder of the first level
        P=[y["path"] for x in web(f"{b}/tree/refs%2Fpr%2F{n}") if x["type"]=="directory" for y in web(f"{b}/tree/refs%2Fpr%2F{n}/{urllib.parse.quote(x['path'])}?limit=1000") or [] if y["type"]=="file"]
    g=collections.defaultdict(set)
    for p in P:
        m=re.search(r"^(.*?)(\d+)-of-(\d+)",p)
        if m: g[(m[1],int(m[3]))].add(int(m[2]))
    return i,dict(proposal=n,numbered_groups=len(g),gaps=[f"{k[0]}: {len(v)} of {k[1]}" for k,v in g.items() if len(v)<k[1]])
with ThreadPoolExecutor(5) as ex: G=dict(ex.map(go,R))
json.dump(G,open(U+"fixes_gaps.json","w",encoding="utf-8"),indent=0,ensure_ascii=False); print(len(G),"requests | with gaps:",{i:v["gaps"] for i,v in G.items() if v["gaps"]})
