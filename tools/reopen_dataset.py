"""Find a working way to open a Hugging Face dataset whose loading script is no longer supported.

  python reopen_dataset.py <owner/name>

The program tries two routes and prints a command that you can paste into your own code:
  1. the converted copy (Parquet) that the Hub may have made, and
  2. the dataset's own files, read with the standard readers of the `datasets` library.
It opens one row to make sure that a route works. A copy can be incomplete, so the program also compares its
subsets with those that the loading script defines. The script is only read as text: no code from the dataset is ever run.
Needs: datasets (4 or newer), huggingface_hub, requests.
"""
import collections, json, logging, os, re, sys, time

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1"); os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
import datasets, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from script_subsets import script, layout, norm
datasets.disable_progress_bars(); logging.disable(logging.CRITICAL)

# file types that a standard reader can open: (reader, pattern)
TYPES = (("parquet", r"\.parquet$"), ("json", r"\.(jsonl?|ndjson)(\.(gz|bz2|xz|zst|lz4))?$"), ("csv", r"\.(csv|tsv)(\.(gz|bz2|xz|zst))?$"), ("arrow", r"\.(arrow|feather)$"),
         ("text", r"\.txt(\.(gz|bz2|xz|zst))?$"), ("webdataset", r"\.tar$"), ("zip", r"\.zip$"), ("imagefolder", r"\.(jpe?g|png|webp|gif)$"), ("audiofolder", r"\.(wav|mp3|flac|ogg|opus)$"),
         ("videofolder", r"\.(mp4|webm|mkv|avi)$"))
NOT_DATA = re.compile(r"(?i)(dataset_infos?|config|package|vocab|requirements|license|readme|dummy|stats|checksums?|metadata_schema|languages?)[^/]*\.(json|txt|csv|zip)$")
NETWORK = re.compile(r"(?i)connect|timed? ?out|reset|429|too many|50[234]|server disconnected|remote end")


def files(name, version="main"):
    """[(size, path)] of all files, or None if this version does not exist."""
    out, url = [], f"https://huggingface.co/api/datasets/{name}/tree/{version}?recursive=true"
    while url:
        for k in range(8):
            try: r = requests.get(url, timeout=30)
            except requests.RequestException: time.sleep(1 + k); continue
            if r.status_code == 429: time.sleep(int(r.headers.get("Retry-After", "30")) + 1); continue
            break
        else: raise SystemExit("The Hub cannot be reached at the moment. Please try again later.")
        if r.status_code == 404: return None
        if r.status_code in (401, 403): raise SystemExit("This dataset is restricted. Ask its owner for access first." if version == "main" else "No access.")
        out += [(x.get("size", 0), x["path"]) for x in r.json() if x.get("type") == "file"]; url = r.links.get("next", {}).get("url")
    return out


def one_row(reader, path, **more):
    """Open a file and read its first row. Returns (column names, error)."""
    for k in range(7):
        try:
            d = datasets.load_dataset(reader, data_files=path, split="train", streaming=True, **more)
            try: d = d.decode(False)   # do not decode pictures or sound
            except Exception: pass
            row = next(iter(d), None); return (list(row), "") if row else (None, "the file has no rows")
        except Exception as e:
            err = " ".join(str(e).split())[:160]
            if NETWORK.search(err) and k < 6: time.sleep(2 * (k + 1)); continue
            return None, err


def literal(path): return re.sub(r"([\[\*\?])", r"[\1]", path)   # these characters would be read as wildcards
def command(reader, path, more): return "load_dataset(\n    " + json.dumps(reader) + ",\n    data_files=" + json.dumps(path) + "".join(f",\n    {k}={v!r}" for k, v in more.items()) + ",\n)"


def script_text(name):
    for k in range(7):
        try: r = requests.get(f"https://huggingface.co/datasets/{name}/resolve/main/{name.split('/')[-1]}.py", timeout=30); return r.text if r.ok else ""
        except requests.RequestException: time.sleep(1 + k)
    return ""


def missing_subsets(name, F):
    """Subsets that the script defines but the copy does not have: (number in the script or None, missing names)."""
    how, names, _ = script(script_text(name) or "x=1")
    if not names or len(names) < 2: return None, []
    have = {norm(c) for c in layout([(p, 0) for p in F])}; return len(names), [n for n in names if norm(n) not in have]


def converted_copy(name):
    F = [p for _, p in files(name, "refs%2Fconvert%2Fparquet") or [] if p.endswith(".parquet")]
    if not F: return dict(works=False, note="The Hub has no converted copy.")
    partial = any(re.search(r"(^|/)partial", p) for p in F); defined, missing = missing_subsets(name, F); path = f"hf://datasets/{name}@refs%2Fconvert%2Fparquet/{literal(F[0])}"; cols, err = one_row("parquet", path); parts = sorted({"/".join(p.split("/")[:-1]) for p in F})
    return dict(works=bool(cols), partial=partial, defined=defined, missing=missing, parts=parts, columns=cols, note=err, command=command("parquet", f"hf://datasets/{name}@refs%2Fconvert%2Fparquet/{parts[0]}/*.parquet", {}))


def own_files(name, F):
    groups = collections.defaultdict(list)
    for size, p in F:
        if size > 100 and not p.endswith((".py", ".md", ".gitattributes")) and not NOT_DATA.search(p): groups[next((r for r, c in TYPES if re.search(c, p, re.I)), "other")].append((size, p))
    if not groups: return dict(works=False, note="Nothing but the script is left, so there is no data to open.")
    main = max(groups, key=lambda k: sum(s for s, _ in groups[k])); G = sorted(groups[main]); note = ""   # the type that holds the most bytes is most likely the main data
    if main == "other": return dict(works=False, note="The main data is stored in a format that needs its own software: " + ", ".join(sorted({os.path.splitext(p)[1] for _, p in G})[:6]))
    for size, p in dict.fromkeys([G[len(G) // 4], G[len(G) // 2], G[0]]):
        path, reader, more = f"hf://datasets/{name}/{literal(p)}", main, {}
        if main == "zip":   # look inside the archive
            import zipfile; from huggingface_hub import HfFileSystem
            inside = None
            for k in range(8):
                try: inside = [q for q in zipfile.ZipFile(HfFileSystem(skip_instance_cache=True).open(f"datasets/{name}/{p}")).infolist() if q.file_size > 50 and not q.is_dir() and "__MACOSX" not in q.filename]; break
                except Exception as e:
                    note = " ".join(str(e).split())[:160]
                    if not NETWORK.search(note): break
                    time.sleep(2 * (k + 1))
            if inside is None: continue
            H = collections.defaultdict(list); [H[next((r for r, c in TYPES if r not in ("zip", "webdataset") and re.search(c, q.filename, re.I)), "other")].append(q) for q in inside]
            reader = max(H, key=lambda k: sum(q.file_size for q in H[k])) if H else "other"
            if reader == "other": note = "The archive holds a format that needs its own software."; continue
            p = min(H[reader], key=lambda q: q.file_size).filename; path = f"zip://{p}::{path}"
        if re.search(r"\.tsv(\.|$)", p, re.I): more = {"delimiter": "\t"}
        cols, note = one_row(reader, path, **more)
        if cols:
            folder, end = os.path.split(p)[0], re.search(r"(\.[a-z0-9]+(\.(gz|bz2|xz|zst|lz4))?)$", p, re.I)[1]; every = path if main == "zip" else f"hf://datasets/{name}/" + (literal(folder) + "/" if folder else "") + "*" + end
            return dict(works=True, reader=reader, tested=path, columns=cols, files_of_this_type=len(G), command=command(reader, every, more))
    return dict(works=False, note=note)


def why(note): return "not usable with the standard reader, because some lines are too long. Read the file line by line with Python instead." if "CAPACITY" in (note or "") else "The connection to the Hub failed several times, so this route could not be checked. Please try again." if NETWORK.search(note or "") else "not usable. " + (note or "")


def reopen(name):
    F = files(name)
    if F is None: raise SystemExit("There is no public dataset with this name.")
    script = f"{name.split('/')[-1]}.py"; return dict(dataset=name, has_script=any(p == script for _, p in F), copy=converted_copy(name), own=own_files(name, F))


if __name__ == "__main__":
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    r = reopen(sys.argv[1].replace("https://huggingface.co/datasets/", "").strip("/")); b, o = r["copy"], r["own"]
    print(f"\n{r['dataset']}: " + ("depends on a loading script, so it no longer opens by name." if r["has_script"] else "has no loading script. Opening it by name may work as usual."))
    state = lambda b: "works, but the Hub marks it as holding ONLY PART of the data." if b["partial"] else f"works, but it is INCOMPLETE. Missing subsets ({len(b['missing'])} of {b['defined']}): {', '.join(b['missing'][:12])}{' ...' if len(b['missing']) > 12 else ''}." if b["missing"] else f"works, and all {b['defined']} subsets of the script are there." if b["defined"] else "works."
    print("\n1. Converted copy on the Hub: " + (state(b) + f" Columns: {', '.join(b['columns'][:8])}\n   Parts: {', '.join(b['parts'][:6])}{' ...' if len(b['parts']) > 6 else ''}\n\n{b['command']}" if b["works"] else why(b["note"])))
    print("\n2. The dataset's own files: " + (f"work. Columns: {', '.join(o['columns'][:8])}\n   Tested with one of {o['files_of_this_type']} files of the main type. Other folders can be opened in the same way.\n\n{o['command']}" if o["works"] else why(o["note"])) + "\n")
