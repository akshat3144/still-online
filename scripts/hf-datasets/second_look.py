# Second look at the groups of files that did not pass in all_parts.py, by fixed rules: (1) if the file drawn was empty or unreadable, up to four other files of the same group are tried; (2) three more standard formats are read: NumPy arrays without
# Python objects, NIfTI images and FASTA text; (3) archives inside archives are opened one level down; (4) datasets that had run out of time get the remaining groups. No code from a dataset is run. Usage: second_look.py <part> <of> <seconds> ["name ..."]
import sys,glob,threading; ARG=sys.argv[:]; sys.argv=["second_look.py","second"+(ARG[1] if len(ARG)>1 else "")]; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from all_parts import *
import struct,zlib,numpy as np
def fmt(i,p,s,b=None):   # the three formats, from the start of the file (b: bytes of a file inside an archive)
    q=p.lower(); f=Web(i,p,s) if b is None else io.BytesIO(b)
    if q.endswith(".npy"):
        v=np.lib.format.read_magic(f); sh,_,d=(np.lib.format.read_array_header_1_0 if v==(1,0) else np.lib.format.read_array_header_2_0)(f)
        if d.hasobject: return False,"numpy with Python objects"
        a=np.frombuffer(f.read(min(400000,max(d.itemsize,int(np.prod(sh))*d.itemsize))//d.itemsize*d.itemsize),dtype=d); return a.size>0,f"numpy {sh} {d}"
    if q.endswith((".nii",".nii.gz")):
        h=f.read(200000); h=zlib.decompressobj(31).decompress(h)[:352] if q.endswith(".gz") else h[:352]; return h[344:347] in(b"n+1",b"ni1"),f"nifti {struct.unpack('<8h',h[40:56])[1:4]}"
    if q.endswith((".fa",".fasta",".fna",".faa",".fa.gz",".fasta.gz")):
        h=f.read(60000); h=zlib.decompressobj(31).decompress(h) if q.endswith(".gz") else h; t=h.decode("utf-8","replace"); return t.startswith(">") and len(re.sub(r"(?m)^>.*$","",t).strip())>5,"fasta"
    return None,"format needs its own software"
def archive(i,p,s,k):   # one level down: tar.gz, tar or zip members of an archive
    out={}; f=Web(i,p,s)
    if k=="zip":
        z=zipfile.ZipFile(f)
        for x in [x for x in z.infolist() if kind(x.filename) in("tar.gz","tar","zip") and "__MACOSX" not in x.filename][:3]:
            t=tarfile.open(fileobj=z.open(x),mode="r|*"); D=[]
            for m in t:
                if m.isfile() and m.size and not NOT.search(m.name): D.append((m.name,t.extractfile(m).read(1<<20)))
                if len(D)>=6: break
            r=inside([(n,len(b)) for n,b in D],dict(D).get,p); out[x.filename]={a:b["ok"] for a,b in r.items()}
    else:
        t=tarfile.open(fileobj=f,mode="r:") if k=="tar" else tarfile.open(fileobj=Short(f,60<<20),mode="r|*")
        for m in t:
            if not m.isfile() or kind(m.name) not in("tar.gz","tar","zip"): continue
            g=t.extractfile(m); u=tarfile.open(fileobj=Short(g,30<<20),mode="r|*") if kind(m.name)!="zip" else None; D=[]
            if u is not None:
                for y in u:
                    if y.isfile() and y.size and not NOT.search(y.name): D.append((y.name,u.extractfile(y).read(1<<20)))
                    if len(D)>=4: break
            r=inside([(n,len(b)) for n,b in D],dict(D).get,p); out[m.name]={a:b["ok"] for a,b in r.items()}; break
    return out
def dataset(i,F,R):
    rnd=random.Random(i+"2"); A=[(p,s) for p,s in F if s>0 and not NOT.search(p)]; o=dict(id=i,parts=[]); G=collections.defaultdict(list); tot=sum(s for _,s in A) or 1
    for p,s in A: G[(os.path.dirname(p),kind(p))].append((p,s))
    if len(G)>40:
        N=collections.defaultdict(list); [N[(re.sub(r"\d+","#",d),k)].extend(v) for (d,k),v in G.items()]; G=N
    if len(G)>60:
        N=collections.defaultdict(list); [N[("/".join(d.split("/")[:2]),k)].extend(v) for (d,k),v in G.items()]; G=N
    of={p:g for g,v in G.items() for p,_ in v}; done={of.get(p["file"]) for p in R.get("parts",[])}; todo=[of[p["file"]] for p in R.get("parts",[]) if p["ok"] is not True and p["file"] in of]
    if R.get("stopped") or not R.get("parts"): rest=[g for g in G if g not in done]; rnd.shuffle(rest); todo+=rest[:max(0,30-len(done))]
    for g in todo:
        v=G[g]; k=g[1]; big=[x for x in v if x[1]>=1500] or v; cand=rnd.sample(big,min(4,len(big))); e=dict(folder=g[0],type=k,n=len(v),share=round(sum(s for _,s in v)/tot,6),empty=sum(s<1500 for _,s in v),ok=False); o["parts"].append(e)
        for p,s in cand:
            try:
                if k=="other": ok,how=fmt(i,p,s); d=dict(ok=ok,how=how)
                else:
                    names=[]; d=part(i,k,p,s,names)
                    if d["ok"] is not True and k in("zip","tar","tar.gz"): a=archive(i,p,s,k); d=dict(ok=bool(a) and all(all(x is not False for x in z.values()) and any(z.values()) for z in a.values()),inside=str(a)[:300])
            except Exception as x: d=dict(ok=False,error=clean(x))
            e.update(file=p,size=s,**d)
            if d["ok"] is not False: break
    return o
if __name__=="__main__":
    part_,of_,sec=int(ARG[1]),int(ARG[2]),float(ARG[3]); L=json.load(gzip.open(U+"own_lists.json.gz","rt",encoding="utf-8")); V=json.load(open(U+"levels.json",encoding="utf-8")); PP={}
    for f in sorted(glob.glob(U+"all_parts_[0-9].json"))+sorted(glob.glob(U+"all_parts_redo_[0-9].json")): PP.update({r["id"]:r for r in json.load(open(f,encoding="utf-8")) if r.get("parts")})
    out=U+f"second_look_{part_}.json"; R={r["id"]:r for r in (json.load(open(out,encoding="utf-8")) if os.path.exists(out) else [])}; stop=time.time()+sec
    Q=ARG[4].split() if len(ARG)>4 else [i for i in sorted(L) if V[i]["copy"]!="all" and V[i]["fix"]!="all" and L[i]["files"] and (i not in PP or PP[i].get("stopped") or any(p["ok"] is not True for p in PP[i]["parts"]))]
    print(len(Q),"datasets")
    for i in Q[part_%of_::of_]:
        if (i in R and "error" not in R[i] and len(ARG)<5) or time.time()>stop: continue
        o={}; t0=time.time()
        def go():
            try: o.update(dataset(i,L[i]["files"],PP.get(i,{})))
            except Exception as e: o.update(id=i,error=clean(e))
        t=threading.Thread(target=go,daemon=True); t.start(); t.join(900); r=json.loads(json.dumps(o)) if o.get("id") else dict(id=i,error="slow"); r["finished"]=not t.is_alive(); r["seconds"]=round(time.time()-t0); R[i]=r; json.dump(list(R.values()),open(out,"w",encoding="utf-8"),indent=0,ensure_ascii=False)
        print(i,"| still not ok:",[(p["type"],p["n"],p["share"],(p.get("how") or p.get("error") or p.get("inside") or "")[:40]) for p in r.get("parts",[]) if p["ok"] is not True][:3],"| ok",sum(p["ok"] is True for p in r.get("parts",[])),"of",len(r.get("parts",[])),r.get("error",""),r["seconds"],"s")
    os._exit(0)
