# Datasets of the two random samples that hold nothing but a script: does the README name a homepage or a repository outside the Hub, so that a person could still find the data? Only the finding is saved, not the texts. Result: tests/readme_links.json
import json,urllib.request,urllib.parse,sys,time,re,os
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8"); U="data/tests/"; ND=json.load(open(U+"no_data.json",encoding="utf-8")); L=json.load(open(U+"levels.json",encoding="utf-8")); OUT=U+"readme_links.json"
Q=[i for i,v in ND.items() if v["only_script"] and not L[i]["restricted"] and {"random","labelled"}&set(L[i]["groups"])]; T=json.load(open(sys.argv[1],encoding="utf-8")) if len(sys.argv)>1 else {}   # optional: texts that were already fetched
FIELD=re.compile(r"(?i)^\W*(?:dataset )?(homepage|repository|website)\W*:?\W*(.*)$"); HUB=re.compile(r"https?://(?:www\.)?(?:huggingface\.co|hf\.co)",re.I)
def named(t):
    l=[x for x in re.sub(r"(?s)\A---.*?\n---","",t).split("\n") if x.strip()]
    for k,x in enumerate(l):
        m=FIELD.match(x)
        if not m: continue
        s=x if "http" in x else (l[k+1] if k+1<len(l) and not re.sub(r"[\W_]","",m[2]) and re.match(r"^[\[<(]*https?://",l[k+1].strip()) else "")   # a heading with the link on the next line
        if any(not HUB.match(u) for u in re.findall(r"https?://[^\s\"'<>\]]+",s)): return m[1].lower()
    return None
def get(i):
    if i in T: return i,T[i]
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request("https://huggingface.co/datasets/"+urllib.parse.quote(i)+"/resolve/main/README.md",headers={"User-Agent":"python"}),timeout=15) as a: return i,a.read(400_000).decode("utf-8","replace")
        except urllib.error.HTTPError as e:
            if e.code in(401,403,404): return i,""   # no README
            time.sleep(3)
        except Exception: time.sleep(1)
    return i,None
if __name__=="__main__":
    with ThreadPoolExecutor(6) as ex: X=dict(ex.map(get,Q))
    R={i:dict(readme=bool(t.strip()),names=named(t)) for i,t in X.items() if t is not None}; json.dump(R,open(sys.argv[2] if len(sys.argv)>2 else OUT,"w",encoding="utf-8"),indent=0); print(len(Q),"datasets |",len(R),"answers |",sum(bool(v["names"]) for v in R.values()),"name a homepage or repository | no answer:",[i for i in Q if i not in R])
