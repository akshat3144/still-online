import json,urllib.request,urllib.parse,time,sys
def get(u):
    for i in range(4):
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"research-script/1.0"}),timeout=15)
            return json.load(r), r.headers
        except Exception as e:
            err=e; time.sleep(3)
    raise err
def scan(params,pages=1):
    u="https://huggingface.co/api/datasets?"+urllib.parse.urlencode(params); out=[]
    for i in range(pages):
        d,h=get(u); out+=d
        L=h.get("Link")
        if not L: break
        u=L.split(">")[0][1:]
    return out
def isscript(x):
    n=x["id"].split("/")[-1]
    return any(s["rfilename"]==n+".py" for s in x.get("siblings",[]))
for label,p,pg in [("top1000",{"sort":"downloads","direction":-1,"limit":500,"full":"true"},2),
 ("hi",{"language":"hi","sort":"downloads","direction":-1,"limit":500,"full":"true"},2),
 ("ta",{"language":"ta","sort":"downloads","direction":-1,"limit":500,"full":"true"},2),
 ("bn",{"language":"bn","sort":"downloads","direction":-1,"limit":500,"full":"true"},2)]:
    d=scan(p,pg); s=[x for x in d if isscript(x)]
    print(label,flush=True,*[] ) if False else print(label,"n=",len(d),"script=",len(s),"e.g.",[x["id"] for x in s[:8]])
    sys.stdout.flush(); json.dump([x["id"] for x in s],open(f"script_{label}.json","w"))
