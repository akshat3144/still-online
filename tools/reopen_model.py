"""Reopen a model whose weights exist only in TensorFlow (tf_model.h5) or JAX/Flax (flax_model.msgpack) format.

Transformers 5 no longer reads these files. Both are ordinary containers, so they can be read with standard readers
(HDF5 and MessagePack), without TensorFlow, Flax or the old library, and without running any code from the model's author.
The weights only need new names, and some matrices have to be turned (transposed). The rules below are general; they are
the ones the last version 4 used for its own conversion, written again here in a few lines.

  python reopen_model.py <owner/model> <output folder>     converts the model and saves it as model.safetensors
"""
import io, json, os, re, sys, time
import numpy as np, requests

SESSION = requests.Session(); SESSION.headers["User-Agent"] = "research-pilot"


def _get(url, tries=9, **kw):
    global SESSION
    for k in range(tries):
        try: r = SESSION.get(url, timeout=30, **kw)
        except requests.RequestException:
            SESSION = requests.Session(); SESSION.headers["User-Agent"] = "research-pilot"; time.sleep(min(8, 1 + k)); continue
        if r.status_code == 429: time.sleep(int(r.headers.get("Retry-After", "20")) + 1); continue
        if r.status_code >= 500: time.sleep(1 + k); continue
        return r
    raise IOError("unreachable: " + url[:90])


class RemoteFile(io.RawIOBase):
    """Read-only remote file that fetches only the blocks it needs, so weights can be listed without a full download."""
    def __init__(self, repo, name, block=1 << 16):
        self.src = f"https://huggingface.co/{repo}/resolve/main/{name}"; self._resolve(); self.block, self.pos, self.cache, self.fetched = block, 0, {}, 0
    def _resolve(self):
        r = _get(self.src, headers={"Range": "bytes=0-0"}); self.url = r.url; self.size = int(r.headers["Content-Range"].split("/")[1])
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, o, w=0): self.pos = o if w == 0 else self.pos + o if w == 1 else self.size + o; return self.pos
    def _blk(self, b):
        if b not in self.cache:
            a = b * self.block; r = _get(self.url, headers={"Range": f"bytes={a}-{min(self.size, a + self.block) - 1}"})
            if r.status_code in (401, 403): self._resolve(); r = _get(self.url, headers={"Range": f"bytes={a}-{min(self.size, a + self.block) - 1}"})
            self.cache[b] = r.content; self.fetched += len(r.content)
            if len(self.cache) > 600: self.cache.pop(next(iter(self.cache)))
        return self.cache[b]
    def read(self, n=-1):
        n = self.size - self.pos if n is None or n < 0 else min(n, self.size - self.pos)
        if n <= 0: return b""
        out, p, end = [], self.pos, self.pos + n
        while p < end: b = p // self.block; d = self._blk(b); s = p - b * self.block; t = min(len(d), end - b * self.block); out.append(d[s:t]); p = b * self.block + t
        self.pos = end; return b"".join(out)
    def readinto(self, buf): d = self.read(len(buf)); buf[:len(d)] = d; return len(d)


# ---------- the two old containers ----------
def list_h5(f):
    """[(name, shape, reader)] for every weight in a Keras HDF5 weight file."""
    import h5py
    h = h5py.File(f, "r"); h = h["model_weights"] if "model_weights" in h else h
    def attr(g, k):
        if k in g.attrs: v = list(g.attrs[k])
        else:
            v, i = [], 0
            while f"{k}{i}" in g.attrs: v += list(g.attrs[f"{k}{i}"]); i += 1
        return [x.decode("utf8") if isinstance(x, bytes) else str(x) for x in v]
    out = []
    for l in attr(h, "layer_names") + (["top_level_model_weights"] if "top_level_model_weights" in h else []):   # the last group holds weights that belong to no layer
        for w in attr(h[l], "weight_names"): d = h[l][w]; out.append((w, tuple(d.shape), (lambda d=d: d[()])))
    return out


def list_msgpack(f):
    """[(name, shape, reader)] for every array in a Flax MessagePack file, skipping over the numbers themselves."""
    U = lambda n: int.from_bytes(f.read(n), "big"); out = []
    def item(path):
        b = f.read(1)[0]
        if b <= 0x7F: return b
        if b >= 0xE0: return b - 256
        if 0x80 <= b <= 0x8F or b in (0xDE, 0xDF):
            M = {}
            for _ in range(b & 15 if b < 0x90 else U(2 if b == 0xDE else 4)): k = item(()); k = k.decode() if isinstance(k, bytes) else str(k); M[k] = item(path + (k,))
            if "__msgpack_chunked_array__" in M:   # a very large table is stored in several pieces: join them again
                shape = tuple(M["shape"][str(q)] for q in range(len(M["shape"]))); head = "/".join(path) + "/chunks/"; parts = [e for e in out if e[0].startswith(head)]; parts.sort(key=lambda e: int(e[0].rsplit("/", 1)[1])); out[:] = [e for e in out if not e[0].startswith(head)]
                out.append(("/".join(path), shape, lambda parts=parts, shape=shape: np.concatenate([e[2]().ravel() for e in parts]).reshape(shape)))
            return M
        if 0x90 <= b <= 0x9F or b in (0xDC, 0xDD): return [item(path) for _ in range(b & 15 if b < 0xA0 else U(2 if b == 0xDC else 4))]
        if 0xA0 <= b <= 0xBF or b in (0xD9, 0xDA, 0xDB, 0xC4, 0xC5, 0xC6): return f.read(b & 31 if b < 0xC0 else U({0xD9: 1, 0xDA: 2, 0xDB: 4, 0xC4: 1, 0xC5: 2, 0xC6: 4}[b]))
        if b in (0xC0, 0xC2, 0xC3): return {0xC0: None, 0xC2: False, 0xC3: True}[b]
        if b in (0xCA, 0xCB): return f.read(4 if b == 0xCA else 8)
        if 0xCC <= b <= 0xCF: return U(1 << (b - 0xCC))
        if 0xD0 <= b <= 0xD3: n = 1 << (b - 0xD0); return int.from_bytes(f.read(n), "big", signed=True)
        n = {0xD4: 1, 0xD5: 2, 0xD6: 4, 0xD7: 8, 0xD8: 16}.get(b) or U({0xC7: 1, 0xC8: 2, 0xC9: 4}[b]); code = f.read(1)[0]; start = f.tell()
        if code in (1, 3):   # an array: (shape, type, raw numbers)
            f.read(1); s = f.read(1)[0]; shape = tuple(item(()) for _ in range(s & 15)); t = item(()).decode(); q = f.read(1)[0]; m = U({0xC4: 1, 0xC5: 2, 0xC6: 4}[q]); at = f.tell()
            def rd(at=at, m=m, t=t, shape=shape):
                f.seek(at); raw = f.read(m)
                if t == "bfloat16": return (np.frombuffer(raw, np.uint16).astype(np.uint32) << 16).view(np.float32).reshape(shape)
                return np.frombuffer(raw, np.dtype(t)).reshape(shape)
            out.append(("/".join(path), shape, rd))
        f.seek(start + n); return None
    item(()); return out


# ---------- general renaming rules ----------
def from_tf(name, nd):
    n = name.replace(":0", ""); n = re.sub(r"/[^/]*___([^/]*)/", r"/\1/", n).replace("_._", "/"); n = re.sub(r"//+", "/", n).split("/"); n = n[1:] if len(n) > 1 else n; last = n[-1]
    turn = (3, 2, 0, 1) if last == "kernel" and nd == 4 else (2, 1, 0) if last in ("kernel", "pointwise_kernel", "depthwise_kernel") and nd == 3 else (1, 0) if nd == 2 and (last in ("kernel", "pointwise_kernel", "depthwise_kernel") or "emb_projs" in n or "out_projs" in n) else None
    n[-1] = {"kernel": "weight", "embeddings": "weight", "gamma": "weight", "beta": "bias", "pointwise_kernel": "pointwise.weight", "depthwise_kernel": "depthwise.weight", "moving_mean": "running_mean", "moving_variance": "running_var", "weight_g": "parametrizations.weight.original0", "weight_v": "parametrizations.weight.original1"}.get(last, last)
    return ".".join(n), turn


def from_flax(name, nd):
    n = name.split("/"); n = n[1:] if n[0] in ("params", "batch_stats") else n; last = n[-1]
    turn = (3, 2, 0, 1) if last == "kernel" and nd == 4 else (2, 1, 0) if last == "kernel" and nd == 3 else (1, 0) if last == "kernel" and nd == 2 else None
    n[-1] = {"kernel": "weight", "scale": "weight", "embedding": "weight", "mean": "running_mean", "var": "running_var", "weight_g": "parametrizations.weight.original0", "weight_v": "parametrizations.weight.original1"}.get(last, last)
    return ".".join(n), turn


def unstack(weights):
    """Some JAX models keep the same weight of all layers stacked in one table (a path part such as "FlaxBartDecoderLayers"). Split it into one table per layer."""
    for name, shape, rd in weights:
        if not re.search(r"(^|/)Flax\w+Layers(/|$)", name): yield name, shape, rd; continue
        box = {}
        def one(i, rd=rd, box=box):
            if "a" not in box: box["a"] = rd()
            return box["a"][i]
        for i in range(shape[0]): yield re.sub(r"(^|/)Flax\w+Layers(/|$)", rf"\g<1>{i}\g<2>", name), tuple(shape[1:]), (lambda i=i, one=one: one(i))


def match(weights, target, prefix, rule):
    """Pair old weights with the names and shapes the current model expects. Returns {new name: (reader, turn, shape)} and the leftovers."""
    done, extra, spare = {}, [], {}
    for name, shape, rd in unstack(weights):
        n, turn = rule(name, len(shape)); s = tuple(shape[i] for i in turn) if turn else tuple(shape); ok = None
        for c in (n, f"{prefix}.{n}", n[len(prefix) + 1:] if prefix and n.startswith(prefix + ".") else n, n.split(".", 1)[-1], ".".join(n.split(".")[:1] + n.split(".")[2:])):   # the last two drop the outer name of a saved base model, and the inner name in a pair of models
            if c in target:
                if tuple(target[c]) == s: ok = (c, turn, None)
                elif tuple(target[c]) == tuple(shape): ok = (c, None, None)
                elif tuple(x for x in target[c] if x != 1) == tuple(x for x in s if x != 1): ok = (c, turn, tuple(target[c]))
                if ok: break
        if ok: done[ok[0]] = (rd, ok[1], ok[2])
        else: extra.append(name)
        if n.endswith(".decoder.bias"): spare[n.replace(".decoder.bias", ".bias")] = (rd, None, None)
    for k in done:   # ALBERT in TensorFlow stores two output offsets; the one in use is "decoder/bias", the other stays empty
        for c, v in spare.items():
            if k == c or k.endswith("." + c) or c.endswith("." + k): done[k] = v
    if "shared.weight" in done:   # T5-like models: encoder and decoder read the same word table as the model itself
        for k in target:
            if k.endswith("embed_tokens.weight") and k not in done and tuple(target[k]) == tuple(target["shared.weight"]): done[k] = done["shared.weight"]
    return done, extra


def take(rd, turn, shape):
    a = rd(); a = a.transpose(turn) if turn else a; a = a.reshape(shape) if shape is not None else a; return np.ascontiguousarray(a) if a.ndim else np.array(a)   # single numbers must stay single numbers


def file_names(model, tensors):
    """Newer versions rename parts of some models while they open them. This gives the names as they stand in a model file: {name inside: {name in the file: shape}}."""
    try: from transformers.core_model_loading import revert_weight_conversion as back
    except ImportError: back = None
    out = {}
    for k, t in tensors.items():
        plain = lambda a: re.sub(r"\.beta$", ".bias", re.sub(r"\.gamma$", ".weight", a)) if k.endswith((".weight", ".bias")) else a   # very old names; the library reads the usual ones too
        try: out[k] = {plain(a): tuple(b.shape) for a, b in back(model, {k: t}).items()} if back else {k: tuple(t.shape)}
        except Exception: out[k] = {k: tuple(t.shape)}
    return out


def expected(repo, arch=None):
    """Names and shapes the current library expects for this model, built from its settings without any weights."""
    import torch, transformers; from transformers import AutoConfig
    cfg = AutoConfig.from_pretrained(repo)
    if getattr(cfg, "output_attentions", False): cfg._attn_implementation = "eager"   # the default way of computing attention cannot return it
    a = re.sub(r"^(TF|Flax)", "", arch or (cfg.architectures or ["AutoModel"])[0]); cls = getattr(transformers, a, None)
    with torch.device("meta"): model = cls(cfg) if cls else transformers.AutoModel.from_config(cfg)
    buf = {k for k, _ in model.named_buffers()}; tied = set(); seen = {}
    for k, v in model.named_parameters(remove_duplicate=False):
        if id(v) in seen: tied.add(k)
        seen.setdefault(id(v), k)
    try: tied |= {k for k in (getattr(model, "all_tied_weights_keys", None) or {})}
    except Exception: pass
    par, buf = file_names(model, dict(model.named_parameters(remove_duplicate=False))), file_names(model, dict(model.named_buffers()))
    return {a: s for v in par.values() for a, s in v.items()}, {a: s for v in buf.values() for a, s in v.items()}, {a for k in tied for a in par.get(k, buf.get(k, {k: 0}))}, model.base_model_prefix, type(model).__name__, model


def old_files(repo):
    j = _get(f"https://huggingface.co/api/models/{repo}?blobs=true").json(); F = {f["rfilename"]: f.get("size") or 0 for f in j.get("siblings", [])}
    return {p: s for p, s in F.items() if re.match(r"^(tf_model|flax_model)[^/]*\.(h5|msgpack)$", p)}, F


def list_weights(repo, names):
    W, R = [], []
    for p in sorted(names): f = RemoteFile(repo, p); R.append(f); W += list_h5(f) if p.endswith(".h5") else list_msgpack(f)
    return W, R


if __name__ == "__main__":
    repo, out = sys.argv[1], sys.argv[2]; old, _ = old_files(repo); h5 = [p for p in old if p.endswith(".h5")]; names = h5 or list(old); W, _ = list_weights(repo, names)
    par, buf, tied, pre, cls, model = expected(repo); m, extra = match(W, {**buf, **par}, pre, from_tf if h5 else from_flax); miss = [k for k in par if k not in m and k not in tied]
    from safetensors.numpy import save_file
    os.makedirs(out, exist_ok=True); save_file({k: take(*v) for k, v in m.items()}, os.path.join(out, "model.safetensors"), metadata={"format": "pt"}); model.config.save_pretrained(out)
    print(json.dumps(dict(model=repo, opened_as=cls, weights_read=len(W), placed=len(m), missing=miss[:5], not_used=extra[:5])))
