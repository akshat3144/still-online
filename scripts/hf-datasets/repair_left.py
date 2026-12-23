# Finishes the cut-short tests: repair_measure.py, one dataset per process, 3 at a time, time limit with one longer retry, shared API budget (under 200 requests per 5 minutes).
# usage: repair_left.py three|sample input.json out.json workfolder
import sys,os,re,json,time,subprocess,threading,runpy,concurrent.futures as cf
H=os.path.dirname(os.path.abspath(__file__)); LIMIT,WINDOW=190,300
def stamps(f):
    try: return [t for t in (float(x) for x in open(f).read().split()) if t>time.time()-WINDOW]
    except FileNotFoundError: return []
def take(f,waitfile):
    """one API request from the shared budget; time spent waiting is written to waitfile so it does not count against the time limit"""
    start=time.time()
    while True:
        try: h=os.open(f+".lock",os.O_CREAT|os.O_EXCL)
        except OSError:
            try:
                if time.time()-os.path.getmtime(f+".lock")>10: os.remove(f+".lock")   # left behind by a killed process
            except OSError: pass
            time.sleep(.05); continue
        try:
            s=stamps(f); ok=len(s)<LIMIT
            if ok: open(f,"w").write(" ".join(map(str,s+[time.time()])))
        finally: os.close(h); os.remove(f+".lock")
        if ok: return
        time.sleep(3); open(waitfile,"a").write("3 ")
def patch(budget,waitfile):
    import requests,httpx
    for cls in (requests.Session,httpx.Client):
        old=cls.send
        def send(self,*a,_old=old,**k):
            req=a[0] if a else k["request"]
            if "huggingface.co/api/" in str(req.url): take(budget,waitfile)
            r=_old(self,*a,**k)
            if r.status_code==429 and "huggingface.co" in str(req.url):   # waiting for the rate limit must not count against the time limit
                m=re.search(r"t=(\d+)",r.headers.get("RateLimit","")); w=float(r.headers.get("Retry-After") or (m.group(1) if m else 60))
                open(waitfile,"a").write("%d " % (min(w,307)+3))
            return r
        cls.send=send
if sys.argv[1]=="child":
    import faulthandler; faulthandler.dump_traceback_later(140)   # where is it if it hangs
    budget,waitfile=sys.argv[2],sys.argv[3]; patch(budget,waitfile); sys.argv=[H+"/repair_measure.py"]+sys.argv[4:]; runpy.run_path(sys.argv[0],run_name="__main__"); os._exit(0)
mode,src,out,W=sys.argv[1:5]; os.makedirs(W,exist_ok=True); budget=os.path.join(os.path.dirname(os.path.abspath(W)),"api_budget.txt")
items=json.load(open(src,encoding="utf-8")); R={}; lock=threading.Lock(); free=[0,1,2]
def save():
    json.dump([R[i] for i in items if i in R],open(out+".tmp","w",encoding="utf-8"),ensure_ascii=False); os.replace(out+".tmp",out)
def run(i,limit):
    n=i.replace("/","__")+f".{limit}"; inp,o,w=[os.path.join(W,n+e) for e in (".in",".json",".wait")]
    for c in [os.path.join(W,i.replace("/","__")+f".{l}.json") for l in (150,300)]:
        if os.path.exists(c): return json.load(open(c,encoding="utf-8"))[0]
    with lock: slot=free.pop()
    try:
        json.dump([""]*slot+[i],open(inp,"w")); open(w,"w").close()
        p=subprocess.Popen([sys.executable,os.path.abspath(__file__),"child",budget,w,mode,inp,str(slot),"3",o],env=dict(os.environ,TMO=str(limit+3600),MAXPAGES="60"),stdout=subprocess.DEVNULL,stderr=open(os.path.join(W,n+".err"),"w"))
        t0=time.time()
        while p.poll() is None:
            waited=sum(float(x) for x in open(w).read().split())
            if time.time()-t0>limit+waited: p.kill(); p.wait(); break
            time.sleep(1)
        if os.path.exists(o): return json.load(open(o,encoding="utf-8"))[0]
        return dict(id=i,error="no answer" if p.returncode!=0 else "process ended without a result",limit=limit)
    finally:
        with lock: free.append(slot)
for limit in (150,300):
    todo=[i for i in items if i not in R or "error" in R[i] and (R[i]["error"].startswith(("no answer","process ended")))]
    with cf.ThreadPoolExecutor(3) as ex:
        F={ex.submit(run,i,limit):i for i in todo}
        for f in cf.as_completed(F):
            with lock: R[F[f]]=f.result(); save()
            print(limit,len(R),F[f],R[F[f]].get("error",""),flush=True)
print("DONE")
