# Rescued datasets (opened from their own files) that also have a PARTIAL converted copy, which the Hub once made with the script: do up to 100 rows of an own file appear in that copy with the same content? The matching files were paired by name. Two datasets of pictures are left out.
import json,os,re,sys,tempfile,time,collections,ast; part,of,stop=int(sys.argv[1]),int(sys.argv[2]),time.time()+float(sys.argv[3])
os.environ.update(HF_HOME=os.path.join(tempfile.gettempdir(),"hf_test_cache","partial"+str(part)),HF_HUB_DISABLE_TELEMETRY="1",HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",HF_HUB_DISABLE_SYMLINKS_WARNING="1"); import datasets,logging; from itertools import islice; datasets.disable_progress_bars(); logging.disable(logging.CRITICAL); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
P=[("NTU-NLP-sg/xCodeEval","json","apr/test/C#.jsonl","apr/partial-test/0000.parquet"),("bigscience/xP3","json","ca/merged_ca.jsonl","ca/train/0000.parquet"),("hltcoe/megawika","json","data/af/af-00000-of-00005.jsonl","af/af/0000.parquet"),("miracl/miracl-corpus","json","miracl-corpus-v1.0-bn/docs-0.jsonl.gz","bn/train/0000.parquet"),("codeparrot/github-code-clean","parquet","data/train-00000-of-00880.parquet","all-all/partial-train/0000.parquet"),("bigscience/xP3all","json","ak/merged_ak.jsonl","ak/train/0000.parquet"),("bigscience/xP3mt","json","ak/merged_ak.jsonl","ak/train/0000.parquet"),("allenai/peS2o","json","data/v1/train-00000-of-00020.json.gz","v1/partial-train/0000.parquet"),("codeparrot/github-code","parquet","data/train-00000-of-01126.parquet","all-all/partial-train/0000.parquet"),("bigcode/commitpack","json","data/abap/abap-0001.jsonl","abap/train/0000.parquet"),("facebook/wiki_dpr","parquet","data/psgs_w100/no_embeddings/train-00000-of-00028.parquet","psgs_w100.nq.no_index.no_embeddings/partial-train/0000.parquet"),("MMInstruction/M3IT","json","data/captioning/coco-cn/test.jsonl","coco-cn/test/0000.parquet"),("joelniklaus/Multi_Legal_Pile","json","data/bg/legislation/bulgaria_marcell.jsonl.xz","bg_legislation/partial-train/0000.parquet"),("eloukas/edgar-corpus","json","1993/test.jsonl","year_1993/test/0000.parquet"),("joelniklaus/MultiLegalPile_Wikipedia_Filtered","json","data/bg_caselaw_validation_0.jsonl.xz","bg_caselaw/validation/0000.parquet"),("c3po-ai/edgar-corpus","json","1993/test.jsonl","year_1993/test/0000.parquet"),("joelniklaus/MultiLegalPileWikipediaFiltered","json","data/bg_caselaw_validation.0.jsonl.xz","bg_caselaw/validation/0000.parquet"),("Babelscape/SREDFM","json","data/dev.el.jsonl","el/validation/0000.parquet"),("hoskinson-center/proof-pile","json","dev/proofpile_dev.jsonl.gz","default/partial-validation/0000.parquet")]
NET=r"(?i)connect|reset|timed|429|closed|50[234]|too many"; norm=lambda v:re.sub(r"\s+"," ",str(v)).strip()
def flat(v,d=0):
    if isinstance(v,dict): return [y for x in v.values() for y in flat(x,d)]
    if isinstance(v,(list,tuple)): return [y for x in v for y in flat(x,d)]
    if v is None or isinstance(v,bytes): return []
    t=norm(v)
    if d<2 and isinstance(v,str) and t[:1] in "[{" and t[-1:] in "]}":
        for f in (json.loads,ast.literal_eval):
            try: return flat(f(v),d+1)
            except Exception: pass
    return [t] if t else []
def stream(kind,url):
    d=datasets.load_dataset(kind,data_files=url,split="train",streaming=True)
    try: d=d.decode(False)
    except Exception: pass
    return d
def plain(url):
    import requests,urllib.parse
    m=re.match(r"hf://datasets/([^/]+/[^/]+)/(.+)$",url)
    for k in range(7):
        try:
            with requests.get(f"https://huggingface.co/datasets/{m[1]}/resolve/main/{urllib.parse.quote(m[2])}",stream=True,timeout=60) as r:
                r.raise_for_status(); return [json.loads(l) for l in islice((l for l in r.iter_lines(chunk_size=1<<16) if l.strip()),100)]
        except Exception as e:
            if re.search(NET,str(e)) and k<6: time.sleep(2*(k+1)); continue
            raise
def own(kind,url):
    for k in range(7):
        try: return list(islice(stream(kind,url),100))
        except Exception as e:
            if re.search(NET,str(e)) and k<6: time.sleep(75 if '429' in str(e) else 2*(k+1)); continue
            if "CAPACITY" in str(e): return plain(url)
            raise
out=f"data/tests/same_partial_{part}.json"; R=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else []; done={r["id"] for r in R if "own_values_in_copy" in r}; R=[r for r in R if r["id"] in done]
for i,kind,a,b in P[part::of]:
    if i in done or time.time()>stop: continue
    o=dict(id=i,own=a,copy=b)
    try:
        A=own(kind,f"hf://datasets/{i}/{a}"); ours=[flat(r) for r in A]; S=[set(v) for v in ours]; big=["\n".join(sorted(v,key=len,reverse=True))[:300000] for v in ours]; idx=collections.defaultdict(set)
        for n,v in enumerate(S):
            for x in v: idx[x].add(n)
        sc=[0]*len(A); back=[0]*len(A); seen=0; t0=time.time(); cols=None
        for k in range(6):
            try:
                for r in islice(stream("parquet",f"hf://datasets/{i}@refs%2Fconvert%2Fparquet/{b}"),seen,None):
                    seen+=1; cols=cols or list(r); w=flat(r); hit=collections.Counter(n for z in set(w) if 0<len(idx.get(z,()))<=30 for n in idx[z])
                    for n,_ in hit.most_common(5):
                        if max(sc[n],back[n])<.999:
                            ws=set(w); wb=None; sc[n]=max(sc[n],sum(z in S[n] or (len(z)>=4 and z in big[n]) for z in w)/max(1,len(w))); back[n]=max(back[n],sum(z in ws for z in S[n])/max(1,len(S[n])))
                    if all(max(x,b_)>=.95 for x,b_ in zip(sc,back)) or seen>=60000 or time.time()-t0>170: break
                break
            except Exception as e:
                if re.search(NET,str(e)) and k<5: time.sleep(75 if '429' in str(e) else 2*(k+1)); continue
                raise
        g=[k_ for k_ in range(len(A)) if max(sc[k_],back[k_])>=.4]; o.update(rows=len(A),rows_found=round(len(g)/max(1,len(A)),3),values_covered=round(sum(sc[k_] for k_ in g)/max(1,len(g)),3),own_values_in_copy=round(sum(back[k_] for k_ in g)/max(1,len(g)),3),rows_equal=sum(x>=.999 for x in sc),rows_all_own_values=sum(x>=.999 for x in back),compared_with=seen,own_columns=list(A[0])[:12] if A else [],copy_columns=(cols or [])[:12])
    except Exception as e: o["error"]=type(e).__name__+": "+" ".join(str(e).split())[:160]
    R.append(o); json.dump(R,open(out,"w",encoding="utf-8"),indent=0); print(i,"|",o.get("rows"),"rows, found",o.get("rows_found"),"values",o.get("values_covered"),"own values in copy",o.get("own_values_in_copy"),"equal",o.get("rows_equal"),"of",o.get("compared_with"),"|",o.get("error",""))
