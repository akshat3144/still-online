# For every stranded popular dataset: what is in the repository, which backup file could be opened, and which pull request holds a fix?
import json,re,sys,collections,concurrent.futures as cf
sys.path.insert(0,sys.argv[2]); from hfget import *
P=sys.argv[1]; S=json.load(open(P+"/stranded2.json",encoding="utf-8")); FIX=re.compile(r"(?i)parquet|remove.{0,20}script|delete.{0,20}script|script-?less|datasets ?(v|>=)? ?4|support.{0,20}datasets"); D=(".parquet",".json",".jsonl",".csv",".tsv",".txt",".arrow",".zip",".gz",".tar",".zst",".bz2",".xz",".7z",".h5",".npz",".xml",".tgz",".lz4",".pkl",".bin",".tfrecord",".wav",".mp3",".jpg",".png",".ndjson")
def one(r):
    d=get(f"https://huggingface.co/api/datasets/{r['id']}"); f=[k["rfilename"] for k in d.get("siblings",[])] if "siblings" in d else None; own=r["id"].split("/")[-1]+".py"
    data=None if f is None else [x for x in f if x.lower().endswith(D) and not x.lower().endswith(("dataset_infos.json","requirements.txt","dummy_data.zip","license.txt",".gitattributes","dataset_info.json"))]
    r.update(nfiles=None if f is None else len(f),ndata=None if data is None else len(data),sample=(data or [])[:3])
    if r.get("parquet_copy"):
        q=get(f"https://huggingface.co/api/datasets/{r['id']}/tree/refs%2Fconvert%2Fparquet?recursive=true"); g=[(x.get("size",0),x["path"]) for x in q if x["path"].endswith(".parquet")] if isinstance(q,list) else []; r["copy_files"]=len(g); r["copy_partial"]=any("/partial-" in "/"+p for _,p in g); r["copy_test"]=min(g)[1] if g else None; r["copy_test_mb"]=round(min(g)[0]/1e6,2) if g else None
    if r.get("fix_open"):
        n=[]; 
        for p in range(3):
            q=get(f"https://huggingface.co/api/datasets/{r['id']}/discussions?p={p}"); L=q.get("discussions",[]) if isinstance(q,dict) else []; n+=[x["num"] for x in L if x.get("isPullRequest") and x["status"]=="open" and FIX.search(x["title"])]
            if not L or len(L)<10: break
        r["fix_nums"]=sorted(set(n),reverse=True)[:3]
    return r
with cf.ThreadPoolExecutor(3) as p: S=list(p.map(one,S))
json.dump(S,open(sys.argv[2]+"/rescue_plan.json","w",encoding="utf-8")); k=[r for r in S if r["ndata"] is not None]; print("read",len(k),"of",len(S)); print("only a script, no data in the repository:",sum(r["ndata"]==0 for r in k),"| has data files:",sum(r["ndata"]>0 for r in k)); c=[r for r in S if r.get("copy_test")]; print("copies to test",len(c),"| partial",sum(r["copy_partial"] for r in c),"| fixes to test",sum(bool(r.get("fix_nums")) for r in S))
print("no copy at all:",sum(not r.get("copy_test") for r in S),"-> of these, script only:",sum((not r.get("copy_test")) and r["ndata"]==0 for r in k))
