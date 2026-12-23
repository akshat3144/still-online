# The same tests as for the other popular stranded datasets, for the labelled ones found later: does the real library fail, is there a complete backup copy, does a waiting proposal work, can the own files be read (up to three files)?
import json,os,re,sys,tempfile,time; os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","newpop"),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1"); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); import reopen_dataset as T; import requests,datasets
D="data/"; Q=[i for i,v in json.load(open(D+"popular_labelled_checked.json",encoding="utf-8")).items() if v[1]=="script"]; out=D+"popular_new_tests.json"; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else {}; stop=time.time()+float(sys.argv[1])
def real(i,**k):
    for n in range(6):
        try: datasets.load_dataset_builder(i,**k); return "opens"
        except Exception as e:
            m=" ".join(str(e).split())
            if "scripts are no longer supported" in m: return "script error"
            if "onfig name is missing" in m: return "opens"
            if "gated" in m or "authenticated" in m: return "restricted"
            if T.NETWORK.search(m): time.sleep(2*(n+1)); continue
            return "other error: "+m[:100]
    return "unreachable"
for i in Q:
    if i in R or time.time()>stop: continue
    try:
        o=dict(real=real(i)); x=T.reopen(i); b,w=x["backup"],x["own"]; o.update(backup=b["works"],partial=b.get("partial"),own=w["works"],own_note=w.get("note"),reader=w.get("reader")); fix=None
        try: P=[q for q in requests.get(f"https://huggingface.co/api/datasets/{i}/discussions?status=open&type=pull_request",timeout=30).json().get("discussions",[]) if re.search(r"(?i)parquet|script|convert",q["title"])]
        except Exception: P=[]
        for q in P[:3]:
            if real(i,revision=f"refs/pr/{q['num']}")=="opens": fix=q["num"]; break
        o["proposals"]=len(P); o["fix"]=fix
        if b["works"] and not b["partial"]: o.update(status="Full backup copy opens",how=" ".join(b["command"].split()))
        elif fix: o.update(status="Waiting fix opens",how=f'load_dataset("{i}", revision="refs/pr/{fix}")')
        elif w["works"]: o.update(status="Opens from its own files (new)",how=" ".join(w["command"].split()))
        elif b["works"]: o.update(status="Only a partial backup opens",how=" ".join(b["command"].split()))
        else: o.update(status="No ready way; only the script is left" if "Nothing but the script" in (w.get("note") or "") else "No ready way; data files are still there")
    except (SystemExit,Exception) as e: print(i,"failed:",str(e)[:120]); continue
    R[i]=o; json.dump(R,open(out,"w",encoding="utf-8"),indent=0); print(i,"|",o["real"],"|",o["status"],"|",o.get("own_note") or "")
