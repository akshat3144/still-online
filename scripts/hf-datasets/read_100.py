# Stricter test of the 151 popular datasets that can be opened again: read the first 100 rows (or all, if there are fewer) with the route that the rescue list gives. Pictures, sound and video: read 20 files in full and check the start of each. No code from a dataset is run.
import os,sys,json,time,tempfile,re,csv,urllib.parse,itertools
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+"/audio_placeholder")   # sound is passed on as raw bytes, without playing it
part,of,stop=int(sys.argv[1]),int(sys.argv[2]),time.time()+float(sys.argv[3]); LIMIT=int(os.environ.get("LIMIT","150")); only=set(sys.argv[4].split(",")) if len(sys.argv)>4 and sys.argv[4]!="all" else None
os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","r100_"+str(part)),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1"); os.environ.pop("HF_TOKEN",None)
import datasets,logging,requests; datasets.disable_progress_bars(); logging.disable(logging.CRITICAL); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
from datasets.utils.file_utils import xopen
NET=r"(?i)connect|reset|timed? ?out|429|closed|50[234]|too many|readerror|remote end"; clean=lambda e:type(e).__name__+": "+" ".join(str(e).split())[:170]; MEDIA=r"(?i)\.(jpe?g|png|webp|gif|wav|mp3|flac|ogg|opus|mp4|webm|mkv|avi)$"
START=(b"\xff\xd8\xff",b"\x89PNG",b"GIF8",b"RIFF",b"ID3",b"fLaC",b"OggS",b"\xff\xfb",b"\xff\xf3",b"\xff\xf2",b"\x1aE\xdf\xa3"); good=lambda b:len(b)>50 and (b.startswith(START) or b[4:8]==b"ftyp")
def again(f,n=7):
    for k in range(n):
        try: return f()
        except Exception as e:
            if re.search(NET,str(e)) and k<n-1: time.sleep(60 if "429" in str(e) else 2*(k+1)); continue
            raise
def web(u):   # hf://datasets/a/b[@version]/path -> plain address, so that the request limit of the API is not used
    m=re.match(r"hf://datasets/([^/]+/[^/@]+)(?:@([^/]+))?/(.+)$",u); p=re.sub(r"\[([\[\*\?])\]",r"\1",m[3]); return f"https://huggingface.co/datasets/{m[1]}/resolve/{m[2] or 'main'}/{urllib.parse.quote(urllib.parse.unquote(p))}"
def tree(i,rev="main",folder=""):
    def f(): r=requests.get(f"https://huggingface.co/api/datasets/{i}/tree/{rev}{'/'+urllib.parse.quote(folder) if folder else ''}?recursive=true",timeout=30); r.raise_for_status(); return [(x.get("size",0),x["path"]) for x in r.json() if x.get("type")=="file"]
    return again(f)
import gzip; COPY=json.load(gzip.open("data/tests/copies_raw.json.gz","rt",encoding="utf-8"))   # file lists of the copies, from copies_fetch.py
def copy_files(i): return sorted(p for p,_ in COPY[i]["files"] if p.endswith(".parquet"))
def rows(kind,files,more,n=100):
    def f():
        d=datasets.load_dataset(kind,data_files=files,split="train",streaming=True,**more)
        try: d=d.decode(False)
        except Exception: pass
        got=0; t=time.time()
        for r in itertools.islice(d,n):
            assert len(r)>0; got+=1
            if time.time()-t>100: break
        return got
    return again(f)
def plain(url,n=100):   # one JSON object per line, read with Python alone
    def f():
        got=0
        with requests.get(url,stream=True,timeout=60) as r:
            r.raise_for_status()
            for l in r.iter_lines(chunk_size=1<<16):
                if l.strip(): json.loads(l); got+=1
                if got>=n: break
        return got
    return again(f)
def media(i,u):   # u: a picture, sound or video file of the dataset, perhaps inside a ZIP archive
    if u.startswith("zip://"):
        import zipfile; from huggingface_hub import HfFileSystem
        inner,outer=u[6:].split("::",1); p=re.sub(r"\[([\[\*\?])\]",r"\1",re.match(r"hf://datasets/[^/]+/[^/]+/(.+)$",outer)[1])
        def f():
            z=zipfile.ZipFile(HfFileSystem(token=False,skip_instance_cache=True).open(f"datasets/{i}/{urllib.parse.unquote(p)}")); q=[x for x in z.infolist() if re.search(MEDIA,x.filename) and "__MACOSX" not in x.filename and x.file_size>50][:20]; t=time.time(); return [z.read(x) for x in q if time.time()-t<60]
        B=again(f)
    else:
        p=urllib.parse.unquote(re.match(r"hf://datasets/[^/]+/[^/]+/(.+)$",u)[1]); F=[q for s,q in tree(i,folder=os.path.dirname(p)) if re.search(MEDIA,q)][:20]; B=[again(lambda q=q:requests.get(f"https://huggingface.co/datasets/{i}/resolve/main/{urllib.parse.quote(q)}",timeout=60).content) for q in F]
    return len(B),sum(map(good,B))
L=[r for r in csv.DictReader(open("results/popular_rescue_list.csv",encoding="utf-8-sig")) if r["status"].startswith(("Full","Waiting","Opens from")) and (only is None or r["dataset"] in only)]
def test(r):
    i,c=r["dataset"],r["how_to_open"]; o=dict(id=i,route=r["status"].split()[0])
    try:
        if o["route"]=="Waiting":
            rev=re.search(r'revision="([^"]+)"',c)[1]; cfg=again(lambda:datasets.get_dataset_config_names(i,revision=rev)); D=again(lambda:datasets.load_dataset(i,cfg[0],revision=rev,streaming=True)); sp=list(D)[0]
            def f():
                d=D[sp]
                try: d=d.decode(False)
                except Exception: pass
                return sum(1 for _ in itertools.islice(d,100))
            o.update(kind="fix",subsets=cfg[:400],rows=again(f))
        elif o["route"]=="Full":
            F=copy_files(i); m=re.search(r"parquet/([^\"]*)/\*\.parquet",c); a=next((p for p in F if m and p.startswith(m[1]+"/")),F[0]); G=[a]+[p for p in F if p!=a]
            for a in G[:6]:
                o.update(kind="parquet",file=a,rows=rows("parquet",web(f"hf://datasets/{i}@refs%2Fconvert%2Fparquet/{a}"),{}))
                if o["rows"]: break
        else:
            kind=re.match(r'load_dataset\("(\w+)"',c)[1]; u=re.search(r'data_files="([^"]+)"',c)[1]; more={"delimiter":"\t"} if "delimiter" in c else {}; o.update(kind=kind,file=u)
            if kind in ("imagefolder","audiofolder","videofolder") and (u.startswith("zip://") or re.search(MEDIA,u)): a,b=media(i,u); o.update(files=a,files_good=b)
            elif kind in ("imagefolder","audiofolder","videofolder"): a,b=media(i,"zip://x::"+u) if u.endswith(".zip") else (0,0); o.update(files=a,files_good=b)
            else:
                v=u if u.startswith("zip://") or "*" in re.sub(r"\[\*\]","",u) else web(u)
                if u.startswith("zip://"): z,y=u.split("::",1); v=z+"::"+web(y)
                try: o["rows"]=rows(kind,v,more)
                except Exception as e:
                    o["error"]=clean(e)
                    if kind=="json" and v.startswith("https://"):
                        try: o["plain"]=plain(v)
                        except Exception as e2: o["plain_error"]=clean(e2)
    except Exception as e: o["error"]=clean(e)
    return o
if len(sys.argv)>5: print("RESULT"+json.dumps(test(L[0]))); os._exit(0)
import subprocess
out=f"data/tests/read_100_{part}.json"; old=[r for p in range(8) for f in [f"data/tests/read_100_{p}.json"] if os.path.exists(f) for r in json.load(open(f,encoding="utf-8"))]; done={r["id"] for r in old if not re.search(NET+"|too slow",r.get("error","")) and not (r.get("kind")=="parquet" and r.get("rows")==0)}; R=[r for r in (json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []) if r["id"] in done]
for r in [x for x in L if x["dataset"] not in done][part%of::of]:
    if time.time()>stop: break
    t=time.time(); i=r["dataset"]
    try: q=subprocess.run([sys.executable,os.path.abspath(__file__),str(part),"1","0",i,"one"],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=LIMIT).stdout; o=json.loads(q[q.index("RESULT")+6:])
    except subprocess.TimeoutExpired: o=dict(id=i,route=r["status"].split()[0],error=f"too slow (more than {LIMIT} seconds)")
    except ValueError: o=dict(id=i,route=r["status"].split()[0],error="no answer")
    o["seconds"]=round(time.time()-t); R.append(o); json.dump(R,open(out,"w",encoding="utf-8"),indent=0); print(i,"|",o.get("kind"),"|",o.get("rows",""),f"{o.get('files_good')} of {o.get('files')} files" if "files" in o else "","|",o.get("error",""),"| plain:" if "plain" in o else "",o.get("plain",""),"|",o["seconds"],"s")
