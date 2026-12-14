"""Summarise declared floor areas and compare explicit, sourced project targets."""
import math

from shapely.geometry import Point
from shapely.ops import unary_union

from furnish import placed, region
from layout_checks import require
from site_layout import turn_rect


def _check(t, metric, ids, value):
    unit = "m²" if metric.endswith("_m2") else "mm"
    names = {"gap_mm":"投影净距", "width_mm":"宽度", "depth_mm":"进深", "area_m2":"面积",
             "unoccupied_m2":"扣除家具后", "clear_width_mm":"测试通行带宽"}
    label = t.get("label") or (" / ".join(ids) + " · " + names[metric])
    source = t.get("source", "")
    required = t.get("required", False)
    lo, hi = t.get("min"), t.get("max")
    require(isinstance(label, str) and isinstance(source, str) and type(required) is bool,
            "目标名称、依据应为文字，required 应为布尔值。")
    bounded = lo is not None or hi is not None
    require(not required or bounded, f"{label} 设为必达时须写明 min 或 max。")
    require(not bounded or source.strip(), f"{label} 缺少目标来源 source。")
    for limit in (lo, hi):
        if limit is not None:
            require(type(limit) in (int, float) and math.isfinite(limit) and limit >= 0,
                    f"{label} 的上下限必须是非负有限数。")
    require(lo is None or hi is None or lo <= hi, f"{label} 的 min 大于 max。")
    require(math.isfinite(value), f"{label} 未得到有效读数。")
    # Use the unrounded measurement for comparisons, allowing only numerical noise.
    eps = 1e-10 if unit == "m²" else 1e-7
    low = lo is not None and value < lo - eps
    high = hi is not None and value > hi + eps
    if required and (low or high):
        delta = lo-value if low else value-hi
        action = "低于下限" if low else "超出上限"
        raise ValueError(f"{label} 量得 {value:.10g} {unit}，{action} {delta:.8g} {unit}。依据为{source}。")
    return dict(metric=metric, ids=ids, label=label, value=round(value, 9),
                unit=unit, min=lo, max=hi, source=source, required=required,
                met=not (low or high) if bounded else None)


def _target(t, measurements, shapes):
    require(isinstance(t, dict), "brief.targets 每一项应是一个对象。")
    metric, ids = t.get("metric"), t.get("ids")
    require(isinstance(metric, str) and metric in {"gap_mm", *measurements},
            f"未知项目指标 {metric}，请核对设计标准文档。")
    n = 2 if metric == "gap_mm" else 1
    require(isinstance(ids, list) and len(ids) == n and
            all(isinstance(k,str) and k for k in ids) and len(set(ids)) == n,
            f"{metric} 需要填写 {n} 个不同对象的 ID。")
    if metric == "gap_mm":
        for key in ids:
            require(key in shapes, f"未找到要量距的物件 {key}。")
        a, ra = shapes[ids[0]]
        b, rb = shapes[ids[1]]
        # For circular objects keep exact radii instead of tessellating the boundary.
        value = max(0.0, a.distance(b) - ra - rb)
    else:
        key = ids[0]
        require(key in measurements[metric], f"{key} 无对应的 {metric} 读数。")
        value = measurements[metric][key]
        require(value is not None, f"{key} 同时指房间与场地分区，请给两者使用不同 ID。")
    return _check(t, metric, ids, value)


def evaluate(plan: dict, report: dict) -> dict:
    """Run after CAD geometry checks. The caller supplies the matching readback report."""
    require(plan["units"] == "mm", "空间核对使用毫米坐标。")
    brief = plan.get("brief", {})
    require(isinstance(brief,dict) and isinstance(brief.get("targets",[]),list),
            "项目要求放在 brief 对象内，targets 使用数组。")
    yard = plan.get("courtyard") if plan["scenario"] == "interior" else plan
    measurements = {key:{} for key in
                    ("width_mm","depth_mm","area_m2","unoccupied_m2","clear_width_mm")}
    rooms, shapes, notes = [], {}, []
    site = None

    def register(key, geometry, width, depth, radius=0):
        require(key not in shapes, f"物件 ID 重复 {key}")
        shapes[key] = geometry, radius
        measurements["width_mm"][key] = width
        measurements["depth_mm"][key] = depth

    if plan["scenario"] == "interior":
        for item in plan["items"]:
            register(item["id"], placed((0,0,1,1),item), *item["size"][:2])
        furniture = unary_union([geom for geom, _ in shapes.values()])
        bands = [(c["item"],region(c["polygon_mm"],c["item"]))
                 for c in report.get("operating_clearances",[])]
        use = unary_union([shape for _,shape in bands])
        names = {i["id"]:i.get("label") or i["id"] for i in plan["items"]}
        # A layout can pass collision checks while depending on staggered use.
        shared = set()
        for i,(key,shape) in enumerate(bands):
            for other,second in bands[:i]:
                if key != other and shape.intersection(second).area > 1e-5:
                    shared.add("和".join(sorted((names[key],names[other]))))
        if shared:
            notes.append("存在共用操作空间，请核实是否能错时使用。" + "、".join(sorted(shared)) + "。")
        for room in plan["rooms"]:
            key = room["id"]
            area = region(room["polygon"], key)
            occupied = area.intersection(furniture).area
            remaining = area.area - occupied
            measurements["area_m2"][key] = area.area / 1e6
            measurements["unoccupied_m2"][key] = remaining / 1e6
            rooms.append(dict(id=key, label=room.get("label") or key,
                              area_m2=round(area.area / 1e6,4),
                              footprint_m2=round(occupied / 1e6,4),
                              unoccupied_m2=round(remaining / 1e6,4),
                              clearance_m2=round(area.intersection(use).area / 1e6,4)))
        notes.append("剩余面积只扣除已录入家具设备的平面投影，仍含通道、门扇及使用预留。重叠操作区只计一次。")

    if yard:
        yard_report = report["courtyard"] if "courtyard" in plan else report
        boundary = region(yard["boundary"], "boundary")
        patches = []
        for s in yard["surfaces"]:
            key = s["id"]
            surface = region(s["polygon"], key)
            patches.append(surface)
            areas = measurements["area_m2"]
            areas[key] = None if key in areas else surface.area / 1e6
        assigned = boundary.intersection(unary_union(patches)).area
        site = dict(area_m2=round(boundary.area / 1e6,4),
                    surface_m2=round(assigned / 1e6,4),
                    unassigned_m2=round((boundary.area-assigned) / 1e6,4))
        for obj in yard["objects"]:
            key = obj["id"]
            if obj["kind"] in {"bench","chair","table"}:
                w,d = obj["size_mm"]
                register(key,turn_rect(*obj["at"],w,d,obj.get("angle",0)),w,d)
            else:
                r = obj["trunk_radius_mm"] if obj["kind"] == "tree" else obj["radius_mm"]
                register(key,Point(obj["at"]),2*r,2*r,r)
        for route in yard_report["routes"]:
            measurements["clear_width_mm"][route["id"]] = route["tested_clear_width_mm"]
        notes.append("场地按水平投影计。通行宽度取实际通过几何检查的指定带宽，不能据此推定最大净宽。")

    targets = [_target(t,measurements,shapes) for t in brief.get("targets",[])]
    if any(t["metric"] == "gap_mm" for t in targets):
        notes.append("间距为两物件投影的最短直线距离，不考虑中间障碍物。乔木按树干计。")
    return dict(rooms=rooms,site=site,targets=targets,notes=notes)
