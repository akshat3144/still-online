# Read the names and shapes of all weights in the old files of the random 300 models. Only the headers are fetched, never the numbers, so no large download is needed. Many models are read side by side.
import json,os,sys,time,random,re,multiprocessing as mp
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); D="data/tests/"
def one(a):
    i,names,stop=a; p=D+"weight_lists/"+i.replace("/","__")+".json"
    if os.path.exists(p) or time.time()>stop: return None
    import reopen_model as RM; t=time.time()
    try: W,R=RM.list_weights(i,names); json.dump(dict(id=i,files=names,weights=[(n,list(s)) for n,s,_ in W],mb_read=round(sum(f.fetched for f in R)/1e6,1),seconds=round(time.time()-t)),open(p,"w",encoding="utf-8")); return i,len(W),round(time.time()-t)
    except Exception as e: json.dump(dict(id=i,error=type(e).__name__+": "+str(e)[:160]),open(p+".error","w",encoding="utf-8")); return i,"error",str(e)[:80]
if __name__=="__main__":
    P=[json.load(open(D+f"test300_{p}.json",encoding="utf-8")) for p in(0,1,2)]; T=[P[k%3][k//3] for k in range(300) if k//3<len(P[k%3])]; Q=[]; stop=time.time()+float(sys.argv[2])
    for r in T: F=r["old_files"]; h=[p for p in F if p.endswith(".h5") and "/" not in p]; Q.append((r["id"],h or [p for p in F if "/" not in p],stop))
    if len(sys.argv)>3: Q=Q[::-1]   # a second group may start from the other end
    with mp.Pool(int(sys.argv[1])) as pool:
        for k,x in enumerate(pool.imap_unordered(one,Q,chunksize=1)):
            if x and k%15==0: print(k,x,flush=True)
    print("lists",len([f for f in os.listdir(D+"weight_lists") if f.endswith(".json")]))
