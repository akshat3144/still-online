# Random 300 of the models left behind: (1) real file list, (2) was this kind of model supported by the last version 4, (3) does it open in the installed version 5? No model code is run.
import json,os,random,sys,tempfile,time,re,warnings,requests; warnings.filterwarnings("ignore"); part,of=int(sys.argv[1]),int(sys.argv[2]); os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","m300_"+str(part)),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1",TRANSFORMERS_VERBOSITY="critical"); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
D="data/tests/"; O=[x for x in json.load(open(D+"stranded_models.json",encoding="utf-8")) if not x["gated"]]; random.seed(29); Q=random.sample(sorted(O,key=lambda x:x["id"]),300)[part::of]; old=json.load(open(D+"old_support_4.57.6.json")); out=D+os.environ.get("OUT","test300")+f"_{part}.json"; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R}; stop=time.time()+float(sys.argv[3]); S=requests.Session(); S.headers["User-Agent"]="research-pilot"
import transformers
def get(u,js=True):
    global S
    for k in range(9):
        try: r=S.get(u,timeout=20)
        except requests.RequestException: S=requests.Session(); S.headers["User-Agent"]="research-pilot"; time.sleep(1+k); continue
        if r.status_code==429: time.sleep(int(r.headers.get("Retry-After","20"))+1); continue
        return r.json() if r.ok and js else r
    return None
for x in Q:
    if x["id"] in done: continue
    if time.time()>stop: break
    i=x["id"]; m=get(f"https://huggingface.co/api/models/{i}?blobs=true"); o=dict(id=i,labels=x["weights"],created=x["created"],downloads=x["downloads"],keras=x["keras_callback"])
    if not isinstance(m,dict): o["files"]="HTTP "+str(getattr(m,"status_code",None)); R.append(o); continue
    F={f["rfilename"]:f.get("size") or 0 for f in m.get("siblings",[])}; n={p.split("/")[-1] for p in F}; W=[p for p in F if re.match(r"(tf_model|flax_model).*\.(h5|msgpack)$",p.split("/")[-1])]; o.update(old_files={p:F[p] for p in W},current=any(p.startswith("pytorch_model") or p.endswith(".safetensors") for p in n)); c=get(f"https://huggingface.co/{i}/resolve/main/config.json") if "config.json" in F else None; c=c if isinstance(c,dict) else {}; o.update(model_type=c.get("model_type"),arch=(c.get("architectures") or [None])[0]); o["worked_before"]=c.get("model_type") in (old["tf"] if any(p.endswith(".h5") for p in W) else old["flax"]) and bool(W)
    a=re.sub(r"^(TF|Flax)","",o["arch"] or ""); cls=getattr(transformers,a,None) or transformers.AutoModel; o["opened_as"]=cls.__name__
    for k in range(6):
        try: cls.from_pretrained(i); o["result"]="opens"; break
        except Exception as e:
            t=type(e).__name__+": "+" ".join(str(e).split()); o["result"]=("no current weights found" if "does not appear to have a file named" in t else "other error"); o["detail"]=t[:200]
            if re.search(r"(?i)connect|reset|timed|429|max retries|closed",t) and "does not appear" not in t: time.sleep(2*(k+1)); continue
            break
    R.append(o); json.dump(R,open(out,"w",encoding="utf-8"))
json.dump(R,open(out,"w",encoding="utf-8")); print("part",part,len(R),"of",len(Q),transformers.__version__)
