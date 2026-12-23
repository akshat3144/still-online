# Is the repair exact? Models that have BOTH an old weight file and a current one: convert the old file, then compare every number with the current file.
import json,gzip,random,sys,time,os,tempfile,warnings,re,collections; warnings.filterwarnings("ignore"); os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","truth"+sys.argv[2]),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1",TRANSFORMERS_VERBOSITY="critical"); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
import io,numpy as np; import reopen_model as RM; from reopen_model import *; from safetensors.numpy import load; _get=RM._get
kind,part,of,stop,want=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),time.time()+float(sys.argv[4]),int(sys.argv[5]); D="data/tests/"; L=json.load(gzip.open(D+f"models_{kind}.json.gz","rt",encoding="utf-8")); C=sorted(x["id"] for x in L if x["lib"]=="transformers" and "safetensors" in x["weights"] and not x["gated"] and re.search(r"(?i)tiny|mini|small|distil|-xs|nano|base",x["id"])); random.seed(41); random.shuffle(C); C=C[part::of]; out=D+f"truth_{kind}_{part}.json"; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; seen={r["id"] for r in R}
for i in C:
    if time.time()>stop or sum("arrays" in r for r in R)>=want: break
    if i in seen: continue
    o=dict(id=i,kind=kind); t=time.time()
    try:
        old,F=old_files(i); names=[p for p in old if p.endswith(".h5" if kind=="tf" else ".msgpack")]
        if not names or "model.safetensors" not in F or sum(old[p] for p in names)>150e6: continue
        W=[]
        for p in names: b=io.BytesIO(_get(f"https://huggingface.co/{i}/resolve/main/{p}").content); W+=list_h5(b) if kind=="tf" else list_msgpack(b)
        T=load(_get(f"https://huggingface.co/{i}/resolve/main/model.safetensors").content); T={k:v for k,v in T.items() if not re.search(r"position_ids$|token_type_ids$|\.masked_bias$|(?<!c_)attn\.bias$|inv_freq$|num_batches_tracked$",k)}; c=_get(f"https://huggingface.co/{i}/resolve/main/config.json").json(); o.update(model_type=c.get("model_type"),mb=round(sum(old[p] for p in names)/1e6))
        pre=collections.Counter(k.split(".")[0] for k in T).most_common(1)[0][0]; cor=[]; m,extra=match(W,{k:v.shape for k,v in T.items()},pre,from_tf if kind=="tf" else from_flax); same=close=0
        for k,v in m.items():
            a=take(*v).astype("f8"); b=T[k].astype("f8"); same+=bool(np.array_equal(a,b)); close+=bool(np.allclose(a,b,rtol=0,atol=1e-4))
            if a.size>200 and not np.allclose(a,b,rtol=0,atol=1e-4) and a.std()>0 and b.std()>0: cor.append(float(np.corrcoef(a.ravel()[:200000],b.ravel()[:200000])[0,1]))
        o.update(arrays=len(T),found=len(m),identical=same,close=close,not_found=[k for k in T if k not in m][:6],numbers=int(sum(T[k].size for k in m)),similarity_where_different=round(float(np.median(cor)),4) if cor else None,dates={p:None for p in names})
    except Exception as e: o["error"]=type(e).__name__+": "+str(e)[:140]
    o["s"]=round(time.time()-t); R.append(o); json.dump(R,open(out,"w",encoding="utf-8")); print(json.dumps(o)[:330])
