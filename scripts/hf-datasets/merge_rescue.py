# Final status of the 177 stranded popular datasets, from every test: backup copies, waiting fixes, own files (strict test, the 13 tested later, the complete-list re-test, audio) minus the false successes found by eye
import csv,json,glob,collections,os,re,sys
sys.stdout.reconfigure(encoding="utf-8"); D,S,OUT=sys.argv[1],sys.argv[2],sys.argv[3]; J=lambda f:json.load(open(f,encoding="utf-8")); R=list(csv.DictReader(open(D+"/popular_177_rescue_list_before_final.csv",encoding="utf-8-sig"))); P={r["id"]:r for r in J(D+"/rescue_plan.json")}
FALSE={"togethercomputer/RedPajama-Data-V2":"Only a partial backup opens","rsi/PixelsPointsPolygons":"No ready way; data files are still there","orion-ai-lab/S4A":"No ready way; data files are still there"}
W={}
# three datasets do hold data of their own, in file types the first check did not know (.nc, .feather, plain text without a known ending); see no_data_check.json
OWN={"orion-ai-lab/S4A","philipphager/baidu-ultr_uva-mlm-ctr","alexfabbri/multi_news"}
for f in sorted(glob.glob(S+"/miss_*.json")):
    for r in J(f):
        if r.get("works"): W[r["id"]]=(r.get("kind") or r["main"],r.get("file") or r["tried"][-1][1],"tested later")
for f in sorted(glob.glob(S+"/own_*.json")):
    for r in J(f):
        o=r.get("own") or {}
        if o.get("works"): t=next(t for t in o["tried"] if t.get("ok")); W[r["id"]]=(t.get("kind"),t["file"],"complete file list")
for f in sorted(glob.glob(S+"/audio_[0-9].json")):
    for r in J(f):
        if r.get("ok"): W[r["id"]]=(r["kind"],r["file"],"audio, not decoded")
T={r["id"]:r for f in sorted(glob.glob(S+"/three_*.json")) for r in J(f)}
for r in R:
    i=r["dataset"]
    if i in FALSE: r["status"],r["how_to_open"]=FALSE[i],""
    elif i in W and not r["status"].startswith(("Full","Waiting","Opens from")): k,f,_=W[i]; r["status"]="Opens from its own files (new)"; u=f if "://" in f else f"hf://datasets/{i}/{f}"; r["how_to_open"]=f'load_dataset("{k}", data_files="{u}")'
    t=T.get(i); r["files_tested_of_3"]=f"{t['opened']}/{t['tested']}" if t and t.get("tested") else ""
w=csv.DictWriter(open(OUT,"w",encoding="utf-8-sig",newline=""),fieldnames=list(R[0])); w.writeheader(); w.writerows(R); c=collections.Counter(r["status"] for r in R)
for k,v in c.most_common(): print(f"{v:4} {k}")
n=sum(v for k,v in c.items() if k.startswith(("Full","Waiting","Opens from"))); print("can be opened:",n,"of",len(R),f"= {100*n/len(R):.0f}%"); own=[r["dataset"] for r in R if r["status"].startswith("Opens from")]; print("own files:",len(own),"| three-file test done:",sum(1 for i in own if T.get(i,{}).get("tested")),collections.Counter((T[i]["opened"],T[i]["tested"]) for i in own if T.get(i,{}).get("tested")))
print("still closed:",[(r["dataset"],r["status"][14:40]) for r in R if r["status"].startswith(("No ready","Only a partial"))])

# keep the evidence with the data, and count by the type of file that holds the main data
M={r["id"]:r["main"] for r in J(D+"/own_files_rescue_strict.json")}; M.update({r["id"]:r["main"] for f in glob.glob(S+"/miss_*.json") for r in J(f)}); M.update({r["id"]:r["main"] for f in glob.glob(S+"/own_*.json") for r in J(f) if r.get("main")}); M["rsi/PixelsPointsPolygons"]="binary"; M["philipphager/baidu-ultr_uva-mlm-ctr"]="arrow"; M["orion-ai-lab/S4A"]="other"
NM={"json":"JSON","parquet":"Parquet, CSV or Arrow","csv":"Parquet, CSV or Arrow","arrow":"Parquet, CSV or Arrow","zip":"ZIP archives","webdataset":"TAR archives","media":"Images, audio or video","tar.gz":"Compressed archives (tar.gz and similar)"}; st={r["dataset"]:r["status"] for r in R}
cand=[i for i,r in P.items() if (r["ndata"] or i in OWN) and st[i].startswith(("Opens from","No ready way; data","No ready way; only samples","Only a partial"))]; B=collections.defaultdict(lambda:[0,0])
for i in cand: k=NM.get(M.get(i),"Other formats"); B[k][1]+=1; B[k][0]+=st[i].startswith("Opens from")
print("candidates",len(cand),"| opened",sum(v[0] for v in B.values())); [print("  ",k,v) for k,v in sorted(B.items(),key=lambda x:-x[1][1])]
json.dump(dict(later_tests=[dict(id=i,kind=k,file=f,how=h) for i,(k,f,h) in W.items()],false_successes=FALSE,three_files={i:dict(opened=t["opened"],tested=t["tested"]) for i,t in T.items() if t.get("tested")},by_type={k:v for k,v in B.items()},main_type={i:M.get(i) for i in cand}),open(D+"/own_files_more_tests.json","w",encoding="utf-8"),indent=1)
