# Are the converted copies really complete? Second, stricter check of every unmarked copy. A copy is flagged for reading if any rule fails: a subset, split or field of the script is absent, a list in the script cannot be read, the script yields pictures, sound or video but the copy has no bytes, the dataset's files changed after the copy was made, or the copy is much smaller than the dataset's own files.
import json,re,sys,collections,ast,warnings,gzip; warnings.filterwarnings("ignore"); sys.path.insert(0,"scripts/hf-datasets"); import copies_complete as C, copies_fields as CF
U=C.U; S=json.load(open(U+"copies_static.json",encoding="utf-8")); M=json.load(gzip.open(U+"copies_more.json.gz","rt",encoding="utf-8")); norm=C.norm
DOC=re.compile(r"(?i)(readme|licen[cs]e|\.git|dataset_infos?|citation)|\.(py|md|ipynb|sh|cfg|toml|yaml|yml|txt\.md)$"); MEDIA=re.compile(r"(?i)\.(jpe?g|png|webp|gif|bmp|tiff?|wav|mp3|flac|ogg|opus|m4a|mp4|webm|mkv|avi|mov)\b"); FEAT=re.compile(r"(?<![A-Za-z_])(Image|Audio|Video)\(")
def flags(i):
    v=C.O[i]; s=v["script"]; r=S[i]; m=M[i]; f=[]; cols=[set(t["columns"]) for t in m["schema"]]; anyb=any(t["binary"] for t in m["schema"]); allc=set().union(*cols) if cols else set(); L=C.layout(v["files"])
    if r["missing_script"]: f.append("subsets")
    code="\n".join(l for l in s.split("\n") if not l.strip().startswith("#"))
    if r["how"].startswith("list not") or re.search(r"def builder_configs|def create_configs|BUILDER_CONFIGS\s*=\s*(?![\s\[\\(])",code) or (r["script_subsets"] is None and re.search(r"(?<!class )\b\w*Config\([^)]*name\s*=",code)): f.append("subset list unreadable")
    if r["missing_info"] or r["missing_info_splits"]: f.append("card names more")
    if r["splits_nowhere"]: f.append("splits")
    if "?" in r["script_splits"] and not r["info_subsets"]: f.append("split names unreadable")
    if r["partial_word"]: f.append("marked partial")
    for k in CF.fields(s):
        if "?" in k: continue
        if cols and not any(set(k)<=c for c in cols) and len(L)<=12: f.append("fields: "+",".join(sorted(set(k)-max(cols,key=lambda c:len(c&set(k)))))[:80]); break
    if FEAT.search(code) and not anyb: f.append("no bytes although the script yields media")
    elif MEDIA.search(code) and not anyb: f.append("media files in the script, no bytes in the copy")
    own=[(p,z) for p,z in m["own"] if not DOC.search(p.split("/")[-1]) and z>0]; big=sum(z for _,z in own); cb=sum(z for _,z in v["files"])
    late=[c for c in m["changes"] if m["copy_dates"] and c[0]>max(m["copy_dates"]) and not re.search(r"(?i)readme|\.md|licen|typo|card|citation|metadata",c[1])]
    if late and own: f.append(f"{len(late)} changes after the copy: "+"; ".join(c[0]+" "+c[1][:40] for c in late[:3]))
    if own and big>3e6 and cb<.08*big: f.append(f"copy {cb/1e6:.1f} MB, own files {big/1e6:.0f}{'+' if m['own_more'] else ''} MB")
    return f
if __name__=="__main__":
    F={i:flags(i) for i in M}; V=json.load(open(U+"copies_verdict.json",encoding="utf-8")); print(len(F),"checked | no flag",sum(not f for f in F.values()),"| flagged",sum(bool(f) for f in F.values()),"| flagged and so far called complete automatically",sum(bool(f) and V[i]["complete"] and V[i]["how"]=="automatic" for i,f in F.items()))
    print(collections.Counter(re.split(r"[:\d]",x)[0].strip()[:40] for f in F.values() for x in f)); json.dump(F,open(U+"copies_flags2.json","w",encoding="utf-8"),indent=0)
    if len(sys.argv)>1:
        for i,f in F.items():
            if f and V[i]["complete"] and V[i]["how"]=="automatic": print("*",i,V[i]["groups"],"|"," | ".join(f)[:330])
