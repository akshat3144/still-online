# Restricted popular datasets with a viewer label: does the public file list show a loading script (<name>.py in the main folder)? The files themselves need permission, but the list does not. Saves as it goes and continues where it stopped.
import json,os,sys,time,threading,collections,concurrent.futures as cf; import requests; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); D="data/"; out=D+"popular_labelled_restricted.json"; stop=time.time()+float(sys.argv[1]); Q=[i for i,v in json.load(open(D+"popular_labelled_checked.json",encoding="utf-8")).items() if v[1]=="restricted"]; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else {}; loc=threading.local(); lock=threading.Lock()
def state(i):
    u=f"https://huggingface.co/api/datasets/{i}/tree/main"; name=i.split("/")[-1]+".py"
    for page in range(200):
        for k in range(12):
            if time.time()>stop: return None
            s=getattr(loc,"s",None)
            if s is None: s=loc.s=requests.Session(); s.headers["User-Agent"]="research-pilot"
            try: r=s.get(u,timeout=25)
            except requests.RequestException: loc.s=None; time.sleep(.5+k); continue
            if r.status_code==429: time.sleep(int(r.headers.get("Retry-After","30"))+1); continue
            if r.status_code>=500: time.sleep(1+k); continue
            break
        else: return None
        if r.status_code in (401,403,404): return "gone" if r.headers.get("X-Error-Code") in ("RepoNotFound","RevisionNotFound","EntryNotFound") or r.status_code!=403 else "hidden"
        if any(x.get("type")=="file" and x["path"]==name for x in r.json()): return "script"
        u=r.links.get("next",{}).get("url")
        if not u: return "none"
    return "long list"
def one(i):
    z=state(i)
    if z:
        with lock:
            R[i]=z
            if len(R)%50==0: json.dump(R,open(out+".tmp","w",encoding="utf-8")); os.replace(out+".tmp",out)
with cf.ThreadPoolExecutor(3) as p: list(p.map(one,[i for i in Q if i not in R]))
json.dump(R,open(out+".tmp","w",encoding="utf-8")); os.replace(out+".tmp",out); print(len(R),"of",len(Q),dict(collections.Counter(R.values())),[i for i,v in R.items() if v not in("none",)])
