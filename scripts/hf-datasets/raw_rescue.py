# New rescue route: ignore the dead script and open the dataset's own data files directly with the library's standard readers. One row is read from the smallest suitable file; no dataset code is run.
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
    for kind,pat in K:
        g=sorted((s,p) for s,p in F if re.search(pat,p,re.I) and not SKIP.search(p) and s>100)
        for s,p in ([g[0],g[len(g)//2]] if len(g)>1 else g)[:2]:
            if s>60e6 and kind in("webdataset","zip"): o["tried"].append((kind,p,"too large to test")); continue
            url=f"hf://datasets/{i}/"+urllib.parse.quote(p); k2,ex=kind,{}
            if kind=="csv" and ".tsv" in p.lower(): ex={"delimiter":"\t"}
            if kind=="zip":
                try:
                    import zipfile; from huggingface_hub import HfFileSystem
                    n=[z.filename for z in sorted(zipfile.ZipFile(HfFileSystem(token=False).open(f"datasets/{i}/{p}")).infolist(),key=lambda z:z.file_size) if z.file_size>50 and not z.is_dir()]; m=next(((a,b) for b in n for a,c in K[:5] if re.search(c,b,re.I) and not SKIP.search(b)),None)
                    if not m: o["tried"].append((kind,p,"archive of "+(n[0].split(".")[-1] if n else "nothing"))); continue
                    k2=m[0]; url="zip://"+m[1]+"::"+url; ex={"delimiter":"\t"} if m[1].lower().endswith(".tsv") else {}
                except Exception as e: o["tried"].append((kind,p,clean(e))); continue
            ok,d=row(k2,url,ex); o["tried"].append((k2,p,d))
            if ok: o.update(works=True,kind=k2,file=p,url=url,detail=d,extra=ex); break
        if o["works"]: break
    R.append(o); json.dump(R,open(out,"w",encoding="utf-8"))
