# Can the models left behind be rebuilt? For the random 300: read the list of weights in the old file (only the headers, not the numbers), rename them by the general rules, and check that EVERY weight the current library expects is there with the right shape.
import json,os,random,sys,tempfile,time,re,warnings,logging; warnings.filterwarnings("ignore"); part,of=int(sys.argv[1]),int(sys.argv[2]); os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","m300_"+str(part)),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1",TRANSFORMERS_VERBOSITY="critical"); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); logging.disable(logging.CRITICAL)
import reopen_model as RM; from reopen_model import *; D="data/tests/"; T=[r for r in json.load(open(D+f"test300_{part}.json",encoding="utf-8")) if r.get("old_files") and not r.get("current")]; out=D+f"rebuild_{part}.json"; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R}; stop=time.time()+float(sys.argv[3])
for r in T:
    i=r["id"]
    if i in done: continue
    if time.time()>stop: break
    t=time.time(); o=dict(id=i,model_type=r["model_type"],arch=r["arch"]); F=r["old_files"]; h5=[p for p in F if p.endswith(".h5") and "/" not in p]; names=h5 or [p for p in F if "/" not in p]
    for k in range(3):
        try:
            par,buf,tied,pre,cls,_=expected(i,r["arch"]); W,rf=list_weights(i,names); m,extra=match(W,{**buf,**par},pre,from_tf if h5 else from_flax); miss=[q for q in par if q not in m and q not in tied]; o.pop("error",None)
            o.update(opened_as=cls,expected=len(par)-len(tied&set(par)),found=len([q for q in m if q in par and q not in tied]),missing=miss[:8],n_missing=len(miss),not_used=len(extra),examples_not_used=extra[:4],mb=round(sum(F[p] for p in names)/1e6),mb_read=round(sum(f.fetched for f in rf)/1e6,1),complete=not miss); break
        except Exception as e:
            o["error"]=type(e).__name__+": "+" ".join(str(e).split())[:170]
            if not re.search(r"(?i)connect|unreachable|timed|reset|429|closed|truncated|unable to",o["error"]): break
            time.sleep(3)
    o["s"]=round(time.time()-t); R.append(o); json.dump(R,open(out,"w",encoding="utf-8")); print(json.dumps(o)[:300])
json.dump(R,open(out,"w",encoding="utf-8"))
