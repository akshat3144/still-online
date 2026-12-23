# Full loadability audit: what does Hugging Face's own loading service say about each of the 10,000 most-downloaded datasets (list of 22 Dec 2026)? Raw errors are kept for coding by hand.
import gzip,json,sys,time,collections,urllib.parse,concurrent.futures as cf; from hfget import *
src,part,of=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); L=json.load(gzip.open(src,"rt",encoding="utf-8")); Q=[(i+1,x) for i,x in enumerate(L)][part::of]; t=time.time()
def one(q):
    k,x=q; b=dict(rank=k,id=x["id"],downloads=x["downloads"],likes=x["likes"],created=x["createdAt"][:10],modified=x["lastModified"][:10],gated=bool(x.get("gated")),langs=[a[9:] for a in x["tags"] if a.startswith("language:")],tasks=[a[16:] for a in x["tags"] if a.startswith("task_categories:")])
    r=get("https://datasets-server.huggingface.co/splits?dataset="+urllib.parse.quote(x["id"],safe=""),raw=True,tries=8)
    if r is None: return dict(b,http=None)
    try: j=r.json()
    except Exception: j={}
    return dict(b,http=r.status_code,code=r.headers.get("X-Error-Code",""),exc=j.get("cause_exception"),cause=(j.get("cause_message") or "")[:400],error=(j.get("error") or "")[:300],nsplits=len(j.get("splits",[])))
R=[]
with cf.ThreadPoolExecutor(8) as p:
    for n,r in enumerate(p.map(one,Q),1): R.append(r)
json.dump(R,open(f"part{part}.json","w",encoding="utf-8")); print(f"part {part}: {len(R)} in {time.time()-t:.0f}s | http",dict(collections.Counter(r["http"] for r in R)))
