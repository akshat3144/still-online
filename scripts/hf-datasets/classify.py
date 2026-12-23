# Sort the raw answers of the full audit into causes, compare with the separate script census, and test group differences.
import json,re,sys,gzip,collections,math
sys.stdout.reconfigure(encoding="utf-8"); R=json.load(open("part0.json",encoding="utf-8"))+json.load(open("part1.json",encoding="utf-8")); R.sort(key=lambda r:r["rank"]); C={r["id"]:r.get("state2",r["state"]) for r in json.load(open(sys.argv[1]+"/data/census2.json",encoding="utf-8"))}
def why(r):
    m=((r.get("cause") or "")+" | "+(r.get("error") or "")).lower(); c=(r.get("code") or "").lower(); h=r["http"]
    if h==200: return "loads"
    if h in (401,403) or r["gated"] or "gated" in m or "authenticat" in m or "private" in m: return "~restricted"
    if h==404 or "does not exist" in m: return "~gone or renamed"
    if "viewer is disabled" in m or "blocklist" in c or "has been disabled" in m: return "~viewer switched off"
    if h is None or h in (500,502,503,504) and ("notready" in c or "not ready" in m or "retry" in m or "busy" in m): return "~service not ready"
    if "scripts are no longer supported" in m or "arbitrary python" in m: return "loading script removed"
    if "no (supported) data files" in m or "emptydataset" in c or "no supported data files" in m or "is empty" in m or "data files found" in m: return "no files the library can read"
    if "same data file format" in m: return "mixed file formats"
    if "jobmanagercrashed" in c or "jobmanagerexceeded" in c or "timed out" in m or "timeout" in m or "resource" in m: return "~service crashed or timed out"
    if "readme" in m or "yaml" in m or "config" in m and "must" in m or "metadata" in m or "split" in m: return "faulty configuration or splits"
    return "other load error"
for r in R: r["why"]=why(r)
json.dump(R,gzip.open(sys.argv[1]+"/data/loadable_10000.json.gz","wt",encoding="utf-8")); c=collections.Counter(r["why"] for r in R); print("all",len(R)); [print(f"  {k:<34}{v:>6}") for k,v in c.most_common()]
T=[r for r in R if not r["why"].startswith("~")]; B=[r for r in T if r["why"]!="loads"]; n,k=len(T),len(B); p=k/n; print(f"\nopen and testable {n} | do not load {k} = {100*p:.1f}%"); print("of the failures:",{a:f"{b} ({100*b/k:.0f}%)" for a,b in collections.Counter(r["why"] for r in B).most_common()})
print("30-day downloads of failing ones:",f"{sum(r['downloads'] for r in B):,} of {sum(r['downloads'] for r in T):,}")
f=lambda q:(lambda z:f"{sum(r['why']!='loads' for r in z)}/{len(z)} = {100*sum(r['why']!='loads' for r in z)/max(1,len(z)):.1f}%")([r for r in T if q(r)])
print("fail by rank: top 1,000",f(lambda r:r["rank"]<=1000),"| 9,001-10,000",f(lambda r:r["rank"]>9000)); print("by year created:",{y:f(lambda r,y=y:r["created"][:4]==y) for y in ("2022","2023","2024","2025","2026")}); print("languages: English only",f(lambda r:r["langs"]==["en"]),"| one other",f(lambda r:len(r["langs"])==1 and r["langs"]!=["en"]),"| 2-9",f(lambda r:2<=len(r["langs"])<=9),"| 10+",f(lambda r:len(r["langs"])>=10),"| no tag",f(lambda r:not r["langs"]))
s={r["id"] for r in R if r["why"]=="loading script removed"}; a={i for i,v in C.items() if v=="script"}; print(f"\ncross-check with script census: census {len(a)}, service {len(s)}, both {len(s&a)}, service only {sorted(s-a)[:6]}, census but not reported as script error {len(a-s)}:",collections.Counter(r["why"] for r in R if r["id"] in a-s))
print("\nother load errors, most common:"); [print("  ",v,k) for k,v in collections.Counter(((r.get("code") or "")+" / "+(r.get("exc") or "")+" / "+re.sub(r"\s+"," ",(r.get("cause") or r.get("error") or ""))[:95]) for r in T if r["why"] in("other load error",)).most_common(12)]
