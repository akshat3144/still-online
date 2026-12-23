# Can every part of a dataset be read from its own files? Final version, one fixed rule for all datasets. A group is all data files of one kind in one folder. From every group we open the LARGEST file; if there are more than 30 groups, the
# largest group and 29 random ones. If a file cannot be read, up to three others of the group are tried. Archives are looked into, also one level down. NumPy arrays without Python objects, NIfTI and FASTA count as standard formats.
# For pictures, sound and video the bytes are read. No code from a dataset is run. Usage: all_parts2.py <part> <of> <seconds> ["name ..."]; results: tests/parts2_<part>.json (skips what is done)
import sys,glob,threading; MINE=sys.argv[:]; sys.argv=["all_parts2.py","p2"+(MINE[1] if len(MINE)>1 else "")]; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import second_look as Z; from second_look import *
ARG=MINE
_init=Web.__init__
def _big(s,i,p,size): _init(s,i,p,size); s.B=1<<20 if size>4e6 else 1<<18   # fewer, larger requests
Web.__init__=_big
STD=(".npy",".nii",".nii.gz",".fa",".fasta",".fna",".faa",".fa.gz",".fasta.gz")
def limit(f,sec):   # run f() for at most sec seconds
    o={}
    def go():
        try: o["r"]=f()
        except Exception as e: o["r"]=dict(ok=False,error=clean(e))
    t=threading.Thread(target=go,daemon=True); t.start(); t.join(sec); return o.get("r") or dict(ok=False,error="slow")
def rest(i,p,s,k,d):   # files of unknown kind inside an archive: standard formats are read, others count against it from 1% of the bytes
    x=(d.get("inside") or {}).get("other")
    if not x: return d
    if k=="zip": z=zipfile.ZipFile(Web(i,p,s)); L=[(q.filename,q.file_size) for q in z.infolist() if not q.is_dir() and q.file_size and not NOT.search(q.filename) and "__MACOSX" not in q.filename]; read=lambda n:z.open(n).read(3<<20)
    else:
        L=[]; D={}; t=tarfile.open(fileobj=Web(i,p,s),mode="r:") if k=="tar" else tarfile.open(fileobj=Short(Web(i,p,s),40<<20),mode="r|*")
        try:
            for m in t:
                if m.isfile() and m.size and not NOT.search(m.name):
                    L.append((m.name,m.size)); e="."+m.name.split(".",1)[-1].lower() if "." in m.name else ""
                    if kind(m.name)=="other" and len(D)<3: D[m.name]=t.extractfile(m).read(3<<20)
                if len(L)>=60: break
        except (tarfile.ReadError,EOFError,AssertionError): pass
        read=D.get
    O=[(n,z_) for n,z_ in L if kind(n)=="other"]; tot=sum(z_ for _,z_ in L) or 1; std=[(n,z_) for n,z_ in O if n.lower().endswith(STD)]; unk=sum(z_ for n,z_ in O if not n.lower().endswith(STD))/tot; r=dict(unknown_share=round(unk,4))
    if std:
        n=min(std,key=lambda q:q[1])[0]; b=read(n) or b""; ok,how=fmt(i,n,len(b),b); r.update(standard=n,standard_ok=bool(ok),how=how)
        if not ok: d["ok"]=False
    if unk>=.01: d["ok"]=False
    d["others"]=r; return d
def one(i,k,p,s):
    if k=="other": ok,how=fmt(i,p,s); return dict(ok=ok,how=how)
    d=part(i,k,p,s,[])
    if k in("zip","tar","tar.gz"):
        if d["ok"] is not True:
            a=archive(i,p,s,k)
            if a: d=dict(ok=all(all(x is not False for x in z.values()) and any(z.values()) for z in a.values()),nested=str(a)[:300]); return d
        d=rest(i,p,s,k,d)
    return d
def dataset2(i,F):
    rnd=random.Random(i+"p2"); A=[(p,s) for p,s in F if s>0 and not NOT.search(p)]; G=collections.defaultdict(list); tot=sum(s for _,s in A) or 1
    for p,s in A: G[(os.path.dirname(p),kind(p))].append((p,s))
    w=lambda g:sum(s for _,s in G[g]); ks=sorted(G,key=lambda g:(-w(g),g)); pick=ks if len(ks)<=30 else ks[:1]+rnd.sample(ks[1:],29); o=dict(id=i,files=len(A),groups=len(G),tested=len(pick),parts=[]); t0=time.time()
    for g in pick:
        v=sorted(G[g],key=lambda x:(-x[1],x[0])); e=dict(folder=g[0],type=g[1],n=len(v),share=round(w(g)/tot,6)); cand=v[:1]+[v[len(v)//2]]*(len(v)>2)+v[1:2]+v[-1:]*(len(v)>3); seen=set()
        for p,s in cand:
            if p in seen: continue
            seen.add(p); d=limit(lambda:one(i,g[1],p,s),LIMIT); e.update(file=p,size=s,tries=len(seen),**{k:x for k,x in d.items() if k!="columns"},columns=[str(c)[:60] for c in (d.get("columns") or [])][:12])
            if d["ok"] is not False or d.get("error")!="slow" and g[1]=="other": break
        o["parts"].append(e)
        if time.time()-t0>1500: o["stopped"]=True; break
    return o
LIMIT=240
if __name__=="__main__":
    LIMIT=float(ARG[5]) if len(ARG)>5 else 240
    a,b,sec=int(ARG[1]),int(ARG[2]),float(ARG[3]); L=json.load(gzip.open(U+"own_lists.json.gz","rt",encoding="utf-8")); V=json.load(open(U+"levels.json",encoding="utf-8")); out=U+f"parts2_{a}.json"; R={r["id"]:r for r in (json.load(open(out,encoding="utf-8")) if os.path.exists(out) else [])}; stop=time.time()+sec
    done={r["id"] for f in glob.glob(U+"parts2_*.json") for r in json.load(open(f,encoding="utf-8")) if "error" not in r}
    Q=ARG[4].split() if len(ARG)>4 else sorted((i for i in L if V[i]["copy"]!="all" and V[i]["fix"]!="all" and any(s>0 and not NOT.search(p) for p,s in L[i]["files"])),key=lambda i:(len({(os.path.dirname(p),kind(p)) for p,s in L[i]["files"]})>30,i))
    for i in Q[a%b::b]:
        if (i in done and len(ARG)<5) or time.time()>stop: continue
        t0=time.time()
        try: r=dataset2(i,L[i]["files"])
        except Exception as e: r=dict(id=i,error=clean(e))
        r["seconds"]=round(time.time()-t0); R[i]=r; json.dump(list(R.values()),open(out,"w",encoding="utf-8"),indent=0,ensure_ascii=False); P_=r.get("parts",[])
        print(i,"|",r.get("groups"),"groups, tested",len(P_),"ok",sum(p["ok"] is True for p in P_),"| not ok:",[(p["type"],os.path.basename(p["file"])[-26:],p["share"],(p.get("error") or p.get("how") or str(p.get("others") or ""))[:40]) for p in P_ if p["ok"] is not True][:3],r.get("error",""),r["seconds"],"s")
    os._exit(0)
