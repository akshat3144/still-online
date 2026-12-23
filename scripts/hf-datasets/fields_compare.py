# Is the content the same, field by field? Up to 100 rows of a dataset's own file are matched with rows of the converted copy. For every field of the copy we then ask: does our row have a field of the same name with the same value, is the value there under another name, does it differ, or is it absent? Reads files only.
import os,sys,json,gzip,re,io,time,collections,ast,csv,itertools,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); A_=sys.argv; sys.argv=["all_parts.py"]; import all_parts as P; sys.argv=A_; U=P.U; J=lambda f:json.load(gzip.open(U+f,"rt",encoding="utf-8") if f.endswith(".gz") else open(U+f,encoding="utf-8"))
import pyarrow.parquet as pq,urllib.parse
class Web2(P.Web):   # also for files in the branch with the copies
    def __init__(s,i,p,rev="main",size=None):
        u=f"https://huggingface.co/datasets/{i}/resolve/{rev}/{urllib.parse.quote(p)}"
        if not size:
            def f(): r=P.S.get(u,headers={"Range":"bytes=0-1"},timeout=40); r.raise_for_status(); return int(r.headers.get("Content-Range","0-1/0").split("/")[-1])
            size=P.again(f)
        super().__init__(i,p,size); s.u=u
def own_rows(i,p,n=100):
    f=Web2(i,p); q=p.lower()
    if q.endswith(".parquet"): out=[]; [out.extend(b.to_pylist()) for b in itertools.takewhile(lambda b:len(out)<n,pq.ParquetFile(f).iter_batches(batch_size=n))]; return out[:n]
    if re.search(r"\.(arrow|feather)$",q):
        import pyarrow as pa
        try: R=pa.ipc.open_stream(f); b=R.read_next_batch()
        except pa.ArrowInvalid: f.seek(0); b=pa.ipc.open_file(f).get_batch(0)
        return b.slice(0,n).to_pylist()
    raw=f if not re.search(r"\.(gz|bz2|xz)$",q) else gzip.GzipFile(fileobj=f) if q.endswith(".gz") else __import__("lzma").LZMAFile(f) if q.endswith(".xz") else __import__("bz2").BZ2File(f); T=io.TextIOWrapper(io.BufferedReader(raw,1<<18) if isinstance(raw,P.Web) else raw,encoding="utf-8",errors="replace",newline="")
    if re.search(r"\.(csv|tsv)",q): R=list(itertools.islice(csv.reader(T,delimiter="\t" if ".tsv" in q else ","),n+1)); h=R[0]; return [dict(zip(h,r)) for r in R[1:]] if len(set(h))==len(h) else [{f"column {k+1}":x for k,x in enumerate(r)} for r in R[:n]]   # two equal names: the file has no header
    first=T.read(1).lstrip("\ufeff") or T.read(1)
    if first=="[" and re.search(r"\.jsonl",q):   # one list per line
        l=first+T.readline(); out=[]
        while l and len(out)<n: out.append(json.loads(l)); l=T.readline()
        return out
    if first=="[":
        D=json.JSONDecoder(); b=""; out=[]
        while len(out)<n:
            c=T.read(1<<18); b+=c
            while True:
                b=b.lstrip(" \r\n,\t")
                try: x,e=D.raw_decode(b)
                except ValueError: break
                out.append(x); b=b[e:]
                if len(out)>=n: break
            if not c or len(b)>60<<20: break
        return out[:n]
    out=[]; l=first+T.readline()
    while l and len(out)<n:
        if l.strip():
            try: out.append(json.loads(l))
            except ValueError:   # one object over several lines
                x=json.loads(l+T.read()); v=next((v for v in x.values() if isinstance(v,list) and v and isinstance(v[0],dict)),None) if isinstance(x,dict) else x; return (v or [x])[:n]
        l=T.readline()
    return out
sp=lambda v:re.sub(r"\s+"," ",str(v)).strip()
def one(v):   # one value as comparable text
    if v is None: return ""
    if isinstance(v,bool): return str(v).lower()
    if isinstance(v,(int,float)): return ("%.6g"%v) if isinstance(v,float) and not math.isnan(v) else str(v)
    t=sp(v); t="" if t.lower()=="nan" else t
    if re.fullmatch(r"[-+]?\d+(\.\d+)?([eE][-+]?\d+)?",t) and len(t)<18:
        try: x=float(t); return "%.6g"%x if "." in t or "e" in t.lower() else str(int(t))
        except ValueError: pass
    return t.lower() if t.lower() in ("true","false") else t
def flat(v,d=0):
    if isinstance(v,dict): return [y for x in v.values() for y in flat(x,d)]
    if isinstance(v,(list,tuple)): return [y for x in v for y in flat(x,d)]
    if v is None or isinstance(v,bytes): return []
    t=sp(v)
    if d<2 and isinstance(v,str) and t[:1] in "[{" and t[-1:] in "]}":
        for f in (json.loads,ast.literal_eval):
            try: return flat(f(v),d+1)
            except Exception: pass
    return [one(v)] if t and one(v) else []
def leaves(r,pre="",d=0):   # fields, nested ones with their path
    out={}
    for k,v in (r.items() if isinstance(r,dict) else []):
        if isinstance(v,dict) and d<2 and v and not ("bytes" in v and "path" in v): out.update(leaves(v,pre+str(k)+".",d+1))
        else: out[pre+str(k)]=v
    return out
key=lambda k:re.sub(r"[^a-z0-9]","",k.lower().split(".")[-1])
LIMIT,TIME=30000,150
def compare(i,p,copies,rev="refs%2Fconvert%2Fparquet"):
    A=own_rows(i,p); A=[{"dialog":r} if isinstance(r,list) else r for r in A]; assert A and all(isinstance(r,dict) for r in A),"no rows with fields"; L=[leaves(r) for r in A]; S=[set(flat(r)) for r in A]; idx=collections.defaultdict(set)
    for n,v in enumerate(S):
        for x in v: idx[x].add(n)
    best=[(0,None)]*len(A); seen=0; t0=time.time(); used=[]
    for c in copies:
        z=pq.ParquetFile(Web2(i,c,rev)); used.append(c)
        for b in z.iter_batches(batch_size=500):
            for r in b.to_pylist():
                seen+=1; w=set(flat(r)); hit=collections.Counter(n for x in w if 0<len(idx.get(x,()))<=40 for n in idx[x])
                for n,_ in hit.most_common(4):
                    m=len(w&S[n]); sc=m/max(1,min(len(w),len(S[n])))+.001*m
                    if sc>best[n][0]: best[n]=(sc,r)
            if sum(s>=.6 for s,_ in best)>=.98*len(A) and seen>=len(A) or seen>LIMIT or time.time()-t0>TIME: break
        if sum(s>=.6 for s,_ in best)>=.95*len(A) or time.time()-t0>TIME+50: break
    M=[(a,s_,leaves(r)) for a,s_,(sc,r) in zip(L,S,best) if r is not None and sc>=.3]; o=dict(id=i,own=p,copies=used,rows=len(A),matched=len(M),seen=seen,fields={})
    if M: k_=next(n for n,(sc,r) in enumerate(best) if r is not None and sc>=.3); clip=lambda v,d=0:{k:clip(x,d+1) for k,x in v.items()} if isinstance(v,dict) and d<3 else [clip(x,d+1) for x in v[:12]] if isinstance(v,(list,tuple)) and d<3 else v if isinstance(v,(int,float,bool)) or v is None else str(v)[:160]; o["sample"]=[clip(A[k_]),clip(best[k_][1])]   # one matched pair, for the check by a person
    if not M: return o
    for f in sorted({k for _,_,r in M for k in r}):
        c=collections.Counter(); ex=None
        for a,s_,r in M:
            if f not in r: continue
            v=r[f]; x=flat(v)
            if isinstance(v,(bytes,)) or (isinstance(v,dict) and "bytes" in v): c["bytes"]+=1; continue
            same=[k for k in a if key(k)==key(f)]
            if not x: c["empty"]+=1; continue
            if same and any(flat(a[k])==x for k in same): c["equal"]+=1
            elif same and any(set(flat(a[k]))==set(x) for k in same): c["equal"]+=1
            elif all(y in s_ for y in set(x)) or (len(set(x))>=20 and sum(y in s_ for y in set(x))>=.95*len(set(x))): c["elsewhere"]+=1   # long nested fields: at least 95% of their values
            elif sum(len(y)>=8 and any(y in z for z in s_) for y in x)>=.95*len(x) and all(len(y)>=8 for y in x): c["elsewhere"]+=1
            else:
                c["differs" if same else "absent"]+=1
                if ex is None: ex=[str(v)[:90],str(a[same[0]])[:90] if same else None]
        o["fields"][f]=dict(c,**({"example":ex} if ex else {}))
    return o
if __name__=="__main__":
    part,of,stop=int(sys.argv[1]),int(sys.argv[2]),time.time()+float(sys.argv[3]); F=J("same_final.json"); C=J("copies_raw.json.gz"); import glob; Q=[]; REG={i for i,o in F.items() if o["outcome"]=="regrouped"}
    src={}; LIMIT,TIME=(400000,500) if len(sys.argv)>4 else (30000,150); REDO=json.load(open(sys.argv[4],encoding="utf-8")) if len(sys.argv)>4 else None
    for f in sorted(glob.glob(U+"same*_*.json")):
        if "final" in f or "partial" in f: continue
        o=json.load(open(f,encoding="utf-8")); it=[(x.get("id"),x) for x in o if isinstance(x,dict)] if isinstance(o,list) else [(o.get("id"),o)] if "id" in o else list(o.items())
        for i,x in it:
            if isinstance(x,dict) and x.get("file") and (x.get("rows_found") or 0)>=(src.get(i) or (0,))[0]: e=x.get("examples") or ([x["copy"]] if x.get("copy") else []); src[i]=(x.get("rows_found") or 0,x["file"],e)
    for i,o in F.items():
        if o["outcome"] in ("same","changed","different") and i in src:
            _,p,e=src[i]; a=set(re.split(r"[/_.\-]",p.lower())); L=sorted((c for c,_ in C[i]["files"] if c.endswith(".parquet")),key=lambda c:-len(a&set(re.split(r"[/_.\-]",c.lower())))); Q.append((i,p,(list(e)+[c for c in L if c not in e])[:8],"unmarked"))
    s=open("scripts/hf-datasets/same_partial.py",encoding="utf-8").read(); PP=eval(s[s.index("\nP=[")+3:s.index("\nNET=")])
    for i,_,a,b in PP: Q.append((i,a,[b],"marked partial"))
    if REDO: Q=[(i,a,b,g) for i,a,b,g in REDO]
    out=U+("fields_redo.json" if REDO else f"fields_{part}.json"); R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done=set() if REDO else {r["id"] for f in glob.glob(U+"fields_[0-9].json") for r in json.load(open(f,encoding="utf-8")) if "fields" in r}; R=[r for r in R if "fields" in r]; print(len(Q),"pairs, done",len(done))
    for i,p,c,g in [q for q in Q if q[0] not in done][part%of::of]:
        if time.time()>stop: break
        t=time.time()
        try: o=compare(i,p,c)
        except Exception as e: o=dict(id=i,own=p,copies=c,error=P.clean(e))
        o["group"]=g; o["seconds"]=round(time.time()-t); R.append(o); json.dump(R,open(out,"w",encoding="utf-8"),indent=0); T=o.get("fields",{}); w=lambda k:[f for f,x in T.items() if x.get(k,0)>.05*max(1,sum(v for q,v in x.items() if isinstance(v,int)))]
        print(i,"|",o.get("matched"),"of",o.get("rows"),"| fields",len(T),"| differ",w("differs")[:5],"| absent",w("absent")[:5],"|",o.get("error",""),o["seconds"],"s")
