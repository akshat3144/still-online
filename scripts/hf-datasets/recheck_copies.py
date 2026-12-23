# With a fourth argument, the ones that were counted as complete are checked instead.
# Second look at the backup copies of all popular stranded datasets that were not counted as having a complete copy. The first check read only the first page of long file lists. Here every page is read.
import csv,json,os,re,sys,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); import reopen_dataset as T
part,of,stop=int(sys.argv[1]),int(sys.argv[2]),time.time()+float(sys.argv[3]); full=len(sys.argv)>4; out=f"data/tests/recheck_copies_{'full' if full else ''}{part}.json"; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R}
Q=[r for r in csv.DictReader(open("results/popular_177_rescue_list.csv",encoding="utf-8-sig")) if (r["status"].startswith("Full") if full else not r["status"].startswith(("Full","Restricted")))][part::of]
for r in Q:
    i=r["dataset"]
    if i in done or time.time()>stop: continue
    try:
        F=[p for _,p in T.files(i,"refs%2Fconvert%2Fparquet") or [] if p.endswith(".parquet")]; o=dict(id=i,status=r["status"],files=len(F),parts=len({os.path.dirname(p) for p in F}),partial_files=sum(bool(re.search(r"(^|/)partial-",p)) for p in F))
        if F: c,e=T.one_row("parquet",f"hf://datasets/{i}@refs%2Fconvert%2Fparquet/{T.literal(F[len(F)//2])}"); o.update(opens=bool(c),columns=(c or [])[:12],note=e)
    except (SystemExit,Exception) as e: o=dict(id=i,status=r["status"],error=str(e)[:140])
    R.append(o); json.dump(R,open(out,"w",encoding="utf-8"))
print("part",part,len(R),"of",len(Q))
