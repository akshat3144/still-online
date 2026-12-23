# Try the rescues with the real library: (copy) open the smallest backup Parquet file and read one row; (fix) open the dataset at a waiting pull request. No dataset code is run.
import os,sys,json,time,tempfile,collections,urllib.parse
src,part,of,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","r"+str(part)),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1"); os.environ.pop("HF_TOKEN",None)
import datasets,logging; datasets.disable_progress_bars(); logging.disable(logging.CRITICAL); t0=time.time()
TR=("connection","timed out","timeout","reset","429","too many requests","502","503","504","ssl","remote end","server disconnected","not a socket","readerror","connecterror")
def attempt(f):
    last=""
    for k in range(6):
        try: return "works",f()
        except Exception as e:
            last=type(e).__name__+": "+" ".join(str(e).split())[:220]; l=last.lower()
            if any(x in l for x in TR): time.sleep(25 if "429" in l or "too many" in l else 1.5*(k+1)); continue
            return "fails",last
    return "unreachable",last
def copy(r):
    # smallest file first; if a file holds no rows (an empty split), try the next ones
    for path,mb in r["copy_tests"]:
        d=datasets.load_dataset("parquet",data_files=f"hf://datasets/{r['id']}@refs%2Fconvert%2Fparquet/{urllib.parse.quote(path)}",split="train",streaming=True)
        try: d=d.decode(False)     # do not decode audio or images, only check that rows can be read
        except Exception: pass
        if mb>8: return "header read, "+str(len(d.features or {}))+" columns"
        x=next(iter(d),None)
        if x is not None: return "row read, "+str(len(x))+" columns"
    return "only empty files among those tried"
def fix(r,n):
    try: datasets.load_dataset_builder(r["id"],revision=f"refs/pr/{n}"); return f"opens at pull request {n}"
    except ValueError as e:
        if "Config name is missing" in str(e): return f"opens at pull request {n} (needs a configuration name)"
        raise
R=[]
for r in json.load(open(src,encoding="utf-8"))[part::of]:
    o=dict(id=r["id"])
    if r.get("copy_tests"): o["copy"],o["copy_detail"]=attempt(lambda:copy(r))
    for n in r.get("fix_nums") or []:
        o["fix"],o["fix_detail"]=attempt(lambda:fix(r,n))
        if o["fix"]=="works": break
    if len(o)>1: R.append(o); json.dump(R,open(out,"w",encoding="utf-8"))
print(f"part {part}: {len(R)} in {time.time()-t0:.0f}s",flush=True)
