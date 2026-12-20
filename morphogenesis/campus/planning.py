"""Partition a corpus without duplicating works or losing cross-building links."""
from dataclasses import dataclass, asdict
from hashlib import sha256
from math import ceil


@dataclass(frozen=True)
class Building:
    identifier: str
    collection: str
    title: str
    keys: tuple
    x: float
    y: float
    width: float = 12.
    depth: float = 16.


def plan_campus(index, capacity=60, max_buildings=32):
    if type(capacity) is not int or not 1 <= capacity <= 120:
        raise ValueError("Building capacity must lie in [1, 120]")
    if type(max_buildings) is not int or not 1 <= max_buildings <= 32:
        raise ValueError("Building budget must lie in [1, 32]")
    groups=index.collections()
    count=sum(ceil(len(records)/capacity) for records in groups.values())
    if not 1 <= count <= max_buildings:
        raise ValueError(f"Predicted {count} buildings exceeds or falls outside budget")
    buildings=[]
    owner={}
    for collection,records in groups.items():
        chunks=[records[i:i+capacity] for i in range(0,len(records),capacity)]
        digest=sha256(collection.encode("utf-8")).hexdigest()[:16]
        for i,chunk in enumerate(chunks,1):
            identifier=f"building_{digest}_{i:02d}"
            title=collection if len(chunks)==1 else f"{collection} {i}"
            slot=len(buildings)
            # Two rows on either side of a central pedestrian axis.
            building=Building(identifier,collection,title,tuple(r.key for r in chunk),
                              -10. if slot%2==0 else 10.,20.*(slot//2))
            buildings.append(building)
            for r in chunk:
                owner[r.key]=identifier
    if len(owner)!=len(index.records):
        raise ValueError("Document assignment mismatch")
    links=[]
    for record in index.records:
        for key in record.references:
            if key in owner and owner[record.key]!=owner[key]:
                links.append({"source":record.key,"destination":key,
                              "source_building":owner[record.key],
                              "destination_building":owner[key]})
    return tuple(buildings),tuple(links)


def building_records(index,building):
    keys=set(building.keys)
    records=[]
    for key in building.keys:
        data=index.get(key).manifest()
        # The existing local scene compiler rejects unresolved references.
        # Cross-building edges are retained in the campus manifest instead.
        data["references"]=[target for target in data["references"] if target in keys]
        records.append(data)
    return records


def campus_manifest(index,buildings,links):
    return {"schema_version":1,"documents":len(index.records),
            "buildings":[asdict(b) for b in buildings],
            "cross_building_references":list(links)}
