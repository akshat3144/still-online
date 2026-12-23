# Files with fewer than 100 rows: were they read to their end? Counts the rows of each file in a second way, without the standard reader.
import os,sys,json,time,io,gzip,lzma; a_=sys.argv; sys.argv=[a_[0],"7","1","0","none"]; src=open("scripts/hf-datasets/read_100.py",encoding="utf-8").read(); src=src[:src.index("L=[r for r in csv.DictReader(")].replace(">100: break",">420: break"); exec(src)
U="data/tests/"; X=json.load(open(U+"read_100.json",encoding="utf-8")); out=U+"read_100_ends.json"; E=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else {}; import pyarrow.parquet as pq,fsspec
def body(u): return again(lambda:(lambda r:(r.raise_for_status(),r.content)[1])(requests.get(u,timeout=60)))
for i,kind,n,_,f in X["end_not_confirmed"]:
    if i in E or i=="Muennighoff/multi_eurlex": continue
    try:
        if kind=="parquet": m=again(lambda:pq.ParquetFile(fsspec.open(web(f"hf://datasets/{i}@refs%2Fconvert%2Fparquet/{f}"),"rb").open()).metadata.num_rows)
        elif i=="karpathy/tiny_shakespeare": m=1   # one row in each part, by design
        elif f.startswith("zip://"):
            import zipfile; from huggingface_hub import HfFileSystem
            inner,outer=f[6:].split("::",1); b=again(lambda:zipfile.ZipFile(HfFileSystem(token=False,skip_instance_cache=True).open(outer[5:])).read(inner)); b=gzip.decompress(b) if inner.endswith(".gz") else b
            try: json.loads(b); m=1
            except ValueError: m=sum(bool(l.strip()) for l in b.splitlines())
        else:
            b=body(web(f)); b=gzip.decompress(b) if f.endswith(".gz") else lzma.decompress(b) if f.endswith(".xz") else b
            try: json.loads(b); m=1
            except ValueError: m=sum(bool(l.strip()) for l in b.splitlines())
        E[i]=m; print(i,"read",n,"in the file",m,flush=True)
    except Exception as e: print(i,clean(e),flush=True)
    json.dump(E,open(out,"w",encoding="utf-8"),indent=0)
R=[]
for i,f in (("Muennighoff/multi_eurlex",None),("facebook/mlqa",None)):
    F=copy_files(i); q=min(F,key=lambda p:dict(COPY[i]["files"])[p]); t=time.time()
    try: k=rows("parquet",web(f"hf://datasets/{i}@refs%2Fconvert%2Fparquet/{q}"),{}); R.append(dict(id=i,route="Full",kind="parquet",file=q,rows=k,seconds=round(time.time()-t)))
    except Exception as e: R.append(dict(id=i,route="Full",kind="parquet",file=q,error=clean(e)))
    print(R[-1],flush=True)
json.dump(R,open(U+"read_100_9.json","w",encoding="utf-8"),indent=0)
