# The popular datasets whose converted copy is incomplete and that our method opens: the same stricter tests as for the others. (1) up to three files of the main type from different folders, (2) the first 100 rows of one file (20 files for pictures).
import os,sys,json,re,itertools,time; sys.argv=[sys.argv[0],"0","1","0","none","one"][:1]+["0","1","0","none"]+sys.argv[1:]; sys.path.insert(0,"scripts/hf-datasets")
src=open("scripts/hf-datasets/read_100.py",encoding="utf-8").read(); src=src[:src.index("L=[r for r in csv.DictReader(")]; exec(src)
U="data/tests/"; T=json.load(open(U+"incomplete_trees.json",encoding="utf-8")); M={"poloclub/diffusiondb":("zip",r"\.zip$"),"tatsu-lab/alpaca_eval":("json",r"\.json$"),"miracl/miracl":("csv",r"\.tsv$"),"LeoLM/MMLU_de":("parquet",r"\.parquet$"),"cschell/xr-motion-dataset-catalogue":("parquet",r"\.parquet$"),"axiong/pmc_oa":("zip",r"images\.zip$")}
out=U+"incomplete_three.json"; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R if r["opened"]==r["tested"]}; R=[r for r in R if r["id"] in done]
for i,(kind,pat) in M.items():
    if i in done: continue
    F=[p for s,p in T[i] if re.search(pat,p) and s>100]; by={}
    for p in F: by.setdefault(os.path.dirname(p) if kind!="parquet" or "/" in p else "",[]).append(p)
    pick=[by[k][len(by[k])//2] for k in sorted(by)]; pick=[pick[0],pick[len(pick)//2],pick[-1]] if len(pick)>3 else pick
    if len(pick)<3: pick+= [p for p in (F[0],F[len(F)//2],F[-1]) if p not in pick][:3-len(pick)]
    o=dict(id=i,kind=kind,files=[],opened=0,tested=0); t=time.time()
    for p in dict.fromkeys(pick):
        u=f"hf://datasets/{i}/{p}"; o["tested"]+=1
        try:
            if kind=="zip": a,b=media(i,"zip://x::"+u); n=f"{b} of {a} pictures"; good_=b>0 and a==b
            else: n=rows(kind,web(u),{"delimiter":"\t"} if kind=="csv" else {}); good_=n>0
        except Exception as e: n=clean(e); good_=False
        o["opened"]+=good_; o["files"].append((p,n))
    R.append(o); json.dump(R,open(out,"w",encoding="utf-8"),indent=0); print(i,o["opened"],"of",o["tested"],o["files"],round(time.time()-t),"s")
