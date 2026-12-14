"""Checks shared by layout commands. Distances and elevations use millimetres."""
import math

from shapely.geometry import Point


def require(ok, message):
    if not ok:
        raise ValueError(message)


def match_base(doc, plan):
    controls = plan.get("base_controls", [])
    require(len(controls) >= 2, "Base DXF needs two named control points from the selected view")
    found = []
    for c in controls:
        entity = doc.entitydb.get(c["handle"])
        require(entity is not None and entity.dxf.owner == doc.modelspace().block_record_handle,
                f"Missing modelspace control: {c['handle']}")
        kind = entity.dxftype()
        if kind == "LWPOLYLINE":
            pts = list(entity.vertices_in_wcs())
        elif kind == "LINE":
            pts = [entity.dxf.start, entity.dxf.end]
        elif kind == "INSERT":
            pts = [entity.dxf.insert]
        elif kind == "POINT":
            pts = [entity.dxf.location]
        else:
            raise ValueError(f"Choose a LINE, LWPOLYLINE, POINT or INSERT control: {kind}")
        pos = list(pts[c.get("vertex", 0)])[:2]
        delta = math.dist(pos, c["xy"])
        tol = c.get("tolerance_mm", 0.1)
        require(math.isfinite(tol) and tol >= 0 and delta <= tol,
                f"Control {c['handle']} differs by {delta:.2f} mm, allowed {tol} mm")
        found.append({"handle":c["handle"], "xy_mm":pos, "error_mm":delta})
    require(len({tuple(c["xy_mm"]) for c in found}) >= 2, "Controls must be distinct")
    return found


def check_openings(plan, doors, doc=None):
    review = plan.get("opening_review", {})
    require("count" in review and review.get("basis"), "Record identified door/gate count and basis, including zero")
    require(review["count"] == len(doors), f"Opening count differs: {review['count']} expected, {len(doors)} supplied")
    ids = [d["id"] for d in doors]
    require(len(set(ids)) == len(ids), "Duplicate opening IDs")
    layers = review.get("arc_layers", [])
    evidence = []
    if doc is not None and layers:
        arcs = {e.dxf.handle:e for e in doc.modelspace() if e.dxftype()=="ARC" and e.dxf.layer in layers}
        assigned = [d["arc_handle"] for d in doors if "arc_handle" in d]
        require(len(assigned)==len(set(assigned)) and set(assigned)==set(arcs),
                f"Door/gate arcs differ: source {sorted(arcs)}, plan {sorted(assigned)}")
        for d in doors:
            if "arc_handle" not in d:
                continue
            e=arcs[d["arc_handle"]]
            center=e.ocs().to_wcs(e.dxf.center)
            require(math.dist(tuple(center)[:2],d["hinge"])<=.1 and abs(e.dxf.radius-d["width"])<=.1,
                    f"Opening {d['id']} hinge/width differs from base")
            a,b=sorted([d["angle"],d["angle"]+d["sweep"]])
            require(e.ocs().uz.z>0.999999 and
                    all(abs((x-y+180)%360-180)<.01 for x,y in [(e.dxf.start_angle,a),(e.dxf.end_angle,b)]),
                    f"Opening swing differs from base: {d['id']}")
            evidence.append(d["arc_handle"])
    return {"identified":review["count"],"checked":len(doors),"ids":ids,
            "basis":review["basis"],"matched_native_arcs":evidence}


def seat_checks(items, placed):
    by_id = {v["id"]:v for v in items}
    checks = []
    for chair in items:
        if "faces" not in chair:
            continue
        target = by_id[chair["faces"]]
        seat = placed((0,0,1,1),chair)
        table = placed((0,0,1,1),target)
        a,b = seat.centroid,table.centroid
        dx,dy = b.x-a.x,b.y-a.y
        angle=math.radians(chair.get("angle",0))
        facing = dx*math.sin(angle)-dy*math.cos(angle)
        require(facing>0,f"Seat {chair['id']} faces away from {target['id']}")
        distance = seat.distance(table)
        if "max_edge_gap_mm" in chair:
            require(distance<=chair["max_edge_gap_mm"],f"Seat {chair['id']} too far from table")
        checks.append({"seat":chair["id"],"faces":target["id"],"edge_gap_mm":round(distance,2)})
    return checks
