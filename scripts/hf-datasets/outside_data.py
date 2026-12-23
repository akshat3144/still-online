# Which addresses outside the dataset does its script name in code? (Static reading; nothing is run.) Addresses on the Hub that are only an older name of the same dataset are settled by the redirect of the Hub. What is left is decided by reading (levels_read.json).
# Result: tests/outside_data.json; redirects: tests/old_names.json
import json,gzip,re,sys,ast,os,time,requests,concurrent.futures as cf; sys.stdout.reconfigure(encoding="utf-8"); U="data/tests/"
L=json.load(open(U+"levels.json",encoding="utf-8")); O=json.load(gzip.open(U+"own_lists.json.gz","rt",encoding="utf-8")); NM=json.load(open(U+"old_names.json",encoding="utf-8")) if os.path.exists(U+"old_names.json") else {}
def found(s):
    try: t=ast.parse(s)
    except SyntaxError: return re.findall(r"https?://[^\s\"'\\)}]+",s),[]
    skip=set()
    for n in ast.walk(t):
        if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and re.search(r"CITATION|HOMEPAGE|LICENSE|DESCRIPTION|DATASETNAME|PUBMED|_SOURCE_VIEW|^_?(REPO_?)?URL_?(HOME|PAGE)",a.id.upper()) for a in n.targets): skip|={id(x) for x in ast.walk(n)}
        if isinstance(n,ast.keyword) and n.arg in ("citation","homepage","license","description","homepage_url","paper_url","url","data_url_page"): skip|={id(x) for x in ast.walk(n)} if n.arg!="url" else set()
        if isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant): skip|={id(n.value)}
    V=[n.value for n in ast.walk(t) if isinstance(n,ast.Constant) and isinstance(n.value,str) and id(n) not in skip and len(n.value)<400]
    calls=[ast.unparse(n)[:110] for n in ast.walk(t) if isinstance(n,ast.Call) and re.search(r"(load_dataset|hf_hub_download|hf_hub_url|snapshot_download)$",ast.unparse(n.func))]
    return [u for v in V for u in re.findall(r"(?:https?|gs|s3|ftp)://[^\s\"'\\)}<>,]+",v)],calls
def same(i,u):   # an address in this very dataset, also under an older name; None: not on the Hub
    m=re.match(r"https?://(?:www\.)?huggingface\.co/datasets/([\w\-.]+/[\w\-.]+)",u)
    if not m: return None
    a=m[1]
    if a.split("/")[1] in("resolve","raw","blob"): a=a.split("/")[0]
    if a.lower()==i.lower(): return True
    if a not in NM:
        for n in range(6):
            try: r=requests.head("https://huggingface.co/datasets/"+a,timeout=15,allow_redirects=True); NM[a]=r.url.split("/datasets/")[-1] if r.ok else f"status {r.status_code}"; break
            except requests.RequestException: time.sleep(1+n)
    return NM.get(a,"").lower()==i.lower()
out={}
for i,v in L.items():
    if i not in O or v["copy"]=="all" or v["fix"]=="all": continue
    us,calls=found(O[i]["script"]); left=[]
    for u in sorted(set(us)):
        q=same(i,u)
        if q is True or re.search(r"huggingface\.co/(datasets/?$|docs|papers)|apache\.org|creativecommons|arxiv\.org|github\.com/[^/]+/[^/]+/?$|doi\.org|w3\.org",u): continue
        left.append(u)
    other=[]
    for c in calls:
        m=re.findall(r"['\"]([\w\-.]+/[\w\-.]+)['\"]",c)
        for a in m:
            if "/" in a and not re.search(r"\.(json|csv|parquet|zip|txt|gz|py)$",a) and a.lower()!=i.lower() and same(i,"https://huggingface.co/datasets/"+a) is not True: other.append(a)
    if left or other: out[i]=dict(urls=left[:8],datasets=sorted(set(other))[:5])
json.dump(NM,open(U+"old_names.json","w",encoding="utf-8"),indent=0); json.dump(out,open(U+"outside_data.json","w",encoding="utf-8"),indent=0)
if __name__=="__main__":
    print(len(out),"name something outside;",sum(L[i]["own"]=="all" for i in out),"of them counted as all so far")
    for i,o in out.items():
        if L[i]["own"]=="all": print("*",i,[u[:95] for u in o["urls"][:4]],o["datasets"])
