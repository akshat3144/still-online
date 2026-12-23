# Every open change request of every popular stranded dataset, and of every sampled one without a complete copy, whatever its title: does the script disappear, and which data files does it hold? Result: tests/fixes_all.json (skips what is done). Usage: fixes_all.py <seconds>
import json,os,sys,time,re,urllib.request,urllib.parse; from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); U="data/tests/"; OUT=U+"fixes_all.json"; L=json.load(open(U+"levels.json",encoding="utf-8")); R=json.load(open(OUT,encoding="utf-8")) if os.path.exists(OUT) else {}; T0=time.time(); SEC=float(sys.argv[1])
Q=[i for i,v in L.items() if (v["copy"]!="all" or "popular" in v["groups"]) and not v["restricted"] and i not in R]
def web(u):
    for k in range(25):
        if time.time()-T0>SEC: return None
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"python"}),timeout=15) as a: return json.load(a)
        except urllib.error.HTTPError as e:
            if e.code in(400,401,403,404): return dict(error=e.code)
            time.sleep(5 if e.code==429 else 1.5)
        except Exception: time.sleep(.8)
def go(i):
    q=urllib.parse.quote(i); out=[]; p=0; seen=0
    while True:
        d=web(f"https://huggingface.co/api/datasets/{q}/discussions?type=pull_request&status=open&p={p}")
        if d is None: return i,None
        if "error" in d: return i,dict(error=d["error"],open=[])
        x=d.get("discussions",[]); seen+=len(x); out+=[dict(num=z["num"],title=z["title"][:140],created=z["createdAt"][:10]) for z in x if z.get("isPullRequest") and z.get("status") in("open","draft")]; p+=1
        if not x or seen>=d.get("count",0): break
    name=i.split("/")[-1].lower()+".py"
    for z in out:
        d=web(f"https://huggingface.co/api/datasets/{q}/revision/refs%2Fpr%2F{z['num']}?blobs=true")
        if d is None: return i,None
        f=[(s["rfilename"],s.get("size") or 0) for s in d.get("siblings",[])]; z.update(error=d.get("error"),script=any(a.lower()==name for a,_ in f),files=len(f),data=[a for a,b in f if re.search(r"(?i)\.(parquet|arrow|jsonl?|csv|tsv|txt|zip|tar|gz|zst)$",a) and b][:400])
    return i,dict(open=out)
with ThreadPoolExecutor(6) as ex:
    for i,r in ex.map(go,Q):
        if r is not None: R[i]=r
json.dump(R,open(OUT,"w",encoding="utf-8"),indent=0,ensure_ascii=False); print(len(R),"of",len(R)+len([i for i in Q if i not in R]),"| with open requests",sum(bool(r["open"]) for r in R.values()),"| requests",sum(len(r["open"]) for r in R.values()),"|",round(time.time()-T0),"s")
for i,r in R.items():
    c=[z for z in r["open"] if not z.get("script") and not z.get("error") and z.get("data")]
    if c: print("*",i,L[i]["groups"],"fix so far:",L[i]["fix"],"|",[(z["num"],z["title"][:50],len(z["data"]),z["created"]) for z in c][:4])
