# Test 3, second half: many scripts do not name their files one by one. They read a list from another file of the dataset, count through numbers, or use a table inside the script. For these datasets this program builds the list
# in the same way, without running the script, and compares it with the files that are stored. Result: tests/named_files.json. Usage: named_files.py [part of the names ...] (default: all; a dataset that is done is done again)
import ast,collections,gzip,json,os,random,re,sys,time,unicodedata,urllib.parse,urllib.request; from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); U="data/tests/"; OUT=U+"named_files.json"; OL=json.load(gzip.open(U+"own_lists.json.gz","rt",encoding="utf-8"))
files=lambda i:{p:z for p,z in OL[i]["files"]}; script=lambda i:OL[i]["script"]; url=lambda i,p,rev="main":f"https://huggingface.co/datasets/{i}/resolve/{rev}/{urllib.parse.quote(p)}"
def get(i,p,rev="main",n=20,rng=None):
    for k in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(url(i,p,rev),headers={"User-Agent":"python",**({"Range":rng} if rng else {})}),timeout=15) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code in(401,403,404,416): raise
            err=e; time.sleep(3)
        except Exception as e: err=e; time.sleep(1)
    raise err
tail=lambda u:u.split("/resolve/main/")[-1].split("/raw/main/")[-1].lstrip("./"); lines=lambda b:[l.strip() for l in b.decode("utf-8","replace").split("\n") if l.strip()]
def result(named,missing,how,**k): return dict(named=named,not_stored=len(missing),examples=[str(m) for m in missing[:8]],list=how,**k)
def common_voice(i):   # n_shards.json gives the number of sound archives for every language and part; archives of up to 10,240 bytes are empty
    F=files(i); N=json.loads(get(i,"n_shards.json")); named=[f"audio/{l}/{p}/{l}_{p}_{k}.tar" for l,d in N.items() for p,n in d.items() for k in range(n)]; T=collections.defaultdict(list); named+=[f"transcript/{l}/{p}.tsv" for l,d in N.items() for p in d]
    for p,z in F.items():
        m=re.match(r"audio/([^/]+)/([^/]+)/.*\.tar$",p)
        if m: T[(m[1],m[2])].append(z)
    s=get(i,"release_stats.py").decode("utf-8","replace"); S=ast.literal_eval(s[s.index("{",s.index("STATS")):s.rindex("}")+1])["locales"]; have={p.split("/")[1] for p in F if p.startswith("transcript/")}; langs=dict(subsets_in_the_script=len(S),subsets_not_stored=sorted(l for l in S if l not in have or l not in N))   # the subsets of the script are the languages in release_stats.py
    silent=[f"{l}/{p}" for l,d in N.items() for p in d if F.get(f"transcript/{l}/{p}.tsv",0)>400 and not any(z>10240 for z in T[(l,p)])]; miss=[p for p in named if p not in F]
    harmless=[p for p in miss if p.endswith(".tar") and "transcript/"+"/".join(p.split("/")[1:3])+".tsv" in F and F.get("transcript/"+"/".join(p.split("/")[1:3])+".tsv",0)<=400]; return result(len(named),[p for p in miss if p not in harmless],"n_shards.json",not_stored_but_empty=len(harmless),texts_without_any_sound=silent[:8],**langs)
def yml(i): import yaml; t=yaml.load(get(i,"files.yml").decode(),Loader=getattr(yaml,"CSafeLoader",yaml.SafeLoader))["fnames"]; n=[tail(u) for v in t.values() for u in v]; F=files(i); return result(len(n),[p for p in n if p not in F],"files.yml",subsets_in_the_script=len(t),subsets_not_stored=[])   # the languages of the script are the keys of this list
def commit(i): j=json.loads(get(i,tail(re.search(r'URL\s*=\s*"([^"]+)"',script(i))[1]))); n=[tail(u) for v in j.values() for u in v]; F=files(i); return result(len(n),[p for p in n if p not in F],"paths.json")
def chunks(i): n=[f"data/{c}.tar" for c in json.loads(get(i,"lists/chunk_list.json"))]; F=files(i); return result(len(n),[p for p in n if p not in F],"lists/chunk_list.json")
def ids(i): j=json.loads(get(i,"data/id_list.json")); n=[f"data/{k}/{v}.{e}" for v in j for k,e in (("videos","npy"),("prompts","npy"),("metadata","json"))]; F=files(i); return result(len(n),[p for p in n if p not in F],"data/id_list.json",videos=len(j))
def paths(i): F=files(i); n=[tail(l) for p in F if p.endswith(".paths") for l in lines(get(i,p))]; return result(len(n),[p for p in n if p not in F],"three .paths files")
def xd(i): F=files(i); x=[re.sub(r"\.mp4$","",l.split(" ")[0]) for s in ("data/train_list.txt","data/test_list.txt") for l in lines(get(i,s))]; n=[f"data/{d}/{q}.{e}" for q in x for d,e in (("i3d_rgb","npy"),("swin_rgb","npy"),("c3d_rgb","npy"),("video","mp4"))]; return result(len(n),[p for p in n if p not in F],"train_list.txt, test_list.txt")
def pictures(i,L,key,cut=""):   # full paths; some tables start them with a folder that is not stored
    F={unicodedata.normalize("NFC",p) for p in files(i)}; n=[]
    for p in L:
        for a in json.loads(get(i,p)): v=a.get(key) or []; n+=[unicodedata.normalize("NFC",x)[len(cut):] for x in ([v] if isinstance(v,str) else v)]
    return result(len(n),[p for p in n if p not in F],", ".join(L))
def imda(i): F=files(i); p=next(p for p in F if p.endswith("directory_list.json")); j=json.loads(get(i,p)); b={q.split("/")[-1] for q in F}; n=[re.split(r"[/\\]",x)[-1] for v in j.values() for x in v]; return result(len(n),[x for x in n if x not in b],p.split("/")[-1])
def wax(i): F=files(i); S={re.sub(r"\.[a-z]+$","",p.split("/")[-1].lower()) for p in F if p.endswith((".smp",".wav"))}; n=[re.sub(r"\.[a-z]+$","",re.split(r"[\s/]",l)[-1].lower()) for p in F if p.split("/")[-1] in("alloktrainfiles","testfiles") for l in lines(get(i,p))]; return result(len(n),[x for x in n if x not in S],"alloktrainfiles, testfiles")
def spine(i): F={p.split("/")[-1] for p in files(i)}; n=[x.split("/")[-1] for x in re.findall(r"[^\s,;\[\]'\"]+\.nii\.gz",get(i,"metadata/data_split.txt").decode())]; return result(len(n),[x for x in n if x not in F],"metadata/data_split.txt")
def table(i): F=files(i); D=next(ast.literal_eval(n.value) for n in ast.parse(script(i)).body if isinstance(n,ast.Assign) and getattr(n.targets[0],"id","")=="_URLS"); n=[tail(q) for v in D.values() for p in v.values() for q in ([p] if isinstance(p,str) else p)]; return result(len(n),sorted({p for p in n if p not in F}),"table _URLS in the script")
def deep(i): F=files(i); S=ast.literal_eval(re.search(r"SUPPORTED\s*=\s*(\[.*?\])",script(i),re.S)[1]); n=[f"{e}/{k}/{v}.mp4" for e in S for k in [*range(95),*range(99,104)] for v in ("a" if e in("Pexels","Veo") else "abcd" if e=="VideoPoet" else "abcde")]; return result(len(n),[p for p in n if p not in F],"numbers in the script")
def results(i):   # the script reads the list of another dataset, which is gone; the dataset holds an older list of its own
    try: get("mteb/results","paths.json",n=4); gone=False
    except urllib.error.HTTPError as e: gone=e.code==404
    F=files(i); j=json.loads(get(i,"paths.json")); n=[tail(u) for v in j.values() for u in v]; return result(len(n),[p for p in n if p not in F],"paths.json",list_of_the_script_is_gone=gone)
def kakolog(i):   # 174,183 names: 150 random ones are requested
    P=[]
    def walk(d,c=""):
        for k,v in d.items(): (P.append(f"{c}/{k}" if c else k) if v is None else walk(v,f"{c}/{k}" if c else k))
    walk(json.loads(get(i,"dataset_structure.json"))); random.seed(4); S=random.sample(P,150)
    def there(p):
        try: get(i,p,rng="bytes=0-3"); return True
        except urllib.error.HTTPError as e: return e.code==416
        except Exception: return None
    with ThreadPoolExecutor(5) as ex: v=list(zip(S,ex.map(there,S)))
    return result(len(P),[p for p,x in v if x is False],"dataset_structure.json",random_ones_requested=len(S),answered=sum(x is not None for _,x in v))
def birdset(i):   # the data is in the branch "data"
    for k in range(20):
        try: d=json.load(urllib.request.urlopen(urllib.request.Request(f"https://huggingface.co/api/datasets/{i}/revision/data?blobs=true",headers={"User-Agent":"python"}),timeout=20)); break
        except Exception: time.sleep(1)
    F={s["rfilename"] for s in d["siblings"]}; s=script(i); N={k:ast.literal_eval(re.search(k+r"\s*=\s*(\{.*?\})",s,re.S)[1]) for k in ("train_files","test_files","test_5s_files")}; n=[]
    for k,t in (("train_files","train"),("test_files","test"),("test_5s_files","test5s")): n+=[f"{q}/{q}_{'' if q.startswith('XC') else t+'_'}shard_{j:04d}.tar.gz" for q,m in N[k].items() for j in range(1,m+1)]
    return result(len(n),[p for p in n if p not in F],'numbers in the script, branch "data"')
def subtitles(i): F=files(i); s=script(i); u=ast.literal_eval(re.search(r"_URLS\s*=\s*(.*)",s)[1]); N=ast.literal_eval(re.search(r"_N_FILES_PER_SPLIT\s*=\s*(\{.*?\n\})",s,re.S)[1]); n=[tail(u.format(Lang=l,split="",index=k)) for l in N for k in range(N[l]["train"])]; return result(len(n),[p for p in n if p not in F],"numbers in the script")
CV={i:common_voice for i in ("fsicoli/common_voice_15_0","fsicoli/common_voice_16_0","fsicoli/common_voice_17_0","fsicoli/common_voice_19_0","mteb/common_voice_21_0","fsicoli/common_voice_22_0")}
ALL={**CV,"hltcoe/megawika":yml,"bigcode/commitpack":commit,"TempoFunk/medium":chunks,"TempoFunk/small":ids,"language-and-voice-lab/althingi_asr":paths,"jherng/xd-violence":xd,"LLVM-AD/maplm_v1_5":lambda i:pictures(i,["data/train/train.json","data/val/val.json","data/test/test.json"],"images"),
 "Dangindev/viet-cultural-vqa":lambda i:pictures(i,["splits/train_data.json","splits/val_data.json","splits/test_data.json"],"image_path","data/"),"calistacxy/imda-dataset":imda,"KTH/waxholm":wax,"alexanderdann/CTSpine1K":spine,"MMInstruction/M3IT":table,"faridlab/deepaction_v1":deep,"JCorners/results":results,"KakologArchives/KakologArchives":kakolog,"DBD-research-group/BirdSet":birdset,"refine-ai/subscene":subtitles}
if __name__=="__main__":
    Q=[i for i in ALL if len(sys.argv)<2 or any(a in i for a in sys.argv[1:])]
    def go(i):
        try: return i,ALL[i](i)
        except Exception as e: return i,dict(error=type(e).__name__+": "+str(e)[:100])
    with ThreadPoolExecutor(4) as ex:
        for i,r in ex.map(go,Q):
            print(i,json.dumps(r,ensure_ascii=False)[:330])
            if "error" not in r: R=json.load(open(OUT,encoding="utf-8")) if os.path.exists(OUT) else {}; R[i]=r; json.dump(R,open(OUT,"w",encoding="utf-8"),indent=0,ensure_ascii=False)
