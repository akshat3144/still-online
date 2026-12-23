# Does reading a dataset's own files give the same data as its old script did? Uses stranded datasets that have both a complete backup copy (made by the Hub with the script) and data files of their own. Rows from one or two own files are looked up in the backup copy.
import csv,json,os,re,sys,tempfile,time,collections; part,of,stop=int(sys.argv[1]),int(sys.argv[2]),time.time()+float(sys.argv[3])
os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","same"+str(part)),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1")
import datasets,logging,requests; from itertools import islice; datasets.disable_progress_bars(); logging.disable(logging.CRITICAL); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); D="data/"
SKIP=re.compile(r"(?i)(dataset_infos?|config|package|vocab|checksums?|urls?|requirements|license|readme|dummy|stats|languages?)[^/]*\.(json|txt|csv|zip)$"); K=(("parquet",r"\.parquet$"),("json",r"\.(jsonl?|ndjson)(\.(gz|bz2|xz))?$"),("csv",r"\.(csv|tsv)(\.(gz|bz2|xz))?$"),("text",r"\.txt(\.(gz|bz2|xz))?$"),("arrow",r"\.arrow$")); S=requests.Session(); S.headers["User-Agent"]="research-pilot"; NET=r"(?i)connect|reset|timed|429|closed|50[234]"
def api(i,rev):
    global S; F=[]; u=f"https://huggingface.co/api/datasets/{i}/tree/{rev}?recursive=true"
    for _ in range(4):
        for k in range(9):
            try: r=S.get(u,timeout=20)
            except requests.RequestException: S=requests.Session(); S.headers["User-Agent"]="research-pilot"; time.sleep(1+k); continue
            if r.status_code==429: time.sleep(int(r.headers.get("Retry-After","20"))+1); continue
            break
        else: return F
        if not r.ok: return F
        F+=[(x["size"],x["path"]) for x in r.json() if x.get("type")=="file"]; u=r.links.get("next",{}).get("url")
        if not u: break
    return F
def rows(kind,url,n,**ex):
    last=""
    for k in range(6):
        try:
            d=datasets.load_dataset(kind,data_files=url,split="train",streaming=True,**ex)
            if d.features and any(type(f).__name__ in("Image","Audio","Video") for f in d.features.values()): d=d.decode(False)
            return list(islice(d,n)),""
        except Exception as e:
            last=" ".join(str(e).split())[:110]
            if re.search(NET,last): time.sleep(1.5*(k+1)); continue
            return None,last
    return None,last
norm=lambda v:re.sub(r"\s+"," ",str(v)).strip()
def flat(v):
    if isinstance(v,dict): return [y for x in v.values() for y in flat(x)]
    if isinstance(v,(list,tuple)): return [y for x in v for y in flat(x)]
    return [norm(v)] if v is not None and not isinstance(v,bytes) else []
import ast
def flat2(v,d=0):
    """All single values in a row, as text. Text cells that hold a list or a dictionary are opened as well."""
    if isinstance(v,dict): return [y for x in v.values() for y in flat2(x,d)]
    if isinstance(v,(list,tuple)): return [y for x in v for y in flat2(x,d)]
    if v is None or isinstance(v,bytes): return []
    t=norm(v)
    if d<2 and isinstance(v,str) and t[:1] in "[{" and t[-1:] in "]}":
        for f in (json.loads,ast.literal_eval):
            try: return flat2(f(v),d+1)
            except Exception: pass
    return [t] if t else []
tok=lambda p:{re.sub(r"\d+$","",t) or t for t in re.split(r"[\W_]+",p.lower())}-{"data","json","jsonl","csv","tsv","txt","gz","parquet","default","processed",""}
pop=[r["dataset"] for r in csv.DictReader(open("results/popular_rescue_list.csv",encoding="utf-8-sig")) if r["status"].startswith("Full")]; rnd=[r["id"] for f in ("repair_wider_sample_raw.json","tests/random_79.json") for r in json.load(open(D+f,encoding="utf-8")) if r.get("full_copy")]; ALL=list(dict.fromkeys(pop+rnd)); Q=[i for i in ALL if i not in {r["id"] for p in (0,1,2) if os.path.exists(D+f"tests/same2_{p}.json") for r in json.load(open(D+f"tests/same2_{p}.json",encoding="utf-8"))}][part::of]; out=D+f"tests/same2_{part}.json"; SKIPPED={r["id"] for p in(0,1,2) if os.path.exists(D+f"tests/same_data_{p}.json") for r in json.load(open(D+f"tests/same_data_{p}.json",encoding="utf-8")) if r["outcome"]=="no readable data files of its own"}; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R}
for i in Q:
    if i in done: continue
    if time.time()>stop: break
    o=dict(id=i,group="popular" if i in pop else "random")
    if i in SKIPPED: o["outcome"]="no readable data files of its own"; R.append(o); continue
    F=[(s,p) for s,p in api(i,"main") if s>200 and not SKIP.search(p)]; G=[(s,p,k) for s,p in F for k,c in K if re.search(c,p,re.I)]
    if not G: o["outcome"]="no readable data files of its own"; R.append(o); json.dump(R,open(out,"w",encoding="utf-8")); continue
    c=collections.Counter(); [c.update({k:s}) for s,p,k in G]; kind=c.most_common(1)[0][0]; g=sorted((s,p) for s,p,k in G if k==kind and s<30e6); P=[(s,p) for s,p in api(i,"refs%2Fconvert%2Fparquet") if p.endswith(".parquet")]; o["type"]=kind
    if not g or not P: o["outcome"]="files too large to compare" if not g else "no copy found"; R.append(o); json.dump(R,open(out,"w",encoding="utf-8")); continue
    best=None
    for s,p in dict.fromkeys([g[len(g)//2],g[-1]]):
        a,err=rows(kind,f"hf://datasets/{i}/"+re.sub(r"([\[\*\?])",r"[\1]",p),100,**({"delimiter":"\t"} if ".tsv" in p.lower() else {}))
        if not a: o["error"]=err or "no rows"; continue
        C=sorted((x for x in P if x[0]<130e6),key=lambda x:(-len(tok(p)&tok(x[1])),x[0]))[:7]; ours=[set(flat2(r)) for r in a]; big=["\n".join(sorted(v,key=len,reverse=True))[:200000] for v in ours]; bestrow=[(0,0)]*len(a); seen=0; cols=0; used=[]
        for s2,q in C:
            b,err=rows("parquet",f"hf://datasets/{i}@refs%2Fconvert%2Fparquet/{q}",60000)
            if not b: continue
            seen+=len(b); used.append(q); sh=[k for k in a[0] if k in b[0]]; cols=max(cols,len(sh)/max(1,len(b[0]))); idx=collections.defaultdict(list); L=[]
            for n,r in enumerate(b):
                v=[x for x in flat2(r)]; L.append(v)
                for x in set(v):
                    if len(x)>=12 and len(idx[x])<40: idx[x].append(n)
            for n,v in enumerate(ours):
                if bestrow[n][0]>=.999: continue
                c=collections.Counter(m for x in v if len(x)>=12 for m in idx.get(x,()))
                if not c:   # rows without longer text: look for a row that agrees on every shared column
                    if sh and not any(len(x)>=12 for x in v): c=collections.Counter(m for m,r in enumerate(b[:20000]) if all(norm(r.get(k))==norm(a[n].get(k)) for k in sh))
                for m,_ in c.most_common(6):
                    w=[x for x in L[m]]; got=sum(x in v or (len(x)>=4 and x in big[n]) for x in w)/max(1,len(w)); bestrow[n]=max(bestrow[n],(got,1))
            if all(x[1] for x in bestrow) and sum(x[0] for x in bestrow)/len(a)>=.95: break
        f=sum(x[1] for x in bestrow)/len(a); g=sum(x[0] for x in bestrow if x[1])/max(1,sum(x[1] for x in bestrow)); r=dict(file=p,rows=len(a),rows_found=round(f,3),values_covered=round(g,3),columns_covered=round(cols,2),compared_with=seen,copy_files=used[:3])
        if best is None or f*g>best[0]: best=(f*g,r)
        if f>=.98 and g>=.95: break
    if best: o.update(best[1]); f,g=o["rows_found"],o["values_covered"]; o["outcome"]="same content" if f>=.98 and g>=.95 else "same rows, script added or changed fields" if f>=.98 else "partly" if f>.1 else "not found in the parts compared"
    else: o["outcome"]="own file could not be read"
    R.append(o); json.dump(R,open(out,"w",encoding="utf-8")); print(json.dumps(o)[:260])
print("part",part,"done",len(R),"of",len(Q))
