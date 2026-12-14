"""Check operating space and compare authored walls with selected source edges."""
import math

from shapely.geometry import LineString
from shapely.ops import unary_union

from find_near_gaps import geometry
from layout_checks import require
from wall_topology import sample


def check_clearances(items, rooms, obstacles, occupied, place):
    checks, use_states = [], {}
    for item in items:
        for reservation in item.get("clearances", []):
            key, side, depth = item["id"], reservation["side"], reservation["depth_mm"]
            require(math.isfinite(depth) and depth > 0, f"{key}: invalid use depth")
            w, d, _ = item["size"]
            rectangles = {"front": (0, -depth/d, 1, 0), "back": (0, 1, 1, 1+depth/d),
                          "left": (-depth/w, 0, 0, 1), "right": (1, 0, 1+depth/w, 1)}
            require(side in rectangles, f"{key}: unknown use side {side}")
            area = place(rectangles[side], item)
            require(rooms[item["room"]].buffer(1e-7).covers(area),
                    f"{key} {side} clearance leaves {item['room']}")
            for other, shape in obstacles + [(k, s) for k, s in occupied if k != key]:
                require(area.intersection(shape).area <= 1e-5,
                        f"{key} {side} clearance obstructed by {other}")
            state = reservation.get("state")
            if state:
                for other, other_area in use_states.setdefault(state, []):
                    require(area.intersection(other_area).area <= 1e-5,
                            f"{key} and {other} operating clearances conflict in {state}")
                use_states[state].append((key, area))
            checks.append({"item":key, "side":side, "depth_mm":depth,
                           "state":state, "polygon_mm":list(area.exterior.coords)[:-1]})
    return checks


def check_wall_footprint(doc, review, walls):
    """Compare same-level boundary coverage in both directions, including inside loops."""
    if not review.get("compare_base_footprint") or doc is None:
        return None
    tol = review.get("footprint_tolerance_mm", 0.5)
    require(math.isfinite(tol) and tol > 0, "Specify positive footprint_tolerance_mm")
    layers = {name.casefold() for name in review["base_layers"]}
    edges = []
    for entity in doc.modelspace():
        if entity.dxf.layer.casefold() not in layers:
            continue
        elevation, parts, _ = geometry(entity)
        if abs(elevation) <= 1e-7:
            edges.extend(LineString(sample(edge, min(.05, tol/4))) for edge in parts)
    require(walls and edges, "Wall footprint check needs authored wall polygons and base edges")
    base = unary_union(edges)
    authored = unary_union(walls).boundary
    # Buffers with round joins cover the endpoints of open segments.
    missing = base.difference(authored.buffer(tol)).length
    extra = authored.difference(base.buffer(tol)).length
    require(max(missing, extra) <= 1e-5,
            f"Authored wall footprint differs from base: missing {missing:.2f}, extra {extra:.2f} mm")
    return {"tolerance_mm":tol, "source_boundary_mm":round(base.length, 3),
            "authored_boundary_mm":round(authored.length, 3),
            "unmatched_source_mm":round(missing, 5), "unmatched_authored_mm":round(extra, 5)}
