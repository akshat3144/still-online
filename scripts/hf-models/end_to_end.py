# The full repair, start to finish: download the old file, convert it, save it in the current format, open it with the current library, and run the model once. Uses the smallest models of the random 300 to keep the downloads small.
import json,os,sys,io,re,time,tempfile,warnings,logging,shutil; warnings.filterwarnings("ignore"); os.environ.update(HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1",TRANSFORMERS_VERBOSITY="critical",HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","e2e")); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); logging.disable(logging.CRITICAL)
import torch,transformers,numpy as np; import reopen_model as RM; from reopen_model import *; from safetensors.numpy import save_file; D="data/tests/"; T=[r for p in(0,1,2) for r in json.load(open(D+f"test300_{p}.json",encoding="utf-8")) if r.get("worked_before") or r["model_type"]=="longt5"]; T.sort(key=lambda r:(sum(r["old_files"].values()),r["id"])); out=D+os.environ.get("OUT","end_to_end.json"); R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R}; stop=time.time()+float(sys.argv[1]); n=int(sys.argv[2]); Q=T[:n]
if len(sys.argv)>3:   # "types": the smallest model of every type that has not been tried yet
    have={r["model_type"] for r in R if r.get("runs")}|{r["model_type"] for r in Q}
    for r in T:
        if r["model_type"] not in have and sum(r["old_files"].values())<=float(sys.argv[4])*1e6: have.add(r["model_type"]); Q.append(r)
    print("types to try:",[(r["model_type"],round(sum(r["old_files"].values())/1e6)) for r in Q])
for r in Q:
    i=r["id"]
    if i in done or time.time()>stop: continue
    t=time.time(); F=r["old_files"]; h5=[p for p in F if p.endswith(".h5") and "/" not in p]; names=h5 or [p for p in F if "/" not in p]; o=dict(id=i,model_type=r["model_type"],arch=r["arch"],mb=round(sum(F[p] for p in names)/1e6)); tmp=tempfile.mkdtemp(prefix="reopen_")
    try:
        par,buf,tied,pre,cls,model=expected(i,r["arch"]); W=[]
        for p in names: b=io.BytesIO(RM._get(f"https://huggingface.co/{i}/resolve/main/{p}").content); W+=list_h5(b) if h5 else list_msgpack(b)
        m,extra=match(W,{**buf,**par},pre,from_tf if h5 else from_flax); save_file({k:take(*v) for k,v in m.items()},tmp+"/model.safetensors",metadata={"format":"pt"}); model.config.save_pretrained(tmp)
        c=getattr(transformers,cls); new,info=c.from_pretrained(tmp,output_loading_info=True,use_kernels=False); new.eval(); o.update(opened_as=cls,weights=len(m),missing=[k for k in info["missing_keys"]][:5],unexpected=[k for k in info["unexpected_keys"]][:5],mismatched=len(info["mismatched_keys"])); cfg=new.config; ids=torch.randint(5,min(getattr(cfg,"vocab_size",None) or 1000,30000),(1,12)); a=dict(input_ids=ids)
        if new.main_input_name=="pixel_values": s=getattr(cfg,"image_size",224); s=s if isinstance(s,int) else s[0]; a=dict(pixel_values=torch.randn(1,getattr(cfg,"num_channels",3),s,s))
        elif new.main_input_name=="input_features": a=dict(input_features=torch.randn(1,cfg.num_mel_bins,2*cfg.max_source_positions),decoder_input_ids=torch.tensor([[1,2]]))
        elif new.main_input_name=="input_values": a=dict(input_values=torch.randn(1,16000))
        elif getattr(cfg,"is_encoder_decoder",False): a["decoder_input_ids"]=ids[:,:4]
        if "pixel_values" not in a and getattr(cfg,"vision_config",None) is not None: s=cfg.vision_config.image_size; a["pixel_values"]=torch.randn(1,3,s,s)   # text and picture together
        with torch.no_grad(): y=new(**a)
        z=next(v for v in y.values() if torch.is_tensor(v)) if hasattr(y,"values") else y[0]; o.update(runs=bool(torch.isfinite(z).all()),output=list(z.shape))
    except Exception as e: o["error"]=type(e).__name__+": "+" ".join(str(e).split())[:200]
    shutil.rmtree(tmp,ignore_errors=True); o["s"]=round(time.time()-t); R.append(o); json.dump(R,open(out,"w",encoding="utf-8")); print(json.dumps(o)[:360])
