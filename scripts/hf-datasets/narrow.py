import json,re,ssl,sys,time,urllib.request,urllib.parse,urllib.error,certifi
sys.stdout.reconfigure(encoding="utf-8",line_buffering=True); C=ssl.create_default_context(cafile=certifi.where())
def go(q,n=25):
    for _ in range(3):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request("https://api.openalex.org/works?"+urllib.parse.urlencode({"filter":f"title_and_abstract.search:{q}","per-page":n,"sort":"relevance_score:desc","select":"doi,display_name,publication_year,primary_location"}),headers={"User-Agent":"research-pilot"}),timeout=20,context=C).read())
        except urllib.error.HTTPError as e:
            b=e.read()[:160]; time.sleep(3)
        except Exception as e: b=str(e)[:60]
    return {"err":b}
HF='("Hugging Face" OR "HuggingFace")'
Q={"script-based datasets":f'{HF} AND ("loading script" OR "loading scripts" OR "dataset script" OR "dataset scripts" OR "script-based")',"breaking changes":f'{HF} AND ("breaking change" OR "breaking changes" OR "no longer supported" OR "removed support" OR "backward compatibility" OR deprecation) AND (dataset OR datasets)',"abandonment and upkeep":f'{HF} AND (datasets OR "dataset repositories") AND (abandoned OR unmaintained OR maintainers OR "maintenance practices" OR stale)',"dataset repositories studied":f'{HF} AND ("dataset repositories" OR "dataset ecosystem" OR "datasets library" OR "dataset hub" OR "dataset cards") AND (empirical OR "large-scale" OR longitudinal OR mining)',"dataset decay":'("dataset decay" OR "dataset rot" OR "data rot" OR "dataset obsolescence" OR "dataset longevity" OR "dataset loadability") AND ("machine learning" OR "language resources" OR benchmark)',"platform change harms data":'("breaking changes" OR "API deprecation" OR "feature removal") AND ("data repositories" OR "dataset repositories" OR "research datasets" OR "model hub")'}
for k,q in Q.items():
    d=go(q); print(f"\n## {k}: {d.get('meta',{}).get('count',d.get('err'))} hits")
    for w in d.get("results",[])[:15]: print(f"  - {w['publication_year']} {(w['display_name'] or '')[:128]} | {((w.get('primary_location') or {}).get('source') or {}).get('display_name','')[:34]} | {(w['doi'] or '').replace('https://doi.org/','')}")
    time.sleep(1.3)
