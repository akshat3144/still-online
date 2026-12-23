# Datasets that hold nothing but a loading script: does the script name the address of the original data, and does that address still deliver a file? The script is read as text and never run. From each address only the first bytes are requested.
import json,csv,os,re,sys,ast,time,threading,concurrent.futures as cf,warnings,urllib.parse; warnings.filterwarnings("ignore"); import requests; sys.path.insert(0,"scripts/hf-datasets"); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); from script_subsets import ev,run,No
D="data/"; J=lambda f:json.load(open(D+f,encoding="utf-8")); OUT=D+"tests/script_only_addresses.json"; stop=time.time()+float(sys.argv[1]); W={}
for f in ("repair_wider_sample_raw.json","tests/random_79.json","tests/redo_random_out.json","tests/redo2_random_out.json"): W.update({r["id"]:r for r in J(f)})
G={}
for i,r in W.items():
    if r.get("only_script") and not r.get("full_copy") and not (r.get("copy") or {}).get("partial"): G.setdefault(i,[]).append("random")
for r in J("labelled_repairs.json"):
    if r.get("only_script") and not r.get("full_copy") and not (r.get("copy") or {}).get("partial"): G.setdefault(r["id"],[]).append("labelled")
G.setdefault("SEACrowd/wikilingua",[]).append("random")
for r in csv.DictReader(open("results/popular_rescue_list.csv",encoding="utf-8-sig")):
    if "only the script" in r["status"]: G.setdefault(r["dataset"],[]).append("popular")
print(len(G),"datasets"); O=json.load(open(OUT,encoding="utf-8")) if os.path.exists(OUT) else {}; lock=threading.RLock(); H={"User-Agent":"Mozilla/5.0 (compatible; dataset-availability-check)"}
def get(u,**k):
    for n in range(4):
        if time.time()>stop: return None,"time"
        try: return requests.get(u,timeout=25,**k),""
        except requests.exceptions.SSLError as e: return None,"certificate"
        except requests.RequestException as e: err=type(e).__name__; time.sleep(1.2+n)
    return None,err
SKIPNAME=re.compile(r"(?i)homepage|citation|licen[cs]e|description|paper|readme|doc|repo_?url|project|website"); PAGE=re.compile(r"(?i)arxiv\.org|aclanthology|aclweb\.org/anthology/[A-Z]?\d|doi\.org|creativecommons|opensource\.org|apache\.org/licenses|choosealicense|github\.com/huggingface/datasets|semanticscholar|openreview|wikipedia\.org/wiki|huggingface\.co/docs|w3\.org")
def urls(t):
    """addresses in the script, with the names of the constants that hold them; f-strings and joins of constants are resolved where possible"""
    try: tree=ast.parse(t)
    except SyntaxError: return [(None,u) for u in re.findall(r"https?://[^\s\"'<>)\]]+",t)]
    e={}; run(tree.body,e,tree)
    for c in tree.body:
        if isinstance(c,ast.ClassDef): run(c.body,e,tree)
    out=[]
    def walk(v,name,d=0):
        if isinstance(v,str):
            if re.match(r"\s*(https?|ftp)://\S+\s*$",v): out.append((name,v.strip()))
        elif isinstance(v,dict) and d<5: [walk(x,name,d+1) for x in v.values()]
        elif isinstance(v,(list,tuple)) and d<5: [walk(x,name,d+1) for x in v]
    for k,v in e.items():
        if isinstance(k,str): walk(v,k)
    doc={id(n.value) for n in ast.walk(tree) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant)}
    for n in ast.walk(tree):
        if isinstance(n,(ast.JoinedStr,ast.BinOp)) or (isinstance(n,ast.Constant) and isinstance(n.value,str) and id(n) not in doc):
            try: walk(ev(n,e),"inline")
            except Exception: pass
        if isinstance(n,ast.Call) and getattr(n.func,"attr",None)=="join" and n.args:
            try: a=[ev(x,e) for x in n.args]; (isinstance(a[0],str) and a[0].startswith("http") and all(isinstance(x,str) for x in a)) and walk("/".join(x.strip("/") if k else x.rstrip("/") for k,x in enumerate(a)),"join")
            except Exception: pass
    seen={}; 
    for k,u in out: seen.setdefault(u,k if k not in ("inline","join") else seen.get(u,k))
    return [(k,u) for u,k in seen.items()]
def test(u):
    v=re.sub(r"github\.com/([^/]+/[^/]+)/blob/",r"github.com/\1/raw/",u); r,err=get(v,headers={**H,"Range":"bytes=0-3000"},stream=True,allow_redirects=True)
    if r is None: return dict(url=u,ok=False,why=err)
    try: b=next(r.iter_content(3000),b"")
    except Exception as e: b=b""
    ct=r.headers.get("Content-Type","").split(";")[0]; size=int((r.headers.get("Content-Range","/0").split("/")[-1] or 0) if "Content-Range" in r.headers and r.headers["Content-Range"].split("/")[-1].isdigit() else r.headers.get("Content-Length",0) or 0); page=ct=="text/html" or b[:300].lstrip().lower().startswith((b"<!doctype html",b"<html")); att="attachment" in r.headers.get("Content-Disposition","").lower(); drive=b"virus scan warning" in b.lower() or b"download anyway" in b.lower(); r.close()
    return dict(url=u,status=r.status_code,type=ct,size=size,ok=bool(r.status_code in (200,206) and len(b)>20 and (att or drive or not page)),why="" if r.status_code in (200,206) else "status "+str(r.status_code),page=page)
def one(i):
    if i in O or time.time()>stop: return
    r,err=get(f"https://huggingface.co/datasets/{i}/resolve/main/{i.split('/')[-1]}.py")
    if r is None or not r.ok: return
    U=[(k,u) for k,u in urls(r.text) if not PAGE.search(u) and not (k and SKIPNAME.search(k))]; T=[]
    U=U[:1]+U[1:-1][::max(1,len(U)//10)]+U[-1:] if len(U)>12 else U
    for k,u in dict((u,(k,u)) for k,u in U).values(): T.append(dict(test(u),name=k))
    if time.time()>stop: return
    with lock: O[i]=dict(groups=G[i],script_chars=len(r.text),addresses=len(U),tests=T,downloads=bool(re.search(r"dl_manager|download",r.text)),text=r.text); json.dump(O,open(OUT,"w",encoding="utf-8")); print(i,G[i],len(T),"tested",sum(t["ok"] for t in T),"deliver a file |",[(t["url"][:70],t.get("status"),t.get("type"),t["ok"]) for t in T][:3])
with cf.ThreadPoolExecutor(8) as p: list(p.map(one,list(G)))
print("done",len(O),"of",len(G))
