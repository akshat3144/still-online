# Are the converted copies really complete? Step 3: read the end of the Parquet files (columns and number of rows). All files where the dataset states how many rows it should have and the copy has at most 60 files; otherwise the first file of up to four subsets.
import json,gzip,io,os,sys,time,threading,urllib.parse,concurrent.futures as cf,collections,warnings; warnings.filterwarnings("ignore"); import requests,pyarrow.parquet as pq; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
U="data/tests/"; O=json.load(gzip.open(U+"copies_raw.json.gz","rt",encoding="utf-8")); OUT=U+"copies_rows.json"; stop=time.time()+float(sys.argv[1]); R=json.load(open(OUT,encoding="utf-8")) if os.path.exists(OUT) else {}; loc=threading.local(); lock=threading.Lock()
class Tail(io.RawIOBase):   # a file of which only the last bytes are at hand
    def __init__(s,size,b): s.n,s.b,s.p=size,b,0
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o; return s.p
    def read(s,k=-1):
        k=s.n-s.p if k is None or k<0 else k; a=s.p-(s.n-len(s.b))
        if a<0: raise IOError("need more")
        q=s.b[a:a+k]; s.p+=len(q); return q
def one(j):
    i,p,size=j; k=i+"|"+p
    if k in R or time.time()>stop: return
    url=f"https://huggingface.co/datasets/{i}/resolve/refs%2Fconvert%2Fparquet/{urllib.parse.quote(p)}"; want=min(size,1<<16)
    for n in range(9):
        if time.time()>stop: return
        s=getattr(loc,"s",None)
        if s is None: s=loc.s=requests.Session()
        try: r=s.get(url,headers={"Range":f"bytes={size-want}-{size-1}"},timeout=40)
        except requests.RequestException: loc.s=None; time.sleep(1+n); continue
        if r.status_code==429: time.sleep(min(int(r.headers.get("Retry-After","30") or 30)+1,120)); continue
        if r.status_code>=500: time.sleep(1+n); continue
        if not r.ok: o=dict(error=r.status_code); break
        b=r.content; need=int.from_bytes(b[-8:-4],"little")+8
        if need>len(b): want=min(size,need+64); continue
        try: m=pq.read_metadata(Tail(size,b[-want:])); o=dict(rows=m.num_rows,columns=[c.name for c in m.schema.to_arrow_schema()][:60])
        except Exception as e: o=dict(error=type(e).__name__+" "+str(e)[:80])
        break
    else: return
    with lock: R[k]=o
Q=[]
for i,v in O.items():
    F=[(p,s) for p,s in v["files"] if p.endswith(".parquet")]; info=bool(v["infos"] or v["yaml"].get("dataset_info"))
    if not (info and len(F)<=60):
        d={}; [d.setdefault(p.split("/")[0],(p,s)) for p,s in F]; F=list(d.values())[:4]
    Q+=[(i,p,s) for p,s in F]
with cf.ThreadPoolExecutor(10) as x: list(x.map(one,Q))
json.dump(R,open(OUT,"w",encoding="utf-8")); print("read",sum(i+"|"+p in R for i,p,_ in Q),"of",len(Q),"files | errors",collections.Counter(str(v["error"])[:40] for v in R.values() if "error" in v))
