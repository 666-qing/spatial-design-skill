"""Build courtyard and landscape layouts in site coordinates (mm)."""
import json
import math

import ezdxf
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity, shortest_line

from furnish import door_geometry, region, xy
from layout_checks import check_openings, match_base, require

SURFACES = {"paving":"SL-PAVING", "deck":"SL-DECK", "planting":"SL-BED",
            "lawn":"SL-LAWN", "water":"SL-WATER", "gravel":"SL-GRAVEL"}
OBJECTS = {"tree":"SL-TREE", "shrub":"SL-SHRUB", "bench":"SL-SEAT",
           "light":"SL-LIGHT", "rock":"SL-ROCK", "chair":"SL-SEAT","table":"SL-SEAT"}


def number(value, label, positive=False):
    require(math.isfinite(value) and (not positive or value>0), f"Invalid {label}")
    return value


def turn_rect(x,y,w,d,angle):
    return affinity.rotate(box(x-w/2,y-d/2,x+w/2,y+d/2),angle,origin=(x,y))


def build(plan,out,base,model,link=None):
    require(plan["units"]=="mm","Site coordinates must be in mm")
    doc = ezdxf.readfile(base) if base else ezdxf.new("R2010",units=4)
    require(doc.units==4 and not doc.audit().has_errors,"Invalid base DXF or units")
    controls = match_base(doc,plan) if base and link is None else []
    if model and link is None and "FP_LAYOUT" in doc.appids:
        raise ValueError("室内布置 DXF 只能作为参照。若要导出两区模型，请从室内 plan.json 加入 courtyard 和 connection。")
    gates = plan.get("gates",[])
    openings = check_openings(plan,gates,doc if base else None)
    ms = doc.modelspace()
    require("SPATIAL_SITE" not in doc.appids,"Use original underlay and previous revision record")
    doc.appids.new("SPATIAL_SITE")
    feature_layers = set(SURFACES.values()) | set(OBJECTS.values()) | {
        "SL-BOUNDARY","SL-ENTRY","SL-GATE","SL-ROUTE","SL-PROTECT","SL-LEVEL"}
    if "landscape" in plan:
        feature_layers.update({"SL-SCREEN","SL-JOINT"})
    for layer in sorted(feature_layers):
        if layer not in doc.layers:
            color = 3 if layer in {"SL-TREE","SL-SHRUB","SL-BED","SL-LAWN"} else 5 if layer=="SL-WATER" else 7
            doc.layers.add(layer,color=8 if layer=="SL-JOINT" else color,lineweight=30 if layer=="SL-BOUNDARY" else 9 if layer=="SL-JOINT" else 18)
    records = {}
    def tag(e,key):
        e.set_xdata("SPATIAL_SITE",[(1000,key)])
        records[key]=records.get(key,0)+1
    def outline(key,poly,layer):
        tag(ms.add_lwpolyline(xy(poly),close=True,dxfattribs={"layer":layer}),key)
    all_ids = ["boundary",*plan["entries"],*plan.get("stops",{}),
               *(v["id"] for field in ["objects","surfaces","protected","routes","levels","gates","drains"]
                 for v in plan.get(field,[]))]
    require(len(all_ids)==len(set(all_ids)), "Duplicate site feature ID")
    site=region(plan["boundary"],"site")
    outline("boundary",site,"SL-BOUNDARY")
    ground=plan["grade"]
    origin=ground["origin"]
    gx,gy=ground["rise_per_mm"]
    for v in [*origin,gx,gy]:
        number(v,"grade plane")
    def level(pt):
        return origin[2]+(pt[0]-origin[0])*gx+(pt[1]-origin[1])*gy
    entries=plan["entries"]
    require(entries and all(site.boundary.distance(Point(pt))<=.1 for pt in entries.values()),
            "Each entrance must meet site boundary")
    stops={**entries,**plan.get("stops",{})}
    require(len(stops)==len(entries)+len(plan.get("stops",{})),"Duplicate entry/stop")
    for key,pt in stops.items():
        require(site.covers(Point(pt)),f"Stop outside site: {key}")
        tag(ms.add_point(pt,dxfattribs={"layer":"SL-ENTRY"}),key)
    open_leaves = {}
    for gate in gates:
        _,tip=door_geometry(gate)
        a,b=sorted((gate["angle"],gate["angle"]+gate["sweep"]))
        tag(ms.add_arc(gate["hinge"],gate["width"],a,b,dxfattribs={"layer":"SL-GATE"}),gate["id"])
        tag(ms.add_line(gate["hinge"],tip,dxfattribs={"layer":"SL-GATE"}),gate["id"])
        leaf = LineString([gate["hinge"], tip])
        thickness = gate.get("leaf_thickness_mm", 0)
        require(math.isfinite(thickness) and thickness >= 0, f"Invalid leaf thickness: {gate['id']}")
        if thickness:
            leaf = leaf.buffer(thickness / 2, cap_style="flat")
        open_leaves[gate["id"]] = leaf
    solids=[]
    def prism(key,poly,thickness,top_fn):
        ring=xy(orient(poly,1))
        zs=[top_fn(pt)-thickness for pt in ring]
        solids.append(dict(id=key,polygon=ring,z=zs[0],base_z_mm=zs,height=thickness))
    protect={}
    for z in plan.get("protected",[]):
        poly=region(z["polygon"],z["id"])
        protect[z["id"]]=poly
        outline(z["id"],poly,"SL-PROTECT")
    objects={}
    for o in plan["objects"]:
        key,kind=o["id"],o["kind"]
        x,y=o["at"]
        require(kind in OBJECTS,f"Unsupported site object {kind}")
        if kind in {"tree","shrub","light","rock"}:
            r=number(o["radius_mm"],key,True)
            footprint=Point(x,y).buffer(r,quad_segs=24)
        else:
            w,d=o["size_mm"]
            footprint=turn_rect(x,y,number(w,key,True),number(d,key,True),o.get("angle",0))
        require(site.covers(footprint),f"{key} outside site")
        height=number(o["height_mm"],key,True)
        base_z=level([x,y])+o.get("base_offset_mm",0)
        if kind=="tree":
            t=number(o["trunk_radius_mm"],key,True)
            require(t<=r,f"{key} trunk wider than crown")
            obstacle=Point(x,y).buffer(t,quad_segs=12)
            if o.get("retained"):
                root=number(o["protection_radius_mm"],key,True)
                protect[key]=Point(x,y).buffer(root,quad_segs=48)
                tag(ms.add_circle((x,y),root,dxfattribs={"layer":"SL-PROTECT"}),key)
            prism("Trees/"+key+"/trunk",obstacle,height*.70,lambda pt:base_z+height*.70)
            prism("Trees/"+key+"/crown",footprint,height*.45,lambda pt:base_z+height)
            tag(ms.add_circle((x,y),t,dxfattribs={"layer":OBJECTS[kind]}),key)
        else:
            obstacle=footprint
            if kind in {"chair","table","bench"}:
                from fixtures import modules
                for index,(a,b,c,edge,low,high) in enumerate(modules(kind),1):
                    part=box((a-.5)*w,(b-.5)*d,(c-.5)*w,(edge-.5)*d)
                    part=affinity.translate(affinity.rotate(part,o.get("angle",0),origin=(0,0)),x,y)
                    prism(f"Objects/{key}/{index}",part,height*(high-low),lambda pt:base_z+height*high)
            else:
                prism("Objects/"+key,footprint,height,lambda pt:base_z+height)
        if kind in {"bench","chair","table"}:
            outline(key,footprint,OBJECTS[kind])
        else:
            tag(ms.add_circle((x,y),r,dxfattribs={"layer":OBJECTS[kind]}),key)
        objects[key]=(o,obstacle)
    for key,(o,obs) in objects.items():
        if not o.get("retained"):
            for owner,zone in protect.items():
                require(not obs.intersects(zone),f"{key} enters protected zone {owner}")
        for other,(_,shape) in objects.items():
            if key<other:
                require(obs.intersection(shape).area<=.001,f"{key} overlaps {other}")
    seat_relations=[]
    for key,(o,obs) in objects.items():
        if "faces" in o:
            target,shape=objects[o["faces"]]
            a=math.radians(o.get("angle",0))
            dx,dy=shape.centroid.x-obs.centroid.x,shape.centroid.y-obs.centroid.y
            require(dx*math.sin(a)-dy*math.cos(a)>0,f"{key} faces away from {target['id']}")
            gap=obs.distance(shape)
            require(gap<=o["max_edge_gap_mm"],f"{key} too far from {target['id']}")
            seat_relations.append({"seat":key,"target":target["id"],"gap_mm":gap})
    surfaces={}
    for s in plan["surfaces"]:
        key,kind=s["id"],s["kind"]
        poly=region(s["polygon"],key)
        require(site.covers(poly),f"{key} crosses site boundary")
        for other,(_,shape) in surfaces.items():
            require(poly.intersection(shape).area<=.001,f"Surface overlap: {key} and {other}")
        if s.get("disturbs_roots",True):
            for owner,zone in protect.items():
                require(poly.intersection(zone).area<=.001,f"{key} disturbs {owner}")
        if kind=="water":
            for other,(_,shape) in objects.items():
                require(poly.intersection(shape).area<=.001,f"Water {key} covers {other}")
        outline(key,poly,SURFACES[kind])
        thickness=number(s["thickness_mm"],key,True)
        top=(lambda pt:s["water_level_mm"]) if kind=="water" else level
        prism("Surfaces/"+key,poly,thickness,top)
        surfaces[key]=(kind,poly)
    pullbacks = []
    chair_use_zones = {}
    usable_ground = unary_union([shape for kind, shape in surfaces.values()
                                 if kind in {"paving", "deck", "lawn"}])
    for key, (seat, occupied) in objects.items():
        if "pullback_mm" not in seat:
            continue
        require(seat["kind"] == "chair", f"Chair pullback assigned to {key}")
        distance = number(seat["pullback_mm"], key, True)
        angle = math.radians(seat.get("angle", 0))
        pulled = affinity.translate(occupied, -distance * math.sin(angle), distance * math.cos(angle))
        # The hull is the exact continuous sweep for a translating rectangular chair.
        swept = occupied.union(pulled).convex_hull
        require(usable_ground.buffer(.001).covers(swept), f"Chair pullback leaves usable ground: {key}")
        for other, (_, obstacle) in objects.items():
            if other != key:
                require(swept.intersection(obstacle).area <= .001, f"{key} pullback blocked by {other}")
        for gate_id, leaf in open_leaves.items():
            require(not swept.relate_pattern(leaf, "T********"), f"{key} pullback hits open gate {gate_id}")
        chair_use_zones[key] = swept
        for other, other_zone in chair_use_zones.items():
            if other != key:
                require(swept.intersection(other_zone).area <= .001,
                        f"Simultaneous pullbacks conflict: {key} and {other}")
        pullbacks.append({"seat": key, "pullback_mm": distance, "polygon_mm":xy(swept)})
    corridors={}
    route_lines={}
    evidence=[]
    walkable=unary_union([shape for kind,shape in surfaces.values() if kind in {"paving","deck"}])
    for route in plan["routes"]:
        key=route["id"]
        line=LineString(route["points"])
        width=number(route["clear_width_mm"],key,True)
        require(line.is_simple and line.length>0,f"Invalid route: {key}")
        for tip,stop in [(line.coords[0],route["from"]),(line.coords[-1],route["to"])]:
            require(math.dist(tip,stops[stop])<=.1,f"{key} misses {stop}")
        corridor=line.buffer(width/2,cap_style="flat",join_style="mitre")
        require(walkable.buffer(.001).covers(corridor),f"{key} lacks continuous paving at {width} mm")
        for owner,(_,obs) in objects.items():
            require(corridor.intersection(obs).area<=.001,f"{key} blocked by {owner}")
        for seat_id, swept in chair_use_zones.items():
            require(corridor.intersection(swept).area <= .001, f"{key} blocked by pulled chair {seat_id}")
        for gate_id, leaf in open_leaves.items():
            require(not corridor.relate_pattern(leaf, "T********"), f"{key} blocked by open gate {gate_id}")
        for gate in gates:
            if gate.get("entry") in {route["from"],route["to"]}:
                is_start=gate["entry"]==route["from"]
                tip,inside=(line.coords[0],line.coords[1]) if is_start else (line.coords[-1],line.coords[-2])
                dx,dy=inside[0]-tip[0],inside[1]-tip[1]
                theta=math.radians(gate["angle"])
                ux,uy=math.cos(theta),math.sin(theta)
                incidence=abs(ux*dy-uy*dx)/math.hypot(dx,dy)
                require(incidence>1e-6,f"{key} approaches opening tangentially")
                half_span=width/(2*incidence)
                along=(tip[0]-gate["hinge"][0])*ux+(tip[1]-gate["hinge"][1])*uy
                require(along-half_span>=-.001 and along+half_span<=gate["width"]+.001,
                        f"{key} clear corridor extends beyond gate {gate['id']}")
        pts=list(line.coords)
        slopes=[(level(b)-level(a))/math.dist(a,b) for a,b in zip(pts,pts[1:]) if a!=b]
        peak=max(map(abs,slopes))
        cross_peak = max(abs(-gx * (b[1] - a[1]) + gy * (b[0] - a[0])) / math.dist(a, b)
                         for a, b in zip(pts, pts[1:]) if a != b)
        if "max_grade" in route:
            require(peak<=route["max_grade"]+1e-8,f"{key} exceeds design grade")
        if "max_cross_grade" in route:
            limit = route["max_cross_grade"]
            require(math.isfinite(limit) and limit >= 0, f"Invalid cross grade limit: {key}")
            require(cross_peak <= limit + 1e-8, f"{key} exceeds design cross grade: {cross_peak:.4f} > {limit:.4f}")
        route3d=[(x,y,level((x,y))) for x,y in pts]
        if link and key==link["route"] and link["step_profile"]:
            forward=route["from"]==link["entry"]
            nodes=route3d if forward else route3d[::-1]
            nodes=link["step_profile"]+nodes[1:]
            route3d=nodes if forward else nodes[::-1]
        tag(ms.add_polyline3d(route3d,dxfattribs={"layer":"SL-ROUTE"}),key)
        corridors[key]=corridor
        route_lines[key]=line
        evidence.append(dict(id=key,length_mm=round(line.length,2),tested_clear_width_mm=width,
                             max_longitudinal_grade=round(peak,5), max_cross_grade=round(cross_peak,5),
                             cross_grade_limit=route.get("max_cross_grade")))
    require(corridors,"Provide at least one usable route")
    connected={next(iter(entries))}
    while True:
        more=set(connected)
        for r in plan["routes"]:
            if connected.intersection({r["from"],r["to"]}):
                more.update([r["from"],r["to"]])
        if more==connected:
            break
        connected=more
    require(connected==set(stops),f"Unconnected entries or stops: {sorted(set(stops)-connected)}")
    access=[]
    for o,obs in objects.values():
        if o["kind"]=="bench" or "service_route" in o:
            key=o["service_route"]
            gap=corridors[key].distance(obs)
            require(gap<=o["max_access_gap_mm"],f"No nearby access for {o['id']}")
            width=number(o["access_width_mm"],o["id"],True)
            # Parallel seat and path edges may have many equally near approaches.
            # Try the seat midpoint first, then the closest pair of endpoints.
            axis = route_lines[key]
            mid_approach = axis.interpolate(axis.project(obs.centroid))
            links = [shortest_line(mid_approach, obs), shortest_line(axis, obs)]
            for link in links:
                selected_gap = corridors[key].distance(Point(link.coords[-1]))
                strip = link.buffer(width / 2, cap_style="flat")
                if selected_gap > o["max_access_gap_mm"] or not walkable.buffer(.001).covers(strip):
                    continue
                if any(strip.intersection(shape).area > .001 for other, (_, shape) in objects.items()
                       if other != o["id"]):
                    continue
                if any(strip.relate_pattern(leaf, "T********") for leaf in open_leaves.values()):
                    continue
                break
            else:
                raise ValueError(f"No clear paved access from {key} to {o['id']} at {width} mm")
            access.append({"id":o["id"],"route":key,"tested_access_width_mm":width,"gap_mm":round(selected_gap,2),
                           "polygon_mm":xy(strip)})
    for gate in gates:
        require(gate.get("entry") in entries,f"Unlinked gate: {gate['id']}")
        a=math.radians(gate["angle"])
        x,y=gate["hinge"]
        closed=LineString([(x,y),(x+gate["width"]*math.cos(a),y+gate["width"]*math.sin(a))])
        require(closed.distance(Point(entries[gate["entry"]]))<=.1,f"Gate misses entry: {gate['id']}")
        swing,_=door_geometry(gate)
        for owner,(_,obs) in objects.items():
            require(swing.intersection(obs).area<=.001,f"{gate['id']} hits {owner}")
    levels=[]
    for s in plan.get("levels",[]):
        x,y=s["at"]
        z=level((x,y))
        tag(ms.add_point((x,y,z),dxfattribs={"layer":"SL-LEVEL"}),s["id"])
        levels.append({"id":s["id"],"z_mm":z})
    drains=[]
    for flow in plan.get("drains",[]):
        pts=flow["points"]
        require(len(pts)>=2 and site.covers(LineString(pts)),f"Invalid flow line: {flow['id']}")
        drop=[level(a)-level(b) for a,b in zip(pts,pts[1:])]
        require(all(d>0 for d in drop),f"Drainage arrow climbs or is level: {flow['id']}")
        tag(ms.add_polyline3d([(x,y,level((x,y))) for x,y in pts],dxfattribs={"layer":"SL-LEVEL"}),flow["id"])
        drains.append({"id":flow["id"],"outlet":flow["outlet"],"fall_mm":sum(drop)})
    if "landscape" in plan:
        from garden_detail import add_details
        add_details(plan,ms,tag,prism,level)
    ids=[s["id"] for s in solids]
    require(len(set(ids))==len(ids),"Duplicate model ID")
    path=out/"site-layout.dxf"
    doc.saveas(path)
    reopened=ezdxf.readfile(path)
    audit=reopened.audit()
    require(not audit.errors and not audit.fixes,"DXF readback errors")
    actual={}
    for e in reopened.modelspace():
        if e.has_xdata("SPATIAL_SITE"):
            k=e.get_xdata("SPATIAL_SITE")[0].value
            actual[k]=actual.get(k,0)+1
    require(actual==records,"Missing or duplicate site objects after readback")
    if model:
        (out/"solids.json").write_text(json.dumps({"units":"mm","solids":solids},ensure_ascii=False),encoding="utf8")
    report=dict(scenario=plan["scenario"],controls=controls,opening_review=openings,site_area_m2=site.area/1e6,
                surface_area_m2={k:round(s.area/1e6,3) for k,(_,s) in surfaces.items()},
                routes=evidence,seat_checks=seat_relations,chair_pullbacks=pullbacks,
                open_leaf_checks=[{"gate":g["id"],"sweep_deg":g["sweep"],
                                   "leaf_thickness_mm":g.get("leaf_thickness_mm",0)} for g in gates],
                object_access=access,protected_zones=list(protect),grade_basis=ground["basis"],levels=levels,drainage_directions=drains,
                readback_entities=sum(actual.values()),assumptions=plan.get("assumptions",[]))
    (out/"layout-check.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
