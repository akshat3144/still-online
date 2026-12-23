# Datasets that only our method opens: complete file lists and script texts, so that every part of a dataset can be tested. Reads only.
import json,csv,gzip,os,re,sys,time,threading,concurrent.futures as cf,warnings; warnings.filterwarnings("ignore"); import requests; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
D="data/"; J=lambda f:json.load(open(D+f,encoding="utf-8")); OUT=D+"tests/own_lists.json.gz"; stop=time.time()+float(sys.argv[1]); V=J("tests/copies_verdict.json"); O2={r["id"]:r for r in J("tests/incomplete_own.json")}; W={}
for f in ("repair_wider_sample_raw.json","tests/random_79.json","tests/redo_random_out.json","tests/redo2_random_out.json"): W.update({r["id"]:r for r in J(f)})
G={}
for r in csv.DictReader(open("results/popular_rescue_list.csv",encoding="utf-8-sig")):
    if r["status"].startswith("Opens from"): G.setdefault(r["dataset"],[]).append("popular")
    elif r["status"].startswith(("No ready way; data files","Only a partial")): G.setdefault(r["dataset"],[]).append("popular, not opened so far")
for i,r in W.items():
    if not (r.get("full_copy") and V[i]["complete"]) and ((r.get("own") or {}).get("works") or (i in O2 and O2[i]["works"])): G.setdefault(i,[]).append("random")
    elif not (r.get("full_copy") and V[i]["complete"]) and not r.get("only_script"): G.setdefault(i,[]).append("random, not opened so far")
for r in J("labelled_repairs.json"):
    if not r.get("full_copy") and (r.get("own") or {}).get("works"): G.setdefault(r["id"],[]).append("labelled")
    elif not r.get("full_copy") and not r.get("only_script"): G.setdefault(r["id"],[]).append("labelled, not opened so far")
for i,v in V.items():
    if not v["complete"] and i not in G: G[i]=["copy incomplete"]
print(len(G),"datasets"); O=json.load(gzip.open(OUT,"rt",encoding="utf-8")) if os.path.exists(OUT) else {}; loc=threading.local(); lock=threading.RLock()
def get(u):
    for n in range(14):
        if time.time()>stop: return None
        s=getattr(loc,"s",None)
        if s is None: s=loc.s=requests.Session()
        try: r=s.get(u,timeout=30)
        except requests.RequestException: loc.s=None; time.sleep(.6+.4*n); continue
        if r.status_code==429: time.sleep(min(int(r.headers.get("Retry-After","30") or 30)+1,90)); continue
        if r.status_code>=500: time.sleep(1+n); continue
        return r
def one(i):
    if i in O or time.time()>stop: return
    F=[]; u=f"https://huggingface.co/api/datasets/{i}/tree/main?recursive=true&limit=1000"
    while u:
        r=get(u)
        if r is None or not r.ok: return
        F+=[(x["path"],x.get("size",0)) for x in r.json() if x.get("type")=="file"]; u=r.links.get("next",{}).get("url") if len(F)<9000 else None   # the first 9,000 files are enough to draw from
    r=get(f"https://huggingface.co/datasets/{i}/resolve/main/{i.split('/')[-1]}.py")
    if r is None: return
    with lock: O[i]=dict(groups=G[i],files=F,script=r.text if r.ok else ""); print(i,len(F),"files")
    with lock: json.dump(O,gzip.open(OUT,"wt",encoding="utf-8"))
with cf.ThreadPoolExecutor(5) as p: list(p.map(one,list(G)))
print("saved",len(O),"of",len(G))
