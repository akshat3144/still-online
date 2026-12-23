# Which popular datasets without a repair title once held a loading script? All 1,124, read through up to eleven old versions of each (first run: a random 120, missed_repairs.py). Only the lists of changes and the presence of the file are read.
import json,gzip,random,re,os,sys,time,threading,collections,warnings,concurrent.futures as cf; warnings.filterwarnings("ignore"); import requests; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
HERE=os.path.dirname(os.path.abspath(__file__)); D="data/"; J=lambda f:json.load(open(D+f,encoding="utf-8")); OUT=D+"tests/missed_repairs_all.json"; stop=time.time()+float(sys.argv[1])
NT=J("popular_new_tests.json"); H=[r for r in J("repair_census.json") if r["ok"] and r["id"] not in NT]
def isrep(i,t): t=t.lower(); return "convert dataset to parquet" in t or bool(re.search(r"(delete|remove|drop)\w*.{0,25}(\bscripts?\b|"+re.escape(i.split("/")[-1].lower())+r"\.py)",t))
N=[r["id"] for r in H if not any(isrep(r["id"],z[1]) for z in r["hits"])]; Q=sorted(N); print("without a repair title",len(N),"sampled",len(Q)); O=json.load(open(OUT if os.path.exists(OUT) else D+"tests/missed_repairs_120.json",encoding="utf-8")); loc=threading.local(); lock=threading.RLock()
last=[0.0]
def req(m,u):
    with lock:   # gentle: at most three requests a second
        w=last[0]+.33-time.time(); w>0 and time.sleep(w); last[0]=time.time()
    for n in range(7):
        if time.time()>stop: return None
        s=getattr(loc,"s",None)
        if s is None: s=loc.s=requests.Session(); s.headers["User-Agent"]="python-requests"
        try: r=s.request(m,u,timeout=30,allow_redirects=False)
        except requests.RequestException: loc.s=None; time.sleep(1+n); continue
        if r.status_code==429: time.sleep(min(int(r.headers.get("Retry-After","30") or 30)+1,120)); continue
        if r.status_code>=500: time.sleep(1+n); continue
        return r
    return None
def one(i):
    if i in O: return
    C=[]; u=f"https://huggingface.co/api/datasets/{i}/commits/main?limit=1000"
    while u and len(C)<2000:
        r=req("GET",u)
        if r is None: return
        if r.status_code in(301,302,307,308): u="https://huggingface.co"+r.headers["Location"] if r.headers["Location"].startswith("/") else r.headers["Location"]; continue
        if not r.ok: break
        C+=r.json(); u=r.links.get("next",{}).get("url")
    C=[dict(id=c["id"],date=c["date"][:10],title=c.get("title","")[:90],by=[a.get("user") for a in c.get("authors",[])][:2]) for c in C][::-1]   # oldest first
    if not C: 
        with lock: O[i]=dict(n=0)
        return
    pick=sorted({0,len(C)-1,*(round(k*(len(C)-1)/6) for k in range(1,6)),*(max([k for k,c in enumerate(C) if c["date"]<d],default=0) for d in("2023-07-01","2024-01-01","2024-07-01","2025-07-09"))}); seen={}
    for k in pick:
        r=req("HEAD",f"https://huggingface.co/datasets/{i}/resolve/{C[k]['id']}/{i.split('/')[-1]}.py")
        if r is None: return
        seen[k]=r.status_code in(200,302,307)
    had=[k for k in pick if seen[k]]; o=dict(n=len(C),had_script=bool(had),checked=[(C[k]["date"],seen[k]) for k in pick])
    if had:   # find the change that removed it
        a=max(had); b=min([k for k in pick if k>a],default=None)
        while b is not None and b-a>1:
            m=(a+b)//2; r=req("HEAD",f"https://huggingface.co/datasets/{i}/resolve/{C[m]['id']}/{i.split('/')[-1]}.py")
            if r is None: return
            if r.status_code in(200,302,307): a=m
            else: b=m
        if b is not None: o["removed_by"]=C[b]
    with lock:
        O[i]=o
        if len(O)%10==0: json.dump(O,open(OUT,"w",encoding="utf-8"))
with cf.ThreadPoolExecutor(4) as p: list(p.map(one,Q))
json.dump(O,open(OUT,"w",encoding="utf-8")); h={i:o for i,o in O.items() if o.get("had_script")}; print("read",len(O),"| once held a script:",len(h)); [print("  ",i,o.get("removed_by")) for i,o in h.items()]
