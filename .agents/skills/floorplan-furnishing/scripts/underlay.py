"""Register a rectified PNG with plan coordinates using two points plus check points."""
import base64
import math
from pathlib import Path
import struct

from layout_checks import require


def registration(path: Path, plan):
    data = path.read_bytes()
    require(data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24, "叠图输入需为 PNG。")
    width,height = struct.unpack(">II",data[16:24])
    spec = plan.get("registration", {})
    controls = spec.get("controls", [])
    require(len(controls) == 2, "叠图需两处 controls，分别记录 px 和 xy_mm。")
    points = []
    for record in [*controls, *spec.get("checks", [])]:
        u,v = record["px"]
        x,y = record["xy_mm"]
        require(0 <= u <= width and 0 <= v <= height and math.isfinite(x) and math.isfinite(y),
                "核对原图像素坐标和 CAD 毫米坐标。")
        # Screen and SVG both point down the page. CAD points up.
        points.append((complex(u,v), complex(x,-y)))
    (a,x),(b,y) = points[:2]
    require(a != b and x != y, "标定两点必须相距一段可测长度。")
    ratio = (y-x)/(b-a)
    offset = x-a*ratio
    errors = [abs(pixel*ratio+offset-world) for pixel,world in points[2:]]
    require(all(abs(v-a)>1e-6 and abs(v-b)>1e-6 for v,_ in points[2:]),
            "独立复量点不能重复使用标定两端。")
    dimensions=[]
    for entry in spec.get("dimensions",[]):
        start,end=entry["px"]
        length=entry["length_mm"]
        require(length>0 and math.isfinite(length) and start!=end and
                all(0<=i<=width and 0<=j<=height for i,j in (start,end)), "复量线段或长度无效。")
        measured=abs(ratio)*math.dist(start,end)
        deviation=measured-length
        tolerance=spec["tolerance_mm"]
        require(math.isfinite(tolerance) and tolerance>=0,"请给出真实的读图容差。")
        if abs(deviation)>tolerance:
            require(str(entry.get("note","")).strip(),
                    f'{entry["label"]} 图上 {measured:.1f} mm，标注 {length} mm。核实端点差异，在 note 说明待复量原因，勿拉伸图形。')
        dimensions.append(dict(label=entry["label"],given_mm=length,measured_mm=round(measured,2),
                               delta_mm=round(deviation,2),pending=abs(deviation)>tolerance,
                               note=entry.get("note","")))
    if errors:
        tolerance = spec.get("tolerance_mm")
        require(isinstance(tolerance,(int,float)) and math.isfinite(tolerance) and tolerance >= 0,
                "请按本次图像精度给出复量容差 tolerance_mm。")
        require(max(errors) <= tolerance+1e-7,
                f"独立点偏差 {max(errors):.2f} mm，超过 {tolerance} mm。核实量取端点、轴向与图像透视。")
    return {"width":width,"height":height,"mm_per_pixel":abs(ratio),
            "svg_matrix":[ratio.real,ratio.imag,-ratio.imag,ratio.real,offset.real,offset.imag],
            "check_errors_mm":errors,"dimensions":dimensions}


def image_element(source, info):
    matrix = " ".join(str(n) for n in info["svg_matrix"])
    data = base64.b64encode(source.read_bytes()).decode("ascii")
    return (f'<image class="underlay" width="{info["width"]}" height="{info["height"]}" '
            f'transform="matrix({matrix})" opacity="0.46" href="data:image/png;base64,{data}"/>')
