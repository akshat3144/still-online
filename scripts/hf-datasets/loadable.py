# Pilot loadability audit: 1,000 random datasets from the 10,000 most downloaded, as judged by Hugging Face's own loading service
import json,random,collections,time,urllib.parse,concurrent.futures as cf; from hfget import *
L=json.load(open("top_list.json",encoding="utf-8")); random.seed(21); Q=random.sample(L,1000); t=time.time()
def one(x):
    g=[a[9:] for a in x["tags"] if a.startswith("language:")]; b=dict(id=x["id"],nl=len(g),en=g==["en"],gated=bool(x.get("gated")),year=x["createdAt"][:4],downloads=x["downloads"])
    r=get("https://datasets-server.huggingface.co/splits?dataset="+urllib.parse.quote(x["id"],safe=""),raw=True,tries=5)
    if r is None: return dict(b,why="unreachable")
    if r.ok: return dict(b,why="loads")
    try: j=r.json()
    except Exception: j={}
    m=(j.get("cause_message") or "")+" | "+(j.get("error") or ""); c=r.headers.get("X-Error-Code",""); l=m.lower()
    k="restricted" if r.status_code in (401,403) or b["gated"] or "gated" in l or "authenticat" in l else "script removed" if "scripts are no longer" in l or "arbitrary python" in l else "viewer turned off" if "viewer is disabled" in l else "no supported data files" if "no (supported) data files" in l or "emptydataset" in c.lower() or "data files found" in l else "mixed file formats" if "infer the same data file format" in l else "not ready / server side" if r.status_code in (500,502,503,504) and "notready" in (c+l).replace(" ","").lower() else "other load error"
    return dict(b,why=k,code=c,http=r.status_code,msg=m[:160])
with cf.ThreadPoolExecutor(8) as p: R=list(p.map(one,Q))
json.dump(R,open("loadable.json","w",encoding="utf-8")); c=collections.Counter(r["why"] for r in R); print(len(R),"in",round(time.time()-t),"s |",dict(c.most_common()))
op=[r for r in R if r["why"] not in("restricted","viewer turned off","unreachable","not ready / server side")]; bad=[r for r in op if r["why"]!="loads"]; print("open and testable:",len(op),"| do not load:",len(bad),f"({100*len(bad)/len(op):.1f}%)")
print("error codes among 'other':",collections.Counter((r["code"],r["msg"][:75]) for r in R if r["why"]=="other load error").most_common(9))
f=lambda q:(lambda z:f"{sum(r['why']!='loads' for r in z)}/{len(z)}")([r for r in op if q(r)]); print("fail by group: English only",f(lambda r:r["en"]),"| 10+ languages",f(lambda r:r["nl"]>=10),"| no language tag",f(lambda r:r["nl"]==0))
