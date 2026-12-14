"""Render modelspace geometry from a reopened DXF; flag unsupported graphics."""
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET

import ezdxf
from ezdxf.path import make_path

COLORS = {
    "FP-FURN":"#a34f29", "SL-PAVING":"#8c7855", "SL-DECK":"#9c5e31",
    "SL-BED":"#4c754c", "SL-LAWN":"#83994a", "SL-TREE":"#286049",
    "SL-SHRUB":"#55804f", "SL-WATER":"#266e87", "SL-PROTECT":"#9e6939",
    "SL-ROCK":"#887962", "SL-LIGHT":"#ba8821", "SL-ROUTE":"#c04c22", "SL-LEVEL":"#566ba2", "SL-SEAT":"#984920",
    "SL-GRAVEL":"#847e74", "SL-SCREEN":"#60503d", "SL-JOINT":"#aaa296", "SL-GATE":"#425950", "SL-ENTRY":"#c04c22",
}
FILLS = {"SL-BED":"#dce7cb","SL-LAWN":"#e8edce","SL-WATER":"#c9e2e8",
         "SL-PAVING":"#e7e2d8","SL-DECK":"#eddaca","SL-SEAT":"#f7cda9",
         "SL-TREE":"#c1d8bd","SL-SHRUB":"#a7c7a1"}


def draw_preview(source: Path, dest: Path):
    doc = ezdxf.readfile(source)
    lines = []
    omitted = Counter()

    def visit(entity, parent="0", key="", depth=0):
        kind = entity.dxftype()
        if depth > 16 or not entity.dxf.is_supported("layer"):
            omitted[kind] += 1
            return
        layer = entity.dxf.layer if entity.dxf.layer != "0" else parent
        for app in ("SPATIAL_SITE","FP_LAYOUT"):
            if entity.has_xdata(app):
                data = entity.get_xdata(app)
                if data:
                    key = str(data[0].value)
        if kind == "INSERT":
            def skipped(child, reason):
                omitted[child.dxftype()] += 1
            for part in entity.virtual_entities(skipped_entity_callback=skipped):
                visit(part, layer, key, depth+1)
        elif kind == "POINT":
            vertex = entity.dxf.location
            lines.append((layer,key,[(vertex.x,-vertex.y)]))
        elif kind in {"LINE","ARC","CIRCLE","LWPOLYLINE","POLYLINE","ELLIPSE","SPLINE"}:
            try:
                points = [(v.x,-v.y) for v in make_path(entity).flattening(1)]
            except (TypeError,ValueError,AttributeError):
                omitted[kind] += 1
                return
            if points:
                lines.append((layer,key,points))
            else:
                omitted[kind] += 1
        else:
            omitted[kind] += 1

    for entity in doc.modelspace():
        visit(entity)
    if not lines:
        raise ValueError("预览未找到支持的模型空间图元。请在 CAD 宿主核对图幅和外参。")
    xs,ys = zip(*(pt for _,_,points in lines for pt in points))
    w,h = max(xs)-min(xs), max(ys)-min(ys)
    span = max(w,h,1)
    pad = span*.045
    svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",
                     viewBox=f"{min(xs)-pad} {min(ys)-pad} {w+2*pad} {h+2*pad}",
                     role="img", **{"aria-label":"从 DXF 回读的平面线稿"})
    groups = {name:ET.SubElement(svg,"g",{"class":name}) for name in ("ground","base","objects","routes")}
    for layer,key,points in lines:
        if layer in {"SL-ROUTE","SL-LEVEL","SL-PROTECT","SL-ENTRY"}:
            category = "routes"
        elif layer in {"SL-PAVING","SL-DECK","SL-BED","SL-LAWN","SL-WATER","SL-GRAVEL","SL-JOINT"}:
            category = "ground"
        elif layer == "FP-FURN" or (layer in COLORS and layer!="SL-GATE"):
            category = "objects"
        else:
            category = "base"
        color = COLORS.get(layer,"#2a403f")
        attrs = {"stroke":color,"stroke-width":str(span/(550 if category=="base" else 720)),
                 "stroke-linejoin":"round","stroke-linecap":"round","data-feature":key}
        if layer=="SL-JOINT":attrs["stroke-width"]=str(span/1850)
        if len(points)==1:
            x,y = points[0]
            ET.SubElement(groups[category],"circle",cx=str(x),cy=str(y),r=str(span/205),fill=color,**attrs)
            continue
        if layer in {"SL-ROUTE","SL-PROTECT","SL-LEVEL"}:
            attrs["stroke-dasharray"] = f"{span/115} {span/175}"
        fill = FILLS.get(layer,"none") if points[0]==points[-1] else "none"
        node = ET.SubElement(groups[category],"polyline",
            points=" ".join(f"{x:.4f},{y:.4f}" for x,y in points),fill=fill,**attrs)
        if key:
            ET.SubElement(node,"title").text = key
    ET.ElementTree(svg).write(dest,encoding="utf-8",xml_declaration=True)
    ET.parse(dest)
    return dict(omitted)
