# The example printed in the paper: the normal way fails, opening the dataset's own files works
import os,tempfile,sys; os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_example"),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1"); sys.stdout.reconfigure(encoding="utf-8")
from datasets import load_dataset
try: load_dataset("miracl/miracl-corpus","hi"); print("normal way: opened")
except Exception as e: print("normal way:",type(e).__name__,"-",str(e)[:120])
d=load_dataset("json",data_files="hf://datasets/miracl/miracl-corpus/miracl-corpus-v1.0-hi/*.jsonl.gz",split="train",streaming=True)
r=next(iter(d)); print("own files: opened, columns",list(r)); print({k:str(v)[:70] for k,v in r.items()})
