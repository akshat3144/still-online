# Open every request that removes the script and holds data (fixes_all.json) with the current library: names of the subsets, and one row of the first and the last subset. Result: tests/fixes_all_test.json. Run with the environment that has datasets 5.2.0. Usage: fixes_all_test.py <part> <of> <cache folder> <seconds> ["names"]
import json,os,sys,time; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); A,B=int(sys.argv[1]),int(sys.argv[2]); os.environ["HF_HOME"]=sys.argv[3]+f"/hf{A}"; os.environ["HF_HUB_DISABLE_PROGRESS_BARS"]="1"
import datasets; datasets.logging.set_verbosity_error(); U="data/tests/"; F=json.load(open(U+"fixes_all.json",encoding="utf-8")); L=json.load(open(U+"levels.json",encoding="utf-8")); OUT=U+f"fixes_all_test_{A}.json"; R={}
Q=[(i,[z for z in r["open"] if not z.get("script") and not z.get("error") and z.get("data")]) for i,r in F.items()]; Q=[(i,z) for i,z in Q if z]; Q=[q for q in Q if len(sys.argv)<6 or q[0] in sys.argv[5].split()]; STOP=time.time()+float(sys.argv[4])   # per dataset: the requests without a script, newest first, until one opens
DONE={}
for q in range(20):
    if os.path.exists(U+f"fixes_all_test_{q}.json"): DONE.update(json.load(open(U+f"fixes_all_test_{q}.json",encoding="utf-8")))
if os.path.exists(OUT): R=json.load(open(OUT,encoding="utf-8"))
def again(f,n=8):
    for k in range(n):
        try: return f()
        except Exception as e:
            err=e
            if any(s in str(e) for s in ("no longer supported","doesn't exist","No (supported) data files","not found")): break
            time.sleep(1.5)
    raise err
for i,Z in Q[A::B]:
    for z in Z[:6]:
        key=f"{i} {z['num']}"
        if key in DONE and DONE[key]["opens"]: break
        if key in DONE or time.time()>STOP: continue
        rev=f"refs/pr/{z['num']}"; o=dict(proposal=z["num"],title=z["title"],created=z["created"],files=len(z["data"]))
        try:
            C=again(lambda:datasets.get_dataset_config_names(i,revision=rev)); o.update(subsets=C); o["rows"]={}
            for c in dict.fromkeys((C[0],C[-1])): D=again(lambda:datasets.load_dataset(i,c,revision=rev,streaming=True)); o["rows"][c]={s:list(again(lambda:next(iter(d))).keys())[:8] for s,d in list(D.items())[:3]}
            o["opens"]=True
        except Exception as e: o.update(opens=False,error=type(e).__name__+": "+str(e)[:160])
        R[key]=o; json.dump(R,open(OUT,"w",encoding="utf-8"),indent=0,ensure_ascii=False); print(key,"| opens",o["opens"],"|",len(o.get("subsets") or []),(o.get("subsets") or [])[:4],"|",str(o.get("error") or "")[:160])
        if o["opens"]: break
