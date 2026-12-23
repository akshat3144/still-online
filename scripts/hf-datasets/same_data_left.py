# Second, more careful pass of same_data.py for datasets that were too large or unclear. Large files are read from their start only; from the backup copy only the columns without pictures or sound are read, block by block.
import json,os,re,sys,tempfile,time,collections; part,of,stop=int(sys.argv[1]),int(sys.argv[2]),time.time()+float(sys.argv[3]); only=sys.argv[4:]
os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","left"+str(part)),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1")
import ast,datasets,logging,pyarrow.parquet as pq,requests; from itertools import islice; from huggingface_hub import HfFileSystem; datasets.disable_progress_bars(); logging.disable(logging.CRITICAL); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); D="data/tests/"
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"same_data.py"),encoding="utf-8").read(); a=src.index("SKIP=re.compile"); b=src.index("pop=[r["); exec(src[a:b])   # the same helper functions as in the first pass
BADR={"own file could not be read","files too large to compare","not found in the parts compared","partly"}; Q=only or [r["id"] for p in(0,1,2) for r in json.load(open(D+f"same2_{p}.json",encoding="utf-8")) if r["outcome"] in BADR]; Q=[i for i in (only or Q)][part::of]; out=D+f"same_left_{os.environ.get('TAG',part)}.json"; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R}
fs=HfFileSystem(token=False)
def copy_rows(i,q,budget):
    """Rows of one backup file, without binary columns, until the time budget is used."""
    t=time.time()
    for k in range(4):
        try:
            f=pq.ParquetFile(fs.open(f"datasets/{i}@refs%2Fconvert%2Fparquet/{q}",block_size=2**20)); cols=[c.name for c in f.schema_arrow if not re.search(r"binary|bytes",str(c.type))]
            for b in f.iter_batches(batch_size=2000,columns=cols):
                yield from b.to_pylist()
                if time.time()-t>budget: return
            return
        except Exception as e:
            if re.search(NET,str(e)) and k<3: time.sleep(3*(k+1)); continue
            raise
for i in Q:
    if i in done or time.time()>stop: continue
    o=dict(id=i); t0=time.time()
    try:
        F=[(s,p) for s,p in api(i,"main") if s>200 and not SKIP.search(p)]; G=[(s,p,k) for s,p in F for k,c in K if re.search(c,p,re.I)]; c=collections.Counter(); [c.update({k:s}) for s,p,k in G]; kind=c.most_common(1)[0][0]; g=sorted((s,p) for s,p,k in G if k==kind); P=[(s,p) for s,p in api(i,"refs%2Fconvert%2Fparquet") if p.endswith(".parquet")]; o.update(type=kind,own_files=len(g),copy_files=len(P)); best=None
        for s,p in list(dict.fromkeys([g[len(g)//2],g[-1],g[0]])):
            a,err=rows(kind,f"hf://datasets/{i}/"+re.sub(r"([\[\*\?])",r"[\1]",p),100,**({"delimiter":"\t"} if ".tsv" in p.lower() else {}))
            if not a: o["error"]=err or "no rows"; continue
            ours=[set(flat2(r)) for r in a]; big=["\n".join(sorted(v,key=len,reverse=True))[:300000] for v in ours]; need=collections.defaultdict(set)
            for n,v in enumerate(ours):
                for x in v:
                    if len(x)>=4: need[x].add(n)
            need={x:v for x,v in need.items() if len(v)<=max(3,len(a)//10) or len(a)<4}; score=[0]*len(a); seen=0; used=[]
            C=sorted(P,key=lambda x:(-len(tok(p)&tok(x[1])),not re.search(r"(^|[/-])0*0?\.parquet$|00000|-of-",x[1]),x[1])); t1=time.time()
            for s2,q in C[:120]:
                if time.time()-t1>float(os.environ.get('READ','60')) or time.time()>stop: break
                used.append(q)
                for r in copy_rows(i,q,25):
                    seen+=1; w=flat2(r); hit=collections.Counter(n for x in set(w) for n in need.get(x,()))
                    for n,_ in hit.most_common(4):
                        if score[n]<.999: score[n]=max(score[n],sum(x in ours[n] or (len(x)>=4 and x in big[n]) for x in w)/max(1,len(w)))
                if sum(x>=.95 for x in score)>=.98*len(a): break
            f=sum(x>=.4 for x in score)/len(a); v=sum(x for x in score if x>=.4)/max(1,sum(x>=.4 for x in score)); r=dict(file=p,mb=round(s/1e6,1),rows=len(a),rows_found=round(f,3),values_covered=round(v,3),compared_with=seen,copy_files_read=len(used),examples=used[:2])
            if best is None or f*v>best[0]: best=(f*v,r)
            if f>=.98 and v>=.95: break
        if best: o.update(best[1])
    except Exception as e: o["error"]=type(e).__name__+": "+" ".join(str(e).split())[:200]
    o["s"]=round(time.time()-t0); R.append(o); json.dump(R,open(out,"w",encoding="utf-8")); print(json.dumps(o,ensure_ascii=False)[:420])
