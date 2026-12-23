# Same random sample as the whole-Hub estimate (seed 17, up to 650 untagged datasets per creation year, made before 9 July 2025): list the ones that still ship a loading script
import gzip,json,random,sys,collections,concurrent.futures as cf
sys.path.insert(0,sys.argv[2]); from headcheck import script
L=json.load(gzip.open(sys.argv[1],"rt")); random.seed(17); S=[]
for y in sorted({x[1][:4] for x in L}): p=[x for x in L if x[1][:4]==y and not x[2]]; S+=random.sample(p,min(len(p),650))
with cf.ThreadPoolExecutor(6) as ex: Z=list(ex.map(lambda x:script(x[0]),S))
O=[dict(id=x[0],created=x[1],downloads=x[3],nlangs=x[4],state=z) for x,z in zip(S,Z)]; json.dump(O,open(sys.argv[3]+"/wide.json","w",encoding="utf-8")); b=[o["id"] for o in O if o["state"]=="script"]; json.dump([(i,"wider sample") for i in b],open(sys.argv[3]+"/qw.json","w")); print("sample",len(O),dict(collections.Counter(o["state"] for o in O).most_common(4)),flush=True)
