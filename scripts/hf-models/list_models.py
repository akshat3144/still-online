# Every model on the Hub that carries the TensorFlow or the JAX label (the Hub adds these from the files), with labels, languages, dates and use
import json,sys,time,requests,gzip
sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); kind,out=sys.argv[1],sys.argv[2]; S=requests.Session(); S.headers["User-Agent"]="research-pilot"; L=[]; X="&".join("expand="+k for k in("tags","cardData","downloads","likes","createdAt","lastModified","library_name","gated","pipeline_tag")); u=f"https://huggingface.co/api/models?filter={kind}&sort=createdAt&direction=1&limit=500&{X}"; t0=time.time(); stop=float(sys.argv[3])
def langs(c):
    l=(c or {}).get("language"); l=[l] if isinstance(l,str) else l if isinstance(l,list) else []; return [str(x).lower()[:12] for x in l]
while u and time.time()-t0<stop:
    try: r=S.get(u,timeout=30)
    except requests.RequestException: S=requests.Session(); S.headers["User-Agent"]="research-pilot"; time.sleep(1); continue
    if r.status_code==429: time.sleep(int(r.headers.get("Retry-After","20"))+1); continue
    if not r.ok: print("stopped",r.status_code,r.text[:100]); break
    L+=[dict(id=x["id"],lib=x.get("library_name"),weights=[t for t in x.get("tags",[]) if t in("tf","jax","pytorch","safetensors","onnx","rust","gguf","tf-keras","keras","openvino","tflite","coreml")],keras_callback="generated_from_keras_callback" in x.get("tags",[]),paper=any(t.startswith("arxiv:") for t in x.get("tags",[])),langs=langs(x.get("cardData")),downloads=x.get("downloads",0),likes=x.get("likes",0),created=x.get("createdAt","")[:10],modified=x.get("lastModified","")[:10],gated=bool(x.get("gated")),task=x.get("pipeline_tag")) for x in r.json()]; u=r.links.get("next",{}).get("url")
json.dump(L,gzip.open(out,"wt",encoding="utf-8")); print(kind,len(L),"complete" if not u else "NOT COMPLETE",round(time.time()-t0),"s")
