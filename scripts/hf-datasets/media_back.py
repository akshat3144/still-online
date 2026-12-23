# Test 2 in the other direction: does a row that names a picture, a sound or a video still have this file? For datasets that count as "all parts" and keep such files as single files or in ZIP archives (their tables of contents can be read alone).
# At most 12 archives per dataset, the smallest first; up to 5,000 rows per table. TAR archives would have to be read from end to end and are left out, except for one small one. Result: tests/media_back.json. Usage: media_back.py <seconds> ["names"]
import sys,re,json,collections,io,glob,os,time,csv,random,zipfile,tarfile,unicodedata,gzip as gz; from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from named_files import files,get,script,U; import urllib.request,urllib.parse
sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); OUT=U+"media_back.json"; T0=time.time(); SEC=float(sys.argv[1]) if __name__=="__main__" else 60
MED=re.compile(r"(?i)\.(jpe?g|png|webp|gif|bmp|tiff?|wav|mp3|flac|ogg|opus|m4a|mp4|avi|webm|npy)$"); TAB=re.compile(r"(?i)\.(jsonl?|csv|tsv|txt|parquet)(\.gz)?$"); NOT=re.compile(r"(?i)(^|/)(readme|licen[cs]e|\.git|dataset_infos?\.|requirements|__macosx|\.ipynb)|\.(py|md)$"); NAME=re.compile(r"(?i)[^\s\"',;|<>\[\](){}]+\.(?:jpe?g|png|webp|gif|bmp|tiff?|wav|mp3|flac|ogg|opus|m4a|mp4|avi|webm)\b")
stem=lambda n:re.sub(r"\.[A-Za-z0-9]+$","",n); base=lambda n:unicodedata.normalize("NFC",os.path.basename(n.replace("\\","/")).lower())
class Remote(io.RawIOBase):   # a stored file that is read piece by piece
    def __init__(s,i,p,size,block=1<<18): s.i,s.p,s.n,s.pos,s.B,s.c=i,p,size,0,block,{}
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.pos
    def seek(s,o,w=0): s.pos=o if w==0 else s.pos+o if w==1 else s.n+o; return s.pos
    def readinto(s,b): d=s.read(len(b)); b[:len(d)]=d; return len(d)
    def read(s,n=-1):
        n=s.n-s.pos if n<0 else min(n,s.n-s.pos); out=b""
        while n>0:
            k=s.pos//s.B
            if k not in s.c:
                m=max(1,min(32,-(-(s.pos%s.B+n)//s.B))); d=get(s.i,s.p,rng=f"bytes={k*s.B}-{min((k+m)*s.B,s.n)-1}")
                for j in range(m): s.c[k+j]=d[j*s.B:(j+1)*s.B]
            q=s.c[k][s.pos%s.B:][:n]
            if not q: break
            out+=q; s.pos+=len(q); n-=len(q)
        return out
Z=lambda i,p:zipfile.ZipFile(io.BufferedReader(Remote(i,p,files(i)[p]),1<<18)); inside=lambda i,p:[m.filename for m in Z(i,p).infolist() if not m.is_dir() and not NOT.search(m.filename)]
def rows(name,b):
    n=name.lower()
    if n.endswith(".gz"): import zlib; b=zlib.decompressobj(31).decompress(b); n=n[:-3]
    if n.endswith(".parquet"): import pyarrow.parquet as pq; return [[str(v)[:300] for v in r.values()] for r in pq.read_table(io.BytesIO(b)).slice(0,5000).to_pylist()]
    t=b.decode("utf-8-sig","replace")
    if n.endswith((".jsonl",".json")):
        if n.endswith(".json"):
            try:
                j=json.loads(t); j=j if isinstance(j,list) else next((v for v in j.values() if isinstance(v,list)),[j]); return [[json.dumps(r,ensure_ascii=False)[:3000]] for r in random.Random(1).sample(j,min(len(j),5000))]
            except Exception: pass
        return [[l[:3000]] for l in t.split("\n")[:-1][:5000] or [t] if l.strip()]
    d="\t" if n.endswith(".tsv") or t[:2000].count("\t")>t[:2000].count(",") else ","; l=re.split(r"\r\n|\r|\n",t); l=l[:-1] if len(l)>2 else l
    try: return [r for r in csv.reader(l[1:5001],delimiter=d) if r]
    except csv.Error: return [x.split(d) for x in l[1:5001] if x]
def general(i):
    F={p:z for p,z in files(i).items() if not NOT.search(p) and z}; M={base(p) for p in F if MED.search(p)}; zips=sorted([p for p in F if p.lower().endswith(".zip")],key=lambda p:F[p]); tabs=[(p,F[p],None) for p in F if TAB.search(p)]
    for k,p in enumerate(zips[:12]):
        z=Z(i,p); L_=[m for m in z.infolist() if not m.is_dir() and not NOT.search(m.filename)]; M|={base(m.filename) for m in L_ if MED.search(m.filename)}
        if k<3: tabs+=[(m.filename,m.file_size,(z,m)) for m in L_ if TAB.search(m.filename) and m.file_size<2e7][:3]
    S={stem(m) for m in M}; n=h=0; how=[]
    for p,z,src in sorted(tabs,key=lambda x:-x[1])[:8]:
        if time.time()-T0>SEC: return None
        R=rows(p,src[0].read(src[1]) if src else get(i,p,rng=f"bytes=0-{min(z,z if p.endswith('.parquet') and z<4e7 else 6_000_000)-1}")); names=[[base(m[0]) for x in r for m in NAME.finditer(x)] for r in R]
        if R and sum(map(bool,names))>=.5*len(R): v=[any(q in M or stem(q) in S for q in x) for x in names if x]; how.append(os.path.basename(p)+": names")
        elif R:
            w=max(map(len,R)); k=max(range(w),key=lambda k:sum(len(r)>k and stem(base(str(r[k]).strip())) in S for r in R[:400])); v=[len(r)>k and (base(str(r[k]).strip()) in S or stem(base(str(r[k]).strip())) in S) for r in R]
            if sum(v)<.3*len(v): continue
            how.append(os.path.basename(p)+f": column {k+1}")
        else: continue
        n+=len(v); h+=sum(v)
    return dict(rows=n,with_file=h,how=how[:4]) if n else None
def exact(L,key,cut=""):   # tables that name every file with its full path
    def f(i): F={unicodedata.normalize("NFC",p) for p in files(i)}; n=[unicodedata.normalize("NFC",x)[len(cut):] for p in L for a in json.loads(get(i,p)) for x in ([a[key]] if isinstance(a[key],str) else a[key])]; return dict(rows=len(n),with_file=sum(x in F for x in n),how=[f"{p.split('/')[-1]}: full paths" for p in L])
    return f
def obimd(i): j=json.loads(get(i,"data.json")); a,b=set(inside(i,"rubbing.zip")),set(inside(i,"facsimile.zip")); return dict(rows=len(j),with_file=sum(x["Rubbing"] in a and x["Facsimile"] in b for x in j),how=["data.json: two pictures per row"])
def coco(i):
    n=h=0
    for p in files(i):
        if p.endswith(".zip"):
            z=Z(i,p); N={base(m) for m in z.namelist()}
            for c in [m for m in z.namelist() if m.endswith("_annotations.coco.json")]: q=json.loads(z.read(c))["images"]; n+=len(q); h+=sum(base(m["file_name"]) in N for m in q)
    return dict(rows=n,with_file=h,how=["_annotations.coco.json: names"])
def pairs(i):   # a text file of the same name for every picture
    F=files(i); z=sorted([p for p in F if p.endswith(".zip")],key=lambda p:F[p])[:6]; L_=[m for p in z for m in inside(i,p)] if z else [p for p in F if not NOT.search(p)]; P={stem(m) for m in L_ if MED.search(m)}; T={stem(m) for m in L_ if m.endswith((".txt",".json"))}; return dict(rows=len(T),with_file=len(T&P),how=[f"same name, {len(z)} archives" if z else "same name"])
def filipino(i): z=Z(i,"fil.zip"); C={base(m) for m in z.namelist()}; r=[x.split(",")[1] for n in ("fil/train.csv","fil/test.csv") for x in re.split(r"\r\n|\r|\n",z.read(n).decode("utf-8-sig","replace"))[1:] if x.count(",")>=3]; return dict(rows=len(r),with_file=sum(base(x) in C for x in r),how=["train.csv, test.csv: names"])
def passports(i):
    with tarfile.open(fileobj=io.BytesIO(get(i,"data/images.tar.gz")),mode="r:*") as t: S={base(m) for m in t.getnames()}
    p=next(p for p in files(i) if p.endswith(".csv")); r=[x for x in re.split(r"\r?\n",get(i,p).decode("utf-8-sig"))[1:] if x.strip()]; return dict(rows=len(r),with_file=sum(any(base(v) in S for v in re.split(r"[;,]",x)) for x in r),how=[p.split("/")[-1]+": names"])
def winogavil(i): z=next(p for p in files(i) if p.endswith(".zip")); M={stem(base(m)) for m in inside(i,z)}; r=list(csv.DictReader(io.StringIO(get(i,"winogavil_dataset.csv").decode("utf-8-sig")))); v=[all(x.lower() in M for x in json.loads(a["candidates"])) for a in r]; return dict(rows=len(v),with_file=sum(v),how=["winogavil_dataset.csv: 5 to 12 pictures per row"])
def two_lines(i):   # scripts in which every sound has two lines, the first of them with its number; the smallest archives
    F=files(i); n=h=0; M=set()
    for p in sorted([p for p in F if p.lower().endswith(".zip")],key=lambda p:F[p])[:12]:
        M|={stem(base(m.filename)) for m in Z(i,p).infolist() if MED.search(m.filename)}
    T=sorted([p for p in F if "/script/" in p.lower() and p.lower().endswith(".txt")],key=lambda p:-F[p])[:8]
    for p in T: x=[l.split("\t")[0].strip() for l in re.split(r"\r?\n",get(i,p).decode("utf-8-sig","replace"))]; x=[v for v in x if re.fullmatch(r"\d{6,}",v)]; n+=len(x); h+=sum(v in M for v in x)
    return dict(rows=n,with_file=h,how=[f"{len(T)} scripts: column 1"])
def filled(i): F=files(i); S={re.sub(r"\.[a-z]+$","",p.split("/")[-1].lower()) for p in F if p.endswith(".wav")}; n=[re.sub(r"\.[a-z]+$","",re.split(r"[\s/]",l)[-1].lower()) for q in ("alloktrainfiles","testfiles") for p in F if p.split("/")[-1]==q for l in get(i,p).decode("latin-1").split("\n") if l.strip()]; return dict(rows=len(n),with_file=sum(x in S for x in n),how=["alloktrainfiles, testfiles"])
def yfcc(i):   # every table belongs to the archive of the same number: the four smallest pairs
    F=files(i); n=h=0
    for p in sorted([p for p in F if p.startswith("data/") and p.endswith(".zip")],key=lambda p:F[p])[:4]:
        k=p.split("/")[-1][:-4]; M={stem(base(m)) for m in inside(i,p)}; r=[json.loads(l) for l in gz.decompress(get(i,f"metadata/metadata_{k}.jsonl.gz")).decode().split("\n") if l.strip()]; f=next(c for c in r[0] if str(r[0][c]).lower() in M or stem(base(str(r[0][c]))) in M); n+=len(r); h+=sum(stem(base(str(x[f]))) in M for x in r)
    return dict(rows=n,with_file=h,how=["metadata_#.jsonl.gz: names, 4 archives"])
def diffusion(i):   # every archive holds a table for its own pictures: the eight smallest archives
    F=files(i); n=h=0
    for p in sorted([p for p in F if p.endswith(".zip")],key=lambda p:F[p])[:8]:
        z=Z(i,p); N={base(m) for m in z.namelist()}; j=json.loads(z.read(next(m for m in z.namelist() if m.endswith(".json")))); n+=len(j); h+=sum(base(k) in N for k in j)
    return dict(rows=n,with_file=h,how=["part-#.json: names, 8 archives"])
SKIP={"Rui6188/50States10K_Sample":"a sample by design; the script gives the pictures of each folder and does not read info.txt","nyanko7/danbooru2023":"the pictures are in 2,020 TAR archives"}
OWN={"LLVM-AD/maplm_v1_5":exact(["data/train/train.json","data/val/val.json","data/test/test.json"],"images"),"Dangindev/viet-cultural-vqa":exact(["splits/train_data.json","splits/val_data.json","splits/test_data.json"],"image_path","data/"),"KLOBIP/OBIMD":obimd,"ahmetkasif/fishlens":coco,"animelover/princess-connect-images":pairs,"animelover/danbooru2022":pairs,"faztasia/baby-anime":pairs,"Khalsuu/filipino_dataset_script":filipino,"UniqueData/generated-vietnamese-passeports-dataset":passports,"severo/winogavil":winogavil,"calistacxy/imda-dataset":two_lines,"KTH/waxholm":filled,"dalle-mini/YFCC100M_OpenAI_subset":yfcc,"poloclub/diffusiondb":diffusion}
if __name__=="__main__":
    L=json.load(open(U+"levels.json",encoding="utf-8")); K={}
    for f in sorted(glob.glob(U+"links_*.json"),key=lambda f:(int(re.findall(r"\d+",f)[-1]),f)):
        for r in json.load(open(f,encoding="utf-8")): K[r["id"]]=r
    R=json.load(open(OUT,encoding="utf-8")) if os.path.exists(OUT) else {}; Q=sys.argv[2].split() if len(sys.argv)>2 else [i for i,v in L.items() if v["own"]=="all" and v["copy"]!="all" and v["fix"]!="all" and i not in R and i not in SKIP and (i in OWN or (K.get(i) or {}).get("media") and any(p.lower().endswith(".zip") or MED.search(p) for p in files(i)))]
    def go(i):
        if time.time()-T0>SEC: return i,None,""
        try: return i,(OWN.get(i) or general)(i),""
        except Exception as e: return i,None,type(e).__name__+": "+str(e)[:80]
    with ThreadPoolExecutor(5) as ex:
        for i,r,e in ex.map(go,Q):
            if r: R[i]=r; json.dump(R,open(OUT,"w",encoding="utf-8"),indent=0,ensure_ascii=False)
            print(i,r or e or "no table that names the files")
    print(len(R),"datasets; rows",sum(r["rows"] for r in R.values()),"| with their file",sum(r["with_file"] for r in R.values()),"| not complete:",{i:r for i,r in R.items() if r["with_file"]<r["rows"]})
