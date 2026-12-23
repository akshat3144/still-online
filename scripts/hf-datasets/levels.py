# One rule for every route: does it give all parts of a dataset, some data, or none? Puts together the checks of the copies, of the waiting fixes and of the datasets' own files (four fixed tests: parts2_*, links_*, coverage, outside_data). Result: tests/levels.json
import json,csv,gzip,glob,re,sys,os,collections; sys.stdout.reconfigure(encoding="utf-8"); D="data/"; U=D+"tests/"; J=lambda f:json.load(gzip.open(D+f,"rt",encoding="utf-8") if f.endswith(".gz") else open(D+f,encoding="utf-8"))
V=J("tests/copies_verdict.json"); W={}
for f in ("repair_wider_sample_raw.json","tests/random_79.json","tests/redo_random_out.json","tests/redo2_random_out.json"): W.update({r["id"]:r for r in J(f)})
LAB={r["id"]:r for r in J("labelled_repairs.json")}; POP={r["dataset"]:r for r in csv.DictReader(open("results/popular_rescue_list.csv",encoding="utf-8-sig"))}
NOTHING=set("Narsil/image_dummy Narsil/asr_dummy jherng/xd-violence andreped/IBDColEpi taesiri/GamePhysics_Grand_Theft_Auto_V monster-monash/Pedestrian SEACrowd/wikilingua".split())   # copies that hold only file names, row numbers or a line of text
marked={r["id"] for f in glob.glob(U+"recheck_copies_[0-9].json") for r in json.load(open(f,encoding="utf-8")) if r.get("partial_files") and r.get("opens")}|{i for i,t in J("popular_new_tests.json").items() if t.get("backup") and t.get("partial")}
def copy(i):
    if i in V: return "all" if V[i]["complete"] else "none" if i in NOTHING else "some"
    c=(W.get(i) or LAB.get(i) or {}).get("copy") or {}; return "some" if i in marked or (c.get("partial") and c.get("opens")) else "none"
def merge(pat):   # later files hold repeated tests and count
    R={}
    for f in sorted(glob.glob(U+pat),key=lambda f:(len(re.findall(r"\d+",f)[-1]),f)):
        for r in json.load(open(f,encoding="utf-8")):
            if "error" not in r or r["id"] not in R: R[r["id"]]=r
    return R
P=merge("parts2_*.json"); K=merge("links_*.json"); C=J("tests/coverage.json"); O_=J("tests/outside_data.json"); FIXED=J("tests/fixes_result.json")["fixes"]; OWN_LISTS=J("tests/own_lists.json.gz")
EYE=json.load(open("scripts/hf-datasets/levels_read.json",encoding="utf-8")); COV=json.load(open("scripts/hf-datasets/coverage_read.json",encoding="utf-8"))   # datasets that did not pass a fixed test, decided by reading; with reasons
def failed(i):
    """the fixed tests that a dataset does not pass: parts, names, subsets, outside"""
    r=P.get(i); f=[]
    if not r or r.get("error") or r.get("stopped"): f.append("parts")
    elif sum(p["share"] for p in r["parts"] if p["ok"] is not True)>=.001: f.append("parts")
    k=K.get(i); media=any(p["type"] in("picture","sound","video") and p["share"]>=.01 or set(p.get("inside") or {})&{"picture","sound","video"} for p in (r or {}).get("parts",[]))
    if (k or {}).get("media") is not False and (media or (k or {}).get("media")) and not (k or {}).get("linked"): f.append("names")
    if not C.get(i,{}).get("passed"): f.append("subsets")
    if i in O_: f.append("outside")
    return f
def own(i,fix):
    """level, how, reason"""
    if not OWN_LISTS.get(i,{}).get("files") or i not in C: return "none","automatic","not tested, because a complete copy or fix exists" if copy(i)=="all" or fix=="all" else "no data files of its own"
    f=failed(i)
    if not f: return "all","automatic","passed all fixed tests"
    e=EYE.get(i); c=COV.get(i)
    if c and c[0]=="missing": return ("none" if e and e[0]=="none" else "some"),"read",c[1]
    if set(f)<={"subsets"} and c: return "all","read",c[1]
    if e and e[0]!="all": return e[0],"read",e[1]
    if ("subsets" in f and not c) or (set(f)-{"subsets"} and not e): return "?","",",".join(f)
    return "all","read","; ".join(x[1] for x in (e if set(f)-{"subsets"} else None,c if "subsets" in f else None) if x)
L={}; ask=[]
G=collections.defaultdict(set); [G[i].add("popular") for i in POP]; [G[i].add("random") for i in W]; [G[i].add("labelled") for i in LAB]
for i,g in G.items():
    st=POP[i]["status"] if i in POP else ""; r=W.get(i) or LAB.get(i) or {}; fix=FIXED[i]["level"] if i in FIXED else "none"; o=own(i,fix)
    if o[0]=="?": ask.append(i)
    L[i]=dict(groups=sorted(g),restricted=st.startswith("Restricted"),copy=copy(i),fix=fix,own=o[0],own_how=o[1],own_why="restricted access, not tested" if st.startswith("Restricted") else o[2],tests_failed=failed(i) if i in C else [],script_only=o[0]=="none" and "pickle" not in o[2] and "not tested" not in o[2] and not st.startswith("Restricted"))
json.dump(L,open(U+"levels.json","w",encoding="utf-8"),indent=0)
if __name__=="__main__":
    z=[i for i,v in L.items() if i in C and v["copy"]!="all" and v["fix"]!="all"]; print(len(L),"datasets | own files tested",len(z),"| passed all fixed tests",sum(L[i]["own_how"]=="automatic" and L[i]["own"]=="all" for i in z),"| read",sum(L[i]["own_how"]=="read" for i in z),"| of these all",sum(L[i]["own_how"]=="read" and L[i]["own"]=="all" for i in z)); need=[i for i in ask if L[i]["copy"]!="all" and L[i]["fix"]!="all"]; print("to read:",len(need))
    for i in need: r=P.get(i) or {}; print("*",i,L[i]["groups"],"| failed:",L[i]["own_why"],"|",r.get("error","") or ("stopped" if r.get("stopped") else ""),[(p["type"],os.path.basename(p["file"])[-24:],p["share"],(p.get("error") or p.get("how") or "")[:24]) for p in r.get("parts",[]) if p["ok"] is not True][:3],[(g["best"],g["how"]) for g in (K.get(i) or {}).get("groups",[])] or (K.get(i) or {}).get("error",""))
