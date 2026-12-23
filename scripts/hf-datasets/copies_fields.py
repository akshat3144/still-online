# Are the converted copies really complete? Step 4: which fields does the script define, and does the copy have them? (The script is read as text and never run.)
import json,re,sys,collections,ast,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,"scripts/hf-datasets"); import copies_complete as C
O=C.O; Q=json.load(open(C.U+"copies_rows.json",encoding="utf-8")); byi=collections.defaultdict(dict)
for k,v in Q.items(): i,p=k.split("|",1); byi[i][p]=v
def fields(t):
    """top-level field names of every Features(...) in the script"""
    try: tree=ast.parse(t)
    except SyntaxError: return []
    e={}; C.run(tree.body,e,tree); out=[]
    for c in ast.walk(tree):
        if isinstance(c,ast.Call) and (getattr(c.func,"attr",None)=="Features" or getattr(c.func,"id",None)=="Features") and c.args:
            a=c.args[0]
            if isinstance(a,ast.Dict):
                k=[]
                for x in a.keys:
                    try: k.append(str(C.ev(x,e)) if x is not None else "?")
                    except Exception: k.append("?")
                out.append(k)
            else: out.append(["?"])
    return out
F={}
if __name__!="__main__": O={}
for i,v in O.items():
    cols={c for p in byi[i] for c in byi[i][p].get("columns",[])}; f=fields(v["script"]); known=[k for k in f if "?" not in k]; miss=[[x for x in k if x not in cols] for k in known]
    F[i]=dict(copy=sorted(cols)[:30],features=len(f),readable=len(known),best=min(miss,key=len) if miss else None,all_missing=[m for m in miss if m])
json.dump(F,open(C.U+"copies_fields.json","w",encoding="utf-8"),indent=0)
print("field list readable:",sum(x["readable"]>0 for x in F.values()),"of",len(F),"| all fields of at least one list are in the copy:",sum(x["best"]==[] for x in F.values()))
for i,x in F.items():
    if x["best"]: print("  ",i,O[i]["groups"],"| absent fields",x["best"][:9],"| copy has",x["copy"][:9])
print("some field list only partly covered (several lists):",[(i,x["all_missing"][:2]) for i,x in F.items() if x["best"]==[] and x["all_missing"]][:40])
print("not readable:",[i for i,x in F.items() if not x["readable"]])
