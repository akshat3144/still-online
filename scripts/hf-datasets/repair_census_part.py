# Full count for "who repaired what": reads the public change titles of EVERY popular dataset created before July 2024 that has no loading script today (1,301), not only the first random 400
import json,re,sys,time,collections,os,gzip; sys.path.insert(0,sys.argv[2]); from hfget import get
D=sys.argv[1]; O=D+"/"+(sys.argv[7] if len(sys.argv)>7 else "repair_census.json"); J=lambda f:json.load(gzip.open(D+"/"+f,"rt",encoding="utf-8") if f.endswith(".gz") else open(D+"/"+f,encoding="utf-8")); L=J("top_list.json.gz"); st={r["id"]:r.get("state2",r["state"]) for r in J("census2.json")}
P=[x["id"] for x in L if x["createdAt"]<"2024-07" and st.get(x["id"],"none")=="none" and not x.get("gated")]; R=json.load(open(O,encoding="utf-8")) if os.path.exists(O) else []; done={r["id"] for r in R}; pace=float(sys.argv[3]); stop=time.time()+float(sys.argv[4]); P=P[int(sys.argv[5]):int(sys.argv[6])] if len(sys.argv)>7 else P; print("population",len(P),"already read",len(done))
for i in P:
    if i in done: continue
    if time.time()>stop: break
    t=time.time(); c=get(f"https://huggingface.co/api/datasets/{i}/commits/main?limit=100"); ok=isinstance(c,list); own=i.split("/")[-1].lower()+".py"
    h=[[k["date"][:10],k.get("title","")[:100],[u.get("user") for u in k.get("authors",[])][:2]] for k in c if re.search(r"(?i)(delete|remove|drop)\w*.{0,25}script|convert dataset to parquet",k.get("title","")) or (own in k.get("title","").lower() and re.search(r"(?i)delete|remove|drop",k.get("title","")))] if ok else []
    R.append(dict(id=i,ok=ok,n=len(c) if ok else None,oldest=c[-1]["date"][:10] if ok and c else None,hits=h))
    if len(R)%20==0: json.dump(R,open(O,"w",encoding="utf-8"))
    time.sleep(max(0,pace-(time.time()-t)))
json.dump(R,open(O,"w",encoding="utf-8")); print("read",len(R),"of",len(P),"| failed",sum(not r["ok"] for r in R),"| repaired",sum(bool(r["hits"]) for r in R))
