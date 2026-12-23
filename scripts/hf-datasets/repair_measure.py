# Repair measurement: "three" opens three main-data files per rescued dataset; "sample" checks backup Parquet copy and own files for random broken datasets. Same strict rules as raw_rescue_strict.py; one row is read, no dataset code is run.
# "own" repeats the strict own-files test with the complete file list (the older script stopped after 3 pages).
# usage: repair_measure.py three|sample|own input.json part of out.json
import os,sys,json,time,tempfile,threading,collections,re
mode,src,part,of,out=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","m"+str(part)),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1"); os.environ.pop("HF_TOKEN",None)
# as in audio_check.py: an empty torchcodec placeholder (datasets only checks it exists; nothing is decoded) and the real torch from the main Python
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"audio_placeholder")); sys.path.append(os.path.join(sys.base_prefix,"Lib","site-packages"))
import requests,datasets,logging; datasets.disable_progress_bars(); logging.disable(logging.CRITICAL); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
K=(("parquet",r"\.parquet$"),("json",r"\.(jsonl?|ndjson)(\.(gz|bz2|xz|zst|lz4))?$"),("csv",r"\.(csv|tsv)(\.(gz|bz2|xz|zst))?$"),("arrow",r"\.(arrow|feather)$"),("text",r"\.txt(\.(gz|bz2|xz|zst))?$"),("webdataset",r"\.tar$"),("zip",r"\.zip$")); SKIP=re.compile(r"(?i)(dataset_infos?|config|package|vocab|requirements|license|readme|dummy|stats|metadata_schema|languages?)[^/]*\.(json|txt|csv|zip)$")
T=K+(("tar.gz",r"\.(tar\.gz|tgz|tar\.bz2|tar\.xz|7z|rar|gz|zst|xz)$"),("media",r"\.(jpe?g|png|webp|gif|wav|mp3|flac|ogg|opus|mp4|webm|mkv|avi)$"),("binary",r"\.(h5|hdf5|npz|npy|pt|bin|pkl|tfrecord|nc|mat|dat|sqlite|db)$"))
INNER=K[:5]+(("media",r"\.(jpe?g|png|webp|wav|mp3|flac|mp4|webm|mkv|avi)$"),); BIG=60e6
S=requests.Session(); S.headers["User-Agent"]="research-pilot"
def get(u):
    global S
    last=None
    for k in range(12):
        try: r=S.get(u,timeout=30)
        except requests.RequestException as e: last=type(e).__name__; S=requests.Session(); S.headers["User-Agent"]="research-pilot"; time.sleep(1+k); continue
        if r.status_code==429:
            m=re.search(r"t=(\d+)",r.headers.get("RateLimit","")); w=r.headers.get("Retry-After") or (m.group(1) if m else 60); time.sleep(min(int(float(w))+3,310)); last="429"; continue
        if r.status_code>=500: last=str(r.status_code); time.sleep(2+2*k); continue
        return r
    raise RuntimeError("API unreachable: "+str(last))
def tree(i,rev):
    F=[]; u=f"https://huggingface.co/api/datasets/{i}/tree/{rev}?recursive=true"
    for _ in range(int(os.environ.get("MAXPAGES",1500))):
        r=get(u)
        if r.status_code==404: return None,"404"
        if not r.ok: return None,"HTTP "+str(r.status_code)
        F+=[(x.get("size",0),x["path"]) for x in r.json() if x.get("type")=="file"]; u=r.links.get("next",{}).get("url")
        if not u: return F,""
    return F,"listing cut: main type judged on the first files only"
def clean(e): return type(e).__name__+": "+" ".join(str(e).split())[:200]
NET=r"(?i)connect|timed? ?out|reset|429|too many|50[234]|not a socket|readerror|server disconnected|remote end|client has been closed"
def row(kind,url,extra):
    last=""
    for k in range(5):
        try:
            d=datasets.load_dataset(kind,data_files=url,split="train",streaming=True,**extra)
            try: d=d.decode(False)
            except Exception: pass
            x=next(iter(d),None)
            return (x is not None and len(x)>0),(str(len(x))+" columns" if x else "no rows"),([str(c)[:60] for c in list(x)[:25]] if x else [])
        except Exception as e:
            last=clean(e)
            if re.search(NET,last): time.sleep(30 if "429" in last else 1.5*(k+1)); continue
            return False,last,[]
    return False,"unreachable "+last,[]
def kind_of(F):
    G=collections.defaultdict(list)
    for s_,p in F:
        if s_<=100 or p.endswith((".py",".md",".gitattributes")) or SKIP.search(p): continue
        G[next((k for k,c in T if re.search(c,p,re.I)),"other")].append((s_,p))
    tot=sum(a for v in G.values() for a,_ in v) or 1; share={k:sum(a for a,_ in v)/tot for k,v in G.items()}
    return G,{k:round(v,3) for k,v in sorted(share.items(),key=lambda x:-x[1])[:3]},(max(share,key=share.get) if share else None)
OPENABLE=set(dict(K))|{"media"}
# paths are passed as they are (percent-encoding them makes the library look for a file that does not exist); only glob characters are escaped
def lit(p): return re.sub(r"([\[\*\?])",r"[\1]",p)
def try_file(i,main,p,size):
    url=f"hf://datasets/{i}/"+lit(p); k2,ex=main,{}; o=dict(file=p,mb=round(size/1e6,3))
    if main=="media": k2="imagefolder" if re.search(r"(?i)\.(jpe?g|png|webp|gif)$",p) else "audiofolder" if re.search(r"(?i)\.(wav|mp3|flac|ogg|opus)$",p) else "videofolder"
    if main=="csv" and ".tsv" in p.lower(): ex={"delimiter":"\t"}
    if main=="zip":
        for k in range(4):
            try:
                import zipfile; from huggingface_hub import HfFileSystem
                z=[q for q in zipfile.ZipFile(HfFileSystem(token=False).open(f"datasets/{i}/{p}")).infolist() if q.file_size>50 and not q.is_dir() and "__MACOSX" not in q.filename]; H=collections.defaultdict(int)
                for q in z: H[next((n for n,c in INNER if re.search(c,q.filename,re.I)),"other")]+=q.file_size
                k2=max(H,key=H.get) if H else "other"; q=min((x for x in z if re.search(dict(INNER).get(k2,"$^"),x.filename,re.I)),key=lambda x:x.file_size,default=None)
                if q is None: o.update(ok=False,detail="archive of another type: "+", ".join(sorted({os.path.splitext(x.filename)[1] for x in z})[:8])); return o
                o["member"]=q.filename; url="zip://"+q.filename+"::"+url; ex={"delimiter":"\t"} if q.filename.lower().endswith(".tsv") else {}
                if k2=="media": k2="audiofolder" if re.search(r"(?i)\.(wav|mp3|flac)$",q.filename) else "videofolder" if re.search(r"(?i)\.(mp4|webm|mkv|avi)$",q.filename) else "imagefolder"
                break
            except Exception as e:
                if re.search(NET,clean(e)) and k<3: time.sleep(3*(k+1)); continue
                o.update(ok=False,detail=clean(e)); return o
    ok,d,cols=row(k2,url,ex); o.update(ok=ok,kind=k2,detail=d,columns=cols); return o
def top(p): return p.split("/")[0] if "/" in p else ""
def three(i):
    F,err=tree(i,"main")
    if F is None: return dict(id=i,error="file list: "+err)
    G,share,main=kind_of(F); D=collections.defaultdict(list)
    if main not in OPENABLE: return dict(id=i,main=main,share=share,files=len(F),listing_note=err,tested=0,opened=0,results=[],note="main type not openable by a standard reader")
    for s_,p in G[main]:
        if not (os.environ.get("EXCLUDE") and re.search(os.environ["EXCLUDE"],p)): D[os.path.dirname(p)].append((s_,p))   # side files found by eye
    # order folders so that different top-level folders come first, spread over the sorted list
    tops=collections.defaultdict(list)
    for d in sorted(D): tops[d.split("/")[0]].append(d)
    keys=sorted(tops); n=len(keys)
    if n>3: keys=[keys[0],keys[n//2],keys[-1]]+[k for j,k in enumerate(keys) if j not in (0,n//2,n-1)]
    Q={}
    for t in keys:
        ds=tops[t]; m=len(ds); Q[t]=[ds[m//2]]+[d for j,d in enumerate(ds) if j!=m//2]
    order=[]; j=0
    while len(order)<len(D):
        for t in keys:
            if j<len(Q[t]): order.append(Q[t][j])
        j+=1
    def ranked(v):
        small=sorted(x for x in v if x[0]<=BIG); q=len(small)//4
        return small[q:]+small[:q][::-1]+sorted(x for x in v if x[0]>BIG)
    R={d:ranked(D[d]) for d in order}; pick=[]; j=0
    while len(pick)<3 and any(j<len(R[d]) for d in order):
        for d in order:
            if j<len(R[d]) and len(pick)<3: pick.append(R[d][j])
        j+=1
    res=[try_file(i,main,p,s_) for s_,p in pick]
    return dict(id=i,main=main,share=share,files=len(F),listing_note=err,main_files=len(G[main]),main_folders=len(D),tested=len(res),opened=sum(r["ok"] for r in res),results=res)
def copy_check(i):
    F,err=tree(i,"refs%2Fconvert%2Fparquet")
    if F is None: return dict(exists=False,note="no branch" if err=="404" else err)
    g=sorted((s_,p) for s_,p in F if p.endswith(".parquet"))
    if not g: return dict(exists=False,note="branch without parquet files")
    o=dict(exists=True,files=len(g),partial=any(seg.startswith("partial-") for _,p in g for seg in p.split("/")[:-1]),opens=False,note=err)
    # smallest file first; if a file holds no rows (an empty split), try the next ones
    for s_,p in g[:6]:
        url=f"hf://datasets/{i}@refs%2Fconvert%2Fparquet/{lit(p)}"; ok,d,cols=row("parquet",url,{}); o.update(file=p,mb=round(s_/1e6,3),detail=d,columns=cols,opens=ok)
        if ok or d!="no rows": break
    return o
def sample(i):
    o=dict(id=i); c=o["copy"]=copy_check(i)
    F,err=tree(i,"main")
    if F is None: o["error"]="file list: "+err; return o
    G,share,main=kind_of(F); o.update(files=len(F),share=share,main=main,other_files=[p for _,p in F if not p.endswith((".py",".md",".gitattributes"))][:12],listing_note=err)
    o["full_copy"]=bool(c["exists"] and not c["partial"] and c["opens"])
    if o["full_copy"]: return o
    if main is None: o["only_script"]=True; return o
    o["own"]=own_files(i,G,main); return o
def own_files(i,G,main):
    own=dict(works=False,tried=[])
    if main not in OPENABLE: own["note"]="main type not openable by a standard reader"; return own
    D=collections.Counter()
    for a,p in G[main]: D[top(p)]+=a
    t=D.most_common(1)[0][0]; g=sorted((a,p) for a,p in G[main] if top(p)==t)
    for a,p in list(dict.fromkeys([g[len(g)//4],g[len(g)//2],g[0]]))[:3]:
        if a>BIG and main in ("json","csv","text"):
            small=[x for x in g if x[0]<=BIG]
            if small: a,p=small[len(small)//2]
        r=try_file(i,main,p,a); own["tried"].append(r)
        if r["ok"]: own["works"]=True; break
    return own
def own_only(i):
    F,err=tree(i,"main")
    if F is None: return dict(id=i,error="file list: "+err)
    G,share,main=kind_of(F); return dict(id=i,files=len(F),listing_note=err,share=share,main=main,own=own_files(i,G,main) if main else None)
if __name__=="__main__":
    items=[x[0] if isinstance(x,list) else x for x in json.load(open(src,encoding="utf-8"))][part::of]
    R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R}; f={"three":three,"sample":sample,"own":own_only}[mode]
    for i in items:
        if i in done: continue
        box={}
        def work():
            try: box["r"]=f(i)
            except Exception as e: box["r"]=dict(id=i,error=clean(e))
        th=threading.Thread(target=work,daemon=True); th.start(); th.join(float(os.environ.get("TMO",420)))
        R.append(box.get("r") or dict(id=i,error="no answer within the time limit")); json.dump(R,open(out+".tmp","w",encoding="utf-8")); os.replace(out+".tmp",out); print(len(R),i)
    os._exit(0)
