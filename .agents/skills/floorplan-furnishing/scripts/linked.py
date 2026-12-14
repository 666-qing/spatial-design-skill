"""Build one floor and its attached courtyard in the same millimetre coordinate system."""
import json
import math
from pathlib import Path
import ezdxf
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import unary_union

from layout_checks import require
from furnish import build as indoor, door_geometry, open_leaf, placed
from site_layout import build as outdoor, turn_rect


def perimeter_check(plan):
    yard, joint = plan["courtyard"],plan["connection"]
    key = joint["entry"]
    entry = yard["entries"][key]
    require(not any(g.get("entry")==key for g in yard.get("gates",[])),
            "室内外共享门扇只在室内定义一次。")
    linked = [r for r in yard["routes"] if key in (r["from"],r["to"])]
    require(len(linked)==1,"从门口先设置一段通行带，再在院内分叉。")
    route=linked[0]
    path=route["points"] if route["from"]==key else route["points"][::-1]
    width=joint["clear_width_mm"]
    require(0 < width <= route["clear_width_mm"] and joint["inside_mm"]>0,
            "核对门口要求净宽、室内进深和庭院第一段通行带。")
    length=math.dist(entry,path[1])
    require(length>0 and math.dist(entry,path[0])<=.1,"第一段游线必须从门口起算。")
    ux,uy=[(b-a)/length for a,b in zip(entry,path[1])]
    def at(t):
        return (entry[0]+t*ux,entry[1]+t*uy)
    inner=LineString([at(-joint["inside_mm"]),entry]).buffer(width/2,cap_style="flat")
    outer=LineString([entry,path[1]]).buffer(route["clear_width_mm"]/2,cap_style="flat")
    passage=inner.union(outer)
    door_ids=joint["door_ids"]
    selected=[d for d in plan["doors"] if d["id"] in door_ids]
    require(len(selected)==len(door_ids) and len(selected) in (1,2),"缺少相连的单扇或双扇门。")
    require(any(Polygon(room["polygon"]).covers(Point(at(-joint["inside_mm"]))) for room in plan["rooms"]),
            "室内通行带未接到室内房间，请核对实体墙及门的位置。")
    intervals=[]
    sweeps=[]
    leaves=[]
    for door in selected:
        theta=math.radians(door["angle"])
        a=door["hinge"]
        b=[a[0]+door["width"]*math.cos(theta),a[1]+door["width"]*math.sin(theta)]
        def position(pt):
            x,y=pt[0]-entry[0],pt[1]-entry[1]
            require(abs(x*ux+y*uy)<1.0,"首段通行带应垂直穿过共享门洞，核对门线和院界。")
            return x*uy-y*ux
        intervals.append(sorted([position(a),position(b)]))
        sweeps.append(door_geometry(door,False)[0])
        leaf=open_leaf(door)
        leaves.append(leaf)
    intervals.sort()
    if len(intervals)==2:
        require(abs(intervals[0][1]-intervals[1][0])<=1,"双扇闭合位置不一致。")
    half=max(width,route["clear_width_mm"])/2
    require(intervals[0][0]<=-half+.1 and intervals[-1][1]>=half-.1,
            "通行带偏出实际门洞，请重新对齐庭院入口和门扇。")
    for door,leaf in zip(selected,leaves):
        require(leaf.intersection(passage).area<.01, f'打开的门扇阻挡通行带 {door["id"]}')
    ids=joint.get("step_ids",[])
    by_id={s["id"]:s for s in plan["shell"]}
    obstacles={s["id"]:Polygon(s["polygon"]) for s in plan["shell"] if s.get("plan",True)
               and (s.get("obstacle",True) or s.get("role","wall")=="opening")}
    for item in plan["items"]:
        obstacles["item/"+item["id"]]=placed((0,0,1,1),item)
    site=Polygon(yard["boundary"])
    for room in plan["rooms"]:
        require(Polygon(room["polygon"]).intersection(site).area<.01,
                f'庭院边界侵入室内 {room["id"]}')
    for n,shape in obstacles.items():
        require(shape.intersection(site).area<.01,f"院界侵入房屋或家具 {n}")
    for item in yard["objects"]:
        x,y=item["at"]
        if "size_mm" in item:
            shape=turn_rect(x,y,*item["size_mm"],item.get("angle",0))
        else:
            shape=Point(x,y).buffer(item.get("trunk_radius_mm",item.get("radius_mm")))
        obstacles["garden/"+item["id"]]=shape
    for n,shape in obstacles.items():
        require(shape.intersection(passage).area<.01,f"门前内外通道被占用 {n}")
        require(all(shape.intersection(s).area<.01 for s in sweeps),f"门扇扫过障碍物 {n}")
    grade=yard["grade"]
    x,y,z=grade["origin"]
    gx,gy=grade["rise_per_mm"]
    local=lambda pos:z+(pos[0]-x)*gx+(pos[1]-y)*gy
    top=joint["indoor_z_mm"]
    offset=0.0
    surface_profile=[]
    heights=[top]
    if ids:
        for sid in ids:
            step=by_id[sid]
            shape=Polygon(step["polygon"])
            require(site.buffer(.01).covers(shape),f"台阶未落在庭院内 {sid}")
            depths=[(px-entry[0])*ux+(py-entry[1])*uy for px,py in step["polygon"]]
            end=max(depths)
            require(abs(min(depths)-offset)<=.1 and offset<end<length,f"踏步不连续或首段太短 {sid}")
            strip=LineString([at(offset),at(end)]).buffer(route["clear_width_mm"]/2,cap_style="flat")
            require(shape.buffer(.01).covers(strip),f"踏步有效宽度不足 {sid}")
            level=step.get("z",0)+step["height"]
            surface_profile.extend([[*at(offset),heights[-1]],[*at(offset),level],[*at(end),level]])
            heights.append(level)
            offset=end
        surface_profile.append([*at(offset),local(at(offset))])
        surface_profile=[v for i,v in enumerate(surface_profile) if not i or v!=surface_profile[i-1]]
    heights.append(local(at(offset)))
    drops=[round(a-b,2) for a,b in zip(heights,heights[1:]) if abs(a-b)>.1]
    require(ids or not drops, "门内外高差未落实到踏步，检查地坪标高。")
    require(not drops or all(d*drops[0]>0 for d in drops),"踏步高程连续性异常。")
    for d in selected:
        require(abs(d.get("z",0)-top)<=.1, "门扇底标高与室内基准不符，复核门槛。")
    for obj in yard["objects"]:
        if obj.get("pullback_mm"):
            import shapely.affinity as affine
            angle=math.radians(obj.get("angle",0))
            shape=obstacles["garden/"+obj["id"]]
            moved=affine.translate(shape,-obj["pullback_mm"]*math.sin(angle),obj["pullback_mm"]*math.cos(angle))
            sweep=shape.union(moved).convex_hull
            require(all(sweep.intersection(s).area<.01 for s in sweeps),f'退椅范围进入门扇扫掠区 {obj["id"]}')
    return dict(entry=key,door_ids=door_ids,route=route["id"],inside_mm=joint["inside_mm"],
                opening_mm=round(intervals[-1][1]-intervals[0][0],2),tested_clear_width_mm=width,
                outdoor_width_mm=route["clear_width_mm"],indoor_z_mm=top,outdoor_z_mm=heights[-1],
                step_drops_mm=drops,step_profile=surface_profile,polygon_mm=list(inner.exterior.coords)[:-1])

def build_linked(plan, work:Path, source, model, frame):
    yard=plan["courtyard"]
    area_ids={x["id"] for group in ("surfaces","objects","routes","gates","drains","protected","levels") for x in yard.get(group,[])}
    home_ids={x["id"] for group in ("items","keepouts","doors","shell") for x in plan.get(group,[])}
    duplicates=(area_ids|set(yard["entries"])|set(yard.get("stops",{}))) & home_ids
    require(not duplicates,f"两区对象重名 {sorted(duplicates)}")
    joint=perimeter_check(plan)
    def load(name):
        return json.loads((work/name).read_text("utf8"))
    def save(name,data):
        (work/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf8")
    indoor(plan,work,source,model,frame)
    house=load("layout-check.json")
    if frame:
        doc=ezdxf.readfile(work/"frame.dxf")
        if "SL-BOUNDARY" not in doc.layers:
            doc.layers.add("SL-BOUNDARY",color=7,lineweight=30)
        doc.modelspace().add_lwpolyline(yard["boundary"],close=True,dxfattribs={"layer":"SL-BOUNDARY"})
        doc.saveas(work/"frame.dxf")
        reopened=ezdxf.readfile(work/"frame.dxf")
        require(not reopened.audit().has_errors and "SL-BOUNDARY" in reopened.layers,"框架与院界回读失败。")
    if model:
        first=load("solids.json")["solids"]
    for c in house["operating_clearances"]:
        require(Polygon(joint["polygon_mm"]).intersection(Polygon(c["polygon_mm"])).area < .01,
                f'家具使用范围侵入门前通道 {c["item"]}')
    outdoor(yard,work,work/"furnished.dxf",model,link=joint)
    site=load("layout-check.json")
    # Include interior checks on the actual final drawing, not only on the intermediate.
    from wall_topology import inspect,accept
    final=ezdxf.readfile(work/"site-layout.dxf")
    inserts=[e for e in final.modelspace() if e.dxftype()=="INSERT" and e.has_xdata("FP_LAYOUT")]
    expected={i["id"]:i for i in plan["items"]}
    require(len(inserts)==len(expected),"合图丢失室内图块。")
    for entity in inserts:
        k=entity.get_xdata("FP_LAYOUT")[0].value
        item=expected.pop(k)
        require(math.dist(tuple(entity.dxf.insert)[:2],item["at"])<1e-5 and
                abs((entity.dxf.rotation-item.get("angle",0)+180)%360-180)<1e-5,f"合图时家具移动 {k}")
    if house["wall_topology"]:
        layers=plan["wall_review"]["base_layers"] if source else ["FP-WALL"]
        house["wall_topology"]=inspect(final,layers)
        accept(house["wall_topology"],plan["wall_review"]["faces"])
    if joint["step_profile"]:
        route=next(e for e in final.modelspace() if e.dxftype()=="POLYLINE" and
                   e.has_xdata("SPATIAL_SITE") and e.get_xdata("SPATIAL_SITE")[0].value==joint["route"])
        positions=[tuple(v.dxf.location) for v in route.vertices]
        if math.dist(positions[0],joint["step_profile"][0])>.1:
            positions.reverse()
        require(len(positions)>len(joint["step_profile"]) and
                all(math.dist(a,b)<.1 for a,b in zip(positions,joint["step_profile"])),
                "合图后踏步高程与路径不符。")
    if model:
        second=load("solids.json")["solids"]
        both=first+second
        require(first and second and len({s["id"] for s in both})==len(both),"缺少一组模型或构件重名。")
        save("solids.json",dict(units="mm",solids=both))
        house["model_counts"]=dict(interior=len(first),courtyard=len(second),total=len(both))
    house.update(courtyard=site,connection=joint)
    save("layout-check.json",house)
