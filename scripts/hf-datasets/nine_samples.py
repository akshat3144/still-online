# For the check by a person: a few lines from a dataset's own file next to rows of the converted copy, for the nine comparisons that the rule could not settle.
import json,re,requests,time,io,sys,urllib.parse,warnings; warnings.filterwarnings("ignore"); import pyarrow.parquet as pq; sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
Q=[("PlanTL-GOB-ES/sts-es","hashed_dataset/hashed_test.tsv","STS/test/0000.parquet","rows"),("JeremyAlain/123_test","data/1/file_19.jsonl","data_1/train/0000.parquet","lines"),("ghadeermobasher/BC5CDR-Chemical-Disease","Merged.tsv","BC5CDR-Disease/bc5_cdr-chemical-disease-train.parquet","match"),("vesteinn/swe-nerc","swe_nerc_v1.tsv","swe-nerc/train/0000.parquet","lines"),("vesteinn/sosialurin-faroese-ner","sosialurin.faroese.ner.train.txt","sosialurin-faroese-ner/train/0000.parquet","lines"),("adalbertojunior/punctuation-ptbr-light","test.txt","punctuation-ptbr-light/test/0000.parquet","lines"),("dcassine/trevor","data/en/asr_test.tsv","en/test/0000.parquet","rows"),("ErickP/wiki","train.tsv","default/train/0000.parquet","rows"),("mstz/diamonds","diamonds.csv","cut/train/0000.parquet","rows")]
def get(i,p,rev="main"):
    for k in range(12):
        try:
            r=requests.get(f"https://huggingface.co/datasets/{i}/resolve/{rev}/{urllib.parse.quote(p)}",timeout=60)
            if r.ok: return r.content
            if r.status_code in (404,401,403): return None
        except requests.RequestException: pass
        time.sleep(1.5+k)
out="data/tests/nine_samples.json"; O=json.load(open(out,encoding="utf-8")) if __import__("os").path.exists(out) else {}
for i,a,b,kind in Q:
    if i in O: continue
    A,B=get(i,a),get(i,b,"refs%2Fconvert%2Fparquet")
    if not A or not B: print(i,"could not be read",bool(A),bool(B)); continue
    lines=[l for l in A.decode("utf-8","replace").splitlines()][:4000]; T=pq.read_table(io.BytesIO(B)).slice(0,20000).to_pylist(); tok=lambda s:set(re.findall(r"\w+",str(s)))
    if kind=="lines": own=lines[:16]; copy=T[:2]
    elif kind=="match": own=lines[:16]; w=tok(" ".join(l.split("\t")[0] for l in own)); copy=sorted(T,key=lambda r:-len(w&tok(r["tokens"]))/len(w))[:2]
    else:
        own=lines[:4]; copy=[]
        for l in own[1:4]: w=tok(l); copy.append(max(T,key=lambda r:len(w&tok(r))/max(1,len(tok(r)|w))))
    O[i]=dict(own_file=a,copy_file=b,own=[l[:400] for l in own],copy=[str(r)[:900] for r in copy]); json.dump(O,open(out,"w",encoding="utf-8"),indent=1,ensure_ascii=False); print("==",i); print("   own:",[l[:110] for l in own[:5]]); print("   copy:",[str(r)[:240] for r in copy[:2]])
