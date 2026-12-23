# Can every part of a dataset be read from its own files? The files are grouped by folder and type. From each group one file is opened (at most 30 groups per dataset, drawn at random, every type represented). Archives are looked into. For pictures, sound and video the bytes are read, and we check that a text or table file names them. No code from a dataset is run.
import os,sys,json,gzip,re,io,time,random,zipfile,tarfile,collections,tempfile,urllib.parse,itertools,lzma,bz2
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+"/audio_placeholder",H]; os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","parts_"+(sys.argv[1] if len(sys.argv)>1 else "x")),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1"); os.environ.pop("HF_TOKEN",None)
import requests; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); U="data/tests/"
NET=r"(?i)connect|reset|timed? ?out|429|closed|50[234]|too many|readerror|remote end|incomplete ?read"; clean=lambda e:type(e).__name__+": "+" ".join(str(e).split())[:150]
NOT=re.compile(r"(?i)(^|/)(readme|licen[cs]e|\.git|dataset_infos?\.|citation|changelog|contributing|\.ds_store|requirements|checksums?|sha\d+|md5|thumbs\.db)[^/]*$|\.(py|md|ipynb|sh|cfg|toml|lock|gitignore|gitattributes|gitkeep|yaml|yml|log|slurm|flake8|svg|html?|css|js|bib|ini|pyc|r|jl|bat|pdf|docx?|sql|pptx?|exe|java|c|cpp|m|patch|diff|npmrc|eslintrc)$|(^|/)\.")
T=(("table",r"([._](jsonl?|ndjson|csv|tsv)|\.(parquet|arrow|feather))(\.(gz|bz2|xz|zst|lz4))?$|^data/v\d/[^/]+\.zst$"),("hdf5",r"\.(h5|hdf5|nc)$"),("text",r"\.(txt|xml|nicojk|srt|vtt|conll|conllu|bio|iob2?|textgrid|trn|lst|dat\.txt)(\.(gz|bz2|xz))?$"),("tar.gz",r"\.(tar\.(gz|bz2|xz)|tgz|tbz2?)$"),("tar",r"\.tar$"),("zip",r"\.zip$"),("picture",r"\.(jpe?g|png|webp|gif|bmp|tiff?)$"),("sound",r"\.(wav|mp3|flac|ogg|opus|m4a|sph)$"),("video",r"\.(mp4|webm|mkv|avi|mov|mpe?g)$"),("sheet",r"\.xlsx?$"))
kind=lambda p:next((k for k,c in T if re.search(c,p,re.I)),"other"); MEDIA=("picture","sound","video"); S=requests.Session()
START=(b"\xff\xd8\xff",b"\x89PNG",b"GIF8",b"RIFF",b"ID3",b"fLaC",b"OggS",b"\xff\xfb",b"\xff\xf3",b"\xff\xf2",b"\xff\xfa",b"\x1aE\xdf\xa3",b"BM",b"II*\0",b"MM\0*",b"NIST_1A",b"\0\0\1\xba",b"\0\0\1\xb3"); good=lambda b:len(b)>50 and (b.startswith(START) or b[4:8]==b"ftyp")
def again(f,n=8):
    global S
    for k in range(n):
        try: return f()
        except Exception as e:
            if re.search(NET,str(e)+type(e).__name__) and k<n-1: S=requests.Session(); time.sleep(45 if "429" in str(e) else 1.5*(k+1)); continue
            raise
class Web(io.RawIOBase):   # a file on the Hub that is read in pieces
    def __init__(s,i,p,size): s.u=f"https://huggingface.co/datasets/{i}/resolve/main/{urllib.parse.quote(p)}"; s.n,s.p,s.c=size,0,collections.OrderedDict(); s.B=1<<18
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o; return s.p
    def piece(s,k):
        if k not in s.c:
            def f(): r=S.get(s.u,headers={"Range":f"bytes={k*s.B}-{min(s.n,(k+1)*s.B)-1}"},timeout=60); (r.status_code in (200,206)) or r.raise_for_status(); return r.content[:s.B] if r.status_code==206 or k==0 else b""
            s.c[k]=again(f); len(s.c)>40 and s.c.popitem(last=False)
        return s.c[k]
    def read(s,n=-1):
        n=s.n-s.p if n is None or n<0 else min(n,s.n-s.p); out=[]
        while n>0: k,o=divmod(s.p,s.B); b=s.piece(k)[o:o+n]; assert b,"empty piece"; out.append(b); s.p+=len(b); n-=len(b)
        return b"".join(out)
    def readinto(s,b): d=s.read(len(b)); b[:len(d)]=d; return len(d)
class Short(io.RawIOBase):   # reads a stream only up to a limit
    def __init__(s,f,n): s.f,s.n=f,n
    def readable(s): return True
    def read(s,n=-1): n=min(n if n and n>0 else s.n,s.n); d=s.f.read(n) if n>0 else b""; s.n-=len(d); return d
def solid(v):   # does a value hold anything?
    if isinstance(v,dict): return any(solid(x) for x in v.values())
    if isinstance(v,(list,tuple)): return any(solid(x) for x in v)
    return v is not None and str(v).strip()!=""
def unpack(b,p): return gzip.decompress(b) if p.endswith(".gz") else b
def table_bytes(b,p):   # the start of a table inside an archive, read with Python alone
    if re.search(r"\.parquet$",p,re.I):
        import pyarrow.parquet as pq; return solid(pq.ParquetFile(io.BytesIO(b)).read_row_group(0).slice(0,3).to_pylist())
    if p.lower().endswith(".gz"): b=gzip.GzipFile(fileobj=io.BytesIO(b)).read1(1<<20)
    t=b.decode("utf-8","replace"); l=[x for x in t.splitlines() if x.strip()]
    if re.search(r"\.(jsonl?|ndjson)(\.gz)?$",p,re.I): return bool(l) and (l[0].lstrip()[:1] in "[{" and len(t.strip())>4 and solid(re.sub(r"[\[\]{}\",:\s]","",t[:5000])))
    return len(l)>1 or (bool(l) and len(l[0])>3)
def table_web(i,p,size):   # with general-purpose readers, from the first part of the file
    f=Web(i,p,size); q=p.lower()
    if q.endswith(".parquet"):
        import pyarrow.parquet as pq; z=pq.ParquetFile(f); m=z.metadata; g=m.row_group(0) if m.num_row_groups else None
        if not m.num_rows or g is None: return "empty rows",z.schema_arrow.names
        L=sorted(range(g.num_columns),key=lambda c:g.column(c).total_compressed_size)[:3]; R=z.read_row_group(0,columns=sorted({g.column(c).path_in_schema.split(".")[0] for c in L})).slice(0,50).to_pylist(); return ("ok" if any(solid(r) for r in R) else "empty rows"),z.schema_arrow.names
    if re.search(r"\.(arrow|feather)$",q):
        import pyarrow as pa
        try: r=pa.ipc.open_file(f); b=r.get_batch(0)
        except pa.ArrowInvalid: f.seek(0); r=pa.ipc.open_stream(f); b=r.read_next_batch()
        return ("ok" if solid(b.slice(0,3).to_pylist()) else "empty rows"),b.schema.names
    raw=f if not re.search(r"\.(gz|bz2|xz|zst|lz4)$",q) else gzip.GzipFile(fileobj=f) if q.endswith(".gz") else lzma.LZMAFile(f) if q.endswith(".xz") else bz2.BZ2File(f) if q.endswith(".bz2") else __import__("pyarrow").CompressedInputStream(__import__("pyarrow").PythonFile(f,"r"),"zstd"); b=b""
    while len(b)<(4<<20):
        c=raw.read(1<<17); b+=c
        if not c or b.count(b"\n")>=4 and len(b)>2000: break
    t=b.decode("utf-8","replace").lstrip("\ufeff").strip()
    if re.search(r"\.(csv|tsv)",q):
        import csv as _c; csv_=list(itertools.islice(_c.reader(io.StringIO(t),delimiter="\t" if ".tsv" in q else ","),4)); return ("ok" if len(csv_)>1 and solid(csv_[1:]) or (csv_ and len(t)>3) else "empty rows"),(csv_[0] if csv_ else [])
    D=json.JSONDecoder(strict=False); a=t.lstrip("[ \t\r\n") if t[:1]=="[" else t
    try: x,_=D.raw_decode(a)
    except ValueError:   # one very large object: its beginning has to look like JSON with content
        return ("ok" if a[:1]=="{" and len(re.findall(r'"[^"]{1,80}"\s*:',a[:200000]))>=1 and len(a)>1000 else "fails: not JSON"),re.findall(r'"([^"]{1,60})"\s*:',a[:20000])[:15]
    return ("ok" if solid(x) else "empty rows"),(list(x) if isinstance(x,dict) else [])
def inside(names,read,label):   # one file of every type inside an archive: names = [(name,size)], read(name) -> first bytes
    G=collections.defaultdict(list); [G[kind(n)].append((n,s)) for n,s in names if s>0 and not NOT.search(n) and "__MACOSX" not in n]; out={}
    for k,L in G.items():
        n,s=min(L,key=lambda x:abs(x[1]-20000)) if k!="other" else L[0]
        try: b=read(n); out[k]=dict(n=len(L),file=n,ok=good(b) if k in MEDIA else table_bytes(b,n) if k=="table" else len(b.strip())>3 if k=="text" else b.startswith(b"\x89HDF") if k=="hdf5" else None)
        except Exception as e: out[k]=dict(n=len(L),file=n,ok=False,note=clean(e))
        if k=="other": out[k]["types"]=dict(collections.Counter(os.path.splitext(x)[1].lower() for x,_ in L).most_common(5))
    return out
def part(i,k,p,size,names):
    if k=="table": how,cols=table_web(i,p,size); return dict(ok=how=="ok",how=how,columns=[str(c) for c in cols][:15])
    if k=="text": b=Web(i,p,size).read(min(size,20000)); b=(gzip.GzipFile(fileobj=io.BytesIO(b)).read1(5000) if p.endswith(".gz") else b); return dict(ok=len(b.strip())>3)
    if k in MEDIA: names.append(p); return dict(ok=good(Web(i,p,size).read(min(size,4000))))
    if k=="zip":
        z=zipfile.ZipFile(Web(i,p,size)); L=[(x.filename,x.file_size) for x in z.infolist() if not x.is_dir()]; names+= [n for n,_ in L if kind(n) in MEDIA][:3000]; d=inside(L,lambda n:z.open(n).read(1<<20),p); return dict(ok=bool(d) and all(v["ok"] is not False for v in d.values()) and any(v["ok"] for v in d.values()),inside=d,files=len(L))
    if k in ("tar","tar.gz"):
        f=Web(i,p,size); L=[]; D={}; t0=time.time(); seen=collections.Counter(); tf=tarfile.open(fileobj=f,mode="r:") if k=="tar" else tarfile.open(fileobj=Short(f,40<<20),mode="r|"+("xz" if p.endswith("xz") else "bz2" if "bz" in p[-5:] else "gz"))
        try:
            for m in tf:
                if m.isfile():
                    L.append((m.name,m.size)); q=kind(m.name); seen[q]+=1
                    if seen[q]<=2 and m.size and not NOT.search(m.name): D[m.name]=tf.extractfile(m).read(min(m.size,1<<20))
                if len(L)>=(60 if k=="tar" else 400) or time.time()-t0>60: break
        except (tarfile.ReadError,EOFError,AssertionError): pass
        names+=[n for n,_ in L if kind(n) in MEDIA]; d=inside([(n,s) for n,s in L if n in D],lambda n:D[n],p); return dict(ok=bool(d) and all(v["ok"] is not False for v in d.values()) and any(v["ok"] for v in d.values()),inside=d,files_seen=len(L))
    if k=="hdf5":
        import h5py; z=h5py.File(Web(i,p,size),"r"); L=list(z.keys()); return dict(ok=bool(L) and all(getattr(z[x],"size",1)>0 for x in L[:3]),columns=L[:15])
    if k=="sheet":
        import pandas as pd; r=pd.read_excel(io.BytesIO(Web(i,p,size).read()),nrows=5); return dict(ok=len(r)>0,columns=[str(c) for c in r.columns][:15])
    return dict(ok=None,how="format needs its own software")
def words(i,F,names,pp):   # does a text or table file name the pictures, sounds or videos?
    if not names: return None
    st={re.sub(r"\.[a-z0-9]{2,5}$","",os.path.basename(n),flags=re.I).lower() for n in names}; st={s for s in st if len(s)>=3}; near=set(re.split(r"[/_.\-]",pp.lower())); C=sorted([(p,s) for p,s in F if kind(p) in ("table","text") and s>20 and not NOT.search(p)],key=lambda x:(-len(near&set(re.split(r"[/_.\-]",x[0].lower()))),x[1])); best=(0,"")
    for p,s in C[:7]:
        try:
            if re.search(r"\.parquet$",p,re.I):
                if s>80e6: continue
                import pyarrow.parquet as pq; t=pq.read_table(io.BytesIO(Web(i,p,s).read())); t=" ".join(str(c.to_pylist())[:4000000] for n,c in zip(t.column_names,t.columns) if "binary" not in str(t.schema.field(n).type) and "struct" not in str(t.schema.field(n).type)).lower()
            else:
                b=Web(i,p,s).read(min(s,12<<20))
                try: b=gzip.GzipFile(fileobj=io.BytesIO(b)).read() if p.endswith(".gz") else lzma.LZMADecompressor().decompress(b) if p.endswith(".xz") else b
                except EOFError: pass
                t=b.decode("utf-8","replace").lower()
            h=sum(x in t for x in list(st)[:400])/max(1,min(400,len(st)))
            if h>best[0]: best=(h,p)
            if h>.9: break
        except Exception: continue
    return dict(share_named=round(best[0],3),file=best[1],candidates=len(C),names=len(st))
def dataset(i,F):
    rnd=random.Random(i); F=[(p,s) for p,s in F if s>0]; A=[(p,s) for p,s in F if not NOT.search(p)]; tot=sum(s for _,s in A) or 1; G=collections.defaultdict(list)
    for p,s in A: G[(os.path.dirname(p),kind(p))].append((p,s))
    if len(G)>40:
        N=collections.defaultdict(list); [N[(re.sub(r"\d+","#",d),k)].extend(v) for (d,k),v in G.items()]; G=N
    if len(G)>60:
        N=collections.defaultdict(list); [N[("/".join(d.split("/")[:2]),k)].extend(v) for (d,k),v in G.items()]; G=N
    ks=list(G); rnd.shuffle(ks); first=[]; seen=set()
    for q in sorted(ks,key=lambda q:-sum(s for _,s in G[q])):
        if q[1] not in seen: first.append(q); seen.add(q[1])
    pick=first+[q for q in ks if q not in first][:max(0,30-len(first))]; o=dict(id=i,files=len(A),groups=len(G),bytes_by_type={k:round(sum(s for p,s in A if kind(p)==k)/tot,4) for k in {kind(p) for p,_ in A}},parts=[]); t0=time.time(); names=[]; mp=""
    for q in pick:
        if time.time()-t0>330: o["stopped"]=True; break
        L=sorted(G[q],key=lambda x:x[1]); small=[x for x in L if x[1]<150e6] or L[:1]; p,s=rnd.choice(small); k=q[1]; r=dict(folder=q[0],type=k,file=p,size=s,n=len(L),share=round(sum(x for _,x in L)/tot,4)); a=len(names)
        try:
            r.update(again(lambda:part(i,k,p,s,names),3))
            for p2,s2 in [x for x in sorted(L,key=lambda x:-x[1]) if x[1]<900e6 and x[0]!=p][:4]:
                if not (k in ("tar","tar.gz","zip") and r.get("inside")=={}): break
                r.update(file=p2,size=s2,empty_archives=r.get("empty_archives",0)+1); r.update(again(lambda:part(i,k,p2,s2,names),3))
            if k in ("tar","tar.gz","zip") and r.get("inside")=={}: r.update(ok=True,how="only empty archives")
        except Exception as e: r.update(ok=False,error=clean(e))
        if len(names)>a and not mp: mp=p; first_names=names[a:]
        o["parts"].append(r)
    if names: 
        try: o["named"]=words(i,F,first_names,mp)
        except Exception as e: o["named"]=dict(error=clean(e))
    return o
if __name__=="__main__":
    if sys.argv[1]=="one":
        L=json.load(gzip.open(U+"own_lists.json.gz","rt",encoding="utf-8")); print("RESULT"+json.dumps(dataset(sys.argv[2],L[sys.argv[2]]["files"]))); os._exit(0)
    import subprocess; part_,of,stop=int(sys.argv[1]),int(sys.argv[2]),time.time()+float(sys.argv[3]); L=json.load(gzip.open(U+"own_lists.json.gz","rt",encoding="utf-8")); import glob
    done={r["id"] for f in glob.glob(U+"all_parts_[0-9].json") for r in json.load(open(f,encoding="utf-8")) if "parts" in r}; out=U+(f"all_parts_{part_}.json" if len(sys.argv)<5 else f"all_parts_redo_{part_}.json"); R=[r for r in (json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []) if "parts" in r]
    redo=sys.argv[4].split() if len(sys.argv)>4 else None   # names of datasets to test again
    for i in (redo[part_%of::of] if redo else [x for x in L if x not in done][part_%of::of]):
        if time.time()>stop: break
        t=time.time()
        try: q=subprocess.run([sys.executable,os.path.abspath(__file__),"one",i],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=560); o=json.loads(q.stdout[q.stdout.index("RESULT")+6:])
        except subprocess.TimeoutExpired: o=dict(id=i,error="too slow")
        except ValueError: o=dict(id=i,error=q.stderr[-300:])
        o["seconds"]=round(time.time()-t); R.append(o); json.dump(R,open(out,"w",encoding="utf-8"),indent=0); P=o.get("parts",[]); print(i,"|",o.get("groups"),"groups, tested",len(P),"ok",sum(x["ok"] is True for x in P),"fail",sum(x["ok"] is False for x in P),"own software",sum(x["ok"] is None for x in P),"| named",(o.get("named") or {}).get("share_named"),"|",o.get("error","")[:150],o["seconds"],"s")
