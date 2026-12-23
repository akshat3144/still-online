# For random-sample datasets without a full backup copy: list every file again, apply the "script only" definition, count .feather as Arrow, and redo the own-files test where the main type changes or a network error occurred.
# usage: repair_relist.py results.json out.json
import sys,json,re,os,importlib.util,concurrent.futures as cf
src,out=sys.argv[1],sys.argv[2]; H=os.path.dirname(os.path.abspath(__file__)); sys.argv=["x","own",src,"0","1",out]; os.environ.setdefault("MAXPAGES","60")
sp=importlib.util.spec_from_file_location("rm",H+"/repair_measure.py"); m=importlib.util.module_from_spec(sp)
code=open(H+"/repair_measure.py",encoding="utf-8").read().split('if __name__=="__main__":')[0]; exec(compile(code,"repair_measure","exec"),m.__dict__)
NOTDATA=re.compile(r"(?i)(^|/)(readme[^/]*|licen[sc]e[^/]*|\.gitattributes|\.gitignore|dataset_infos\.json|dummy_data\.zip)$|\.(py|md|lock|cff|pyc)$")
R=json.load(open(src,encoding="utf-8")); D=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else {}
for r in R:
    i=r["id"]
    if r.get("full_copy") or i in D or r.get("error"): continue
    F,err=m.tree(i,"main")
    if F is None: D[i]=dict(error=err)
    else:
        left=[(s,p) for s,p in F if not NOTDATA.search(p)]; G,share,main=m.kind_of(F)
        o=D[i]=dict(script_only=not left,left=[p for _,p in left][:15],n_left=len(left),main=main,share=share,listing_note=err)
        net=any(re.search(m.NET,t["detail"]) for t in (r.get("own") or {}).get("tried",[]) if not t["ok"]) and not (r.get("own") or {}).get("works")
        if left and main and (main!=r.get("main") or net): print("retest",i,r.get("main"),"->",main); o["own"]=m.own_files(i,G,main)
    json.dump(D,open(out,"w",encoding="utf-8")); print(i,D[i].get("script_only"),D[i].get("main"))
os._exit(0)
