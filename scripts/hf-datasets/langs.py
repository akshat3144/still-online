import json,collections,sys,math
sys.stdout.reconfigure(encoding="utf-8"); L=json.load(open("top_list.json",encoding="utf-8")); R=json.load(open("census.json",encoding="utf-8")); st={r["id"]:r["state"] for r in R}
tg=lambda x:any(t.startswith("library:") for t in x["tags"]); rows=[]
for x in L:
    s=st.get(x["id"]); s="none" if s is None and tg(x) else s
    if s in ("script","none"): rows.append((x["id"],s=="script",[t[9:] for t in x["tags"] if t.startswith("language:")],x["createdAt"][:4]))
print("open-access datasets with a settled answer:",len(rows),"| script-based",sum(r[1] for r in rows))
def rate(f): z=[r for r in rows if f(r)]; k=sum(r[1] for r in z); return f"{k}/{len(z)} = {100*k/max(1,len(z)):.1f}%"
print("English only          ",rate(lambda r:r[2]==["en"])); print("one other language    ",rate(lambda r:len(r[2])==1 and r[2]!=["en"])); print("2-9 languages         ",rate(lambda r:2<=len(r[2])<=9)); print("10 or more languages  ",rate(lambda r:len(r[2])>=10)); print("no language tag       ",rate(lambda r:not r[2]))
print("same, only datasets created before 2024 (when scripts were normal):"); old=lambda r:r[3]<"2024"
print("  English only",rate(lambda r:old(r) and r[2]==["en"]),"| one other",rate(lambda r:old(r) and len(r[2])==1 and r[2]!=["en"]),"| 2-9",rate(lambda r:old(r) and 2<=len(r[2])<=9),"| 10+",rate(lambda r:old(r) and len(r[2])>=10))
c=collections.Counter(l for r in rows for l in r[2]); k=collections.Counter(l for r in rows if r[1] for l in r[2]); names=dict(en="English",zh="Chinese",es="Spanish",fr="French",hi="Hindi",bn="Bengali",ta="Tamil",te="Telugu",mr="Marathi",gu="Gujarati",kn="Kannada",ml="Malayalam",pa="Punjabi",ur="Urdu",sw="Swahili",yo="Yoruba",ha="Hausa",ig="Igbo",am="Amharic",ne="Nepali",si="Sinhala",**{"as":"Assamese","or":"Odia"})
print("share of each language's datasets that are script-based:"); print("  "+"; ".join(f"{names[l]} {k[l]}/{c[l]} ({100*k[l]/c[l]:.0f}%)" for l in names if c[l]))
