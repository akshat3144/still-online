# New rescue route: ignore the dead script and open the dataset's own files with the library's standard readers.
# Strict version: the file opened must belong to the file type that holds most of the repository's bytes (the main data), not a side file. One row is read; no dataset code is run.
import os,sys,json,time,tempfile,urllib.parse,collections,re
src,part,of,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; sys.path.insert(0,sys.argv[5]); os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","w"+str(part)),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1"); os.environ.pop("HF_TOKEN",None)
import datasets,logging; from hfget import get; datasets.disable_progress_bars(); logging.disable(logging.CRITICAL)
K=(("parquet",r"\.parquet$"),("json",r"\.(jsonl?|ndjson)(\.(gz|bz2|xz|zst|lz4))?$"),("csv",r"\.(csv|tsv)(\.(gz|bz2|xz|zst))?$"),("arrow",r"\.arrow$"),("text",r"\.txt(\.(gz|bz2|xz|zst))?$"),("webdataset",r"\.tar$"),("zip",r"\.zip$")); SKIP=re.compile(r"(?i)(dataset_infos?|config|package|vocab|requirements|license|readme|dummy|stats|metadata_schema|languages?)[^/]*\.(json|txt|csv|zip)$")
def clean(e): return type(e).__name__+": "+" ".join(str(e).split())[:150]
def row(kind,url,extra):
    last=""
    for k in range(5):
        try:
            d=datasets.load_dataset(kind,data_files=url,split="train",streaming=True,**extra)
            try: d=d.decode(False)
            except Exception: pass
            x=next(iter(d),None); return (x is not None and len(x)>0),(str(len(x))+" columns" if x else "no rows")
        except Exception as e:
            last=clean(e)
            if re.search(r"(?i)connect|timed? ?out|reset|429|too many|50[234]|not a socket|readerror",last): time.sleep(20 if "429" in last else 1.5*(k+1)); continue
            return False,last
    return False,"unreachable "+last
R=[]
for i in json.load(open(src))[part::of]:
    F=[]; u=f"https://huggingface.co/api/datasets/{i}/tree/main?recursive=true"
    for _ in range(3):
        q=get(u,raw=True)
        if q is None or not q.ok: break
        F+=[(x.get("size",0),x["path"]) for x in q.json() if x.get("type")=="file"]; u=q.links.get("next",{}).get("url")
        if not u: break
    o=dict(id=i,files=len(F),works=False,tried=[])
    T=K+(("tar.gz",r"\.(tar\.gz|tgz|tar\.bz2|tar\.xz|7z|rar|gz|zst|xz)$"),("media",r"\.(jpe?g|png|webp|gif|wav|mp3|flac|ogg|opus|mp4|webm|mkv|avi)$"),("binary",r"\.(h5|hdf5|npz|npy|pt|bin|pkl|tfrecord|nc|mat|dat|sqlite|db)$")); G=collections.defaultdict(list)
    for s_,p in F:
        if s_<=100 or p.endswith((".py",".md",".gitattributes")) or SKIP.search(p): continue
        t=next((k for k,c in T if re.search(c,p,re.I)),"other"); G[t].append((s_,p))
    tot=sum(a for v in G.values() for a,_ in v) or 1; share={k:sum(a for a,_ in v)/tot for k,v in G.items()}; o["share"]={k:round(v,3) for k,v in sorted(share.items(),key=lambda x:-x[1])[:3]}
    main=max(share,key=share.get) if share else None; o["main"]=main
    if main in dict(K) or main=="media":
        D=collections.Counter(); [D.update({p.split("/")[0] if "/" in p else "":a}) for a,p in G[main]]; top=D.most_common(1)[0][0]; g=sorted((a,p) for a,p in G[main] if (p.split("/")[0] if "/" in p else "")==top)
        for a,p in list(dict.fromkeys([g[len(g)//4],g[len(g)//2],g[0]]))[:3]:
            url=f"hf://datasets/{i}/"+urllib.parse.quote(p); k2,ex=main,{}
            if main=="media": k2="imagefolder" if re.search(r"(?i)\.(jpe?g|png|webp|gif)$",p) else "audiofolder" if re.search(r"(?i)\.(wav|mp3|flac|ogg|opus)$",p) else "videofolder"
            if main=="csv" and ".tsv" in p.lower(): ex={"delimiter":"\t"}
            if main=="zip":
                try:
                    import zipfile; from huggingface_hub import HfFileSystem
                    z=[q for q in zipfile.ZipFile(HfFileSystem(token=False).open(f"datasets/{i}/{p}")).infolist() if q.file_size>50 and not q.is_dir() and "__MACOSX" not in q.filename]; H=collections.defaultdict(int)
                    for q in z: H[next((k for k,c in K[:5]+(("media",r"\.(jpe?g|png|webp|wav|mp3|flac)$"),) if re.search(c,q.filename,re.I)),"other")]+=q.file_size
                    k2=max(H,key=H.get) if H else "other"; q=min((x for x in z if re.search(dict(K[:5]+(("media",r"\.(jpe?g|png|webp|wav|mp3|flac)$"),)).get(k2,"$^"),x.filename,re.I)),key=lambda x:x.file_size,default=None)
                    if q is None: o["tried"].append((main,p,"archive of another type")); continue
                    url="zip://"+q.filename+"::"+url; ex={"delimiter":"\t"} if q.filename.lower().endswith(".tsv") else {}
                    if k2=="media": k2="audiofolder" if re.search(r"(?i)\.(wav|mp3|flac)$",q.filename) else "imagefolder"
                except Exception as e: o["tried"].append((main,p,clean(e))); continue
            ok,d=row(k2,url,ex); o["tried"].append((k2,p,d))
            if ok: o.update(works=True,kind=k2,file=p,url=url,detail=d,extra=ex); break
    R.append(o); json.dump(R,open(out,"w",encoding="utf-8"))
