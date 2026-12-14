"""Read a DXF without saving it and identify evidence for a plan's base controls."""
from collections import Counter, defaultdict
from itertools import islice
from math import isfinite
from pathlib import Path

import ezdxf
from ezdxf import bbox
from ezdxf.enums import InsertUnits
from ezdxf.lldxf.const import DXFError


def _control_vertices(entity):
    kind = entity.dxftype()
    if kind == "LINE":
        return (entity.dxf.start, entity.dxf.end)
    if kind == "LWPOLYLINE":
        return entity.vertices_in_wcs()
    if kind == "POINT":
        return (entity.dxf.location,)
    if kind == "INSERT" and entity.ocs().uz.isclose((0, 0, 1)):
        return (entity.dxf.insert,)
    return ()


def _unit_report(code):
    try:
        name = InsertUnits(code).name
    except (ValueError, TypeError):
        name = "Unknown"
    if code == 4:
        note = "图头标为毫米。请以已知实长复核图中比例。"
    elif code in (None, 0) or name == "Unknown":
        note = "单位未能确定。请核实一个已知实长，再将工作副本标定为毫米。"
    else:
        note = "原图使用非毫米单位。请转换为毫米副本后重新检视、获取控制点并复量。"
    return {"insunits": code, "name": name, "declared_mm": code == 4, "note": note}


def inspect_drawing(path: Path) -> dict:
    """Return a JSON-ready modelspace inventory. Coordinates retain drawing units."""
    path = Path(path)
    if path.suffix.lower() != ".dxf":
        raise ValueError("请选择 DXF 文件。DWG 须先用兼容 CAD 另存为 DXF 工作副本。")
    try:
        doc = ezdxf.readfile(path)
    except (OSError, DXFError, ValueError, EOFError) as exc:
        raise ValueError(f"无法读取 DXF {path}: {exc}") from exc

    layers = defaultdict(Counter)
    types = Counter()
    inserts = Counter()
    arc_counts = Counter()
    arcs = defaultdict(list)
    bounds = bbox.BoundingBox()
    missing_bounds = Counter()
    # Keep only extremal points so candidates cover a plan even in a large model.
    directions = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]
    extremes = {}
    first_points = {}
    try:
        for entity in doc.modelspace():
            kind = entity.dxftype()
            layer = entity.dxf.get("layer", "0") if entity.dxf.is_supported("layer") else "0"
            types[kind] += 1
            layers[layer][kind] += 1
            if kind == "INSERT":
                inserts[entity.dxf.name] += 1
            if kind == "ARC":
                arc_counts[layer] += 1
                if len(arcs[layer]) < 12:
                    center = entity.ocs().to_wcs(entity.dxf.center)
                    arcs[layer].append({
                        "arc_handle": entity.dxf.handle, "layer": layer,
                        "center_wcs": list(center), "radius": entity.dxf.radius,
                        "start_angle_ocs_deg": entity.dxf.start_angle,
                        "end_angle_ocs_deg": entity.dxf.end_angle,
                        "positive_xy_plane": entity.ocs().uz.z > 0.999999,
                    })
            for vertex, point in enumerate(_control_vertices(entity)):
                xy = (point.x, point.y)
                if not all(map(isfinite, xy)):
                    continue
                candidate = {"handle": entity.dxf.handle, "vertex": vertex, "xy": list(xy),
                             "layer": layer, "type": kind}
                if len(first_points) < 4:
                    first_points.setdefault(xy, candidate)
                for direction in directions:
                    value = point.x * direction[0] + point.y * direction[1]
                    if direction not in extremes or value > extremes[direction][0]:
                        extremes[direction] = (value, candidate)
            try:
                box = bbox.extents([entity], fast=True)
                if box.has_data and all(map(isfinite, (*box.extmin, *box.extmax))):
                    bounds.extend([box.extmin, box.extmax])
                else:
                    missing_bounds[kind] += 1
            except (RecursionError, DXFError, ValueError, ArithmeticError, IndexError):
                missing_bounds[kind] += 1
    except (DXFError, ValueError, ArithmeticError, IndexError, TypeError) as exc:
        raise ValueError(f"DXF 模型空间有无法解析的实体：{exc}") from exc

    selected = {tuple(c["xy"]): c for _, c in extremes.values()}
    for xy, candidate in first_points.items():
        selected.setdefault(xy, candidate)
    # Sample across layers before selecting further arcs from the same layer.
    arc_samples = list(islice((group[i] for i in range(12) for group in arcs.values()
                               if i < len(group)), 12))
    layer_names = sorted(layers, key=lambda name: (-layers[name].total(), name))
    return {
        "source": str(path), "dxf_version": doc.dxfversion,
        "units": _unit_report(doc.header.get("$INSUNITS")),
        "modelspace_entity_count": types.total(), "entity_types": dict(types),
        "layer_count": len(layers),
        "layers": [{"name": name, "count": layers[name].total(), "types": dict(layers[name])}
                   for name in layer_names[:40]],
        "inserted_block_name_count": len(inserts), "inserted_blocks": dict(inserts.most_common(40)),
        "bounds_wcs": {"min": list(bounds.extmin), "max": list(bounds.extmax)} if bounds.has_data else None,
        "entities_without_bounds_by_type": dict(missing_bounds),
        "control_candidates": list(selected.values()),
        "native_arc_count": arc_counts.total(), "native_arc_layer_count": len(arc_counts),
        "native_arc_layers": dict(arc_counts.most_common(40)), "native_arc_candidates": arc_samples,
        "coverage": [
            "坐标、半径及包络沿用原图单位。范围为 ezdxf 支持几何的近似三维包络，可含图签及多图幅；文字、曲线、代理及外参需另行确认。",
            "图层、类型及图块数量按模型空间顶层实体统计。嵌套图块、外参及纸空间中的门与控制点需另查。按实例名计数的 INSERT 可代表阵列。",
            "每张清单最多显示 40 个图层或块名。控制点最多 12 个，须在目标图幅选相距远、可辨认的点并独立复量。",
            "原生 ARC 最多列 12 个示例。核实整层每个弧均为目标门扇后才填 arc_layers；混合层、块内门及多段线圆弧应单独识别。",
        ],
    }
