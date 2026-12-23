# Polite, keep-alive reader for the public Hugging Face API (retries dropped connections, waits when told to slow down)
import sys,time,threading,requests
sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); _t=threading.local()
def get(u,tries=8,raw=False):
    for i in range(tries):
        try:
            if not hasattr(_t,"s"): _t.s=requests.Session(); _t.s.headers["User-Agent"]="research-pilot"
            r=_t.s.get(u,timeout=20)
            if r.status_code==429: time.sleep(15); continue
            return r if raw else (r.json() if r.ok else {"http":r.status_code})
        except requests.RequestException: _t.s=requests.Session(); time.sleep(.4*(i+1))
    return None if raw else {"error":"connection"}
