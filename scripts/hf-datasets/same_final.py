# Puts the three passes of the comparison together: is the content of a dataset's own files the same as in the copy that the Hub once made with the script? Cases marked "by eye" were decided by looking at both files.
import json,os,csv,collections,sys; sys.stdout.reconfigure(encoding="utf-8"); D="data/"; J=lambda f:json.load(open(D+f,encoding="utf-8")) if os.path.exists(D+f) else []
import glob
pop=[r["dataset"] for r in csv.DictReader(open("results/popular_rescue_list.csv",encoding="utf-8-sig")) if r["status"].startswith("Full")]; rnd=[r["id"] for r in {r["id"]:r for f in ("repair_wider_sample_raw.json","tests/random_79.json","tests/redo2_random_out.json") for r in J(f)}.values() if r.get("full_copy")]; ALL=list(dict.fromkeys(pop+rnd)); F={}
NAME={"same content":"same","same rows, script added or changed fields":"changed","no readable data files of its own":"none"}
for p in (0,1,2):
    for r in J(f"tests/same2_{p}.json"): F[r["id"]]=(NAME.get(r["outcome"],"open"),r.get("rows_found"),r.get("values_covered"),"first pass")
L=J("tests/same_left_all.json")+[r for f in glob.glob(D+"tests/same_left_one_*.json") for r in json.load(open(f,encoding="utf-8"))]
for r in L+J("tests/same_pairs.json"):
    f,v=r.get("rows_found"),r.get("values_covered")
    if "IndexError" in str(r.get("error")): F[r["id"]]=("none",None,None,"second pass")
    elif f is not None and f>=.9 and F.get(r["id"],("open",))[0]=="open": F[r["id"]]=("same" if v>=.95 else "changed",f,v,"second pass")
EYE={"JeremyAlain/123_test":"regrouped","vesteinn/swe-nerc":"regrouped","ghadeermobasher/BC5CDR-Chemical-Disease":"regrouped","vesteinn/sosialurin-faroese-ner":"regrouped","adalbertojunior/punctuation-ptbr-light":"regrouped",   # one word per line, or one file per row
"ErickP/wiki":"changed","mstz/diamonds":"changed","dcassine/trevor":"changed",   # labels turned into numbers; in the last one "False" became true
"PlanTL-GOB-ES/sts-es":"different","monster-monash/Pedestrian":"different",   # own files hold only codes; the copy holds only lists of row numbers
"zakaladin/test_dataset":"not compared","NegarMov/VTONHD_segmented_mask":"not compared","TempoFunk/small":"not compared","flexthink/audiomnist":"not compared",   # pictures, video or sound
"GEM/wiki_lingua":"none","google-research-datasets/qed":"none","SEACrowd/wikilingua":"none","ucirvine/reuters21578":"none"}   # nothing but the script, or only a compressed tar archive
for i,k in EYE.items(): F[i]=(k,None,None,"by eye")
for i in ALL:
    if i not in F: F[i]=("not compared",None,None,"no result")
    elif F[i][0]=="open": F[i]=("not compared",)+F[i][1:]
W={r["id"]:r for f in ("repair_wider_sample_raw.json","tests/random_79.json","tests/redo_random_out.json","tests/redo2_random_out.json") for r in J(f)}; P={r["id"]:r for r in J("rescue_plan.json")}; T=json.load(open(D+"popular_new_tests.json",encoding="utf-8"))
bare=lambda i: "Nothing but the script" in (T[i].get("own_note") or "") if i in T else P[i]["ndata"]==0 and i not in {"orion-ai-lab/S4A","philipphager/baidu-ultr_uva-mlm-ctr","alexfabbri/multi_news"} if i in P else W[i].get("main") is None   # no data files of its own at all
O={i:dict(script_only=F[i][0]=="none" and bare(i),outcome=F[i][0],rows_found=F[i][1],values_covered=F[i][2],how=F[i][3],group="popular" if i in pop else "random") for i in ALL}; json.dump(O,open(D+"tests/same_final.json","w",encoding="utf-8"),indent=0); c=collections.Counter(o["outcome"] for o in O.values()); print(len(O),c,"| compared:",sum(c[k] for k in ("same","changed","regrouped","different"))); print("not compared:",[i for i,o in O.items() if o["outcome"]=="not compared"]); print("changed:",[(i,o["values_covered"]) for i,o in O.items() if o["outcome"]=="changed"])
