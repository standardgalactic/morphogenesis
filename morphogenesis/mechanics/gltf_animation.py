"""Combine disjoint, synchronized rotation clips in a generated GLB.

Only used for our own rigid rotor exports; not a general animation merger.
"""
import json
import struct


def read_glb(path):
    data=path.read_bytes()
    magic,version,length,size,kind=struct.unpack("<4sIIII",data[:20])
    if magic!=b"glTF" or version!=2 or length!=len(data) or kind!=0x4E4F534A:
        raise ValueError("Invalid GLB container")
    return json.loads(data[20:20+size]),data[20+size:]


def write_glb(path, doc, tail):
    raw=json.dumps(doc,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    raw+=b" "*(-len(raw)%4)
    path.write_bytes(struct.pack("<4sIIII",b"glTF",2,20+len(raw)+len(tail),
                                 len(raw),0x4E4F534A)+raw+tail)


def merge_rotor_clips(path, names):
    doc,tail=read_glb(path)
    clips=doc.get("animations",[])
    if len(clips)<=1:
        return
    merged={"name":"Coupled rotation","samplers":[],"channels":[]}
    targets=set()
    for clip in clips:
        offset=len(merged["samplers"])
        merged["samplers"].extend(clip["samplers"])
        for ch in clip["channels"]:
            target=ch["target"]
            name=doc["nodes"][target["node"]]["name"]
            if target["path"]!="rotation" or name in targets or name not in names:
                raise ValueError("Cannot merge non-disjoint rotor clips")
            targets.add(name)
            merged["channels"].append({**ch,"sampler":ch["sampler"]+offset})
    if targets!=set(names):
        raise ValueError("Rotor clips do not cover the assembly")
    doc["animations"]=[merged]
    write_glb(path,doc,tail)


def synchronized_clip(path, expected, duration, mesh_count, name="Slider crank"):
    """Merge disjoint transform channels from our own generated GLB."""
    doc,tail=read_glb(path)
    clips=doc.get("animations",[])
    if not clips:
        raise ValueError("No animation exported")
    merged={"name":name,"channels":[],"samplers":[]}
    seen=set()
    moving={name for name,_ in expected}
    for clip in clips:
        offset=len(merged["samplers"])
        merged["samplers"].extend(clip["samplers"])
        for channel in clip["channels"]:
            target=channel["target"]
            key=(doc["nodes"][target["node"]]["name"],target["path"])
            if key in seen or key[0] not in moving or key[1] not in ("translation","rotation","scale"):
                raise ValueError(f"Unexpected or duplicate animation channel: {key}")
            seen.add(key)
            if key in expected:
                sampler=clip["samplers"][channel["sampler"]]
                accessor=doc["accessors"][sampler["input"]]
                span=accessor["max"][0]-accessor["min"][0]
                if abs(span-duration)>1e-4 or accessor["count"]<3:
                    raise ValueError(f"Incorrect duration or sampling: {key}")
            merged["channels"].append({**channel,"sampler":channel["sampler"]+offset})
    if not expected<=seen or len(doc.get("meshes",[]))!=mesh_count:
        raise ValueError(f"Export lost parts or tracks: {expected-seen}")
    doc["animations"]=[merged]
    write_glb(path,doc,tail)
    return dict(clips=1,channels=len(seen),required_channels=len(expected),meshes=mesh_count)


def validate_glb(path, names, duration):
    """Check the serialized clip, rather than only its source Blender actions."""
    doc,_=read_glb(path)
    animations=doc.get("animations",[])
    if len(animations)!=1:
        raise ValueError(f"Expected one synchronized animation, got {len(animations)}")
    clip=animations[0]
    channels=[c for c in clip["channels"] if c["target"]["path"]=="rotation"]
    targets={doc["nodes"][c["target"]["node"]]["name"] for c in channels}
    if targets!=set(names):
        raise ValueError("Animation must contain every rotor")
    seconds=[]
    for c in channels:
        sampler=clip["samplers"][c["sampler"]]
        accessor=doc["accessors"][sampler["input"]]
        span=accessor["max"][0]-accessor["min"][0]
        if abs(span-duration)>1e-4:
            raise ValueError(f"Animation duration mismatch: {span} vs {duration}")
        if accessor["count"]<3:
            raise ValueError("Insufficient rotational samples to encode full turns")
        seconds.append(span)
    return {"clips":len(animations),"rotation_channels":len(channels),
            "duration_seconds":max(seconds),"meshes":len(doc.get("meshes",[]))}
