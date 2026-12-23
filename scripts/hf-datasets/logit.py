# Is the multilingual gap just an age or popularity effect? Logistic regression + permutation test on the top 10,000 (open-access datasets).
import json,sys,numpy as np
from sklearn.linear_model import LogisticRegression
sys.stdout.reconfigure(encoding="utf-8"); L=json.load(open("top_list.json",encoding="utf-8")); st={r["id"]:r["state"] for r in json.load(open("census.json",encoding="utf-8"))}
HI={"en","zh","es","fr","de","ja","ru","pt","it","ar","ko","nl"}; X=[];y=[];yr=[];nl=[];low=[];en=[]
for i,x in enumerate(L):
    s=st.get(x["id"]); s="none" if s is None else s
    if s not in("script","none"): continue
    g=[t[9:] for t in x["tags"] if t.startswith("language:")]
    if not g: continue
    y.append(s=="script"); yr.append(int(x["createdAt"][:4])); nl.append(len(g)); low.append(any(l not in HI for l in g)); en.append(g==["en"]); X.append(np.log10(i+1))
y,yr,nl,low,en,X=map(np.array,(y,yr,nl,low,en,X)); print("datasets with a language tag:",len(y),"| affected",y.sum()); print("affected if it includes any smaller language:",f"{y[low].mean():.3f} ({y[low].sum()}/{low.sum()})","| otherwise",f"{y[~low].mean():.3f} ({y[~low].sum()}/{(~low).sum()})")
D=np.column_stack([low,nl>=10,X]+[(yr==k) for k in (2023,2024,2025,2026)]).astype(float); m=LogisticRegression(C=1e6,max_iter=5000).fit(D,y); p=m.predict_proba(D)[:,1]; se=np.sqrt(np.diag(np.linalg.inv((D1:=np.column_stack([np.ones(len(y)),D])).T@(D1*(p*(1-p))[:,None]))))[1:]
for n,b,s in zip(("includes a smaller language","10 or more languages","log10 rank","created 2023 (vs 2022)","2024","2025","2026"),m.coef_[0],se): print(f"  {n:<30} odds ratio {np.exp(b):7.2f}  95% CI {np.exp(b-1.96*s):.2f}-{np.exp(b+1.96*s):.2f}")
print("within each creation year, 10+ languages vs English only:"); [print("  ",k,f"{y[(yr==k)&(nl>=10)].sum()}/{((yr==k)&(nl>=10)).sum()} vs {y[(yr==k)&en].sum()}/{((yr==k)&en).sum()}") for k in (2022,2023,2024,2025,2026)]
rng=np.random.default_rng(0); obs=y[nl>=10].mean()-y[en].mean(); c=0
for _ in range(4000):
    q=y.copy()
    for k in np.unique(yr): j=np.where(yr==k)[0]; q[j]=q[rng.permutation(j)]
    c+=(q[nl>=10].mean()-q[en].mean())>=obs
print(f"gap {obs:.3f}; chance of a gap this large after shuffling within creation year: {(c+1)/4001:.4f}")
