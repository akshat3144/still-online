# Second half of the rebuild check, on the computer itself: does every weight that the current library expects appear in the old file's list, with the right shape?
import json,os,sys,re,glob,tempfile,warnings,logging,collections; warnings.filterwarnings("ignore"); os.environ.update(HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1",TRANSFORMERS_VERBOSITY="critical",HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","m300_x")); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); logging.disable(logging.CRITICAL)
from reopen_model import *; D="data/tests/"; T={r["id"]:r for p in(0,1,2) for r in json.load(open(D+f"test300_{p}.json",encoding="utf-8"))}; out=D+os.environ.get("OUT","rebuild.json"); R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R}
for f in sorted(glob.glob(D+"weight_lists/*.json")):
    L=json.load(open(f,encoding="utf-8")); i=L["id"]
    if i in done: continue
    r=T[i]; o=dict(id=i,model_type=r["model_type"],arch=r["arch"],kind="tf" if L["files"][0].endswith(".h5") else "jax",weights=len(L["weights"]))
    try:
        par,buf,tied,pre,cls,_=expected(i,r["arch"]); m,extra=match([(n,tuple(s),None) for n,s in L["weights"]],{**buf,**par},pre,from_tf if o["kind"]=="tf" else from_flax); need=[q for q in par if q not in tied]; miss=[q for q in need if q not in m]; o.update(opened_as=cls,expected=len(need),found=len(need)-len(miss),missing=miss[:8],not_used=len(extra),examples_not_used=extra[:5],complete=not miss)
    except Exception as e: o["error"]=type(e).__name__+": "+" ".join(str(e).split())[:170]
    R.append(o); json.dump(R,open(out,"w",encoding="utf-8"))
print("checked",len(R),"| every weight found",sum(r.get("complete",False) for r in R),"| errors",sum("error" in r for r in R)); [print("  ",r["id"][:44],r["model_type"],r["arch"],r.get("opened_as"),f"{r.get('found')}/{r.get('expected')}",r.get("missing",[])[:4],"| unused",r.get("not_used"),r.get("examples_not_used",[])[:3],r.get("error","")[:120]) for r in R if not r.get("complete")]
