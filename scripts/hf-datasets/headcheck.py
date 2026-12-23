# Same test as datasets.load_dataset: does <repo>/<repo name>.py exist on the main branch? (HEAD request, nothing downloaded)
import re,time,threading,requests
_l=threading.local(); _pause=[0.0]; _k=threading.Lock()
def script(i,tries=9):
    u=f"https://huggingface.co/datasets/{i}/resolve/main/{i.split('/')[-1]}.py"
    for k in range(tries):
        w=_pause[0]-time.time()
        if w>0: time.sleep(w)
        try:
            if not hasattr(_l,"s"): _l.s=requests.Session(); _l.s.headers["User-Agent"]="research-pilot"
            r=_l.s.head(u,timeout=15,allow_redirects=False); m=re.search(r"r=(\d+);t=(\d+)",r.headers.get("RateLimit",""))
            if r.status_code==429 or (m and int(m[1])<25):
                with _k: _pause[0]=max(_pause[0],time.time()+(int(m[2]) if m else 60)+2)
                if r.status_code==429: continue
            if r.status_code in (200,301,302,307,308): return "script"
            c=r.headers.get("X-Error-Code",""); return "none" if c=="EntryNotFound" else (c or f"http{r.status_code}")
        except requests.RequestException: _l.s=requests.Session(); time.sleep(.3*(k+1))
    return "unreachable"
