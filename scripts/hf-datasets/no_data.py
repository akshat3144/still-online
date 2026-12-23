# Which stranded datasets hold data files of their own, and which hold only the script? Decided from the full file lists; scripts, descriptions, settings, dummy data and pictures for the README do not count. Result: tests/no_data.json
import json,gzip,re,sys; sys.stdout.reconfigure(encoding="utf-8"); D="data/"; U=D+"tests/"; J=lambda f:json.load(gzip.open(f,"rt",encoding="utf-8") if f.endswith(".gz") else open(f,encoding="utf-8")); L=J(U+"levels.json"); M=J(U+"copies_more.json.gz"); O=J(U+"own_lists.json.gz"); X=J(U+"more_lists.json.gz"); W={}   # more_lists: file lists fetched on 23 December 2026 for all datasets without one, and again for all that seemed to hold only a script
for f in ("repair_wider_sample_raw.json","tests/random_79.json","tests/redo_random_out.json","tests/redo2_random_out.json","labelled_repairs.json"): W.update({r["id"]:r for r in J(D+f)})
SMALL=re.compile(r"(?i)(^|/)(readme[^/]*|\.git\w+|licen[cs]e[^/]*|citation[^/]*|dataset_infos?\.json|dummy_data\.zip|requirements[^/]*|[^/]*\.(py|md|lock|bib|pyc|sh|ipynb|cff|toml|cfg|yml|yaml|svg|html?|gif|pdf|js|log|rmd|r|docx?))$|(^|/)(dummy|\.[^/]+)/"); PIC=re.compile(r"(?i)\.(png|jpe?g|webp)$")
R={}
for i in L:
    f=[p for p,_ in (O.get(i) or {}).get("files",[])] or [p for p,_ in (M.get(i) or {}).get("own",[])] or [p for p,_ in (X.get(i) or {}).get("files",[])]
    if not f: R[i]=dict(only_script=bool(W[i].get("only_script")) if i in W else L[i]["script_only"],how="first test"); continue
    d=[p for p in f if not SMALL.search(p)]; q=[p for p in d if not PIC.search(p)]
    if d and not q and len(d)<=3 and L[i]["own"]!="all": d=[]   # at most three pictures and nothing else: they belong to the README
    R[i]=dict(only_script=not d or i=="deepmind/pg19",how="file list",files=len(d))
json.dump(R,open(U+"no_data.json","w",encoding="utf-8"),indent=0)
if __name__=="__main__":
    import collections
    for g in("random","labelled","popular"): z=[i for i in R if g in L[i]["groups"]]; print(g,len(z),"only a script",sum(R[i]["only_script"] for i in z),"decided by",dict(collections.Counter(R[i]["how"] for i in z)))
    print("only a script, but own files were read:",[i for i in R if R[i]["only_script"] and L[i]["own"] in("all","some")]); print("has files, but counted among the 89 without data:",[i for i in R if not R[i]["only_script"] and L[i]["script_only"] and L[i]["copy"]=="none" and L[i]["fix"]=="none"])
