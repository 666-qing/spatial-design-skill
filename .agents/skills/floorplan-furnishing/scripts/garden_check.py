"""Optional planting, ground, sightline and revision review after site_layout.build."""
from collections import defaultdict
import json
import math
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union

from layout_checks import require
from site_layout import turn_rect


def _positive(n, label):
    require(type(n) in (int,float) and math.isfinite(n) and n > 0, f"{label} 应为正数。")
    return n


def _pt(pt, n, label):
    require(isinstance(pt,(tuple,list)) and len(pt)==n and
            all(type(v) in (float,int) and math.isfinite(v) for v in pt),
            f"{label} 需要 {n} 个有限坐标。")
    return pt


def _areas(yard):
    areas = defaultdict(float)
    mats = defaultdict(float)
    for row in yard["surfaces"]:
        area = Polygon(row["polygon"]).area / 1e6
        k = row["kind"]
        mat = row.get("material", k)
        require(isinstance(mat,str) and mat.strip(), f'{row["id"]} 缺少材质名称。')
        areas[k] += area
        mats[mat] += area
    site = Polygon(yard["boundary"]).area / 1e6
    return dict(site_area_m2=round(site,4),hard_m2=round(areas["paving"]+areas["deck"],4),
                soft_m2=round(areas["planting"]+areas["lawn"],4),water_m2=round(areas["water"],4),
                gravel_m2=round(areas["gravel"],4),
                unassigned_m2=round(max(0.,site-sum(areas.values())),4),
                materials_m2={k:round(a,4) for k,a in mats.items()})


def _features(y, spatial_only=False):
    # Compare actual form, not how the designer named it or ordered the vertices.
    out = {}
    def put(layer, item, shape, *keys):
        key=item["id"]
        require(key not in out,f"庭院构件重名 {key}")
        attrs={k:item[k] for k in keys if k in item}
        if spatial_only:
            for field in ("material","species","form","mature_diameter_mm","clear_stem_mm","module_mm","joint_origin","stagger"):
                attrs.pop(field,None)
        out[key]=(layer,shape.normalize().wkb_hex,json.dumps(attrs,sort_keys=True))
    for i in y["surfaces"]:
        put("地表",i,Polygon(i["polygon"]),"kind","material","thickness_mm","water_level_mm",
            "module_mm","joint_origin","stagger")
    for i in y["routes"]:
        put("游线",i,LineString(i["points"]),"clear_width_mm")
    for i in y["objects"]:
        layer = ("种植" if i["kind"] in ("tree","shrub")
                 else "家具" if i["kind"] in ("bench","chair","table") else "造景")
        put(layer,i,Point(i["at"]),"kind","size_mm","radius_mm","trunk_radius_mm","height_mm",
            "angle","base_offset_mm","species","form","clear_stem_mm","mature_diameter_mm")
    for i in y.get("landscape",{}).get("screens",[]):
        put("围合",i,LineString([i["a"],i["b"]]),"height_mm","material","thickness_mm","vine")
    return out


def _changed_layers(a,b):
    groups = {v[0] for v in (*a.values(),*b.values())}
    return sorted(g for g in groups if sorted(v for v in a.values() if v[0]==g)
                  != sorted(v for v in b.values() if v[0]==g))


def _changes(y, old, areas):
    a,b = _features(old),_features(y)
    for group in ("objects","surfaces","routes","screens"):
        def rows(source):
            return (source.get("landscape",{}) if group=="screens" else source).get(group,[])
        now={i["id"]:i for i in rows(y)}
        for i in rows(old):
            if not (i.get("retained") or i.get("locked")):
                continue
            key=i["id"]
            j=now.get(key)
            require(j and (not i.get("retained") or j.get("retained"))
                    and (not i.get("locked") or j.get("locked")),
                    f"上一版保留项 {key} 丢失或取消锁定，请核实变更依据。")
            # Allow adding species records without changing the surveyed geometry.
            keys=("at","kind","angle","size_mm","radius_mm","trunk_radius_mm","base_offset_mm",
                  "height_mm","protection_radius_mm","thickness_mm","water_level_mm","clear_width_mm")
            require(a[key][1]==b[key][1] and all(i.get(k)==j.get(k) for k in keys)
                    and all(i[k]==j.get(k) for k in ("material","module_mm","joint_origin","stagger") if k in i),
                    f"保留项 {key} 的位置或规格发生变化，请先核实。")
    add,remove = sorted(b.keys()-a.keys()),sorted(a.keys()-b.keys())
    modified = sorted(k for k in a.keys() & b.keys() if a[k]!=b[k])
    changed=_changed_layers(a,b)
    spatial=_changed_layers(_features(old,True),_features(y,True))
    before=_areas(old)
    return dict(changed_groups=changed,landscape_changed=any(g!="家具" for g in changed),
                spatial_groups=[g for g in spatial if g!="家具"],
                added=add,removed=remove,modified=modified,
                hard_delta_m2=round(areas["hard_m2"]-before["hard_m2"],4),
                soft_delta_m2=round(areas["soft_m2"]-before["soft_m2"],4),
                gravel_delta_m2=round(areas["gravel_m2"]-before["gravel_m2"],4))


def _plants(y, site, paths, warnings):
    beds = unary_union([Polygon(s["polygon"]) for s in y["surfaces"]
                        if s["kind"] in ("planting","lawn")])
    groups=defaultdict(list)
    maturity=[]
    crowns=[]
    for i in y["objects"]:
        if i["kind"] not in ("tree","shrub"):
            continue
        key=i["id"]
        center=Point(i["at"])
        tree=i["kind"]=="tree"
        if not i.get("retained"):
            require(beds.covers(center) and beds.boundary.distance(center) >=
                    (i["trunk_radius_mm"] if tree else 0)-.001,
                    f"{key} 的株心或树干超出种植面，请在种植带内落位。")
        if i.get("retained") and "mature_diameter_mm" not in i:
            continue
        form=i.get("form","canopy" if tree else "bush")
        name=i.get("species") or "待选种"
        require(form in ("canopy","bush","ground","spire","grass") and isinstance(name,str),
                f"{key} 的 form 或 species 无效。")
        groups[name,form].append(key)
        if "mature_diameter_mm" not in i or not i.get("species"):
            warnings.append(f"{key} 缺种类或成株幅度，未填幅度时暂按图示外径估计。")
        d=_positive(i.get("mature_diameter_mm",2*i["radius_mm"]),key)
        r=d/2
        if d<2*i["radius_mm"]:
            warnings.append(f"{key} 的成株幅度小于当前图示，请核实修剪假设。")
        margins={k:s.distance(center)-r for k,s in paths.items()}
        route_ids=[k for k,gap in margins.items() if gap<-.001]
        nearest=min(margins,key=margins.get) if margins else None
        edge=site.boundary.distance(center)-r
        row=dict(id=key,diameter_mm=d,routes=route_ids,nearest_route=nearest,
                 route_margin_mm=round(margins[nearest],2) if nearest is not None else None,
                 edge_margin_mm=round(edge,2),outside_site=edge<-.001,overlaps=[])
        for other,pt,radius in crowns:
            if pt.distance(center) < r+radius-.001:
                row["overlaps"].append(other["id"])
                other["overlaps"].append(key)
        crowns.append((row,center,r))
        maturity.append(row)
    for label,field in (("成株投影进入通行带，复核枝下净空或修剪","routes"),
                        ("成株投影越过院界，复核邻界与维护","outside_site")):
        keys=[m["id"] for m in maturity if m[field]]
        if keys:
            warnings.append(f"{label} · "+"、".join(keys))
    planting=[dict(species=name,form=form,count=len(ids),ids=ids) for (name,form),ids in groups.items()]
    return planting,maturity


def _sightlines(y, landscape, paths, warnings):
    x0,y0,z0=y["grade"]["origin"]
    gx,gy=y["grade"]["rise_per_mm"]
    def floor(xy):
        return z0+(xy[0]-x0)*gx+(xy[1]-y0)*gy
    volumes=[]
    ids=set()
    for o in y["objects"]:
        xy=o["at"]
        k=o["id"]
        ids.add(k)
        base=floor(xy)+o.get("base_offset_mm",0)
        top=base+o["height_mm"]
        if o["kind"]=="tree":
            stem=o.get("clear_stem_mm",.55*o["height_mm"])
            require(type(stem) in (int,float) and 0<=stem<o["height_mm"],
                    f"{k} 的枝下高必须在地面与树顶间。")
            volumes.append((k,Point(xy).buffer(o["trunk_radius_mm"]),base,top))
            base+=stem
        shape=(Point(xy).buffer(o["radius_mm"]) if "radius_mm" in o
               else turn_rect(*xy,*o["size_mm"],o.get("angle",0)))
        volumes.append((k,shape,base,top))
    site=Polygon(y["boundary"])
    plants={obj["id"]:obj for obj in y["objects"] if obj["kind"] in ("tree","shrub")}
    for s in landscape.get("screens",[]):
        key=s["id"]
        require(key and key not in ids,f"景墙或构件重名 {key}")
        ids.add(key)
        line=LineString([_pt(s[k],2,key) for k in ("a","b")])
        require(line.length>.001,f"{key} 的屏障两端点重合。")
        height=_positive(s["height_mm"],key)
        depth=_positive(s.get("thickness_mm",40),key)
        footprint=line.buffer(depth/2,cap_style="flat")
        if "vine" in s:
            v=s["vine"]
            lo,hi=_pt(v["t"],2,key)
            require(v["root"] in plants and 0<=lo<hi<=1 and v["side"] in (-1,1)
                    and 0<=v["low_mm"]<v["high_mm"]<=height,
                    f"{key} 请核对藤本根部、牵引段和高度。")
            a,b=[line.interpolate(t,normalized=True) for t in (lo,hi)]
            vine=LineString([a,b]).offset_curve(v["side"]*80).buffer(55,cap_style="flat")
            if not site.covers(vine):
                warnings.append(f"{key} 藤本牵引超出边界，检查内侧方向。")
            for rid,area in paths.items():
                require(vine.intersection(area).area<=.001,f"{key} 牵引段压入游线 {rid}。")
        if not site.buffer(.1).covers(footprint):
            warnings.append(f"屏障 {key} 含厚度局部超出院界，请核实原有背景或新建范围。")
        for rid,area in paths.items():
            require(footprint.intersection(area).area<=.001,f"屏障 {key} 侵入游线 {rid}。")
        volumes.append((key,footprint,None,height))
    views=[]
    seen=set()
    for v in landscape.get("views",[]):
        k=v["id"]
        require(k and k not in seen,f"视线名称重复 {k}")
        seen.add(k)
        focus=v.get("focus")
        require(not focus or focus in ids,f"视线 {k} 的主景 {focus} 没有对应物件或屏障。")
        eye=_pt(v["eye"],3,k)
        aim=_pt(v["target"],3,k)
        ray=LineString([eye[:2],aim[:2]])
        require(ray.length>.001,f"视线 {k} 的水平投影过短。")
        blocks=[]
        for key,shape,base,top in volumes:
            if key==focus or key in blocks:
                continue
            cut=shape.intersection(ray)
            if cut.is_empty:
                continue
            # Along the clipped 2D interval both ray and grade are affine.
            zs=[]
            for pt in cut.coords:
                t=ray.project(Point(pt),normalized=True)
                z=eye[2]+(aim[2]-eye[2])*t
                zs.append(z-floor(pt) if base is None else z)
            if min(zs)<=top and max(zs)>=(0 if base is None else base):
                blocks.append(key)
        if blocks:
            warnings.append(f"{k} 视线遇到 " + "、".join(blocks) + "，需从模型判断框景或遮挡。")
        views.append(dict(id=k,label=v.get("label",k),focus=focus,
                          distance_mm=round(math.dist(eye,aim),2),blockers=blocks))
    return views


def evaluate(yard,previous_yard=None):
    """Receive the validated courtyard / site, never the top-level indoor document."""
    if "landscape" not in yard:
        if previous_yard and "landscape" in previous_yard:
            raise ValueError("本次删除了上一版 landscape，请先核实是否遗漏庭院设计数据。")
        return None
    land=yard["landscape"]
    require(isinstance(land,dict),"landscape 应为对象。")
    for key in ("views","screens"):
        require(isinstance(land.get(key,[]),list),f"landscape.{key} 应为列表。")
    paths={r["id"]:LineString(r["points"]).buffer(r["clear_width_mm"]/2,
           cap_style="flat",join_style="mitre") for r in yard["routes"]}
    areas=_areas(yard)
    warnings=[]
    changes=_changes(yard,previous_yard,areas) if previous_yard else None
    if changes and not changes["landscape_changed"]:
        warnings.append("庭院地表、游线、种植和造景未变，勿把家具调整或视角变化计作新景观方案。")
    elif changes and not changes["spatial_groups"]:
        warnings.append("仅材质、品种或冠幅等资料变化，未改变景观分区和布置。")
    planting,maturity=_plants(yard,Polygon(yard["boundary"]),paths,warnings)
    views=_sightlines(yard,land,paths,warnings)
    if not views:
        warnings.append("尚未声明庭院视点，补查入口、转角和坐席所见。")
    return dict(**areas,retained_count=sum(1 for i in yard["objects"] if i.get("retained")),
                planting=planting,maturity=maturity,views=views,changes=changes,warnings=warnings)
