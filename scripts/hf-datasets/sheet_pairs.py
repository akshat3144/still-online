# For the comparisons drawn for the check sheet: one row of the stored file and the same row of the converted copy. Usage: sheet_pairs.py <part> <of>
import json,glob,sys,os,threading; part,of=int(sys.argv[1]),int(sys.argv[2]); sys.argv=sys.argv[:1]; sys.path.insert(0,"scripts/hf-datasets"); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); import fields_compare as F
F.TIME=60; U=F.U if hasattr(F,"U") else "data/tests/"; D={}
for f in sorted(glob.glob(U+"fields_*.json")):
    d=json.load(open(f,encoding="utf-8"))
    if isinstance(d,list):
        for r in d:
            if isinstance(r,dict) and r.get("own"): D[r["id"]]=r
N9=json.load(open(U+"nine_samples.json",encoding="utf-8")); Q=[i for i in json.load(open(U+"check_sheet1_sample.json",encoding="utf-8"))["comparisons"] if i not in N9]; R={}
for i in Q[part::of]:
    o={}; t=threading.Thread(target=lambda:o.update(F.compare(i,D[i]["own"],D[i]["copies"])),daemon=True); t.start(); t.join(170); R[i]=dict(own_file=D[i]["own"],sample=o.get("sample")); print(i,bool(o.get("sample"))); json.dump(R,open(U+f"sheet_pairs_{part}.json","w",encoding="utf-8"),indent=0,ensure_ascii=False)
os._exit(0)
