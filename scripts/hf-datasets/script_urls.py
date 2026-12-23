# Read the loading script of every stranded popular dataset (as text, never run) and list the outside addresses it downloads data from
import json,re,sys,time,os,ssl,certifi,http.client,urllib.parse
D=sys.argv[1]; O=D+"/script_urls.json"; S=json.load(open(D+"/stranded2.json",encoding="utf-8")); R=json.load(open(O,encoding="utf-8")) if os.path.exists(O) else []; done={r["id"] for r in R if r["ok"]}; R=[r for r in R if r["ok"]]
C=ssl.create_default_context(cafile=certifi.where()); H=None; t0=time.time()
def get(p,host="huggingface.co",hop=0):
    global H
    for k in range(5):
        try:
            if H is None: H=http.client.HTTPSConnection(host,timeout=20,context=C)
            H.request("GET",p,headers={"User-Agent":"research-pilot"}); r=H.getresponse(); b=r.read()
            if r.status in(301,302,307,308) and hop<3:
                l=r.getheader("Location"); 
                if l.startswith("/"): return get(l,host,hop+1)
                return r.status,b""
            if r.status==429: time.sleep(20); continue
            return r.status,b
        except Exception: H=None; time.sleep(1.5*(k+1))
    return 0,b""
for x in S:
    i=x["id"]
    if i in done: continue
    s,b=get(f"/datasets/{i}/resolve/main/{urllib.parse.quote(i.split('/')[-1])}.py"); t=b.decode("utf-8","replace")
    u=re.findall(r"https?://[^\s\"'<>)\]}\\]+",t); R.append(dict(id=i,ok=s==200,status=s,size=len(t),urls=sorted(set(u))[:60],downloads="download" in t,text=t if len(t)<60000 else t[:60000])); json.dump(R,open(O,"w",encoding="utf-8"))
    if time.time()-t0>540: break
print("read",sum(r["ok"] for r in R),"of",len(S),"in",round(time.time()-t0),"s")
