# Sums up the test with the first 100 rows (read_100_*.json, incomplete_three.json) for the popular datasets that can be opened again. A file with fewer than 100 rows counts only if it was read to its end.
import json,glob,csv,sys,requests,time,urllib.parse,re,warnings; warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8"); U="data/tests/"; J=lambda f:json.load(open(U+f,encoding="utf-8")); D={}
good=lambda r:bool(r.get("rows")) or (r.get("files") and r.get("files")==r.get("files_good"))
for f in sorted(glob.glob(U+"read_100_[0-9]*.json")):
    for r in json.load(open(f,encoding="utf-8")):
        if r["id"] not in D or (r.get("rows") or r.get("files_good") or 0)>(D[r["id"]].get("rows") or D[r["id"]].get("files_good") or 0): D[r["id"]]=r
for t in J("incomplete_three.json"): p,n=t["files"][0]; D[t["id"]]=dict(id=t["id"],kind=t["kind"],file=p,rows=n if isinstance(n,int) else None,files=20 if not isinstance(n,int) else None,files_good=20 if not isinstance(n,int) else None)
L=[r["dataset"] for r in csv.DictReader(open("results/popular_rescue_list.csv",encoding="utf-8-sig")) if r["status"].startswith(("Full","Waiting","Opens from"))]; Q=J("copies_rows.json"); E=J("read_100_ends.json") if glob.glob(U+"read_100_ends.json") else {}
short=[i for i in L if i in D and D[i].get("rows") and D[i]["rows"]<100]; unsure=[]
for i in short:
    r=D[i]; n=(Q.get(i+"|"+str(r.get("file"))) or {}).get("rows")
    if n is None: n=E.get(i)
    r["rows_in_file"]=n
    if n is None or min(n,100)>r["rows"]: unsure.append((i,r["kind"],r["rows"],n,r.get("file")))
bad=[i for i in L if i not in D or not good(D[i])]; ok=len(L)-len(bad)-len(unsure); S=dict(tested=len(L),ok=ok,full_hundred=sum((D[i].get("rows") or 0)>=100 for i in L if i in D),short=len(short),media=sum(bool(D[i].get("files")) for i in L if i in D))
json.dump(dict(summary=S,not_ok=bad,end_not_confirmed=unsure,datasets={i:D[i] for i in L if i in D}),open(U+"read_100.json","w",encoding="utf-8"),indent=0); print(S); print("not ok:",[(i,D.get(i)) for i in bad]); print("end not confirmed:"); [print("  ",x) for x in unsure]
