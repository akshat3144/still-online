# Are the converted copies really complete? Step 1: for every copy that the Hub does not mark as partial, save its file list, the script's text and what the README and dataset_infos.json say about subsets and splits. Reads only.
import json,csv,os,re,sys,time,threading,gzip,concurrent.futures as cf,warnings; warnings.filterwarnings("ignore"); import requests,yaml; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
D="data/"; J=lambda f:json.load(open(D+f,encoding="utf-8")); OUT=D+"tests/copies_raw.json.gz"; stop=time.time()+float(sys.argv[1])
R=list(csv.DictReader(open("results/popular_rescue_list.csv",encoding="utf-8-sig"))); pop=[r["dataset"] for r in R if r["status"].startswith("Full")]; W={}
for f in ("repair_wider_sample_raw.json","tests/random_79.json","tests/redo_random_out.json","tests/redo2_random_out.json"): W.update({r["id"]:r for r in J(f)})
G={}
for g,z in (("popular",pop),("random",[i for i,r in W.items() if r.get("full_copy")]),("labelled",[r["id"] for r in J("labelled_repairs.json") if r.get("full_copy")])):
    print(g,len(z)); [G.setdefault(i,[]).append(g) for i in z]
O=json.load(gzip.open(OUT,"rt",encoding="utf-8")) if os.path.exists(OUT) else {}; loc=threading.local(); lock=threading.Lock()
def get(u):
    for n in range(9):
        if time.time()>stop: return None
        s=getattr(loc,"s",None)
        if s is None: s=loc.s=requests.Session()
        try: r=s.get(u,timeout=30)
        except requests.RequestException: loc.s=None; time.sleep(1+n); continue
        if r.status_code==429: time.sleep(min(int(r.headers.get("Retry-After","30") or 30)+1,120)); continue
        if r.status_code>=500: time.sleep(1+n); continue
        return r
def one(i):
    if i in O or time.time()>stop: return
    F=[]; u=f"https://huggingface.co/api/datasets/{i}/tree/refs%2Fconvert%2Fparquet?recursive=true"
    while u:
        r=get(u)
        if r is None: return
        if not r.ok: F=None; break
        F+=[(x["path"],x.get("size",0)) for x in r.json() if x.get("type")=="file"]; u=r.links.get("next",{}).get("url")
    raw={}
    for k,p in (("readme","README.md"),("infos","dataset_infos.json"),("script",i.split("/")[-1]+".py")):
        r=get(f"https://huggingface.co/datasets/{i}/resolve/main/{p}")
        if r is None: return
        raw[k]=r.content.decode("utf-8","replace") if r.ok else ""
    m=re.match(r"\s*---\s*\n(.*?)\n---",raw["readme"],re.S); y={}
    if m:
        try: y=yaml.safe_load(m[1]) or {}
        except Exception: y={}
    y={k:y.get(k) for k in ("dataset_info","configs","config_names") if isinstance(y,dict) and y.get(k)}
    try: inf={k:{s:(v or {}).get("num_examples") for s,v in ((c or {}).get("splits") or {}).items()} for k,c in json.loads(raw["infos"]).items()} if raw["infos"] else {}
    except Exception: inf={}
    with lock:
        O[i]=dict(groups=G[i],files=F,yaml=json.loads(json.dumps(y,default=str)),infos=inf,script=raw["script"])
        if len(O)%20==0: json.dump(O,gzip.open(OUT,"wt",encoding="utf-8"))
with cf.ThreadPoolExecutor(6) as p: list(p.map(one,list(G)))
json.dump(O,gzip.open(OUT,"wt",encoding="utf-8")); print("saved",len(O),"of",len(G),"| no copy list:",sum(v["files"] is None for v in O.values()),"| no script text:",[i for i,v in O.items() if not v["script"]][:8])
