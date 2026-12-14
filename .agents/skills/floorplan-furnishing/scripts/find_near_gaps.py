"""Locate near misses in selected, planar, millimetre DXF edges without editing."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import math
from pathlib import Path

import ezdxf
from shapely.geometry import box
from shapely.strtree import STRtree

EPS = 1e-7  # numerical equality in mm, independent of the search radius


@dataclass
class Edge:
    handle: str
    start: tuple
    end: tuple
    center: tuple | None = None
    radius: float = 0
    direction: int = 1
    circle: bool = False

    def bounds(self):
        if self.center is not None:
            x, y = self.center
            return box(x-self.radius, y-self.radius, x+self.radius, y+self.radius)
        x, y = self.start
        u, v = self.end
        return box(min(x,u)-EPS, min(y,v)-EPS, max(x,u)+EPS, max(y,v)+EPS)

    def nearest(self, point):
        x, y = point
        if self.center is None:
            a, b = self.start
            dx, dy = self.end[0]-a, self.end[1]-b
            t = max(0., min(1., ((x-a)*dx + (y-b)*dy) / (dx*dx + dy*dy)))
            return (a + t*dx, b + t*dy)
        cx, cy = self.center
        angle = math.atan2(y-cy, x-cx)
        first = math.atan2(self.start[1]-cy, self.start[0]-cx)
        last = math.atan2(self.end[1]-cy, self.end[0]-cx)
        def sweep(to_angle):
            return ((to_angle - first) * self.direction) % math.tau
        if self.circle or sweep(angle) <= sweep(last):
            return (cx + self.radius*math.cos(angle), cy + self.radius*math.sin(angle))
        return min((self.start, self.end), key=lambda p: math.dist(p, point))


def read_edge(entity, handle):
    if entity.dxftype() == "LINE":
        start, end = entity.dxf.start, entity.dxf.end
        if abs(start.z-end.z) > EPS:
            raise ValueError("non_horizontal")
        if start.distance(end) <= EPS:
            raise ValueError("zero_length")
        return start.z, Edge(handle, tuple(start)[:2], tuple(end)[:2])
    if entity.dxftype() not in {"ARC", "CIRCLE"}:
        raise ValueError(entity.dxftype())
    normal = entity.ocs().uz
    if math.hypot(normal.x, normal.y) > 1e-12:
        raise ValueError("non_horizontal")
    center = entity.ocs().to_wcs(entity.dxf.center)
    radius = entity.dxf.radius
    if radius <= EPS:
        raise ValueError("zero_radius")
    circle = entity.dxftype() == "CIRCLE"
    if circle:
        start = end = (center.x+radius, center.y)
    else:
        start, end = tuple(entity.start_point)[:2], tuple(entity.end_point)[:2]
    return center.z, Edge(handle, start, end, tuple(center)[:2], radius,
                          1 if normal.z > 0 else -1, circle)


def geometry(entity):
    kind = entity.dxftype()
    handle = entity.dxf.handle
    if kind in {"LINE", "ARC", "CIRCLE"}:
        height, edge = read_edge(entity, handle)
        ends = [] if edge.circle else [edge.start, edge.end]
        return height, [edge], ends
    if kind not in {"LWPOLYLINE", "POLYLINE"}:
        raise ValueError(kind)
    if kind == "POLYLINE" and (entity.is_poly_face_mesh or entity.is_polygon_mesh):
        raise ValueError("mesh")
    parts = [read_edge(e, handle) for e in entity.virtual_entities()]
    if not parts:
        raise ValueError("empty_polyline")
    height = parts[0][0]
    if any(abs(z-height) > EPS for z, _ in parts):
        raise ValueError("non_horizontal")
    if kind == "LWPOLYLINE":
        pts = list(entity.vertices_in_wcs())
    else:
        pts = list(entity.points_in_wcs())
    # CAD stores negative bulges as reversed ARC segments. The source vertices
    # preserve authored polyline endpoints in either orientation.
    ends = [] if entity.is_closed else [tuple(pts[0])[:2], tuple(pts[-1])[:2]]
    return height, [edge for _, edge in parts], ends


def scan(drawing, layers, radius):
    if drawing.units != 4:
        raise ValueError("Expected millimetres ($INSUNITS = 4).")
    planes = defaultdict(list)
    skipped = Counter()
    inserts = 0
    for entity in drawing.modelspace():
        if entity.dxftype() == "INSERT":
            inserts += 1
        if entity.dxf.layer.casefold() not in layers:
            continue
        try:
            height, edges, ends = geometry(entity)
        except ValueError as err:
            skipped[str(err)] += 1
            continue
        planes[round(height, 7)].append((edges, ends))
    candidates = []
    isolated_ends = 0
    for height, rows in planes.items():
        all_edges = [edge for edges, _ in rows for edge in edges]
        tree = STRtree([edge.bounds() for edge in all_edges])
        for edges, ends in rows:
            if not ends or math.dist(*ends) <= EPS:
                continue
            handle = edges[0].handle
            for tip, other in (ends, ends[::-1]):
                x, y = tip
                hits = {}
                for index in tree.query(box(x-radius, y-radius, x+radius, y+radius)):
                    edge = all_edges[index]
                    if edge.handle == handle:
                        continue
                    target = edge.nearest(tip)
                    distance = math.dist(tip, target)
                    if distance <= radius and (edge.handle not in hits or
                                               distance < hits[edge.handle][0]):
                        hits[edge.handle] = (distance, target)
                own_gap = math.dist(tip, other)
                if len(edges) > 1 and own_gap <= radius:
                    hits[handle] = (own_gap, other)
                if any(distance <= EPS for distance, _ in hits.values()):
                    continue
                if not hits:
                    isolated_ends += 1
                for target_handle, (distance, target) in sorted(hits.items()):
                    candidates.append(dict(handle=handle, xy_mm=tip, z_mm=height,
                        target_handle=target_handle, target_xy_mm=target,
                        distance_mm=round(distance, 7)))
    return dict(checked_entities=sum(map(len, planes.values())),
                candidate_observations=candidates,
                open_ends_without_nearby_edge=isolated_ends,
                skipped_selected=dict(skipped), modelspace_inserts_not_expanded=inserts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path)
    parser.add_argument("--layer", action="append", required=True)
    parser.add_argument("--within-mm", type=float, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.within_mm) or args.within_mm <= EPS:
        parser.error("within-mm must be finite and greater than 1e-7 mm")
    result = scan(ezdxf.readfile(args.drawing), {s.casefold() for s in args.layer},
                  args.within_mm)
    print(json.dumps(result, indent=2))
    if not result["checked_entities"]:
        parser.exit(2, "No supported edges in the selected scope. Verify layer and input.\n")


if __name__ == "__main__":
    main()