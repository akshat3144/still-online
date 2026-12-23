# Runs repair_measure.py one dataset per process (3 at a time) and kills a process that hangs; results are saved per dataset in a folder.
# usage: repair_watch.py three|sample|own input.json folder seconds
import sys,os,json,subprocess,concurrent.futures as cf
mode,src,d,T=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]); os.makedirs(d,exist_ok=True); H=os.path.dirname(os.path.abspath(__file__))
def one(i):
    n=i.replace("/","__"); inp,out=f"{d}/{n}.in",f"{d}/{n}.json"
    if os.path.exists(out): return
    json.dump([i],open(inp,"w"))
    try: subprocess.run([sys.executable,H+"/repair_measure.py",mode,inp,"0","1",out],env=dict(os.environ,TMO=str(T-20)),timeout=T,capture_output=True)
    except subprocess.TimeoutExpired: pass
    if not os.path.exists(out): json.dump([dict(id=i,error="no answer within %d s"%T)],open(out,"w"))
    print(i,flush=True)
items=[x[0] if isinstance(x,list) else x for x in json.load(open(src,encoding="utf-8"))]
with cf.ThreadPoolExecutor(3) as p: list(p.map(one,items))
print("WATCH DONE")
