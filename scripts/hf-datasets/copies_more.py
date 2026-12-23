# Are the converted copies really complete? More evidence for every unmarked copy: when it was made and whether the dataset changed later, how large the dataset's own files are, and which columns of the copy hold bytes (pictures, sound). Reads only.
import json,gzip,io,os,re,sys,time,threading,urllib.parse,concurrent.futures as cf,warnings; warnings.filterwarnings("ignore"); import requests,pyarrow.parquet as pq,pyarrow as pa; sys.path.insert(0,"scripts/hf-datasets"); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
U="data/tests/"; C=json.load(gzip.open(U+"copies_raw.json.gz","rt",encoding="utf-8")); OUT=U+"copies_more.json.gz"; stop=time.time()+float(sys.argv[1]); O=json.load(gzip.open(OUT,"rt",encoding="utf-8")) if os.path.exists(OUT) else {}; loc=threading.local(); lock=threading.RLock()
src=open("scripts/hf-datasets/copies_rows.py",encoding="utf-8").read(); exec(src[src.index("class Tail"):src.index("def one(j)")])
def get(u,**k):
    for n in range(14):
        if time.time()>stop: return None
        s=getattr(loc,"s",None)
        if s is None: s=loc.s=requests.Session()
        try: r=s.get(u,timeout=30,**k)
        except requests.RequestException: loc.s=None; time.sleep(.6+.4*n); continue
        if r.status_code==429: time.sleep(min(int(r.headers.get("Retry-After","30") or 30)+1,120)); continue
        if r.status_code>=500: time.sleep(1+n); continue
        return r
def types(i,p,size):
    want=min(size,1<<16)
    for _ in range(3):
        r=get(f"https://huggingface.co/datasets/{i}/resolve/refs%2Fconvert%2Fparquet/{urllib.parse.quote(p)}",headers={"Range":f"bytes={size-want}-{size-1}"})
        if r is None or not r.ok: return None
        b=r.content; need=int.from_bytes(b[-8:-4],"little")+8
        if need<=len(b): break
        want=min(size,need+64)
    m=pq.read_metadata(Tail(size,b[-want:])); s=m.schema.to_arrow_schema(); hasb=lambda t:pa.types.is_binary(t) or pa.types.is_large_binary(t) or (pa.types.is_struct(t) and any(hasb(t.field(k).type) for k in range(t.num_fields))) or (pa.types.is_list(t) and hasb(t.value_type)); return dict(file=p,rows=m.num_rows,bytes=size,columns={f.name:str(f.type)[:60] for f in s},binary=[f.name for f in s if hasb(f.type)])
def one(i):
    if i in O or time.time()>stop: return
    o={}
    r=get(f"https://huggingface.co/api/datasets/{i}/commits/refs%2Fconvert%2Fparquet?limit=5"); 
    if r is None: return
    o["copy_dates"]=[c["date"][:10] for c in r.json()] if r.ok else []
    r=get(f"https://huggingface.co/api/datasets/{i}/commits/main?limit=60")
    if r is None: return
    o["changes"]=[(c["date"][:10],c.get("title","")[:80]) for c in r.json()] if r.ok else []
    r=get(f"https://huggingface.co/api/datasets/{i}/tree/main?recursive=true&limit=1000")
    if r is None: return
    o["own"]=[(x["path"],x.get("size",0)) for x in r.json() if x.get("type")=="file"] if r.ok else []; o["own_more"]=bool(r.ok and r.links.get("next")); F=[(p,s) for p,s in C[i]["files"] if p.endswith(".parquet")]; d={}; [d.setdefault("/".join(p.split("/")[:-2]) or p.split("/")[0],(p,s)) for p,s in F]; T=[]
    for p,s in list(d.values())[:12]:
        t=types(i,p,s)
        if t is None: return
        T.append(t)
    o["schema"]=T
    with lock:
        O[i]=o
        if len(O)%10==0: json.dump(O,gzip.open(OUT,"wt",encoding="utf-8"))
with cf.ThreadPoolExecutor(5) as p: list(p.map(one,list(C)))
json.dump(O,gzip.open(OUT,"wt",encoding="utf-8")); print("read",len(O),"of",len(C))
