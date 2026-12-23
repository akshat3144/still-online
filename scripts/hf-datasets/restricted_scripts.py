# Restricted datasets in the random samples: their file lists are public, so it can be seen whether they hold a loading script. No assumption is needed.
import json,os,sys,time,threading,concurrent.futures as cf,warnings; warnings.filterwarnings("ignore"); import requests; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
D="data/"; J=lambda f:json.load(open(D+f,encoding="utf-8")); OUT=D+"tests/restricted_scripts.json"; stop=time.time()+float(sys.argv[1]); Q={}
for v in J("wider_sample_2600.json"):
    if v["state"] not in ("script","none"): Q[v["id"]]=("without label",v["created"][:4],v["state"])
for f in ("labelled_sample_3000.json","labelled_sample_7000.json","labelled_by_year.json"):
    for i,(y,s) in J(f).items():
        if s not in ("script","none"): Q[i]=("with label",y,s)
import collections; print(len(Q),collections.Counter((a,c) for a,_,c in Q.values())); O=json.load(open(OUT,encoding="utf-8")) if os.path.exists(OUT) else {}; loc=threading.local(); lock=threading.RLock()
def one(i):
    if i in O or time.time()>stop: return
    for n in range(12):
        if time.time()>stop: return
        s=getattr(loc,"s",None)
        if s is None: s=loc.s=requests.Session()
        try: r=s.get(f"https://huggingface.co/api/datasets/{i}",timeout=30)
        except requests.RequestException: loc.s=None; time.sleep(.6+.4*n); continue
        if r.status_code==429: time.sleep(min(int(r.headers.get("Retry-After","30") or 30)+1,90)); continue
        if r.status_code>=500: time.sleep(1+n); continue
        break
    else: return
    if r.ok:
        o=r.json(); F=[x["rfilename"] for x in o.get("siblings") or []]; st="script" if o["id"].split("/")[-1]+".py" in F or i.split("/")[-1]+".py" in F else "none" if F else "no list"
    else: st="status "+str(r.status_code)
    with lock:
        O[i]=dict(group=Q[i][0],year=Q[i][1],was=Q[i][2],now=st)
        if len(O)%20==0: json.dump(O,open(OUT,"w",encoding="utf-8"),indent=0)
with cf.ThreadPoolExecutor(3) as p: list(p.map(one,list(Q)))
json.dump(O,open(OUT,"w",encoding="utf-8"),indent=0); print("read",len(O),"of",len(Q),collections.Counter((o["group"],o["now"]) for o in O.values())); print([i for i,o in O.items() if o["now"] not in ("none",)][:20])
