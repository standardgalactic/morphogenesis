"""Renderer-independent structural descriptors and layout measurements."""
from collections import Counter, defaultdict
from math import isfinite


def spatial_metrics(scene):
    """Packing of conservative station XY envelopes, not solid compactness."""
    boxes=[s["bounds"] for s in scene["stations"] if "bounds" in s]
    if not boxes:
        raise ValueError("No station envelopes")
    areas=[]
    for lo,hi in boxes:
        if any(not isfinite(x) for x in (*lo,*hi)) or any(hi[i]<=lo[i] for i in (0,1)):
            raise ValueError("Invalid station envelope")
        areas.append((hi[0]-lo[0])*(hi[1]-lo[1]))
    for i,(lo,hi) in enumerate(boxes):
        for a,b in boxes[:i]:
            if all(min(hi[j],b[j])>max(lo[j],a[j]) for j in (0,1)):
                raise ValueError("Overlapping station envelopes")
    width=max(hi[0] for lo,hi in boxes)-min(lo[0] for lo,hi in boxes)
    depth=max(hi[1] for lo,hi in boxes)-min(lo[1] for lo,hi in boxes)
    envelope=width*depth
    return dict(footprint_width=width,footprint_depth=depth,
                station_area=sum(areas),envelope_area=envelope,
                packing=min(1.,sum(areas)/envelope))


def graph_descriptors(recipe):
    """Typed rooted forest, invariant under station renaming and reordering."""
    import json
    by_id={s["id"]:s for s in recipe["stations"]}
    children=defaultdict(list)
    for s in by_id.values():
        children[s["source"]].append(s["id"])
    shapes={}
    paths={}
    depths={}
    def visit(node,path):
        kind=by_id[node]["kind"]
        path=path+(kind,)
        paths[node]=path
        depths[node]=len(path)
        shapes[node]=(kind,tuple(sorted(visit(child,path) for child in children[node])))
        return shapes[node]
    for root in children["drive"]:
        visit(root,())
    if len(shapes)!=len(by_id):
        raise ValueError("Graph is not a rooted forest")
    structural,parameters=Counter(),Counter()
    for name,s in by_id.items():
        kind=s["kind"]
        source="drive" if s["source"]=="drive" else by_id[s["source"]]["kind"]
        structural[("kind",kind)]+=1
        structural[("edge",source,kind)]+=1
        structural[("subtree",shapes[name])]+=1
        for key,value in sorted(s.get("parameters",{}).items()):
            parameters[(paths[name],shapes[name],key,json.dumps(value,sort_keys=True,separators=(",",":")))]+=1
    pairs=matches=0
    for group in children.values():
        counts=Counter(shapes[n] for n in group)
        pairs+=len(group)*(len(group)-1)//2
        matches+=sum(c*(c-1)//2 for c in counts.values())
    return dict(depth=max(depths.values()),families=len({s["kind"] for s in by_id.values()}-{"ratio"}),
                branch_pairs=pairs,repeated_branch_pairs=matches,
                regularity=matches/pairs if pairs else 0.),structural,parameters


def multiset_distance(a,b):
    """Weighted Jaccard distance between nonnegative count dictionaries."""
    keys=a.keys()|b.keys()
    total=sum(max(a.get(k,0),b.get(k,0)) for k in keys)
    return 1-sum(min(a.get(k,0),b.get(k,0)) for k in keys)/total if total else 0.
