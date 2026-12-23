# Sums up the comparison field by field (fields_*.json). A field agrees if at least 95% of its values are in our row, under the same or another name.
import json,glob,sys,collections; sys.stdout.reconfigure(encoding="utf-8"); U="data/tests/"; D={}
for f in sorted(glob.glob(U+"fields_*.json")):
    if "final" in f or "_in" in f: continue
    for r in json.load(open(f,encoding="utf-8")):
        if "fields" in r and (r["id"] not in D or r.get("matched",0)>=D[r["id"]].get("matched",0) or "redo" in f): D[r["id"]]=r
        elif "error" in r: D.setdefault(r["id"],r)
def state(x):
    n=sum(x.get(k,0) for k in ("equal","elsewhere","differs","absent")); 
    return "no values" if not n else "bytes" if x.get("bytes",0)>n else "agrees" if x.get("equal",0)>=.95*n else "agrees, other name" if x.get("equal",0)+x.get("elsewhere",0)>=.95*n else "differs" if x.get("differs",0)>=x.get("absent",0) else "absent"
for r in D.values():
    if "fields" in r and r["fields"]: r["states"]={f:state(x) for f,x in r["fields"].items()}; r["bad"]={f:s for f,s in r["states"].items() if s in ("differs","absent")}
V=json.load(open(U+"copies_verdict.json",encoding="utf-8")); READ=json.load(open("scripts/hf-datasets/fields_read.json",encoding="utf-8")); OLD=json.load(open(U+"same_final.json",encoding="utf-8")); SKIP={"johnlohjy/imda_nsc_p3_same_closemic_test":"one text without fields","faztasia/baby-anime":"one text without fields","helenlu/ade20k":"the file is compared with its own conversion","monster-monash/Pedestrian":"the copy holds only row numbers"}
good=lambda r:"bad" in r and not r["bad"] and r.get("matched",0)>=.9*r.get("rows",1); O={}
for i,r in D.items():
    if i in SKIP: continue
    O[i]=dict(copy="complete" if r.get("group")=="unmarked" and V[i]["complete"] else "incomplete",result="every field agrees" if good(r) else READ.get(i,["?"])[0],why="" if good(r) else READ.get(i,["",""])[1],rows=r.get("rows"),matched=r.get("matched"),fields=len(r.get("fields",{})))
for i,o in OLD.items():
    if o["outcome"]=="regrouped": O[i]=dict(copy="complete" if V[i]["complete"] else "incomplete",result="regrouped",why="one word per line or one file per row in the stored file, whole sentences or tables in the copy"+("; the tags were also turned into numbers" if i=="vesteinn/swe-nerc" else ""),rows=None,matched=None,fields=None)
S={c:dict(collections.Counter(o["result"] for o in O.values() if o["copy"]==c),n=sum(o["copy"]==c for o in O.values())) for c in ("complete","incomplete")}; base=[i for i in OLD if V[i]["complete"]]; S["with_copy"]=len(base); S["script_only"]=sum(OLD[i]["script_only"] for i in base); S["left_out"]=len(base)-S["script_only"]-S["complete"]["n"]; S["skipped"]=SKIP
for c in ("complete","incomplete"):
    g=[D[i] for i,o in O.items() if o["copy"]==c and o["result"]=="every field agrees" and i in D]; f=lambda r,k:any(v.get(k) for v in r["fields"].values() if not (v.get("equal") if k!="elsewhere" else 0)); S[c].update(agree_renamed=sum(f(r,"elsewhere") for r in g),agree_pictures=sum(f(r,"bytes") for r in g),agree_empty=sum(any(v.get("empty") and not v.get("equal") and not v.get("elsewhere") for v in r["fields"].values()) for r in g),agree_plain=sum(not f(r,"elsewhere") and not f(r,"bytes") and not any(v.get("empty") and not v.get("equal") and not v.get("elsewhere") for v in r["fields"].values()) for r in g),fewest_rows=min((r["matched"]/r["rows"] for r in g),default=None))
json.dump(dict(summary=S,datasets=O),open(U+"fields_final.json","w",encoding="utf-8"),indent=0,ensure_ascii=False)
if __name__=="__main__":
    print(json.dumps(S)); print("to read:",[i for i,o in O.items() if o["result"]=="?"]); sys.exit()
    print(len(D),"datasets;",sum("bad" in r and not r["bad"] for r in D.values()),"with every field in our rows")
    for i,r in D.items():
        if r.get("bad") or r.get("error") or r.get("matched",0)<.9*r.get("rows",1): print("*",i,r.get("group"),"|",r.get("matched"),"of",r.get("rows"),"|",r.get("error","")[:90],{f:(s,r["fields"][f].get("example")) for f,s in list(r.get("bad",{}).items())[:5]},"| own",r.get("own"),"| copies",r.get("copies",[])[:2])
