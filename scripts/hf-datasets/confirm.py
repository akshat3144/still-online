# Independent confirmation: what does Hugging Face's own viewer service report when it tries to load each affected dataset, and a control group?
import json,random,collections,urllib.parse,concurrent.futures as cf; from hfget import *
R=json.load(open("census2.json",encoding="utf-8")); L=json.load(open("top_list.json",encoding="utf-8")); s=[r["id"] for r in R if r.get("state2",r["state"])=="script"]
random.seed(9); un=random.sample([r["id"] for r in R if r["kind"]=="untagged" and r["state"]=="none"],60); ok=random.sample([x["id"] for x in L if any(t.startswith("library:") for t in x["tags"])],60)
def one(i):
    r=get("https://datasets-server.huggingface.co/splits?dataset="+urllib.parse.quote(i,safe=""),raw=True,tries=5)
    if r is None: return i,"unreachable"
    if r.ok: return i,"loads"
    try: j=r.json()
    except Exception: return i,f"http {r.status_code}"
    m=j.get("cause_message") or j.get("error") or ""; return i,("SCRIPT ERROR" if "scripts are no longer supported" in m else "viewer disabled by owner" if "viewer is disabled" in m else "access restricted" if r.status_code in(401,403) or "gated" in m.lower() or "authent" in m.lower() else "other: "+m[:70])
out={}
for n,g in (("affected",s),("untagged, no script",un),("tagged",ok)):
    with cf.ThreadPoolExecutor(6) as p: z=list(p.map(one,g))
    out[n]=z; c=collections.Counter(("other" if v.startswith("other") else v) for _,v in z); print(n,len(g),dict(c)); print("    examples of other:",collections.Counter(v for _,v in z if v.startswith("other")).most_common(4))
json.dump(out,open("confirm.json","w",encoding="utf-8"))
