# Do datasets WITH a viewer label ever need a loading script? Second part, by creation year: 2,500 more labelled datasets each from 2022 and 2023 and 1,200 each from 2024 and 2025 (seed 2028), after a plain random sample (labelled_sample.py) had shown that such cases are old. Same test. Saves as it goes and continues where it stopped.
import gzip,json,os,random,sys,time,collections,threading,concurrent.futures as cf; import requests; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); D="data/"; out=D+"labelled_by_year.json"; stop=time.time()+float(sys.argv[1]); L=[x for x in json.load(gzip.open(D+"all_datasets_before_july2025.json.gz","rt",encoding="utf-8")) if x[2]]; done={i for f in ("labelled_sample_3000.json","labelled_sample_7000.json") if os.path.exists(D+f) for i in json.load(open(D+f,encoding="utf-8"))}; random.seed(2028); Q=[x for y,n in (("2022",2500),("2023",2500),("2024",1200),("2025",1200)) for x in random.sample([x for x in L if x[1][:4]==y and x[0] not in done],n)]; random.shuffle(Q); R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else {}; loc=threading.local(); lock=threading.Lock()
def state(i):
    """script / none / restricted / gone, from the answer for the file <name>.py (nothing is downloaded)"""
    for k in range(8):
        if time.time()>stop: return None
        s=getattr(loc,"s",None)
        if s is None: s=loc.s=requests.Session(); s.headers["User-Agent"]="research-pilot"
        try:
            r=s.head(f"https://huggingface.co/datasets/{i}/resolve/main/{i.split('/')[-1]}.py",timeout=20,allow_redirects=False)
            for _ in range(3):   # a dataset that was renamed answers with a redirect to its new name: look there
                if r.status_code in (301,302,307,308) and r.headers.get("Location","").startswith("/datasets/"): r=s.head("https://huggingface.co"+r.headers["Location"],timeout=20,allow_redirects=False)
        except requests.RequestException: loc.s=None; time.sleep(.5+k); continue
        if r.status_code==429: time.sleep(int(r.headers.get("Retry-After","30"))+1); continue
        if r.status_code>=500: time.sleep(1+k); continue
        c=r.headers.get("X-Error-Code",""); return "script" if r.status_code in (200,301,302,307,308) else "none" if c=="EntryNotFound" else "restricted" if c=="GatedRepo" or r.status_code==403 else "gone" if c in("RepoNotFound","RevisionNotFound") or r.status_code==401 else f"HTTP {r.status_code} {c}"
    return None
def one(x):
    z=state(x[0])
    if z:
        with lock:
            R[x[0]]=[x[1][:4],z]
            if len(R)%50==0: json.dump(R,open(out+".tmp","w",encoding="utf-8")); os.replace(out+".tmp",out)
with cf.ThreadPoolExecutor(4) as p: list(p.map(one,[x for x in Q if x[0] not in R]))
json.dump(R,open(out+".tmp","w",encoding="utf-8")); os.replace(out+".tmp",out); print(len(R),"of",len(Q),dict(collections.Counter(v[1] for v in R.values())),[i for i,v in R.items() if v[1]=="script"][:20])
