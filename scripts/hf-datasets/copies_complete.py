# Are the converted copies really complete? Step 2: which subsets and splits does the dataset itself define (script, read as text and never run; README header; dataset_infos.json), and are they all in the copy?
import json,gzip,re,sys,collections,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8")
U="data/tests/"; O=json.load(gzip.open(U+"copies_raw.json.gz","rt",encoding="utf-8")); norm=lambda s:re.sub(r"[^a-z0-9]+","-",str(s).lower()).strip("-")
from script_subsets import No,ev,run,script,layout
R={}
if __name__=="__main__":
    for i,v in O.items():
        L=layout(v["files"]); how,sub,sp=script(v["script"]); info={k:s for k,s in v["infos"].items()}
        di=v["yaml"].get("dataset_info"); di=[di] if isinstance(di,dict) else di or []
        for c in di:
            if isinstance(c,dict): info.setdefault(str(c.get("config_name") or "default"),{}).update({str(s.get("name")):s.get("num_examples") for s in (c.get("splits") or []) if isinstance(s,dict)})
        have={norm(c):c for c in L}; exp=sub if sub is not None else None; r=dict(groups=v["groups"],copy_subsets=len(L),how=how,script_subsets=len(sub) if sub is not None else None,script_splits=sp,info_subsets=len(info),partial_word=any("partial" in p for p,_ in v["files"]),bytes=sum(s for _,s in v["files"]))
        r["missing_script"]=[x for x in (sub or []) if norm(x) not in have] if sub is not None else None; r["missing_info"]=[x for x in info if norm(x) not in have]
        if len(L)==1 and ((sub is not None and len(sub)<=1) or (sub is None and how=="no list of subsets")): r["missing_script"]=[]; r["missing_info"]=[] if len(info)<=1 else r["missing_info"]
        ms=[]; 
        for c,s in info.items():
            k=have.get(norm(c)) or (list(L)[0] if len(L)==1 and len(info)==1 else None)
            if k: ms+=[f"{c}/{x}" for x in s if norm(x) not in {norm(y) for y in L[k]}]
        r["missing_info_splits"]=ms; allsp={norm(y) for z in L.values() for y in z}; r["splits_nowhere"]=[x for x in sp if x!="?" and norm(x) not in allsp]; r["copy_splits"]=sorted({y for z in L.values() for y in z})[:12]; R[i]=r
    json.dump(R,open(U+"copies_static.json","w",encoding="utf-8"),indent=0); print("how:",collections.Counter(r["how"].split(":")[0] for r in R.values()))
    ok=lambda r:(r["missing_script"]==[] ) and not r["missing_info"] and not r["missing_info_splits"] and not r["splits_nowhere"] and not r["partial_word"]
    print("nothing missing:",sum(map(ok,R.values())),"of",len(R)); [print(g,"nothing missing",sum(ok(r) for r in R.values() if g in r["groups"]),"of",sum(g in r["groups"] for r in R.values())) for g in ("popular","random","labelled")]
