# Open each dataset with the real library (datasets 5.2.0), exactly as a new user would: load_dataset_builder(name). No data files are downloaded and no dataset code is run.
import os,sys,json,time,tempfile,collections,concurrent.futures as cf
src,part,of,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; H=os.path.join(tempfile.gettempdir(),"hf_test_cache",str(part))
os.environ.update(HF_HOME=H,HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1",HF_HUB_ETAG_TIMEOUT="15",HF_HUB_DOWNLOAD_TIMEOUT="20"); os.environ.pop("HF_TOKEN",None)
import datasets; datasets.disable_progress_bars(); datasets.logging.set_verbosity_error()
import logging; logging.disable(logging.CRITICAL)
Q=json.load(open(src,encoding="utf-8"))[part::of]; t0=time.time()
TR=("connection","timed out","timeout","reset","429","too many requests","temporarily","502","503","504","couldn't reach","ssl","remote end","max retries","server disconnected")
def one(q):
    i,g=q; last=""
    for k in range(9):
        try: datasets.load_dataset_builder(i); return dict(id=i,group=g,result="opens",detail="",tries=k+1)
        except Exception as e:
            m=" ".join(str(e).split()); n=type(e).__name__; last=f"{n}: {m[:260]}"; l=(n+" "+m).lower()
            if "scripts are no longer supported" in l: return dict(id=i,group=g,result="script error",detail=last,tries=k+1)
            if "config name is missing" in l: return dict(id=i,group=g,result="opens",detail="needs a configuration name",tries=k+1)
            if "gated" in l or "authenticated" in l: return dict(id=i,group=g,result="restricted",detail=last,tries=k+1)
            if any(x in l for x in TR): time.sleep(20 if "429" in l or "too many" in l else 1.2*(k+1)); continue
            return dict(id=i,group=g,result="other error",detail=last,tries=k+1)
    return dict(id=i,group=g,result="unreachable",detail=last,tries=9)
R=[]
# one dataset at a time per process: many parallel connections get dropped by the network
for q in Q: R.append(one(q)); json.dump(R,open(out,"w",encoding="utf-8"))
print(f"part {part}: {len(R)} in {time.time()-t0:.0f}s",dict(collections.Counter((r['group'],r['result']) for r in R)),flush=True)
