# Writes the two levels of levels.json into the public list results/popular_rescue_list.csv, with a tested command for every dataset that can be read
import json,csv,glob,sys; sys.stdout.reconfigure(encoding="utf-8"); U="data/tests/"; P="results/popular_rescue_list.csv"
FIX=json.load(open(U+"fixes_result.json",encoding="utf-8"))["fixes"]
HAND={"refine-ai/subscene":'load_dataset("json", data_files="hf://datasets/refine-ai/subscene/arabic/*.json.gz")',"LeoLM/MMLU_de":'load_dataset("LeoLM/MMLU_de", "abstract_algebra", revision="refs/pr/1")',"DBD-research-group/BirdSet":'load_dataset("parquet", data_files="hf://datasets/DBD-research-group/BirdSet@data/POW/POW_metadata_test.parquet"); sounds in the .tar.gz files of the same folder',"InstaDeepAI/plant-genomic-benchmark":"Python: open(); tested with the file chromatin_access/arabidopis_thaliana_test.fa","Narsil/asr_dummy":"Python: soundfile; tested with the file 1.flac","ccdv/cnn_dailymail":"Python: tarfile; tested with the file dailymail_stories.tgz","dinggd/50salads":"Python: zipfile and numpy; tested with the file 50salads.zip","TempoFunk/small":"Python: numpy; tested with the file data/videos/10008494.npy"}
L=json.load(open(U+"levels.json",encoding="utf-8")); R=list(csv.DictReader(open("paper/older/popular_rescue_list_round1.csv",encoding="utf-8-sig"))); S=json.load(open(U+"script_only_verdict.json",encoding="utf-8"))
C={}; T={}
for f in sorted(glob.glob(U+"open_commands_[0-9].json"))+sorted(glob.glob(U+"open_commands_redo_[0-9].json")): C.update({r["id"]:r["command"] for r in json.load(open(f,encoding="utf-8")) if r["ok"]})
for f in sorted(glob.glob(U+"parts2_*.json"),key=lambda f:(len(f),f)): T.update({r["id"]:r for r in json.load(open(f,encoding="utf-8")) if r.get("parts")})
TOOL={"tar.gz":"tarfile","tar":"tarfile","zip":"zipfile","hdf5":"h5py","other":"the reader named in the note","table":"json or pandas","text":"open()","sound":"soundfile","picture":"PIL"}; new=[]
for r in R:
    i=r["dataset"]; v=L[i]; ba=v["copy"]=="all" or v["fix"]=="all"; old=r["status"]
    r["before"]="not tested" if v["restricted"] else "all parts" if ba else "some data" if "some" in (v["copy"],v["fix"]) else "nothing"; r["with_our_method"]="not tested" if v["restricted"] else "all parts" if ba or v["own"]=="all" else "some data" if v["copy"]=="some" or v["own"]=="some" else "nothing"
    if v["restricted"]: pass
    elif v["copy"]=="all": r["status"]="Full converted copy opens"
    elif v["fix"]=="all":
        r["status"]="Waiting fix opens"
        if "refs/pr/" not in (r["how_to_open"] or "") and i in HAND: r["how_to_open"]=HAND[i]; r["note"]=FIX[i]["why"]
    elif v["own"]=="all": r["status"]="Opens from its own files (new)"
    elif v["own"]=="some": r["status"]="Opens from its own files (new), in part"
    elif v["copy"]=="some": r["status"]="Only a partial converted copy opens"
    else: r["status"]="No ready way; only the script is left" if v["script_only"] else "No ready way; data files are still there"
    if v["own"] in("all","some") and not ba:
        r["note"]=v["own_why"]
        if not r["how_to_open"] or "convert" in r["how_to_open"] or "refs/pr/" in r["how_to_open"]:   # not from a request that is incomplete
            t=T.get(i); p=next((p for p in (t or {}).get("parts",[]) if p["ok"]),None); r["how_to_open"]=HAND.get(i) or C.get(i) or (f"Python: {TOOL.get(p['type'],p['type'])}; tested with the file {p['file']}" if p else "")
            new.append((i,r["how_to_open"][:110]))
    elif i in S: r["note"]={"address works":"The script names an address that still delivers the data (23 December 2026)","address dead":"The address in the script gives an error or does not answer","no data named":"The script names no data"}.get(S[i]["verdict"],S[i]["verdict"])
    r["kinds_of_files_tested"]=(lambda t:f"{sum(p['ok'] is True for p in t['parts'])} of {len(t['parts'])}" if t else "")(T.get(i)); r.pop("files_tested_of_3",None)
K=["dataset","rank","downloads_30_days","likes","created","last_changed","languages","result_real_library","status","before","with_our_method","how_to_open","note","kinds_of_files_tested","also_has_working_fix","models_naming_it"]
with open(P,"w",encoding="utf-8-sig",newline="") as f: w=csv.DictWriter(f,K); w.writeheader(); w.writerows(R)
if __name__=="__main__":
    import collections; print(len(R),collections.Counter(r["status"] for r in R)); print(collections.Counter((r["before"],r["with_our_method"]) for r in R)); print("without a command:",[r["dataset"] for r in R if r["with_our_method"]!="nothing" and r["with_our_method"]!="not tested" and not r["how_to_open"]]); [print("  new:",*n) for n in new]
