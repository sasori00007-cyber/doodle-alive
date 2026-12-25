#!/usr/bin/env python3
"""按原画横截面生成可从纸面鼓起再回画的 GLB。只用 Python 3 标准库。"""
import argparse
import json
import math
import struct
from pathlib import Path

def make(scene):
    w,h=scene["size"]
    unit=2/max(w,h)
    doc={"asset":{"version":"2.0","generator":"Doodle Alive"},"scene":0,
         "scenes":[{"nodes":[]}],"nodes":[],"meshes":[],"accessors":[],
         "materials":[],"bufferViews":[]}
    buf=bytearray()
    def add(data,kind="VEC3",indices=False):
        n={"VEC3":3,"SCALAR":1}[kind]
        rows=data if n>1 else [(x,) for x in data]
        layout=struct.Struct("<"+str(n)+("I" if indices else "f"))
        start=len(buf)
        for row in rows:
            buf.extend(layout.pack(*row))
        doc["bufferViews"].append({"buffer":0,"byteOffset":start,"byteLength":len(buf)-start})
        acc={"componentType":5125 if indices else 5126,"count":len(rows),"type":kind,
             "bufferView":len(doc["bufferViews"])-1}
        if not indices:
            cols=list(zip(*rows))
            acc.update(min=list(map(min,cols)),max=list(map(max,cols)))
        doc["accessors"].append(acc)
        return len(doc["accessors"])-1

    seconds=float(scene.get("seconds",8))
    ring=int(scene.get("sides",96))
    if min(w,h,seconds)<=0 or not 12<=ring<=512:
        raise ValueError("画幅和时长必须为正，圆周分段数应为 12 至 512。")
    anim={"name":"Into the drawing","samplers":[],"channels":[]}
    # Sample a smooth opening, leave the actor solid, then fold back onto the drawing.
    def ease(u):
        u=min(1,max(0,u))
        return u*u*u*(10+u*(-15+6*u))
    time=add([i*seconds/180 for i in range(181)],"SCALAR")
    for layer in scene["parts"]:
        name=layer["name"]
        rows=layer["rings"]
        if len(rows)<2:
            raise ValueError(name+" 至少需要两个横截面")
        px,py=layer.get("pivot",[w/2,h/2])
        z=layer.get("z",0)
        P=[];D=[];N=[];J=[]
        # The flat target and the volume share topology. Independent pin positions
        # allow the paper silhouette to differ from the finished model.
        for row in rows:
            x,y,a,b=row[:4]
            dx,dy,r=row[4:7] if len(row)>=7 else [x,y,a]
            wave=row[7] if len(row)>7 else 0
            for k in range(ring):
                phi=2*math.pi*k/ring
                vx,vy,vz=a*math.sin(phi),wave*math.cos(phi*8),b*math.cos(phi)
                P.append([(x+vx-px)*unit,(py-y-vy)*unit,vz*unit])
                D.append([(dx+r*math.sin(phi)-x-vx)*unit,(y+vy-dy)*unit,-vz*unit])
        for j in range(len(rows)-1):
            for k in range(ring):
                a=j*ring+k
                b=j*ring+(k+1)%ring
                J.extend([a,a+ring,b,b,a+ring,b+ring])
        for j in range(len(rows)):
            for k in range(ring):
                a=P[max(j-1,0)*ring+k];b=P[min(j+1,len(rows)-1)*ring+k]
                u=j*ring
                v=P[u+(k-1)%ring];q=P[u+(k+1)%ring]
                ax,ay,az=[f-g for f,g in zip(b,a)]
                bx,by,bz=[f-g for f,g in zip(q,v)]
                n=[ay*bz-az*by,az*bx-ax*bz,ax*by-ay*bx]
                length=math.sqrt(sum(f*f for f in n))
                N.append([f/length for f in n] if length else [0,1 if j==0 else -1,0])
        color=bytes.fromhex(layer["color"].lstrip("#"))
        if len(color)!=3:raise ValueError(name+" 颜色需为六位十六进制")
        props={"baseColorFactor":[(v/255)**2.2 for v in color]+[1.0],
               "roughnessFactor":layer.get("roughness",.5),"metallicFactor":layer.get("metal",.06)}
        idx=len(doc["nodes"])
        doc["materials"].append({"name":name,"pbrMetallicRoughness":props,"doubleSided":True})
        primitive={"attributes":{"POSITION":add(P),"NORMAL":add(N)},"material":idx,
                   "indices":add(J,"SCALAR",True),"targets":[{"POSITION":add(D)}]}
        doc["meshes"].append({"name":name,"weights":[0],"extras":{"targetNames":["Paper"]},"primitives":[primitive]})
        doc["nodes"].append({"name":name,"mesh":idx,"translation":[(px-w/2)*unit,(h/2-py)*unit,z*unit]})
        doc["scenes"][0]["nodes"].append(idx)
        delay=layer.get("delay",0)
        if not 0<=delay<=.18:raise ValueError(name+" 的 delay 应在 0 至 0.18 之间")
        weight=add([1-ease((min(i,180-i)/180-.05-delay)/.26) for i in range(181)],"SCALAR")
        anim["samplers"].append({"input":time,"output":weight,"interpolation":"LINEAR"})
        anim["channels"].append({"sampler":idx,"target":{"node":idx,"path":"weights"}})
    if not doc["nodes"]:raise ValueError("至少画一个部件")
    doc["animations"]=[anim]
    doc["buffers"]=[{"byteLength":len(buf)}]
    header=json.dumps(doc,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
    header+=b" "*(-len(header)%4)
    def chunk(t,b):return struct.pack("<I4s",len(b),t)+b
    return (struct.pack("<4sII",b"glTF",2,28+len(header)+len(buf))
            +chunk(b"JSON",header)+chunk(b"BIN\0",buf))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scene",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    if args.out.suffix.lower()!=".glb":ap.error("输出文件扩展名应为 .glb")
    args.out.parent.mkdir(exist_ok=True,parents=True)
    args.out.write_bytes(make(json.loads(args.scene.read_text(encoding="utf-8-sig"))))
    print(args.out)
