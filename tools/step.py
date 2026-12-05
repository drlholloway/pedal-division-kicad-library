import re
def load(path):
    txt = open(path, errors="ignore").read()
    head, data = txt.split("DATA;", 1)
    ents = {}
    for m in re.finditer(r"#(\d+)\s*=\s*(.*?);\s*(?=#\d+\s*=|ENDSEC)", data, re.S):
        ents[int(m.group(1))] = " ".join(m.group(2).split())
    return txt, ents
def refs(s): return [int(x) for x in re.findall(r"#(\d+)", s)]
def typ(s): return re.match(r"\(?\s*([A-Z_0-9]+)", s).group(1)
def points(ents, root, cache={}):
    seen, stack, pts = set(), [root], []
    while stack:
        i = stack.pop()
        if i in seen or i not in ents: continue
        seen.add(i); s = ents[i]
        if s.startswith("CARTESIAN_POINT"):
            pts.append(tuple(float(v) for v in re.findall(r"-?\d+\.?\d*(?:[eE][-+]?\d+)?", s.split(",", 1)[1])[:3]))
        else: stack.extend(refs(s))
    return pts
