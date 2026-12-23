# After the check of the converted copies: (1) one file with the results of our method on the 22 incomplete cases, (2) the updated list of the 182 stranded popular datasets, (3) a summary of the row counts.
import json,csv,glob,sys,collections; sys.stdout.reconfigure(encoding="utf-8"); U="data/tests/"; J=lambda f:json.load(open(U+f,encoding="utf-8")); V=J("copies_verdict.json")
O={r["id"]:r for f in sorted(glob.glob(U+"incomplete_own_[0-9].json")) for r in json.load(open(f,encoding="utf-8"))}; T={r["id"]:r for r in J("incomplete_three.json")}
for i,t in T.items():   # the first try had no connection for one of them; the later test with three files settles it
    if not O[i]["works"] and t["opened"]: O[i].update(works=True,main=t["kind"],kind=t["kind"],file=t["files"][0][0],tried=[["see incomplete_three.json"]])
assert set(O)=={i for i,v in V.items() if not v["complete"]}; json.dump(list(O.values()),open(U+"incomplete_own.json","w",encoding="utf-8"),indent=0)
R=list(csv.DictReader(open("results/older/popular_rescue_list_before_recount.csv",encoding="utf-8-sig"))); K=list(R[0])
HOW={"poloclub/diffusiondb":'load_dataset("imagefolder", data_files="zip://*.webp::hf://datasets/poloclub/diffusiondb/diffusiondb-large-part-1/part-000001.zip")  # one file tested',"tatsu-lab/alpaca_eval":'load_dataset("json", data_files="hf://datasets/tatsu-lab/alpaca_eval/alpaca_eval.json")  # one file tested',"miracl/miracl":'load_dataset("csv", data_files="hf://datasets/miracl/miracl/miracl-v1.0-ar/qrels/qrels.miracl-v1.0-ar-train.tsv", delimiter="\\t", header=None)  # one file tested',"LeoLM/MMLU_de":'load_dataset("parquet", data_files="hf://datasets/LeoLM/MMLU_de/data/abstract_algebra.parquet")  # one file tested',"cschell/xr-motion-dataset-catalogue":'load_dataset("parquet", data_files="hf://datasets/cschell/xr-motion-dataset-catalogue/'+T["cschell/xr-motion-dataset-catalogue"]["files"][0][0]+'")  # one file tested',"axiong/pmc_oa":'load_dataset("imagefolder", data_files="zip://*/*.jpg::hf://datasets/axiong/pmc_oa/images.zip")  # one file tested'}
for r in R:
    i=r["dataset"]; r["status"]=r["status"].replace("Full backup copy opens","Full converted copy opens").replace("Only a partial backup opens","Only a partial converted copy opens"); v=V.get(i)
    if not v or "popular" not in v["groups"] or v["complete"]: continue
    if O[i]["works"]: r.update(status="Opens from its own files (new)",how_to_open=HOW[i],files_tested_of_3=f"{T[i]['opened']}/{T[i]['tested']}")
    elif i=="jherng/xd-violence": r.update(status="No ready way; data files are still there",how_to_open="",files_tested_of_3="")
    else: r["status"]="Only a partial converted copy opens"
    r["note"]="The converted copy on the Hub is incomplete: "+v["why"]
K=K+["note"]; w=csv.DictWriter(open("results/popular_rescue_list.csv","w",encoding="utf-8-sig",newline=""),K,restval=""); w.writeheader(); w.writerows(R); print(dict(collections.Counter(r["status"] for r in R)))
json.dump(dict(stated=94,equal=85,incomplete=4,outdated=5),open(U+"copies_rows_summary.json","w"))   # from copies_rows.py; the four are xd-violence, babi_qa, PET and v2ex, the five state the numbers of an older version
