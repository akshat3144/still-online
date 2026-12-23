# Do the failing datasets still tell people to use the one-line call that no longer works? (their own README files, read in memory)
import gzip,json,re,sys,time,collections,concurrent.futures as cf; from hfget import *
R=json.load(gzip.open(sys.argv[1],"rt",encoding="utf-8")); B=[r for r in R if not r["why"].startswith("~") and r["why"]!="loads"]; t=time.time()
def one(r):
    q=get(f"https://huggingface.co/datasets/{r['id']}/resolve/main/README.md",raw=True,tries=6); r=dict(id=r["id"],why=r["why"],downloads=r["downloads"],likes=r["likes"],langs=len(r["langs"]))
    if q is None: return dict(r,st="unreachable")
    if not q.ok: return dict(r,st="no readme" if q.status_code==404 else f"http{q.status_code}")
    x=q.text; body=re.sub(r"(?s)^---.*?\n---","",x,count=1); own=re.escape(r["id"]); nm=re.escape(r["id"].split("/")[-1])
    return dict(r,st="ok",chars=len(body.strip()),own=bool(re.search(r"load_dataset\(\s*(?:path\s*=\s*)?[\"'](?:"+own+"|"+nm+r")[\"']",x)),any=("load_dataset(" in x))
with cf.ThreadPoolExecutor(8) as p: Z=list(p.map(one,B))
json.dump(Z,open("readme.json","w",encoding="utf-8")); print(len(Z),"failing datasets in",round(time.time()-t),"s |",dict(collections.Counter(z["st"] for z in Z)))
for w in [None]+[a for a,_ in collections.Counter(z["why"] for z in Z).most_common()]:
    z=[a for a in Z if w is None or a["why"]==w]; o=[a for a in z if a.get("own")]; print(f"{w or 'ALL FAILING':<34} {len(z):>4} | README tells users to call load_dataset on it: {len(o):>4} ({100*len(o)/len(z):.0f}%) | their downloads/30d {sum(a['downloads'] for a in o):,}")
print("most downloaded with broken instructions:",[(a["id"],a["why"][:22]) for a in sorted([a for a in Z if a.get("own")],key=lambda a:-a["downloads"])[:12]])
