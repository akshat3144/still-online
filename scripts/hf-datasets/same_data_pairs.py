# Last pass of same_data.py: datasets for which the matching pair of files was chosen by hand (own file, file of the backup copy). Reads the start of the own file and the text columns of the copy, then looks up up to 100 rows.
import os,sys,json,io,zlib,csv,re,ast,collections,concurrent.futures as cf; import requests,pyarrow.parquet as pq; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); csv.field_size_limit(10**9); D="data/tests/"
P=[("silver/lccc","lccc_base_test.jsonl.gz","base/test/0000.parquet"),("BlackSamorez/2ch_b_dialogues","dialogues.jsonl","dialogues/train/0000.parquet"),("wmt/wikititles","data/v3/wikititles-v3.bn-hi.tsv.gz","bn-hi/train/0000.parquet"),("dcassine/trevor","data/en/asr_test.tsv","en/test/0000.parquet"),("flax-sentence-embeddings/stackexchange_title_best_voted_answer_jsonl","3dprinting.stackexchange.com.jsonl.gz","3dprinting/train/0000.parquet"),("codeparrot/apps","train.jsonl","all/train/0000.parquet"),("nlphuji/flickr30k","flickr_annotations_30k.csv","TEST/test/0000.parquet"),("sagot/lefff_morpho","lefff_morpho-3.5.json","default/test/0000.parquet"),("RAR-b/winogrande","qrels/test.tsv","default/test/0000.parquet"),("nglaura/pubmedlay-summarization","test.txt","pubmed_lay/pubmedlay-summarization-test-00000-of-00003.parquet"),("monster-monash/Pedestrian","Pedestrian_X.csv","default/test/0000.parquet"),("oooriii/solr_fine_tunning_ca","dataset_20230724.tsv.gz","default/train/0000.parquet"),("qanastek/ELRC-Medical-V2","csv/en-cs.csv","en-cs/train/0000.parquet"),("Divyanshu/IE_SemParse","","IE-ATIS_bn/test/0000.parquet"),("vesteinn/swe-nerc","swe_nerc_v1.tsv","swe-nerc/train/0000.parquet"),("research-backup/qa_squadshifts_synthetic_random","seed_0/bart-base-squad.end2end.amazon/validation.jsonl","bart-base-squad.end2end.amazon.seed_0/validation/0000.parquet")]
def get(u,rng=None):
    for k in range(6):
        try:
            r=requests.get(u,timeout=30,headers={"User-Agent":"research-pilot",**({"Range":f"bytes=0-{rng}"} if rng else {})})
            if r.ok: return r.content
        except Exception: pass
    raise IOError("no answer")
class Rem(io.RawIOBase):
    def __init__(s,u):
        for k in range(8):
            try: r=requests.get(u,headers={"Range":"bytes=0-0"},timeout=30); r.headers["Content-Range"]; break
            except Exception:
                if k==7: raise
        s.url=r.url; s.n=int(r.headers["Content-Range"].split("/")[1]); s.p=0; s.got=0
    def readable(s): return True
    def seekable(s): return True
    def tell(s): return s.p
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o; return s.p
    def read(s,k=-1):
        k=s.n-s.p if k is None or k<0 else min(k,s.n-s.p)
        if k<=0: return b""
        d=b""
        for _ in range(8):
            try:
                r=requests.get(s.url,headers={"Range":f"bytes={s.p}-{s.p+k-1}"},timeout=60); d=r.content
                if r.status_code in(200,206) and len(d)==k: s.p+=k; s.got+=k; return d
            except Exception: pass
        raise IOError("read")
    def readinto(s,b): d=s.read(len(b)); b[:len(d)]=d; return len(d)
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"same_data.py"),encoding="utf-8").read(); exec(src[src.index("norm=lambda v"):src.index("tok=lambda p")])
def one(a):
    i,own,copy=a; o=dict(id=i,file=own,copy=copy)
    try:
        if not own:
            F=[x["path"] for x in json.loads(get(f"https://huggingface.co/api/datasets/{i}/tree/main?recursive=true")) if x.get("type")=="file"]; own=next(f for f in F if re.search(r"(?i)atis.*(/|_)bn[./_]",f)); o["file"]=own
        x=get(f"https://huggingface.co/datasets/{i}/resolve/main/{own}",4000000)
        if own.endswith(".gz"): x=zlib.decompressobj(31).decompress(x,12000000)
        t=x.decode("utf-8","replace"); L=t.split("\n")[:400]
        if ".json" in own:
            R=[]
            for l in L:
                try: R.append(json.loads(l))
                except Exception: pass
            if not R:   # one large list instead of lines
                d=json.JSONDecoder(); k=t.find("[")+1
                while len(R)<100:
                    while k<len(t) and t[k] in " \n\r\t,": k+=1
                    try: v,k=d.raw_decode(t,k); R.append(v)
                    except Exception: break
        elif own.endswith((".tsv",".tsv.gz")): R=[l.rstrip("\r").split("\t") for l in L if l.strip()]
        elif own.endswith(".csv"): R=list(csv.reader(io.StringIO(t)))[:200]; R=R[1:] if i!="monster-monash/Pedestrian" else R
        else: R=[l for l in L if l.strip()]
        R=[r for r in R if r][:100]; o["rows"]=len(R); ours=[set(flat2(r)) for r in R]; big=["\n".join(sorted(v,key=len,reverse=True))[:400000] for v in ours]; idx=collections.defaultdict(set)
        for n,v in enumerate(ours):
            for z in v: idx[z].add(n)
        f=pq.ParquetFile(io.BufferedReader(Rem(f"https://huggingface.co/datasets/{i}/resolve/refs%2Fconvert%2Fparquet/{copy}"),1<<20)); cols=[c.name for c in f.schema_arrow if not re.search(r"binary|bytes",str(c.type))]; score=[0]*len(R); seen=0
        for b in f.iter_batches(batch_size=3000,columns=cols):
            for r in b.to_pylist():
                seen+=1; w=flat2(r); hit=collections.Counter(n for z in set(w) if len(idx.get(z,()))<=30 for n in idx.get(z,()))
                for n,_ in hit.most_common(6):
                    if score[n]<.999: score[n]=max(score[n],sum(z in ours[n] or (len(z)>=4 and z in big[n]) for z in w)/max(1,len(w)))
            if seen>=120000 or sum(q>=.95 for q in score)>=.98*len(score): break
        g=[q for q in score if q>=.4]; o.update(columns=cols[:12],rows_found=round(len(g)/len(R),3),values_covered=round(sum(g)/max(1,len(g)),3),compared_with=seen,example_own=str(R[0])[:200],example_copy=str(r)[:200])
    except Exception as e: o["error"]=type(e).__name__+": "+str(e)[:120]
    return o
if __name__=="__main__":
    old={o["id"]:o for o in (json.load(open(D+"same_pairs.json",encoding="utf-8")) if os.path.exists(D+"same_pairs.json") else [])}; Q=[a for a in P if (old.get(a[0]) or {}).get("rows_found",0)<.9 and (len(sys.argv)<2 or a[0] in sys.argv[1:])]
    with cf.ThreadPoolExecutor(4) as p: O=list(p.map(one,Q))
    old.update({o["id"]:o for o in O if "error" not in o or o["id"] not in old}); json.dump(list(old.values()),open(D+"same_pairs.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
    for o in O: print(o["id"],"|",o.get("rows"),"rows, found",o.get("rows_found"),"values",o.get("values_covered"),"of",o.get("compared_with"),"|",o.get("columns"),"| own:",o.get("example_own","")[:130],"| copy:",o.get("example_copy","")[:150],o.get("error",""))
