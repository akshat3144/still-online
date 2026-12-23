# Do text or tables name the pictures and sounds? Direct checks for datasets where the general test looked at too small a piece of a large table.
import sys,json,gzip,re,io,os,zipfile,tarfile; sys.path.insert(0,"scripts/hf-datasets"); sys.argv=["all_parts.py"]; import all_parts as A
L=json.load(gzip.open(A.U+"own_lists.json.gz","rt",encoding="utf-8")); out=A.U+"link_checks.json"; O=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else {}
def names(i,p,s,n=60):
    f=A.Web(i,p,s)
    if p.endswith(".zip"): return [x.filename for x in zipfile.ZipFile(f).infolist() if not x.is_dir()][:4000]
    out=[]
    for m in tarfile.open(fileobj=f,mode="r:"):
        if m.isfile(): out.append(m.name)
        if len(out)>=n: break
    return out
stem=lambda n:re.sub(r"\.[a-z0-9]{2,5}$","",os.path.basename(n),flags=re.I)
def share(N,t): S=sorted({stem(n) for n in N if A.kind(n) in A.MEDIA})[:500]; return round(sum(x in t for x in S)/max(1,len(S)),3),len(S)
def read(i,p,s,mx=90<<20): b=A.Web(i,p,s).read(min(s,mx)); return b.decode("utf-8","replace")
for i in [x for x in L if "common_voice" in x]:
    if i in O: continue
    F=dict(L[i]["files"]); C=sorted((s,p) for p,s in F.items() if re.search(r"audio/[^/]+/(dev|test)/.*\.tar$",p) and 2e5<s<2e7); r=[]
    for s,p in C[len(C)//3:][:3]:
        lang,sp=p.split("/")[1:3]; T=[q for q in F if re.search(rf"transcripts?/{re.escape(lang)}/{sp}\.tsv$",q)]
        if T: r.append((p,*A.again(lambda:share(names(i,p,s),read(i,T[0],F[T[0]])))))
    O[i]=r; print(i,r,flush=True); json.dump(O,open(out,"w",encoding="utf-8"),indent=0)
for i,p,q in (("osv5m/osv5m","images/test/04.zip","test.csv"),("St4n/my_datasets","audio.zip","text.zip"),("artpods56/EcclesialSchematisms","images/images_part14.tar",None)):
    if i in O or i not in L: continue
    F=dict(L[i]["files"])
    if q is None: q=next(x for x in F if A.kind(x) in ("table","text") and not A.NOT.search(x))
    N=A.again(lambda:names(i,p,F[p]))
    if q.endswith(".zip"): z=zipfile.ZipFile(A.Web(i,q,F[q])); t=" ".join(z.read(x).decode("utf-8","replace") for x in z.namelist())
    elif q.endswith(".parquet"):
        import pyarrow.parquet as pq; x=pq.ParquetFile(A.Web(i,q,F[q])); c=[n for n in x.schema_arrow.names if "string" in str(x.schema_arrow.field(n).type)]; t=str(x.read(columns=c).to_pylist())
    else: t=read(i,q,F[q])
    O[i]=[(p,q,*share(N,t),N[:2],t[:160])]; print(i,O[i],flush=True); json.dump(O,open(out,"w",encoding="utf-8"),indent=0)
