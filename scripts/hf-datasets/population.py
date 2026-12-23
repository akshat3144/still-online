# How many script-dependent datasets are there beyond the popular ones? List datasets from oldest to newest, then check a random sample of the untagged ones.
import json,random,time,collections,math,concurrent.futures as cf; from hfget import *; from headcheck import script
u="https://huggingface.co/api/datasets?sort=createdAt&direction=1&limit=1000&expand=createdAt&expand=downloads&expand=tags"; L=[]; t=time.time(); end="2025-07-09"
while u and time.time()-t<420:
    r=get(u,raw=True)
    if r is None or not r.ok: print("listing stopped",r and r.status_code); break
    d=r.json(); L+=[(x["id"],x["createdAt"][:10],any(a.startswith("library:") for a in x.get("tags",[])),x.get("downloads",0),sum(a.startswith("language:") for a in x.get("tags",[]))) for x in d]; u=r.links.get("next",{}).get("url")
    if not d or L[-1][1]>=end: break
L=[x for x in L if x[1]<end]; json.dump(L,open("population.json","w")); print("listed",len(L),"datasets created",L[0][1],"to",L[-1][1],"in",round(time.time()-t),"s | untagged by year",dict(sorted(collections.Counter(x[1][:4] for x in L if not x[2]).items())),"| all by year",dict(sorted(collections.Counter(x[1][:4] for x in L).items())))
random.seed(17); tot=0; var=0; res={}
for y in sorted({x[1][:4] for x in L}):
    p=[x for x in L if x[1][:4]==y and not x[2]]; s=random.sample(p,min(len(p),650))
    with cf.ThreadPoolExecutor(10) as ex: z=list(ex.map(lambda x:script(x[0]),s))
    k=sum(v=="script" for v in z); n=sum(v in("script","none") for v in z); q=k/max(1,n); tot+=len(p)*q; var+=len(p)**2*q*(1-q)/max(1,n); res[y]=(len(p),n,k); print(f"  {y}: untagged {len(p)}, checked {n}, script-based {k} = {100*q:.1f}% -> about {len(p)*q:.0f} | other answers",dict(collections.Counter(v for v in z if v not in("script","none"))))
json.dump(res,open("population_result.json","w")); print(f"estimated script-dependent datasets created before 9 July 2025: {tot:.0f} (95% range about {tot-1.96*var**.5:.0f} to {tot+1.96*var**.5:.0f})"); print("DONE",round(time.time()-t),"s")
