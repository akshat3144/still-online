# Draws every figure of the paper from numbers.json (300 dpi PNG for Word, PDF for the journal)
import json,csv,collections,os,sys,matplotlib; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from languages import languages; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patches import FancyBboxPatch
H=os.path.dirname(os.path.abspath(__file__)); N=json.load(open(H+"/numbers.json")); B,G,DG,INK,MUT,RED="#257de0","#c9ccd1","#9aa0a8","#191919","#5f6368","#c8372d"
plt.rcParams.update({"font.family":"Arial","font.size":8.5,"axes.edgecolor":DG,"axes.linewidth":.7,"axes.spines.top":False,"axes.spines.right":False,"xtick.color":MUT,"ytick.color":INK,"xtick.major.size":0,"ytick.major.size":0,"text.color":INK,"axes.labelcolor":MUT})
def save(f,n): __import__("os").makedirs(f"{H}/figures",exist_ok=True); f.savefig(f"{H}/figures/{n}.png",dpi=300,bbox_inches="tight",facecolor="white"); f.savefig(f"{H}/figures/{n}.pdf",bbox_inches="tight",facecolor="white"); plt.close(f)
def box(a,x,y,w,h,t,fc="white",ec=DG,c=INK,b=False,ls="-",fs=8): a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0,rounding_size=1.2",fc=fc,ec=ec,lw=1,ls=ls)); a.text(x+w/2,y+h/2,t,ha="center",va="center",color=c,fontsize=fs,fontweight="bold" if b else "normal",linespacing=1.25)
def arr(a,x1,x2,y,ok=True):
    a.annotate("",xy=(x2,y),xytext=(x1,y),arrowprops=dict(arrowstyle="-|>",color=DG if ok else RED,lw=1.2,ls="-" if ok else (0,(3,2)),shrinkA=0,shrinkB=0))
    if not ok: a.text((x1+x2)/2,y+2.6,"broken",ha="center",va="bottom",color=RED,fontsize=6.8)
# Fig 1: where the path from user to data breaks, in four real cases
f,a=plt.subplots(figsize=(6.9,3.75)); a.set_xlim(0,146); a.set_ylim(0,72); a.axis("off"); X=(47,73,99,125); w,h=15.5,9.5
for y,t,sb,L,k in ((57,"A way of reading is removed","Hugging Face datasets 4.0\n(July 2025)",("User code","Library","Loading\nscript","Data files"),1),(39,"A file format is dropped","Hugging Face transformers 5.0\n(January 2026)",("User code","Library","Old weight\nformat","Trained\nmodel"),1),(21,"One dataset is removed","scikit-learn 1.2\n(December 2022)",("User code","Library","Built-in\ndataset"),1),(3,"A whole library is retired","torchtext\n(last release April 2024)",("User code","Library","Dataset\nloaders","Data files"),0)):
    a.text(0,y+h/2+2.6,t,fontweight="bold",fontsize=8.6,va="center"); a.text(0,y+h/2-2.9,sb,color=MUT,fontsize=7.6,va="center",linespacing=1.2)
    for i,l in enumerate(L):
        gone=(i==k+1); end=i==3; box(a,X[i],y,w,h,l,fc="#fdeceb" if gone else ("#eaf2fd" if end else "white"),ec=RED if gone else (B if end else DG),ls=(0,(3,2)) if gone else "-")
        if i<len(L)-1: arr(a,X[i]+w,X[i+1],y+h/2,ok=(i!=k))
save(f,"fig1_four_ways")
# Fig 2: how datasets and models were found and tested
P=N["pop"]; ML=N["models_left"]; ch=sum(v["checked"] for v in N["est"]["by_year"].values()); f,a=plt.subplots(figsize=(6.9,3.55)); a.set_xlim(0,128); a.set_ylim(-1,63); a.axis("off")
E_=N["est"]; k_=sum(v["script"]+v["labelled_script"] for v in E_["by_year"].values()); RL=N["real"]; pn=RL["popular"]["script error"]; pr=N["top"]["stranded"]-pn
R=((46,"Datasets:\nwhole Hub",(f"{P['all']:,}\nmade before\nthe release",f"{P['untagged']:,} without,\n{P['labelled']:,} with\na viewer label",f"{ch+E_['labelled_checked']:,}\nchecked at\nrandom",f"{k_}\nneed the\nremoved script",f"{RL['whole_hub_failed']} of {RL['whole_hub_tested']}\nfail to open")),(25,"Datasets:\npopular",("10,000\nmost\ndownloaded",f"{N['top']['untagged']:,} without,\n{10000-N['top']['untagged']:,} with\na viewer label",f"{10000-N['top']['hidden']:,}\nchecked, all\nstill public",f"{N['top']['stranded']}\nneed the\nremoved script",f"{pn} of {pn}\nfail to open")),(2,"Models:\nwhole Hub",(f"{ML['labelled']:,}\nwith TensorFlow\nor JAX files",f"{ML['transformers']:,}\nfor the library\ntransformers",f"{ML['stranded']:,}\nwithout current\nweights","300\ndrawn at\nrandom","300 of 300\nfail to open")))
for y,t,L in R:
    a.text(0,y+7,t,fontweight="bold",fontsize=8.6,va="center",linespacing=1.3)
    for i,l in enumerate(L): hot=i>=3 if "Data" in t else i in(2,4); x=16+i*22.6; box(a,x,y,19.4,14,l,fs=7.3,fc="#eaf2fd" if hot else "white",ec=B if hot else DG); (i<4) and arr(a,x+19.4,x+22.6,y+7)
a.text(16+4*22.6+9.4,24.2,f"{pr} more need permission",ha="center",va="top",fontsize=6.8,color=MUT); a.text(16+4*22.6+9.4,45.2,f"{k_-RL['whole_hub_tested']} more need permission",ha="center",va="top",fontsize=6.8,color=MUT); save(f,"fig2_how_tested")
# Fig 3: (a) datasets and (b) models by creation year
Y=N["est"]["by_year"]; f,(a,b)=plt.subplots(1,2,figsize=(6.9,2.75),gridspec_kw=dict(width_ratios=[4,5],wspace=.16)); k=list(Y); v=[Y[i]["est"] for i in k]; e=[[Y[i]["est"]-Y[i]["range"][0] for i in k],[Y[i]["range"][1]-Y[i]["est"] for i in k]]; a.bar(range(4),v,width=.55,color=B); a.errorbar(range(4),v,yerr=e,fmt="none",ecolor=INK,elinewidth=1,capsize=3)
for i,(q,z) in enumerate(zip(v,e[1])): a.text(i,q+z+95,f"{round(q,-1):,.0f}",ha="center",fontsize=8.5)
a.set_xticks(range(4),["2022\nor earlier","2023","2024","2025\n(to 8 July)"]); a.set_ylim(0,1.13*max(Y[i]["range"][1] for i in k)); a.set_title("a",loc="left",fontsize=9.5,fontweight="bold",pad=8); a.set_ylabel("Stranded datasets (estimate)")
M=N["models_by_year"]; ks=["2022","2023","2024","2025","2026"]; k1=[M[y][0] for y in ks]; k2=[M[y][1] for y in ks]; b.bar(range(5),k1,width=.55,color=B); b.bar(range(5),k2,bottom=[u+45 for u in k1],width=.55,color="#b4b9c1")
for i,(u,w) in enumerate(zip(k1,k2)): b.text(i,u+w+130,f"{u+w:,}",ha="center",fontsize=8.5)
b.set_xticks(range(5),["2022\nor earlier","2023","2024","2025","2026"]); b.set_ylim(0,6500); b.set_title("b",loc="left",fontsize=9.5,fontweight="bold",pad=8); b.set_ylabel("Stranded models (full count)"); b.legend([plt.Rectangle((0,0),1,1,color=B),plt.Rectangle((0,0),1,1,color="#b4b9c1")],["Keras training tool","Other uploads"],frameon=False,fontsize=8.2,loc="upper right",handlelength=1,borderaxespad=0,bbox_to_anchor=(1,.93))
for q in(a,b): q.set_yticks([]); q.spines["left"].set_visible(False)
save(f,"fig3_by_year")
# Fig 4: who is hit
f,(a,b)=plt.subplots(1,2,figsize=(6.9,3.3),gridspec_kw={"width_ratios":[1,1.2],"wspace":.33}); TY=N["ten_by_year"]; ys=["2022","2023","2024","2025","2026"]
for i,y in enumerate(ys):
    for k,(d,col) in enumerate(((.2,B),(-.2,"#aeb4bc"))):
        o,n,sh,lo,hi=TY[y][k]; q=4-i+d; a.barh(q,sh,height=.36,color=col); a.plot([lo,hi],[q,q],color=INK,lw=1); a.text(hi+1.4,q,f"{sh:.1f}%",va="center",fontsize=7.8); a.text(hi+(18 if sh>=10 else 15),q-.02,f"{o} of {n:,}",va="center",fontsize=6.6,color=MUT)
a.set_yticks(range(4,-1,-1),["2022 or\nearlier","2023","2024","2025","2026"]); a.set_xlim(0,104); a.set_xticks([]); a.spines["bottom"].set_visible(False); a.set_title("a",loc="left",fontsize=10,fontweight="bold",x=-.27); a.set_xlabel("Share that no longer open"); a.set_ylabel("Creation year"); a.legend([plt.Rectangle((0,0),1,1,color=B),plt.Rectangle((0,0),1,1,color="#aeb4bc")],["Ten or more languages","Fewer than ten"],frameon=False,fontsize=7.8,loc="lower right",handlelength=1,labelspacing=.3,bbox_to_anchor=(1.06,.12))
LA=N["langs_all"]; C5=set(N["langs_summary"]["class5"]); b.grid(color="#eceef0",lw=.7); b.set_axisbelow(True)
for l,r in sorted(LA.items(),key=lambda z:z[1]["name"] in C5): top=r["name"] in C5; b.plot(r["in_collections"],r["share"],"o",ms=5.4 if top else 4.6,color=B if top else "#aeb4bc",mec="white",mew=.6,zorder=3 if top else 2,clip_on=False)
for l,dx,dy,ha in (("en",1.8,-.1,"left"),("zh",1.8,-.1,"left"),("es",-1.7,.35,"right"),("ja",-1.7,-.35,"right"),("fr",-1.5,.75,"right"),("de",1.7,-.5,"left"),("ar",-.6,1.15,"left"),("vi",-1.7,.2,"right"),("mn",-1.9,.1,"right"),("ig",-3.2,-.2,"right"),("la",-1.9,-.1,"right")): r=LA[l]; b.text(r["in_collections"]+dx,r["share"]+dy,r["name"],fontsize=7.2,ha=ha,va="center",color=INK if r["name"] in C5 else MUT)
b.set_xlim(0,102); b.set_ylim(0,27); b.set_xticks([0,25,50,75,100],["0","25","50","75","100%"]); b.set_yticks([0,5,10,15,20,25],["0","5","10","15","20","25%"]); b.tick_params(axis="y",colors=MUT); b.set_title("b",loc="left",fontsize=10,fontweight="bold",x=-.2); b.set_xlabel("Share of the language's popular datasets\nthat list ten or more languages"); b.set_ylabel("Share that no longer open"); b.legend([plt.Line2D([],[],marker="o",ls="",color=B,ms=5.4),plt.Line2D([],[],marker="o",ls="",color="#aeb4bc",ms=4.6)],["Seven languages with most resources","Other languages"],frameon=False,fontsize=7.4,loc="lower right",bbox_to_anchor=(1.03,-.02),handletextpad=.1,labelspacing=.3); save(f,"fig4_who_is_hit")
# Fig 5: odds ratios
r=N["logit"]["rows"]; K=[("10 or more languages","Lists ten or\nmore languages"),("log10 of popularity rank","Less popular\n(rank ten times lower)"),("created 2023","Created in 2023\n(against 2022)"),("created 2024","Created in 2024"),("created 2025","Created in 2025")]; f=plt.figure(figsize=(3.3,2.35)); a=f.add_axes([.285,.17,.375,.81]); a.axvline(1,color=MUT,lw=1,ls=(0,(4,3)))
for i,(k,l) in enumerate(K): o,lo,hi=r[k]; y=4-i; a.plot([lo,hi],[y,y],color=DG,lw=1.6); a.plot(o,y,"o",color=B if i==0 else MUT,ms=6); a.text(16,y,f"{o:.2f} ({lo:.2f} to {hi:.2f})",va="center",fontsize=7.8)
a.set_xscale("log"); a.set_xlim(.0085,12); a.set_xticks([.01,.1,1,10],["0.01","0.1","1","10"]); a.minorticks_off(); a.set_yticks(range(4,-1,-1),[l for _,l in K]); a.set_ylim(-.6,4.6); a.tick_params(labelsize=7.8); a.set_xlabel("Odds ratio (1 = no difference)",fontsize=7.8); save(f,"fig5_odds")
# Fig 6: when repairs happened and who made them
import datetime as dt
Q=N["repairs_by_quarter"]; ks=sorted(Q); f,a=plt.subplots(figsize=(6.9,2.7)); a.bar(range(len(ks)),[Q[k][0] for k in ks],width=.62,color=B,label="Proposed or made by two library maintainers"); a.bar(range(len(ks)),[Q[k][1] for k in ks],bottom=[Q[k][0]+(.9 if Q[k][0] and Q[k][1] else 0) for k in ks],width=.62,color="#b4b9c1",label="Everyone else")
for i,k in enumerate(ks):
    t=sum(Q[k]); t and a.text(i,t+2.2,str(t),ha="center",fontsize=8)
x=ks.index("2025Q3")-.5+8/92; top=max(sum(v) for v in Q.values()); a.axvline(x,ymax=.8,color=MUT,lw=1.2,ls=(0,(4,3))); a.text(x+.12,top*.86,"Scripts stop working\n9 July 2025",fontsize=8,color=INK,va="top",linespacing=1.2)
a.set_xticks(range(len(ks)),[("Q"+k[-1]+("\n"+k[:4] if k[-1]=="1" or i==0 else "")) for i,k in enumerate(ks)],fontsize=7.6); a.set_yticks([]); a.spines["left"].set_visible(False); a.set_ylim(0,top*1.14); a.set_ylabel("Repaired datasets"); a.legend(frameon=False,fontsize=8,loc="upper right",handlelength=1); save(f,"fig6_repairs")
# Fig 7: what can be read, before and after, on two levels
Z=N["popular_levels"]; n=Z["all"]["n"]; f,a=plt.subplots(figsize=(6.9,1.95)); before=(Z["copy_all"],Z["fix"],0,Z["all"]["before_some"]-Z["all"]["before_all"],n-Z["all"]["before_some"]); after=(Z["copy_all"],Z["fix"],Z["all"]["after_all"]-Z["all"]["before_all"],Z["all"]["after_some"]-Z["all"]["after_all"],n-Z["all"]["after_some"]); col=("#1b5fb0",B,"#7fb2ee",G,"#eceef0"); lab=("Complete converted copy","Waiting fix","Own files (our method)","Only some data","Nothing")
for y,V in ((1,before),(0,after)):
    x=0
    for v,c,i in zip(V,col,range(5)):
        if v: a.barh(y,v-.6,left=x,height=.5,color=c); a.text(x+v/2,y,str(v),ha="center",va="center",color="white" if i<2 else INK,fontsize=8.5)
        x+=v
    q=sum(V[:3]); a.annotate("",xy=(0,y+.36),xytext=(q-.6,y+.36),arrowprops=dict(arrowstyle="-",color=INK,lw=.8)); a.text(q/2,y+.4,f"All parts: {q}",ha="center",va="bottom",fontsize=8,fontweight="bold")
a.set_yticks([1,0],["Before","With our method"]); a.set_xlim(0,n+2); a.set_ylim(-.42,1.66); a.set_xticks([]); a.spines[["bottom","left"]].set_visible(False); a.legend([plt.Rectangle((0,0),1,1,color=c) for c in col],lab,loc="upper center",bbox_to_anchor=(.45,-.02),ncol=5,frameon=False,fontsize=7.6,handlelength=1,columnspacing=1.2); save(f,"fig7_opened"); print("before:",before,"after:",after)

# Fig 8: what our method adds for multilingual datasets and for selected languages
import gzip
X={x["id"]:x for x in json.load(gzip.open(H+"/../data/top_list.json.gz","rt",encoding="utf-8"))}; LV=json.load(open(H+"/../data/tests/levels.json",encoding="utf-8")); Q=[(v,languages(X[i_]["tags"])) for i_,v in LV.items() if "popular" in v["groups"] and not v["restricted"]]
rd=lambda v:v["copy"]=="all" or v["fix"]=="all"; al=lambda v:rd(v) or v["own"]=="all"; rows=[("All",lambda L:True),("Fewer than ten,\nor none listed",lambda L:len(L)<10),("Ten or more\nlanguages",lambda L:len(L)>=10)]+[(n,(lambda c:lambda L:c in L)(c)) for c,n in (("hi","Hindi"),("bn","Bengali"),("ta","Tamil"),("mr","Marathi"),("sw","Swahili"),("yo","Yoruba"),("ig","Igbo"))]
f=plt.figure(figsize=(3.3,3.35)); a=f.add_axes([.30,.165,.67,.825]); out={}
for i,(n,g) in enumerate(rows):
    z=[s for s,L in Q if g(L)]; b,c=sum(map(rd,z)),sum(map(al,z)); y=len(rows)-1-i-(.35 if i>2 else 0); out[n]=(b,c,len(z)); a.plot([100*b/len(z),100*c/len(z)],[y,y],color=G,lw=2.2,solid_capstyle="round",zorder=1); a.plot(100*b/len(z),y,"o",ms=6,color="white",mec=DG,mew=1.5,zorder=2); a.plot(100*c/len(z),y,"o",ms=6.5,color=B,zorder=2); a.text(100*b/len(z)-3.4,y,str(b),ha="right",va="center",fontsize=7.8,color=MUT); a.text(100*c/len(z)+3,y,str(c),ha="left",va="center",fontsize=7.8)
a.set_yticks([len(rows)-1-i-(.35 if i>2 else 0) for i in range(len(rows))],[f"{n} ({out[n][2]})" for n,_ in rows]); a.set_xlim(0,112); a.set_xticks([0,25,50,75,100],["0","25","50","75","100%"]); a.grid(axis="x",color="#eceef0",lw=.7); a.set_axisbelow(True); a.tick_params(labelsize=7.8); a.set_xlabel("Share of which all parts can be read",fontsize=7.8); a.set_ylim(-1.0,len(rows)-.1)
a.legend([plt.Line2D([],[],marker="o",ls="",color="white",mec=DG,mew=1.5,ms=6),plt.Line2D([],[],marker="o",ls="",color=B,ms=6.5)],["Copies and fixes only","With our method"],frameon=False,fontsize=7.8,loc="upper center",bbox_to_anchor=(.36,-.12),ncol=2,handletextpad=.2); save(f,"fig8_multilingual"); print("fig8",out)

# Fig 9: what the change did to other projects
Q=N["reports"]; f,(a,b)=plt.subplots(1,2,figsize=(6.9,2.5)); f.subplots_adjust(left=.235,right=.985,wspace=.78)
W1=[("Testing AI models",Q["broke"]["evaluation"]),("Tutorials and courses",Q["broke"]["tutorial"]),("Other datasets and libraries",Q["broke"]["data_library"]),("Training AI models",Q["broke"]["training"]),("Applications",Q["broke"]["application"]),("Automated tests",Q["broke"]["tests"]),("Unclear or other",Q["broke"]["unclear"]+Q["broke"]["other"])]
W2=[("No solution offered",Q["response"]["none_yet"]),("Stay with an old version",Q["response"]["old_version"]),("Use another dataset",Q["response"]["other_dataset"]),("Read the files directly",Q["response"]["direct_files"]),("Use a converted copy",Q["response"]["converted_copy"]),("Remove the dataset",Q["response"]["removed"]),("Convert it themselves",Q["response"]["own_conversion"]),("Something else",Q["response"]["other"])]
assert sum(v for _,v in W1)==sum(v for _,v in W2)==Q["relevant"]
for q,W,t in((a,W1,"a"),(b,W2,"b")):
    q.barh(range(len(W)),[v for _,v in W],height=.58,color=B); q.set_yticks(range(len(W)),[l for l,_ in W]); q.invert_yaxis(); q.set_xticks([]); q.spines["bottom"].set_visible(False); q.set_xlim(0,max(v for _,v in W)*1.12); q.set_title(t,loc="left",fontsize=9.5,fontweight="bold",pad=5,x=-.78 if q is a else -.66)
    for k_,(l,v) in enumerate(W): q.text(v+max(x for _,x in W)*.02,k_,str(v),va="center",fontsize=8.3)
save(f,"fig9_projects")
