# Sums up the checks of rescued datasets against incomplete copies: 19 with a copy marked as partial (same_partial_*.json) and those with an unmarked but incomplete copy that were compared earlier (same_final.json).
import json,glob,sys; sys.stdout.reconfigure(encoding="utf-8"); U="data/tests/"; J=lambda f:json.load(open(U+f,encoding="utf-8")); D={}
for f in sorted(glob.glob(U+"same_partial_[0-9].json")):
    for r in json.load(open(f,encoding="utf-8")):
        if "own_values_in_copy" in r: D[r["id"]]=dict(rows=r["rows"],rows_found=r["rows_found"],values_covered=r["values_covered"],own_values_in_copy=r["own_values_in_copy"],source="copy marked as partial")
V=J("copies_verdict.json"); O={r["id"]:r["works"] for r in J("incomplete_own.json")}
for i,o in J("same_final.json").items():
    if not V[i]["complete"] and O[i] and o["outcome"] in ("same","changed"): D[i]=dict(rows=None,rows_found=o["rows_found"],values_covered=o["values_covered"],source="unmarked copy")
for r in D.values(): r["outcome"]="same" if r["values_covered"]>=.94 else "changed"
S=dict(compared=len(D),all_rows=sum(r["rows_found"]>=.99 for r in D.values()),same=sum(r["outcome"]=="same" for r in D.values()),changed=sum(r["outcome"]=="changed" for r in D.values()),marked=sum(r["source"]=="copy marked as partial" for r in D.values()))
json.dump(dict(summary=S,datasets=D,left_out="monster-monash/Pedestrian: its copy holds only row numbers"),open(U+"same_partial.json","w",encoding="utf-8"),indent=0); print(S); print([(i,r["values_covered"]) for i,r in D.items() if r["outcome"]=="changed"])
