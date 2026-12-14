"""Emit material joints clipped to the actual surface and editable screen prisms."""
import math
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from layout_checks import require

def joints(surface, poly):
    """Full courses from the declared datum. Suppress co-linear perimeter strokes."""
    w,h=surface["module_mm"]
    x0,y0=surface.get("joint_origin",[0,0])
    shift=surface.get("stagger",0)
    require(all(type(v) in (int,float) and math.isfinite(v) for v in (w,h,x0,y0,shift))
            and min(w,h)>0 and 0<=shift<1, "检查铺装模数、起点与错缝比例。")
    ax,ay,bx,by=poly.bounds
    def span(a,b,c,d):
        return range(math.floor((a-c)/d),math.ceil((b-c)/d))
    rows=span(ay,by,y0,h)
    require(len(rows)*(3+(bx-ax)/w)<60000,"铺装分缝过密，请复核毫米单位或缩小出图范围。")
    def clipped(a,b):
        hit=LineString((a,b)).intersection(poly).difference(poly.boundary)
        for stroke in getattr(hit,"geoms",[hit]):
            if stroke.geom_type=="LineString" and stroke.length>.01:
                yield tuple(stroke.coords[0]),tuple(stroke.coords[-1])
    for j in rows:
        y=y0+j*h
        yield from clipped((ax,y),(bx,y))
        x=x0+(j%2)*shift*w
        for i in span(ax,bx,x,w):
            yield from clipped((x+i*w,y),(x+i*w,y+h))


def add_details(yard,ms,tag,prism,level):
    for s in yard["surfaces"]:
        if "module_mm" not in s: continue
        poly=Polygon(s["polygon"])
        for pt,end in joints(s,poly):
            tag(ms.add_line(pt,end,dxfattribs={"layer":"SL-JOINT"}),s["id"])
    for s in yard["landscape"].get("screens",[]):
        thickness=s.get("thickness_mm",40)
        area=orient(LineString([s["a"],s["b"]]).buffer(thickness/2,cap_style="flat"),1)
        key=s["id"]
        tag(ms.add_lwpolyline(list(area.exterior.coords)[:-1],close=True,
            dxfattribs={"layer":"SL-SCREEN"}),key)
        h=s["height_mm"]
        prism("Screens/"+key,area,h,lambda point:level(point)+h)
