# Do the waiting fixes that open have every subset that the loading script defines? (The script is read as text and never run.)
import os,sys,json,csv,re,time,tempfile,requests,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,"scripts/hf-datasets"); os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","fixes"),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1")
import datasets,logging; logging.disable(logging.CRITICAL); from script_subsets import script,norm; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
def again(f,n=8):
    for k in range(n):
        try: return f()
        except Exception as e:
            if k==n-1: raise
            time.sleep(60 if "429" in str(e) else 2+k)
out="data/tests/fixes_complete.json"; O=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else {}
for r in csv.DictReader(open("results/popular_rescue_list.csv",encoding="utf-8-sig")):
    if not r["status"].startswith("Waiting") or r["dataset"] in O: continue
    i=r["dataset"]; rev=re.search(r'revision="([^"]+)"',r["how_to_open"])[1]
    try:
        t=again(lambda:(lambda q:(q.raise_for_status(),q.text)[1])(requests.get(f"https://huggingface.co/datasets/{i}/resolve/main/{i.split('/')[-1]}.py",timeout=30))); how,names,parts=script(t); have=again(lambda:datasets.get_dataset_config_names(i,revision=rev)); miss=[n for n in names or [] if norm(n) not in {norm(h) for h in have}]
        O[i]=dict(revision=rev,how=how,script=len(names) if names else None,fix=len(have),missing=miss,fix_names=have[:12]); print(i,rev,"|",how[:40],"| script",O[i]["script"],"| fix",len(have),"| missing",len(miss),miss[:6],"|",have[:5])
    except Exception as e: print(i,type(e).__name__,str(e)[:120])
    json.dump(O,open(out,"w",encoding="utf-8"),indent=0)
