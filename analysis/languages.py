# One code per language. Dataset authors use two-letter codes (ig), three-letter codes (ibo) and codes with a region (pt-BR). This turns them into one, with the official ISO 639-3 table (iso639-3.sil.org, 22 December 2026).
# An individual language that belongs to a macrolanguage with a two-letter code (for example Standard Arabic, arb) is counted under that code, because authors mix both.
import csv,os
_D=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","data")+"/"; _T=list(csv.DictReader(open(_D+"iso-639-3.tab",encoding="utf-8-sig"),delimiter="\t")); ONE={}
for r in _T:
    if r["Part1"]:
        for k in ("Id","Part2b","Part2t"):
            if r[k]: ONE[r[k]]=r["Part1"]
_NAME={r["Id"]:r["Part1"] for r in _T}
for r in csv.DictReader(open(_D+"iso-639-3-macrolanguages.tab",encoding="utf-8-sig"),delimiter="\t"):
    if _NAME.get(r["M_Id"]) and not _NAME.get(r["I_Id"]): ONE.setdefault(r["I_Id"],_NAME[r["M_Id"]])
NOT_A_LANGUAGE={"code","multilingual","mul","und","zxx","mis","other"}
def languages(tags):
    """The set of different languages in a dataset's tags."""
    out=set()
    for t in tags:
        if t.startswith("language:"):
            c=t[9:].lower().split("-")[0].split("_")[0]
            if c and c not in NOT_A_LANGUAGE: out.add(ONE.get(c,c))
    return out
