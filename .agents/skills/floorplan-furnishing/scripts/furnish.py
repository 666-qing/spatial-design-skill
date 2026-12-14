"""Build a single-level millimetre DXF and optional layout solids from an agent's plan."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import ezdxf
from fixtures import modules,add_details
from layout_checks import match_base,check_openings,seat_checks
from interior_checks import check_clearances, check_wall_footprint
from wall_topology import inspect as inspect_edges, accept as accept_edges
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union


def require(condition, message):
    if not condition:
        raise ValueError(message)


def region(points, label):
    shape = Polygon(points)
    require(shape.is_valid and shape.area > 0, f"Invalid polygon: {label}")
    return orient(shape, 1)


def xy(shape):
    return [list(q) for q in shape.exterior.coords[:-1]]


def placed(rect, item):
    w,d,_ = item["size"]
    x,y = item["at"]
    a,b,c,e = rect
    shape = box(a*w,b*d,c*w,e*d)
    return affinity.translate(affinity.rotate(shape,item.get("angle",0),origin=(0,0)),x,y)


def door_geometry(door, guarded=True):
    x,y = door["hinge"]
    r, angle, sweep = door["width"], door["angle"], door["sweep"]
    require(r > 0 and 0 < abs(sweep) <= 180, "Invalid door size or sweep")
    count = math.ceil(abs(sweep) / 2)
    def tip(degrees):
        t = math.radians(degrees)
        return (x+r*math.cos(t),y+r*math.sin(t))
    arc = [tip(angle+sweep*i/count) for i in range(count+1)]
    # A circumscribed sector includes the small space outside each sampled chord.
    allowance = r * (1-math.cos(math.radians(abs(sweep)/count/2)))
    sector = Polygon([(x,y),*arc])
    return (sector.buffer(allowance) if guarded else sector),arc[-1]


def open_leaf(door):
    thick = door["leaf_mm"]
    require(0 < thick < door["width"] and math.isfinite(thick),"Invalid door thickness")
    from shapely.geometry import LineString
    _,tip = door_geometry(door)
    return LineString([door["hinge"],tip]).buffer(
        math.copysign(thick, -door["sweep"]), single_sided=True, cap_style="flat")


def build(plan, out, base, model, frame=False):
    require(plan["units"] == "mm", "Convert plan to mm")
    doc = ezdxf.readfile(base) if base else ezdxf.new("R2010",units=4)
    require(doc.units == 4, "Base DXF must use verified mm coordinates")
    audit = doc.audit()
    require(not audit.errors and not audit.fixes, "Source DXF needs repairs; reconcile a separate copy")
    controls = match_base(doc,plan) if base else []
    openings = check_openings(plan,plan.get("doors",[]),doc if base else None)
    seats = seat_checks(plan["items"],placed)
    ms = doc.modelspace()
    layer = "FP-FURN"
    require(layer not in doc.layers, "FP-FURN already exists; reconcile previous placements")
    if not base:
        for name,weight in [("FP-WALL",35),("FP-OPENING",18),("FP-FIXED",25)]:
            doc.layers.add(name,color=7,lineweight=weight)
    solids = []
    ids = set()
    def solid(label,shape,z,h):
        require(h > 0 and math.isfinite(h) and math.isfinite(z), f"Invalid height: {label}")
        require(label not in ids, f"Duplicate solid ID: {label}")
        ids.add(label)
        solids.append(dict(id=label,polygon=xy(orient(shape,1)),z=z,height=h))
    keepouts = [(r["id"],region(r["polygon"],r["id"])) for r in plan.get("keepouts",[])]
    shell = plan.get("shell",[])
    require(shell or (base and not model), "Supply reconstructed shell for new frames and models")
    shell_ids = set()
    walls = []
    swing_obstacles = []
    for s in shell:
        key = s["id"]
        require(key not in shell_ids, f"Duplicate shell ID: {key}")
        shell_ids.add(key)
        shape = region(s["polygon"],key)
        solid("Frame/"+key,shape,s.get("z",0),s["height"])
        if s.get("plan",True):
            if s.get("role","wall") == "wall":
                walls.append(shape)
            if not base and s.get("role","wall") != "wall":
                layer_name = {"wall":"FP-WALL","opening":"FP-OPENING","fixed":"FP-FIXED"}[s.get("role","wall")]
                ms.add_lwpolyline(xy(shape),close=True,dxfattribs={"layer":layer_name})
            if s.get("obstacle",True):
                keepouts.append((key,shape))
                swing_obstacles.append((key,shape))
    if walls and not base:
        # Work with exact shared vertices. A positive gap remains a gap.
        merged = unary_union(walls)
        require(sum(g.area for g in walls) - merged.area < .001,
                "Wall solids overlap. Split intersections before drawing.")
        for part in getattr(merged,"geoms",[merged]):
            for ring in (part.exterior,*part.interiors):
                ms.add_lwpolyline(list(ring.coords)[:-1],close=True,dxfattribs={"layer":"FP-WALL"})
    wall_match = check_wall_footprint(doc if base else None, plan.get("wall_review", {}), walls)
    swept_doors = []
    check_sweeps = plan.get("opening_review",{}).get("check_wall_sweep")
    if check_sweeps and plan.get("doors"):
        require(walls, "Door swing check requires authored physical wall polygons")
    for door in plan.get("doors",[]):
        swing,tip = door_geometry(door)
        if "leaf_mm" in door:
            leaf = open_leaf(door)
            solid("Frame/door-"+door["id"],leaf,door.get("z",0),door["height_mm"])
        if check_sweeps:
            # The guarded shape used for furniture has a numerical halo along
            # the hinge line. Use the sector itself against its host wall.
            sector,_ = door_geometry(door, guarded=False)
            for obstacle, shape in swing_obstacles:
                require(sector.intersection(shape).area <= 1e-5,
                        f"Door {door['id']} swing obstructed by {obstacle}")
            swept_doors.append(door["id"])
        keepouts.append((door["id"],swing))
        if not base:
            attrs = {"layer":"FP-OPENING"}
            ms.add_line(door["hinge"],tip,dxfattribs=attrs)
            a,b = sorted((door["angle"],door["angle"]+door["sweep"]))
            ms.add_arc(door["hinge"],door["width"],a,b,dxfattribs=attrs)
    rooms = {r["id"]:region(r["polygon"],r["id"]) for r in plan["rooms"]}
    require(len(rooms)==len(plan["rooms"]) and rooms,"Missing or duplicate room ID")
    if frame:
        frame_path = out / "frame.dxf"
        if base:
            from shutil import copyfile
            copyfile(base,frame_path)
        else:
            doc.saveas(frame_path)
        frame_doc=ezdxf.readfile(frame_path)
        require(frame_doc.units == 4 and len(frame_doc.modelspace()) == len(ms)
                and not frame_doc.audit().has_errors,"Frame readback failed")
    doc.layers.add(layer,color=3,lineweight=18)
    occupied = []
    counts = {k:Counter() for k in rooms}
    item_ids = set()
    for i,item in enumerate(plan["items"],1):
        key, room, kind = item["id"],item["room"],item["kind"]
        require(key not in item_ids, f"Duplicate item ID: {key}")
        item_ids.add(key)
        w,d,h = item["size"]
        require(all(v>0 and math.isfinite(v) for v in (w,d,h)), f"Invalid size: {key}")
        shape = placed((0,0,1,1),item)
        require(rooms[room].covers(shape),f"{key} outside {room}")
        for other,poly in [*keepouts,*occupied]:
            require(shape.intersection(poly).area <= 1e-5,f"{key} overlaps {other}")
        occupied.append((key,shape))
        counts[room][kind] += 1
        name = f"FP_ITEM_{i:04}"
        require(name not in doc.blocks,f"Existing block name: {name}")
        block = doc.blocks.new(name)
        block.add_lwpolyline([(0,0),(w,0),(w,d),(0,d)],close=True)
        add_details(block,kind,w,d)
        for n,(a,b,c,e,lo,hi) in enumerate(modules(kind)):
            solid(f"Furniture/{key}/{n+1}",placed((a,b,c,e),item),lo*h,(hi-lo)*h)
        insert = ms.add_blockref(name,item["at"],dxfattribs={"layer":layer,"rotation":item.get("angle",0)})
        if "FP_LAYOUT" not in doc.appids:
            doc.appids.new("FP_LAYOUT")
        insert.set_xdata("FP_LAYOUT",[(1000,v) for v in (key,room,kind)])
    for r in plan["rooms"]:
        for kind,qty in r["required"].items():
            require(counts[r["id"]][kind]>=qty, f"{r['id']} missing required {kind}: {qty}")
    clearances = check_clearances(plan["items"],rooms,keepouts,occupied,placed)
    path = out/"furnished.dxf"
    doc.saveas(path)
    check = ezdxf.readfile(path)
    audit = check.audit()
    require(not audit.errors and not audit.fixes,"Exported DXF failed clean readback")
    placed_refs = {e.get_xdata("FP_LAYOUT")[0].value:e for e in check.modelspace()
                   if e.dxftype()=="INSERT" and e.dxf.layer==layer}
    require(set(placed_refs)==item_ids, "Saved furniture ID mismatch")
    for item in plan["items"]:
        ref=placed_refs[item["id"]]
        require(math.dist(tuple(ref.dxf.insert)[:2],item["at"])<1e-6 and
                abs((ref.dxf.rotation-item.get("angle",0)+180)%360-180)<1e-6,
                f"Round-trip position mismatch: {item['id']}")
    if model:
        (out/"solids.json").write_text(json.dumps({"units":"mm","solids":solids},ensure_ascii=False),encoding="utf8")
    topo = plan.get("wall_review")
    require(topo and "faces" in topo, "Declare expected closed wall profiles and layers")
    layers = topo["base_layers"] if base else ["FP-WALL"]
    topology = inspect_edges(check,layers) if topo["faces"] or any(e.dxf.layer in layers for e in check.modelspace()) else None
    if topology is not None:
        accept_edges(topology,topo["faces"])
    report = {"controls":controls,"openings":openings,"seat_checks":seats,"wall_topology":topology,
              "operating_clearances":clearances,"base_wall_footprint":wall_match,
              "door_sweeps_against_shell":swept_doors,
              "declared_keepouts":len(plan.get("keepouts",[])),"new_furniture":counts,"readback_inserts":len(placed_refs),
              "source":str(base) if base else "agent-authored frame",
              "checks":["declared room containment","declared keepouts and swings",
                        "furniture overlaps","program quantities","DXF reload and insert transforms"],
              "assumptions":plan.get("assumptions",[])}
    (out/"layout-check.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("out",type=Path,help="New output directory")
    p.add_argument("--base-dxf",type=Path)
    p.add_argument("--model-data",action="store_true")
    args = p.parse_args()
    require(not args.out.exists(),"Choose a new output directory")
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        stage = Path(tmp)/"result"
        stage.mkdir()
        build(json.loads(args.plan.read_text("utf-8-sig")),stage,args.base_dxf,args.model_data)
        stage.rename(args.out)
