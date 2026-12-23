# Audio datasets: open one main file each with the standard readers, without decoding, and check that the bytes returned are real audio (file signature)
import os,sys,json,time,tempfile,re; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+"/audio_placeholder"); sys.path.append(os.path.join(sys.base_prefix,"Lib","site-packages")); part,of,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","a"+str(part)),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1"); os.environ.pop("HF_TOKEN",None)
import datasets,logging; datasets.disable_progress_bars(); logging.disable(logging.CRITICAL); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
Q=json.load(open(sys.argv[4],encoding="utf-8"))[part::of]; SIG={b"RIFF":"wav",b"ID3":"mp3",b"fLaC":"flac",b"OggS":"ogg",b"\xff\xfb":"mp3",b"\xff\xf3":"mp3",b"\xff\xf2":"mp3",b"\xff\xfa":"mp3"}; R=[]
def look(x):
    for k,v in x.items():
        b=v.get("bytes") if isinstance(v,dict) else v if isinstance(v,bytes) else None
        if b: return next((n for s,n in SIG.items() if b.startswith(s)),"unknown "+repr(b[:6])),len(b),k
    return None,0,None
for i,kind,f in Q:
    o=dict(id=i,file=f,kind=kind); t=time.time()
    for k in range(4):
        try:
            d=datasets.load_dataset(kind,data_files=f"hf://datasets/{i}/"+re.sub(r"([\[\*\?])",r"[\1]",f),split="train",streaming=True); d=d.decode(False); x=next(iter(d)); s,n,c=look(x); o.update(ok=True,columns=list(x)[:8],audio=s,size=n); break
        except Exception as e: o.update(ok=False,detail=type(e).__name__+": "+" ".join(str(e).split())[:200]); time.sleep(2*(k+1)) if re.search(r"(?i)connect|reset|timed|429|closed",o["detail"]) else None
        if not re.search(r"(?i)connect|reset|timed|429|closed",o.get("detail","")): break
    o["s"]=round(time.time()-t); R.append(o); json.dump(R,open(out,"w",encoding="utf-8")); print(json.dumps(o)[:300])
