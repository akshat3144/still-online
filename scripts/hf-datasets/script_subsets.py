"""Which subsets does a loading script define? The script is read as text and never run. script(text) returns (how, names of the subsets or None, names of the splits); layout(files) returns the subsets and splits of a converted copy."""
import ast,collections,re
norm=lambda s:re.sub(r"[^a-z0-9]+","-",str(s).lower()).strip("-")
class No(Exception): pass
FN={"list":list,"sorted":sorted,"set":lambda *a:list(dict.fromkeys(*a)),"tuple":tuple,"range":lambda *a:list(range(*a))[:6000],"str":str,"int":int,"len":len,"zip":lambda *a:list(zip(*a)),"enumerate":lambda *a:list(enumerate(*a)),"dict":dict,"product":lambda *a:list(__import__("itertools").product(*a)),"permutations":lambda *a:list(__import__("itertools").permutations(*a)),"combinations":lambda *a:list(__import__("itertools").combinations(*a)),"min":min,"max":max,"reversed":lambda a:list(reversed(a)),"chain":lambda *a:[x for z in a for x in z]}
def ev(n,e):
    if isinstance(n,ast.Constant): return n.value
    if isinstance(n,ast.Name):
        if n.id in e: return e[n.id]
        raise No("name "+n.id)
    if isinstance(n,(ast.List,ast.Tuple,ast.Set)):
        o=[]
        for x in n.elts: o+=list(ev(x.value,e)) if isinstance(x,ast.Starred) else [ev(x,e)]
        return tuple(o) if isinstance(n,ast.Tuple) else o
    if isinstance(n,ast.Dict):
        d={}
        for k,v in zip(n.keys,n.values):
            if k is None: d.update(ev(v,e)); continue
            try: w=ev(v,e)
            except No: w=None
            d[ev(k,e)]=w
        return d
    if isinstance(n,ast.BinOp):
        a,b=ev(n.left,e),ev(n.right,e)
        if isinstance(n.op,ast.Add): return a+b
        if isinstance(n.op,ast.Mod) and isinstance(a,str): return a%b
        if isinstance(n.op,ast.Sub): return [x for x in a if x not in b] if isinstance(a,list) else a-b
        if isinstance(n.op,ast.Mult): return a*b
        if isinstance(n.op,ast.BitOr): return {**a,**b} if isinstance(a,dict) else list(dict.fromkeys(list(a)+list(b)))
    if isinstance(n,ast.JoinedStr): return "".join(format(ev(v.value,e),(ev(v.format_spec,e) if v.format_spec else "")) if isinstance(v,ast.FormattedValue) else v.value for v in n.values)
    if isinstance(n,ast.Subscript):
        o=ev(n.value,e)
        if isinstance(n.slice,ast.Slice): return o[slice(*[ev(x,e) if x else None for x in (n.slice.lower,n.slice.upper,n.slice.step)])]
        try: return o[ev(n.slice,e)]
        except (KeyError,IndexError,TypeError): raise No("item")
    if isinstance(n,(ast.ListComp,ast.GeneratorExp,ast.SetComp)): return [ev(n.elt,x) for x in loops(n.generators,e)]
    if isinstance(n,ast.DictComp): return {ev(n.key,x):ev(n.value,x) for x in loops(n.generators,e)}
    if isinstance(n,ast.IfExp): return ev(n.body,e) if ev(n.test,e) else ev(n.orelse,e)
    if isinstance(n,ast.Compare) and len(n.ops)==1:
        a,b=ev(n.left,e),ev(n.comparators[0],e); return {"Eq":lambda:a==b,"NotEq":lambda:a!=b,"In":lambda:a in b,"NotIn":lambda:a not in b,"Lt":lambda:a<b,"Gt":lambda:a>b,"Is":lambda:a is b,"IsNot":lambda:a is not b,"LtE":lambda:a<=b,"GtE":lambda:a>=b}[type(n.ops[0]).__name__]()
    if isinstance(n,ast.BoolOp): v=[ev(x,e) for x in n.values]; return all(v) if isinstance(n.op,ast.And) else any(v)
    if isinstance(n,ast.UnaryOp): v=ev(n.operand,e); return not v if isinstance(n.op,ast.Not) else -v
    if isinstance(n,ast.Attribute) and n.attr in ("name","value","label"): 
        o=ev(n.value,e)
        if isinstance(o,dict) and n.attr in o: return o[n.attr]
    if isinstance(n,ast.Call):
        if isinstance(n.func,ast.Attribute):
            if n.func.attr in FN and isinstance(n.func.value,ast.Name) and n.func.value.id=="itertools": return FN[n.func.attr](*[ev(x,e) for x in n.args])
            o=ev(n.func.value,e); a=[ev(x,e) for x in n.args]; k={x.arg:ev(x.value,e) for x in n.keywords}
            if isinstance(o,(dict,str)) and n.func.attr in ("keys","values","items","lower","upper","format","replace","split","join","title","strip","get","capitalize","startswith","endswith","rstrip","lstrip","splitlines","copy"): r=getattr(o,n.func.attr)(*a,**k); return list(r) if n.func.attr in ("keys","values","items") else r
        if isinstance(n.func,ast.Name) and n.func.id in FN:
            a=[]
            for x in n.args: a+=list(ev(x.value,e)) if isinstance(x,ast.Starred) else [ev(x,e)]
            return FN[n.func.id](*a,**{x.arg:ev(x.value,e) for x in n.keywords})
    raise No(type(n).__name__)
def bind(t,v,e):
    if isinstance(t,ast.Name): e[t.id]=v
    else: [bind(a,b,e) for a,b in zip(t.elts,v)]
def loops(G,e):
    if not G: yield e; return
    for v in ev(G[0].iter,e):
        x=dict(e); bind(G[0].target,v,x)
        if all(ev(c,x) for c in G[0].ifs): yield from loops(G[1:],x)
def cfg_name(n,e,tree):   # name of the subset that one BuilderConfig(...) call makes
    for k in n.keywords:
        if k.arg=="name": return ev(k.value,e)
        if k.arg is None:
            try: d=ev(k.value,e)
            except No: continue
            if isinstance(d,dict) and "name" in d: return d["name"]
    f=n.func.id if isinstance(n.func,ast.Name) else n.func.attr if isinstance(n.func,ast.Attribute) else ""
    for c in ast.walk(tree):   # a config class or helper that builds the name itself
        g=None
        if isinstance(c,ast.ClassDef) and c.name==f: g=next((q for q in c.body if isinstance(q,ast.FunctionDef) and q.name=="__init__"),None); skip=1
        if isinstance(c,ast.FunctionDef) and c.name==f: g=c; skip=0
        if g is None: continue
        P=[a.arg for a in g.args.args][skip:]; x=dict(e); D=g.args.defaults
        for a,d in zip(P[len(P)-len(D):],D):
            try: x[a]=ev(d,e)
            except No: pass
        for a,d in zip([a.arg for a in g.args.kwonlyargs],g.args.kw_defaults):
            try: x[a]=ev(d,e) if d is not None else None
            except No: pass
        for a,v in zip(P,n.args):
            try: x[a]=ev(v,e)
            except No: pass
        for k in n.keywords:
            try: x[k.arg]=ev(k.value,e)
            except No: pass
        for q in ast.walk(g):
            if isinstance(q,ast.Assign) and isinstance(q.targets[0],ast.Name):
                try: x[q.targets[0].id]=ev(q.value,x)
                except (No,Exception): pass
        for q in ast.walk(g):
            if isinstance(q,ast.Call):
                for k in q.keywords:
                    if k.arg=="name": return ev(k.value,x)
        if "name" in x and x["name"] is not None: return x["name"]
    if n.args: return ev(n.args[0],e)
    raise No("no name")
def names(n,e,tree):
    if isinstance(n,(ast.List,ast.Tuple)): return [x for q in n.elts for x in names(q.value if isinstance(q,ast.Starred) else q,e,tree)]
    if isinstance(n,(ast.ListComp,ast.GeneratorExp)): return [x for q in loops(n.generators,e) for x in names(n.elt,q,tree)]
    if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Add): return names(n.left,e,tree)+names(n.right,e,tree)
    if isinstance(n,ast.Name) and ("cfg",n.id) in e: return e[("cfg",n.id)]
    if isinstance(n,ast.IfExp): return names(n.body if ev(n.test,e) else n.orelse,e,tree)
    if isinstance(n,ast.Call):
        if isinstance(n.func,ast.Name) and n.func.id in ("list","sorted"): return names(n.args[0],e,tree)
        return [str(cfg_name(n,e,tree))]
    raise No(type(n).__name__)
def run(body,e,tree,cls=False):   # follow simple statements in order: constants, loops that append, assignments
    for n in body:
        try:
            tg=n.targets[0] if isinstance(n,ast.Assign) else n.target if isinstance(n,(ast.AnnAssign,ast.AugAssign)) and n.value else None
            if isinstance(tg,ast.Name):
                add=isinstance(n,ast.AugAssign)
                try: v=ev(n.value,e); e[tg.id]=e[tg.id]+v if add else v
                except (No,KeyError,TypeError,AttributeError,ValueError): pass
                if tg.id=="BUILDER_CONFIGS" or "onfig" in tg.id.lower() or "CFG" in tg.id:
                    try: q=names(n.value,e,tree); e[("cfg",tg.id)]=e.get(("cfg",tg.id),[])+q if add else q; e.pop("why"+tg.id,None)
                    except No as x: e["why"+tg.id]=str(x)
            elif isinstance(tg,ast.Tuple): bind(tg,ev(n.value,e),e)
            elif isinstance(n,ast.For):
                for v in ev(n.iter,e): bind(n.target,v,e); run(n.body,e,tree)
            elif isinstance(n,ast.If): run(n.body if ev(n.test,e) else n.orelse,e,tree)
            elif isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and isinstance(n.value.func.value,ast.Name):
                o,f=n.value.func.value.id,n.value.func.attr; a=n.value.args
                if f in ("append","extend"):
                    if o=="BUILDER_CONFIGS" or ("cfg",o) in e: e[("cfg",o)]=e.get(("cfg",o),[])+names(a[0],e,tree)
                    else: e[o]=e[o]+([ev(a[0],e)] if f=="append" else list(ev(a[0],e)))
                elif f=="update": e[o]={**e[o],**ev(a[0],e)}
        except (No,KeyError,TypeError,AttributeError,ValueError,IndexError) as x:
            if "BUILDER_CONFIGS" in ast.dump(n): e["whyBUILDER_CONFIGS"]=type(x).__name__+" "+str(x)[:60]
SP={"TRAIN":"train","TEST":"test","VALIDATION":"validation"}
def script(t):
    """(how, subsets, splits) from the text of a script."""
    try: tree=ast.parse(t)
    except SyntaxError: return "cannot be parsed",None,[]
    e={}; run(tree.body,e,tree); how,sub="no list of subsets",None
    for c in tree.body:
        if isinstance(c,ast.ClassDef) and any("BUILDER_CONFIGS" in ast.dump(q) for q in c.body if isinstance(q,(ast.Assign,ast.AnnAssign,ast.For,ast.Expr,ast.AugAssign,ast.If))):
            x=dict(e); run(c.body,x,tree)
            if ("cfg","BUILDER_CONFIGS") in x and "whyBUILDER_CONFIGS" not in x: how,sub="list read",list(dict.fromkeys(x[("cfg","BUILDER_CONFIGS")]))
            else: how="list not readable: "+str(x.get("whyBUILDER_CONFIGS","?"))
    s=set()
    for c in ast.walk(tree):
        if isinstance(c,ast.Call) and (getattr(c.func,"attr",None)=="SplitGenerator" or getattr(c.func,"id",None)=="SplitGenerator"):
            v=next((k.value for k in c.keywords if k.arg=="name"),c.args[0] if c.args else None)
            if isinstance(v,ast.Attribute) and v.attr in SP: s.add(SP[v.attr])
            elif isinstance(v,ast.Constant): s.add(str(v.value))
            elif isinstance(v,ast.Call) and v.args and isinstance(v.args[0],ast.Constant): s.add(str(v.args[0].value))
            else: s.add("?")
    return how,sub,sorted(s)
def layout(F):   # subsets and splits in the copy
    L=collections.defaultdict(set)
    for p,_ in F:
        if not p.endswith(".parquet"): continue
        q=p.split("/")
        if len(q)>=3: L["/".join(q[:-2])].add(q[-2])
        elif len(q)==2: m=re.search(r"-([a-zA-Z_]+?)(?:-\d+-of-\d+|-\d+)?\.parquet$",q[1]); L[q[0]].add(m[1] if m else q[1])
    return L
