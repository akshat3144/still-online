# Which waiting fixes count? Puts together fixes_all.json (every open request), fixes_all_test_*.json (opened with the current library) and the comparison with the subsets and parts that the script defines. Result: tests/fixes_result.json
import json,glob,re,collections,datetime as dt,statistics as st,sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8"); U="data/tests/"; J=lambda f:json.load(open(U+f,encoding="utf-8")); L=J("levels.json"); F=J("fixes_all.json"); T={}
for f in sorted(glob.glob(U+"fixes_all_test_*.json")):
    for k,o in json.load(open(f,encoding="utf-8")).items():
        if k not in T or o["opens"]: T[k]=o
FX=re.compile(r"(?i)parquet|(remove|delete)\b.{0,30}(script|\.py)|script-?less|datasets ?(v|>=)? ?4|support.{0,20}datasets")
# compared by reading the list of subsets and parts in the script with those of the request
READ={"Helsinki-NLP/kde4":[6,"all","all five subsets"],"phucdev/fabner":[1,"all","all four subsets, each with its three parts"],"LeoLM/MMLU_de":[1,"all","all 57 subsets, each with its two parts"],"Birchlabs/wds-dataset-viewer-test":[3,"all","only the script is deleted; both archives open without it"],
"webis/tldr-17":[2,"all","one Parquet file with all 3,848,330 rows"],
"refine-ai/subscene":[9,"some","only 21 of the 121 files of the Arabic subset; the others are in two more requests"],
"Eurolingua/mmlux":[1,"some","only German and French, two of 20 languages"],"Eurolingua/hellaswagx":[1,"some","only German and French, two of 20 languages"],"Eurolingua/arcx":[1,"some","only German and French, two of 20 languages"],"tau/zero_scrolls":[6,"some","only the part for validation, the part for testing is missing"]}
OLD=J("fixes_complete.json")   # the ten popular ones that were compared before (fixes_complete.py): nothing missing
R={i:dict(proposal=p,level=l,why=w) for i,(p,l,w) in READ.items()}; import csv; H={r["dataset"]:re.search(r"refs/pr/(\d+)",r["how_to_open"] or "") for r in csv.DictReader(open("paper/older/popular_rescue_list_round1.csv",encoding="utf-8-sig"))}
R.update({i:dict(proposal=next((o["proposal"] for k,o in T.items() if k.startswith(i+" ") and o["opens"]),None) or int(H[i][1]),level="all",why="every subset that the script defines") for i,v in OLD.items() if not v["missing"] and i not in R})
if os.path.exists(U+"fixes_gaps.json"): G=J("fixes_gaps.json"); assert not [i for i,v in R.items() if v["level"]=="all" and (i not in G or G[i]["gaps"] or G[i]["proposal"]!=v["proposal"])],"a complete fix lacks numbered files or was not checked (fixes_gaps.py)"
P=[i for i in F if "popular" in L[i]["groups"]]; W={i:[z for z in F[i]["open"] if FX.search(z["title"])] for i in P}; other=[(i,z["num"],z["title"]) for i in P for z in F[i]["open"] if not FX.search(z["title"]) and not z.get("script") and z.get("data")]; W={i:v for i,v in W.items() if v}
first={t["id"] for t in json.load(open("data/rescue_tests.json",encoding="utf-8")) if t.get("fix")=="works"}|{i for i,t in json.load(open("data/popular_new_tests.json",encoding="utf-8")).items() if isinstance(t,dict) and t.get("fix")}   # opened in the first test, 22 December
ok={i for i in W if i in first or any(T.get(f"{i} {z['num']}",{}).get("opens") for z in W[i])}; day=dt.date(2026,12,22); age=[(day-min(dt.date.fromisoformat(z["created"]) for z in v)).days for v in W.values()]
no_script={i for i in W if any(not z.get("script") and z.get("data") and not z.get("error") for z in W[i])}
json.dump(dict(fixes=R,popular=dict(looked_up=len(P),with_proposal=len(W),open=len(ok),script_still_there=len(set(W)-no_script),median_days=st.median(age),over_year=sum(a>365 for a in age),opens=sorted(ok),fails=sorted(set(W)-ok))),open(U+"fixes_result.json","w",encoding="utf-8"),indent=0,ensure_ascii=False)
print(collections.Counter(v["level"] for v in R.values()),"| popular looked up",len(P),"with a proposal",len(W),"| opens",len(ok),"| script still there",len(set(W)-no_script),"| median days",st.median(age)); print("without a script, but not opened:",sorted((i,[(z["num"],(T.get(f"{i} {z['num']}") or {}).get("error","not tested")[:90]) for z in W[i] if not z.get("script")]) for i in no_script-ok))
print("no script, but the title says something else:",other)
import script_subsets as SS, gzip; O=json.load(gzip.open(U+"own_lists.json.gz","rt",encoding="utf-8"))
for i,(n,l,w) in READ.items():   # the names in the script against the names in the request
    try: s=SS.script(O[i]["script"])[1:] if i in O else None
    except Exception as e: s=None
    got=next((o.get("subsets") for k,o in T.items() if k==f"{i} {n}"),None); print("  ",i,l,"| script:",len(s[0] or []) if s else "?",s[1] if s else "","| request:",len(got or []),"| same names:",set(map(str.lower,s[0] or []))<=set(map(str.lower,got or [])) if s and s[0] else "one subset")
