# Waiting fixes for the random samples: open change requests of every sampled dataset without a complete copy, chosen by the same words in the title as for the popular ones. Result: tests/fixes_random.json (skips what is done)
import json,re,time,requests,concurrent.futures as cf,os,sys; sys.stdout.reconfigure(encoding="utf-8"); U="data/tests/"; OUT=U+"fixes_random.json"
FX=re.compile(r"(?i)parquet|remove.{0,20}script|delete.{0,20}script|script-?less|datasets ?(v|>=)? ?4|support.{0,20}datasets"); L=json.load(open(U+"levels.json",encoding="utf-8")); R=json.load(open(OUT,encoding="utf-8")) if os.path.exists(OUT) else {}
Q=[i for i,v in L.items() if set(v["groups"])&{"random","labelled"} and v["copy"]!="all" and i not in R]; stop=time.time()+float(sys.argv[1])
def go(i):
    out=[]; p=0
    while time.time()<stop:
        for n in range(7):
            try:
                r=requests.get(f"https://huggingface.co/api/datasets/{i}/discussions",params=dict(type="pull_request",status="open",p=p),timeout=20)
                if r.status_code==429: time.sleep(20); continue
                break
            except requests.RequestException: time.sleep(1+n)
        else: return i,None
        if not r.ok: return i,dict(status=r.status_code,open=[])
        d=r.json(); out+=[dict(num=x["num"],title=x["title"][:140],created=x["createdAt"][:10]) for x in d.get("discussions",[]) if x.get("isPullRequest") and x.get("status") in("open","draft")]; p+=1
        if p*max(1,len(d.get("discussions",[])))>=d.get("count",0) or not d.get("discussions"): return i,dict(status=200,open=out)
    return i,None
with cf.ThreadPoolExecutor(4) as x:
    for i,r in x.map(go,Q):
        if r is not None: R[i]=r
json.dump(R,open(OUT,"w",encoding="utf-8"),indent=0,ensure_ascii=False); H={i:[q for q in r["open"] if FX.search(q["title"])] for i,r in R.items()}; print(len(R),"looked up of",len(Q)+len(R)-len([i for i in Q if i in R]),"| with an open request",sum(bool(r["open"]) for r in R.values()),"| with a fitting title",sum(map(bool,H.values()))); [print("  ",i,q) for i,q in H.items() if q]
