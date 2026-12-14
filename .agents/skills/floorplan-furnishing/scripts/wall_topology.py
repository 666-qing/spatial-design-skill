"""Polygonize wall outlines from one view, layer set and elevation; read-only."""
import argparse
from collections import Counter
import json
import math

import ezdxf
from shapely.geometry import LineString
from shapely.ops import polygonize_full, unary_union

from find_near_gaps import geometry


def sample(edge, chord):
    if edge.center is None:
        return [edge.start,edge.end]
    x,y = edge.center
    a = math.atan2(edge.start[1]-y,edge.start[0]-x)
    b = math.atan2(edge.end[1]-y,edge.end[0]-x)
    span = math.tau if edge.circle else ((b-a)*edge.direction) % math.tau
    step = min(math.pi/4,4*math.asin(math.sqrt(min(1,chord/(2*edge.radius)))))
    n = max(1,math.ceil(span/step))
    pts = [(x+edge.radius*math.cos(a+edge.direction*span*j/n),
            y+edge.radius*math.sin(a+edge.direction*span*j/n)) for j in range(1,n)]
    return [edge.start,*pts,edge.end]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dxf")
    p.add_argument("--layer",action="append",required=True)
    p.add_argument("--z-mm",type=float,default=0)
    p.add_argument("--chord-mm",type=float,default=.05)
    p.add_argument("--expect-faces",type=int,help="Delivery check: require this many faces and clean edges")
    args = p.parse_args()
    if not math.isfinite(args.chord_mm) or args.chord_mm<=0:
        p.error("chord-mm must be positive")
    doc = ezdxf.readfile(args.dxf)
    if doc.units!=4:
        p.error("Expected millimetres")
    result = inspect(doc,args.layer,args.z_mm,args.chord_mm)
    print(json.dumps(result,indent=2))
    if args.expect_faces is not None:
        accept(result,args.expect_faces)


def accept(result, expected):
    if (len(result["face_areas_mm2"]) != expected or result["cuts"] or result["dangles"]
            or result["invalid_rings"] or result["skipped_selected"] or result["coincident_length_mm"] > 1e-5):
        raise ValueError(
            f"墙线未通过。应有 {expected} 个闭合面，实际 {len(result['face_areas_mm2'])} 个，"
            f"重合 {result['coincident_length_mm']:.3f} mm，切边 {len(result['cuts'])} 处，"
            f"悬线 {len(result['dangles'])} 处，无效环 {len(result['invalid_rings'])} 处，"
            f"跳过 {result['skipped_selected']}。请比对源墙带节点或用 wall_topology.py 检查。")


def inspect(doc,selected,elevation=0,chord=.05):
    layers = {v.casefold() for v in selected}
    lines,skipped = [],Counter()
    for entity in doc.modelspace():
        if entity.dxf.layer.casefold() not in layers:
            continue
        try:
            z,edges,_ = geometry(entity)
        except ValueError as err:
            skipped[str(err)] += 1
            continue
        if abs(z-elevation)>1e-7:
            continue
        lines.extend(LineString(sample(edge,chord)) for edge in edges)
    if not lines:
        raise ValueError("No supported edges in selected layers/elevation")
    network = unary_union(lines)
    faces,cuts,dangles,invalid = polygonize_full([network])
    def defects(collection):
        return [{"bounds_mm":g.bounds,"length_mm":g.length} for g in collection.geoms]
    return {"sampled_edges":len(lines),"chord_mm":chord,
        "face_areas_mm2":[g.area for g in faces.geoms],
        "coincident_length_mm":max(0,sum(line.length for line in lines)-network.length),
        "cuts":defects(cuts),"dangles":defects(dangles),"invalid_rings":defects(invalid),
        "skipped_selected":dict(skipped)}


if __name__=="__main__":
    main()
