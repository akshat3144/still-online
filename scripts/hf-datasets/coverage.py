# Is anything missing that the script would deliver? For datasets read from their own files: (1) every subset that the script names must appear in the path of a data file, (2) every data file that the script names must exist.
# Archives must be stored under the name in the script. If the script reads a list of files, the list is compared as well (named_files.py).
# The script is read as text and never run. Datasets that do not pass are read one by one (levels_read.json). Result: tests/coverage.json
import json,gzip,re,sys,os,ast; sys.path.insert(0,"scripts/hf-datasets"); sys.stdout.reconfigure(encoding="utf-8"); import script_subsets as SS
U="data/tests/"; O=json.load(gzip.open(U+"own_lists.json.gz","rt",encoding="utf-8")); L=json.load(open(U+"levels.json",encoding="utf-8"))
NOT=re.compile(r"(?i)(^|/)(readme|licen[cs]e|\.git|dataset_infos?\.|requirements)[^/]*$|\.(py|md|ipynb|sh|lock|gitignore|gitattributes|yaml|yml)$"); GEN=re.compile(r"(?i)^(default|all|full|plain[-_ ]?text|main|base|v?\d+(\.\d+)*|.*(builder)?config.*)$"); EXT=r"\.(jsonl?|csv|tsv|txt|parquet|arrow|xml|zip|tgz|tar|h5|hdf5|npy|npz|conllu?|feather)(\.(gz|bz2|xz|zst))?$|\.(tar\.gz|gz|xz|bz2|zst)$"
ARC=re.compile(r"(?i)\.(zip|tgz|tar|tbz2?)$|\.tar\.\w+$"); LISTS=json.load(open(U+"named_files.json",encoding="utf-8"))   # named_files.json: datasets whose script takes the names from a list, a table or numbers
n=lambda s:re.sub(r"[^a-z0-9]+","-",str(s).lower()).strip("-"); R={}
for i,v in L.items():
    if i not in O or v["copy"]=="all" or v["fix"]=="all": continue
    s=O[i]["script"]; F=[p for p,z in O[i]["files"] if not NOT.search(p) and z>0]; P=["-"+n(p)+"-" for p in F]; name=n(i.split("/")[1])
    if not F: continue
    try: how,sub,sp=SS.script(s)
    except Exception as e: how,sub,sp="not readable: "+type(e).__name__,None,[]
    miss=[]
    for x in sub or []:
        k=n(x)
        if len(sub)==1 or GEN.match(str(x)) or k==name or not k: continue
        alt={k,"-".join(reversed(k.split("-"))),k.replace("-","")}|({k[len(name)+1:]} if k.startswith(name+"-") else set())
        if not any(any("-"+a+"-" in p or (len(a)>=5 and a in p.replace("-","")) for p in P) for a in alt if a): miss.append(str(x))
    try: C=[c.value for c in ast.walk(ast.parse(s)) if isinstance(c,ast.Constant) and isinstance(c.value,str) and len(c.value)<200 and re.search(EXT,c.value,re.I) and "{" not in c.value and "%" not in c.value and " " not in c.value.strip() and not c.value.startswith("*")]
    except SyntaxError: C=[]
    B={p.split("/")[-1].lower() for p in F}; packed=any(re.search(r"\.(zip|tar|tgz|tar\.\w+)$",p,re.I) for p in F); own=i.lower(); gone=sorted({c for c in C if re.match(r"[A-Za-z0-9]",c.split("/")[-1]) and "\\" not in c and "*" not in c and not (packed and not c.startswith("http") and not ARC.search(c)) and c.split("/")[-1].lower() not in B})   # endings such as _test.jsonl are no names; files inside an archive cannot be seen in the list
    gone=[c for c in gone if not re.fullmatch(r"(?i)_?\.?(nii|tar|jsonl?|csv|tsv|txt|parquet)\.(gz|xz|zst|bz2)",c)]; full={c for c in C if ("resolve/main/" in c or "/" in c) and re.match(r"[A-Za-z0-9]",c.split("/")[-1])}; tail=lambda c:c.split("resolve/main/")[-1].lstrip("./"); S_=set(F)
    if miss and sub and len({tail(c) for c in full})>=len(sub) and all(tail(c) in S_ for c in full): miss=[]   # the script names every file in full, and all of them are stored
    try: g=next((ast.get_source_segment(s,q) or "" for q in ast.walk(ast.parse(s)) if isinstance(q,ast.FunctionDef) and q.name=="_split_generators"),"")
    except SyntaxError: g=""
    lst=LISTS.get(i); reads=bool(re.search(r"json\.load|yaml\.|readlines\(|read_csv\(|\.read\(\)|HfApi",re.sub(r"(?m)^\s*#.*$","",g))); gone=gone+[f"{lst['not_stored']} of {lst['named']} files in the list ({lst['list']})"] if lst and lst["not_stored"] else gone+["(reads a list that was not compared)"] if reads and not lst else gone
    if "subsets_in_the_script" in (lst or {}): miss=lst["subsets_not_stored"]; gone+=["(archives of empty parts are not stored)"]*bool(lst.get("not_stored_but_empty"))
    if lst and "random_ones_requested" in lst: gone.append("(only a random part of the list was compared)")
    R[i]=dict(how=how,subsets=len(sub) if sub is not None else None,missing=miss,files_named=len(set(C)),files_missing=gone[:12],passed=bool((sub is not None or how=="no list of subsets" or "subsets_in_the_script" in (lst or {})) and not miss and not gone))
json.dump(R,open(U+"coverage.json","w",encoding="utf-8"),indent=0,ensure_ascii=False)
if __name__=="__main__":
    A=[i for i in R if L[i]["own"]=="all"]; print(len(R),"datasets;",len(A),"so far 'all parts': passed",sum(R[i]["passed"] for i in A)); 
    for i in A:
        r=R[i]
        if not r["passed"]: print("*",i,"|",r["how"][:28],"| subsets",r["subsets"],"missing",len(r["missing"]),r["missing"][:6],"| files not there",r["files_missing"][:4])
