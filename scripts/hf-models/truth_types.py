# Second round of the exactness check, on models never used while the rules were written: tiny test models made by Hugging Face that exist in TensorFlow and PyTorch format. Up to two per model type. Every number is compared.
import json,gzip,random,sys,time,os,re,io,collections,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
import numpy as np,torch; import reopen_model as RM; from reopen_model import *
part,of,stop=int(sys.argv[1]),int(sys.argv[2]),time.time()+float(sys.argv[3]); D="data/tests/"; L=json.load(gzip.open(D+"models_tf.json.gz","rt",encoding="utf-8")); base=lambda i:re.sub(r"(For[A-Z].*|LMHead.*|DoubleHeads.*|WithLMHead.*|Encoder.*|Decoder.*|Vision.*|Text.*|Generator.*|Model.*)$","",i.split("tiny-random-")[1]) or re.sub(r"Model.*$","",i.split("tiny-random-")[1]); G=collections.defaultdict(list)
for x in sorted(L,key=lambda x:x["id"]):
    if x["id"].startswith("hf-tiny-model-private/tiny-random-") and "pytorch" in x["weights"]: G[base(x["id"])].append(x["id"])
random.seed(5); Q=[i for t in sorted(G) for i in random.sample(G[t],min(2,len(G[t])))]; out=D+f"truth_types_{part}.json"; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R}
if part==0: print("types",len(G),"models chosen",len(Q))
if os.environ.get("ONLY"): Q=[os.environ["ONLY"]]   # one single model
for i in Q[part::of]:
    if i in done or time.time()>stop: continue
    o=dict(id=i,type=base(i)); t=time.time()
    try:
        g=lambda f:RM._get(f"https://huggingface.co/{i}/resolve/main/{f}"); a=g("tf_model.h5"); b=g("pytorch_model.bin")
        if not (a.ok and b.ok): raise IOError(f"HTTP {a.status_code} {b.status_code}")
        W=list_h5(io.BytesIO(a.content)); T={k:v.numpy() for k,v in torch.load(io.BytesIO(b.content),map_location="cpu",weights_only=True).items()}; T={k:v for k,v in T.items() if not re.search(r"position_ids$|token_type_ids$|masked_bias$|(?<!c_)attn\.bias$|inv_freq$|num_batches_tracked$|relative_position_index$|attn_mask$|crossattention\.(masked_)?bias$",k)}; pre=collections.Counter(k.split(".")[0] for k in T).most_common(1)[0][0]
        for k in list(T):   # the current library renamed the two parts of weight-normalised layers
            for u,v in (("weight_g","parametrizations.weight.original0"),("weight_v","parametrizations.weight.original1")):
                if k.endswith("."+u): T[k[:-len(u)]+v]=T.pop(k)
        m,extra=match(W,{k:v.shape for k,v in T.items()},pre,from_tf); same=[k for k,v in m.items() if np.array_equal(take(*v),T[k])]; close=[k for k,v in m.items() if np.allclose(take(*v).astype("f8"),T[k].astype("f8"),rtol=0,atol=1e-5)]; got=[T[k] for k in same]; miss=[k for k in T if k not in m]; dup=[k for k in miss if any(T[k].shape==q.shape and np.array_equal(T[k],q) for q in got)]
        o.update(tables=len(T),placed=len(m),identical=len(same),within_0_00001=len(close),second_copies=len(dup),missing=[k for k in miss if k not in dup][:10],n_missing=len(miss)-len(dup),differ=[k for k in m if k not in close][:10],old_tables=len(W),unused=len(extra),examples_unused=extra[:6],numbers=int(sum(T[k].size for k in same)))
    except Exception as e: o["error"]=type(e).__name__+": "+" ".join(str(e).split())[:160]
    o["s"]=round(time.time()-t); R.append(o); json.dump(R,open(out,"w",encoding="utf-8")); print(o["type"],i.split("random-")[1],o.get("identical"),"/",o.get("tables"),"second copies",o.get("second_copies"),"missing",o.get("n_missing"),o.get("missing",[])[:3],"differ",o.get("differ",[])[:3],"unused",o.get("examples_unused",[])[:3],o.get("error",""))
