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
