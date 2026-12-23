# One fixed rule for all datasets with pictures, sound or video: do they still have their text? For up to three groups of such files (the largest and two random ones) we draw up to 20 files and ask whether
#   (a) a table or text of the dataset, or of the same archive, contains the name of the file, or (b) a text or table file has the same name, or (c) the files are sorted into folders with names (classes).
# A group is linked if one of the three holds for at least 80% of the files drawn. No code from a dataset is run. Usage: links.py <part> <of> <seconds> ["name name ..."]; results: tests/links_<part>.json
import sys,glob,threading; ARG=sys.argv[:]; sys.argv=["links.py","links"+(ARG[1] if len(ARG)>1 else "")]; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from all_parts import *
_init=Web.__init__
def _big(s,i,p,size): _init(s,i,p,size); s.B=1<<22 if size>3e7 else 1<<20 if size>4e6 else 1<<18   # fewer, larger requests
Web.__init__=_big
GEN=re.compile(r"(?i)^(part|shard|split|chunk|batch|block|images?|img|pics?|photos?|train(ing)?|test(ing)?|val(id(ation)?)?|dev|eval|data|dataset|audios?|clips?|wavs?|sounds?|videos?|frames?|files?|raw|full|all|sample|archive|jpegimages|media|\d+)?[-_ ]?\d*$")
base=lambda p:p.replace("\\","/").split("/")[-1]; stem=lambda p:re.sub(r"(\.[A-Za-z0-9]{1,5}){1,2}$","",base(p)) or base(p)
def text_of(i,p,s,cap=60<<20):
    q=p.lower()
    if q.endswith(".parquet"):
        import pyarrow.parquet as pq, pyarrow as pa; z=pq.ParquetFile(Web(i,p,s)); out=[]; n=0; cols=[f.name for f in z.schema_arrow if pa.types.is_string(f.type) or pa.types.is_large_string(f.type) or pa.types.is_integer(f.type)]
        for b in z.iter_batches(20000,columns=cols):
            for c in b.columns: x=" ".join(map(str,c.to_pylist())); out.append(x); n+=len(x)
            if n>cap: break
        return " ".join(out)
    f=Web(i,p,s); raw=f if not re.search(r"\.(gz|bz2|xz|zst)$",q) else gzip.GzipFile(fileobj=f) if q.endswith(".gz") else lzma.LZMAFile(f) if q.endswith(".xz") else bz2.BZ2File(f) if q.endswith(".bz2") else __import__("pyarrow").CompressedInputStream(__import__("pyarrow").PythonFile(f),"zstd"); b=[]; n=0
    while n<cap:
        c=raw.read(1<<20)
        if not c: break
        b.append(c); n+=len(c)
    return b"".join(b).decode("utf-8","replace")
def scan(i,p,z,s,cap=300<<20,sec=100):   # share of the files drawn whose names occur in a table or text; stops as soon as nearly all are found
    if p.lower().endswith(".parquet"): t=text_of(i,p,z); return sum((len(stem(x))>=5 and stem(x) in t) or base(x) in t for x in s)/len(s)
    f=Web(i,p,z); q=p.lower(); raw=f if not re.search(r"\.(gz|bz2|xz|zst)$",q) else gzip.GzipFile(fileobj=f) if q.endswith(".gz") else lzma.LZMAFile(f) if q.endswith(".xz") else bz2.BZ2File(f) if q.endswith(".bz2") else __import__("pyarrow").CompressedInputStream(__import__("pyarrow").PythonFile(f),"zstd")
    left=set(range(len(s))); keys=[(stem(x) if len(stem(x))>=5 else base(x)).encode() for x in s]; n=0; old=b""; t0=time.time()
    while n<cap and time.time()-t0<sec:
        c=raw.read(1<<22)
        if not c: break
        b=old+c; left-={k for k in left if keys[k] in b}; old=b[-400:]; n+=len(c)
        if len(left)<=.05*len(s): break
    return 1-len(left)/len(s)
def group(i,F,p):   # names in one group of media files, and the tables next to them
    k=p["type"]; size=p["size"]; f=p["file"]
    if k in MEDIA: d=os.path.dirname(f); return [q for q,_ in F if kind(q) in MEDIA and re.sub(r"\d+","#",os.path.dirname(q))==re.sub(r"\d+","#",d)],{},[q for q,_ in F if kind(q) in("table","text")]
    names,tabs,side=[],{},[]
    if k=="zip":
        z=zipfile.ZipFile(Web(i,f,size)); L=[x for x in z.infolist() if not x.is_dir() and "__MACOSX" not in x.filename]; names=[x.filename for x in L if kind(x.filename) in MEDIA]; side=[x.filename for x in L if kind(x.filename) in("table","text")]
        for x in sorted((x for x in L if kind(x.filename)=="table" or kind(x.filename)=="text" and x.file_size>2000),key=lambda x:-x.file_size)[:4]:
            if x.file_size<40e6: tabs[x.filename]=z.read(x).decode("utf-8","replace")
    else:
        t=tarfile.open(fileobj=Web(i,f,size),mode="r:") if k=="tar" else tarfile.open(fileobj=Short(Web(i,f,size),60<<20),mode="r|"+("xz" if f.endswith("xz") else "bz2" if "bz" in f[-5:] else "gz")); t0=time.time()
        try:
            for m in t:
                if not m.isfile(): continue
                q=kind(m.name)
                if q in MEDIA: names.append(m.name)
                elif q in("table","text"):
                    side.append(m.name)
                    if m.size<20e6 and len(tabs)<4 and m.size>2000: tabs[m.name]=t.extractfile(m).read().decode("utf-8","replace")
                if len(names)>=(120 if k=="tar" else 600) or time.time()-t0>50: break
        except (tarfile.ReadError,EOFError,AssertionError): pass
    return names,tabs,side
def dataset(i,F,P):
    rnd=random.Random(i); F=[(p,s) for p,s in F if s>0 and not NOT.search(p)]; M=[p for p in P["parts"] if (p["type"] in MEDIA and (p["share"]>=.01 or p["n"]>=10)) or set(p.get("inside") or {})&set(MEDIA)]
    if not M: return dict(id=i,media=False)
    M.sort(key=lambda p:-p["share"]); pick=M[:1]+rnd.sample(M[1:],min(2,len(M)-1)); o=dict(id=i,media=True,groups=[]); T=[(p,s) for p,s in F if kind(p) in("table","text") and s>20]
    for p in pick:
        names,tabs,side=group(i,F,p); s=rnd.sample(names,min(20,len(names))); g=dict(file=p["file"],drawn=len(s)); o["groups"].append(g)
        if not s: g.update(best=0,how="no names"); continue
        S={stem(x) for x in side}|{re.sub(r"[-_.](mask|label|seg|gt|ann(otation)?s?)$","",stem(x)) for x in side}; pair=sum(stem(x) in S for x in s)/len(s)
        par=lambda x:(x.replace("\\","/").split("/")[-2:-1] or [""])[0]; ALL=[q for q,_ in F if kind(q) in MEDIA] if p["type"] in MEDIA else names; cl={c for c in map(par,ALL) if c and not GEN.match(c)}; fold=sum(par(x) in cl for x in s)/len(s) if len(cl)>=2 else 0
        g.update(pair=round(pair,2),folder=round(fold,2),classes=len(cl)); hit=lambda t:sum((len(stem(x))>=5 and stem(x) in t) or base(x) in t for x in s)/len(s); best=(0,"")
        for n,t in tabs.items(): best=max(best,(hit(t),"in the archive: "+n))
        if max(best[0],pair)<.8:
            if not tabs:   # tables packed in other small archives
                for n,z_ in [(n,z_) for n,z_ in F if kind(n)=="zip" and n!=p["file"] and z_<30e6][:4]:
                    try:
                        z=zipfile.ZipFile(Web(i,n,z_))
                        for x in [x for x in z.infolist() if kind(x.filename) in("table","text") and "__MACOSX" not in x.filename and x.file_size<20e6][:4]: best=max(best,(hit(z.read(x).decode("utf-8","replace")),n+": "+x.filename))
                    except Exception as e: g["note"]=clean(e)
            near=set(re.split(r"[/_.\-]",p["file"].lower())); Q=sorted(T,key=lambda x:(-len(near&set(re.split(r"[/_.\-]",x[0].lower()))),x[1]>60e6,-x[1] if x[1]<60e6 else x[1]))[:6]
            for q_,(n,z) in enumerate(Q):   # the table closest by name is read to its end, also if it is very large
                try: best=max(best,(scan(i,n,z,s,cap=900<<20,sec=230) if q_==0 else scan(i,n,z,s),n))
                except Exception as e: g["note"]=clean(e)
                if best[0]>=.95: break
        g.update(table=round(best[0],2),table_file=best[1]); w=max((best[0],"table"),(pair,"same name"),(fold,"folder")); g.update(best=round(w[0],2),how=w[1])
    o["linked"]=all(g["best"]>=.8 for g in o["groups"]); return o
if __name__=="__main__":
    part_,of,sec=int(ARG[1]),int(ARG[2]),float(ARG[3]); L=json.load(gzip.open(U+"own_lists.json.gz","rt",encoding="utf-8")); PP={}
    for f in sorted(glob.glob(U+"all_parts_[0-9].json"))+sorted(glob.glob(U+"all_parts_redo_[0-9].json")): PP.update({r["id"]:r for r in json.load(open(f,encoding="utf-8")) if r.get("parts")})
    out=U+f"links_{part_}.json"; R={r["id"]:r for r in (json.load(open(out,encoding="utf-8")) if os.path.exists(out) else [])}; V=json.load(open(U+"levels.json",encoding="utf-8")); stop=time.time()+sec
    Q=ARG[4].split() if len(ARG)>4 else [i for i in sorted(PP) if i in L and V[i]["copy"]!="all" and V[i]["fix"]!="all" and any(p["type"] in MEDIA or set(p.get("inside") or {})&set(MEDIA) for p in PP[i]["parts"])]
    for i in Q[part_%of::of]:
        if (i in R and "error" not in R[i] and len(ARG)<5) or time.time()>stop: continue
        o={}; t0=time.time()
        def go():
            try: o.update(dataset(i,L[i]["files"],PP[i]))
            except Exception as e: o.update(id=i,error=clean(e))
        t=threading.Thread(target=go,daemon=True); t.start(); t.join(900); r=dict(o) if o.get("id") else dict(id=i,error="slow"); r["seconds"]=round(time.time()-t0); R[i]=r; json.dump(list(R.values()),open(out,"w",encoding="utf-8"),indent=0,ensure_ascii=False); print(i,"|",r.get("linked"),r.get("error",""),[(g["best"],g["how"],g["drawn"]) for g in r.get("groups",[])],r["seconds"],"s")
    os._exit(0)
