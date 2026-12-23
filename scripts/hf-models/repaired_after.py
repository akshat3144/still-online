# Which models gained weights in a current format after the release of transformers 5? Looks at every model that has both formats today, existed before the release, and changed since then.
import json,os,re,sys,time,requests; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); D="data/tests/"; REL="2026-01-26"; S=requests.Session(); S.headers["User-Agent"]="research-pilot"; out=json.load(open(D+"repaired_after.json",encoding="utf-8")) if os.path.exists(D+"repaired_after.json") else []
def get(u):
    global S
    for k in range(9):
        try: r=S.get(u,timeout=20)
        except requests.RequestException: S=requests.Session(); S.headers["User-Agent"]="research-pilot"; time.sleep(1+k); continue
        if r.status_code==429: time.sleep(int(r.headers.get("Retry-After","20"))+1); continue
        return r.json() if r.ok else None
for i in json.load(open(D+"changed_since_release.json")):
    if i in {o["id"] for o in out}: continue
    T=get(f"https://huggingface.co/api/models/{i}/tree/main?expand=true") or []; now={f["path"]:f["lastCommit"]["date"][:10] for f in T if f.get("lastCommit") and re.search(r"^(pytorch_model.*\.bin|model.*\.safetensors|.*\.gguf)$",f["path"])}; C=get(f"https://huggingface.co/api/models/{i}/commits/main") or []; before=[c["id"] for c in C if c["date"][:10]<REL][:1]; had=None
    if before: P=get(f"https://huggingface.co/api/models/{i}/tree/{before[0]}") or []; had=any(re.search(r"^(pytorch_model.*\.bin|model.*\.safetensors|.*\.gguf)$",f["path"]) for f in P)
    out.append(dict(id=i,current_files=now,had_current_weights_before=had,titles_since=[c["title"][:90] for c in C if c["date"][:10]>=REL][:6])); json.dump(out,open(D+"repaired_after.json","w",encoding="utf-8"))
print("looked at",len(out),"| had current weights before the release:",sum(o["had_current_weights_before"] is True for o in out),"| gained them after:",[(o["id"],o["titles_since"][:2]) for o in out if o["had_current_weights_before"] is False],"| unclear:",[o["id"] for o in out if o["had_current_weights_before"] is None])
