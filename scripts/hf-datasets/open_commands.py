# For the popular datasets that our method newly reads: a command that opens a part of them with the current library, tested with the real library (one row, streaming, no script).
# Result: tests/open_commands_<part>.json. Usage: open_commands.py <part> <of>
import json,sys,os,time,threading,warnings; warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); os.environ["HF_HUB_DISABLE_PROGRESS_BARS"]="1"
C=[("KakologArchives/KakologArchives","text","jk1/2009/*.nicojk",{}),("jherng/xd-violence","videofolder","data/video/2005-2804/*.mp4",{}),("zeio/batch","text","threads/0000-0019/*.txt",{}),("EleutherAI/proof-pile-2","json","algebraic-stack/test/*.jsonl.zst",{}),
("ccdv/cnn_dailymail","text","cnn_stories.tgz",{"sample_by":"document"}),("TempoFunk/medium","webdataset","data/*.tar",{}),("KTH/waxholm","audiofolder","scenes_formatted/fp2029/*.wav",{}),("DBD-research-group/BirdSet@data","audiofolder","POW/POW_test_shard_*.tar.gz",{}),
("togethercomputer/RedPajama-Data-V2","json","sample/documents/2023-06/0000/*.json.gz",{}),("InstaDeepAI/plant-genomic-benchmark","fasta","chromatin_access/*_test.fa",{}),("alexanderdann/CTSpine1K","niftifolder","raw_data/labels/MSD-T10/*.nii.gz",{}),("AI4EPS/quakeflow_nc","hdf5","waveform_h5/1987.h5",{}),
("jamescalam/unsplash-image-text","imagefolder","images/*.tgz",{}),("dinggd/50salads","text","50salads.zip",{}),("orion-ai-lab/S4A","hdf5","data/2019/31TCG/*.nc",{}),("texturedesign/td01_natural-ground-textures","imagefolder","train/set14/*.png",{}),("AI4EPS/quakeflow_sc","hdf5","waveform_h5/2000.h5",{}),
("HUPD/hupd","json","data/sample-jan-2016.tar.gz",{}),("rsi/PixelsPointsPolygons","json","data/224/annotations/blocks_with_holes/annotations_NY_train.json",{"field":"images"}),("Narsil/image_dummy","imagefolder","*.png",{}),("Narsil/asr_dummy","audiofolder","*.flac",{}),("helenlu/ade20k","json","train.jsonl",{}),
("AILab-CVC/SEED-Bench","json","SEED-Bench.json",{"field":"questions"}),("EMBO/SourceData","json","token_classification/v_2.0.3/ner/*.jsonl",{})]
def run(c,o):
    import datasets as ds
    i,b,p,k=c
    for n in range(5):
      try:
        d=ds.load_dataset(b,data_files=f"hf://datasets/{i}/{p}",split="train",streaming=True,**k)
        for f in ("image","audio","video","nifti"):
            if d.features and f in d.features and hasattr(d.features[f],"decode"): d=d.cast_column(f,type(d.features[f])(decode=False))
        r=next(iter(d)); o.update(ok=True,fields=list(r)[:8],example=str(next(iter(r.values())))[:80])
        return
      except Exception as e:
        o2=dict(ok=False,error=f"{type(e).__name__}: {e}"[:200])
        if "Connect" not in o2["error"] and "Timeout" not in o2["error"]: break
        time.sleep(2+n)
    o.update(o2)
if __name__=="__main__":
    part,of=int(sys.argv[1]),int(sys.argv[2]); R=[]; ONLY=sys.argv[3].split() if len(sys.argv)>3 else None
    for c in ([c for c in C if c[0].split("@")[0] in ONLY] if ONLY else C)[part::of]:
        o=dict(id=c[0].split("@")[0],command=f'load_dataset("{c[1]}", data_files="hf://datasets/{c[0]}/{c[2]}"'+"".join(f', {a}="{v}"' for a,v in c[3].items())+")"); t0=time.time(); t=threading.Thread(target=run,args=(c,o),daemon=True); t.start(); t.join(150)
        if "ok" not in o: o.update(ok=False,error="slow")
        o=dict(o); o["seconds"]=round(time.time()-t0); R.append(o); print(o["id"],o["ok"],o.get("error") or o.get("fields"),o["seconds"],"s"); json.dump(R,open(f"data/tests/open_commands_{"redo_" if ONLY else ""}{part}.json","w",encoding="utf-8"),indent=0)
    os._exit(0)
