"""Colored copies of two Pedal Division 3D models (geometry untouched):
  694106301002.stp  -> 694106301002-colored.stp   (Würth DC jack: per-body colors)
  ck-6.35-308.step  -> ck-6.35-308-colored.step   (Tayda A-6976 jack: the single mesh shell split into body / bushing / pins)
Usage: python3 recolor.py <3d_models dir> <out dir> [debug]"""
import re, sys, os
from step import load, refs, typ, points
src, out = sys.argv[1], sys.argv[2]
debug = len(sys.argv) > 3
BLACK, METAL, NICKEL = (0.10, 0.10, 0.11), (0.62, 0.62, 0.60), (0.55, 0.55, 0.53)
DBG = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 0.5, 0)]

# ---- DC jack -------------------------------------------------------------------------------------
txt, ents = load(os.path.join(src, "694106301002.stp"))
def colour_of(styled):
    seen, stack = set(), [refs(ents[styled])[0]]
    while stack:
        i = stack.pop()
        if i in seen: continue
        seen.add(i)
        if ents[i].startswith("COLOUR_RGB"): return i
        stack.extend(refs(ents[i]))
styled = sorted(i for i, s in ents.items() if typ(s) == "STYLED_ITEM")
plan = {}
for n, i in enumerate(styled):
    tgt = refs(ents[i])[-1]; p = points(ents, tgt)
    ext = [max(q[a] for q in p) - min(q[a] for q in p) for a in range(3)]
    kind = typ(ents[tgt])
    col = DBG[n] if debug else (BLACK if i in (3871, 2372) else METAL)   # 3871 = molded housing, 2372 = its rear cap; the rest are contacts
    plan[colour_of(i)] = col
    print("DC styled", i, "->", tgt, kind, "pts", len(p), "extent", [round(e, 2) for e in ext], "color", col)
for cid, col in plan.items():
    txt, n = re.subn(r"(#%d\s*=\s*COLOUR_RGB\s*\(\s*'[^']*'\s*,)[^)]*\)" % cid, lambda m: m.group(1) + " %g, %g, %g )" % col, txt)
    assert n == 1, cid
open(os.path.join(out, "694106301002-colored.stp"), "w").write(txt)

# ---- audio jack ----------------------------------------------------------------------------------
txt, ents = load(os.path.join(src, "ck-6.35-308.step"))
shell = next(i for i, s in ents.items() if typ(s) == "CLOSED_SHELL")
groups = {"body": [], "bushing": [], "pins": []}
for f in refs(ents[shell]):
    p = points(ents, f)                      # includes the plane's origin, which lies on the face
    xs, zs = [q[0] for q in p], [q[2] for q in p]
    if min(zs) < -4.9: groups["pins"].append(f)
    elif min(xs) < -7.6: groups["bushing"].append(f)
    else: groups["body"].append(f)
print({k: len(v) for k, v in groups.items()})
nid = max(ents) + 1
new, styled_ids = [], []
for name, col in (("body", BLACK), ("bushing", NICKEL), ("pins", METAL)):
    psa = nid; nid += 7
    new.append("#%d=PRESENTATION_STYLE_ASSIGNMENT((#%d));" % (psa, psa + 1))
    new.append("#%d=SURFACE_STYLE_USAGE(.BOTH.,#%d);" % (psa + 1, psa + 2))
    new.append("#%d=SURFACE_SIDE_STYLE('',(#%d));" % (psa + 2, psa + 3))
    new.append("#%d=SURFACE_STYLE_FILL_AREA(#%d);" % (psa + 3, psa + 4))
    new.append("#%d=FILL_AREA_STYLE('',(#%d));" % (psa + 4, psa + 5))
    new.append("#%d=FILL_AREA_STYLE_COLOUR('',#%d);" % (psa + 5, psa + 6))
    new.append("#%d=COLOUR_RGB('',%g,%g,%g);" % ((psa + 6,) + col))
    for f in groups[name]:                   # one styled item per face, sharing the group's style
        new.append("#%d=STYLED_ITEM('',(#%d),#%d);" % (nid, psa, f)); styled_ids.append(nid); nid += 1
ctx = refs(ents[next(i for i, t in ents.items() if typ(t) == "MANIFOLD_SURFACE_SHAPE_REPRESENTATION")])[-1]
new.append("#%d=MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(%s),#%d);" % (nid, ",".join("#%d" % x for x in styled_ids), ctx))
old_styled = next(i for i, t in ents.items() if typ(t) == "STYLED_ITEM")
txt, n = re.subn(r"#%d\s*=.*?;\s*" % old_styled, "", txt, count=1, flags=re.S); assert n == 1
i = txt.rindex("ENDSEC;")
txt = txt[:i] + "\n".join(new) + "\n" + txt[i:]
open(os.path.join(out, "ck-6.35-308-colored.step"), "w").write(txt)
