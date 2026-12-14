"""Add check dimensions to a separate, millimetre DXF and verify its paper layout."""
import math
from pathlib import Path

import ezdxf
from ezdxf import bbox
from ezdxf.math import BoundingBox2d

from layout_checks import require


DIM, FRAME, VIEW = "FP-DIM", "FP-SHEET", "FP-VIEW"
LAYOUT, STYLE = "FP-A3", "FP-MM"
PAPER, WINDOW = (420, 297), (388, 244)


def pair(value):
    require(isinstance(value,(list,tuple)) and len(value)==2 and
            all(type(n) in (int,float) and math.isfinite(n) for n in value),
            "尺寸界点须为有限毫米坐标 [x,y]。")
    return tuple(value)


def dimensions(plan, extent):
    """Pick real endpoints on the extrema, choosing the shorter outside witnesses."""
    walls = [s for s in plan.get("shell",[]) if s.get("role","wall")=="wall" and s.get("plan",True)]
    footprint = walls or plan.get("rooms",[])
    points = [pair(pt) for obj in footprint for pt in obj["polygon"]]
    site = plan.get("courtyard",plan)
    points.extend(pair(pt) for pt in site.get("boundary",[]))
    require(points,"缺少可量取的墙体、房间或场地边界。")
    for axis in (0,1):
        other = 1-axis
        low,high = min(pt[axis] for pt in points),max(pt[axis] for pt in points)
        require(low<high,"控制范围缺少宽度或高度。")
        choices = []
        for side,edge in [(-1,extent.extmin[other]),(1,extent.extmax[other])]:
            def gap(pt):
                return abs(pt[other]-edge)
            a,b = [min((pt for pt in points if pt[axis]==x),key=gap) for x in (low,high)]
            choices.append((gap(a)+gap(b),side,edge,a,b))
        _,side,edge,a,b = min(choices)
        yield dict(kind=("span_x","span_y")[axis],a=a,b=b,mm=high-low,side=side,edge=edge)
    for custom in plan.get("dimensions",[]):
        a,b = pair(custom["a"]),pair(custom["b"])
        off = custom["offset_mm"]
        require(type(off) in (float,int) and math.isfinite(off) and off!=0 and a!=b,
                "对齐标注需要两个不同点与非零偏移 offset_mm。")
        yield dict(kind="aligned",a=a,b=b,mm=math.dist(a,b),offset_mm=off)


def add_dimensions(doc, rows, scale):
    ms=doc.modelspace()
    doc.dimstyles.new(STYLE,dxfattribs={
        "dimtxt":2.6*scale,"dimasz":2.1*scale,"dimexo":.8*scale,"dimexe":1.3*scale,
        "dimgap":.65*scale,"dimtad":1,"dimtih":0,"dimtoh":0,"dimscale":1,
        "dimlfac":1,"dimdec":2,"dimzin":8,"dimdsep":46})
    labels = []
    for row in rows:
        kw=dict(p1=row["a"],p2=row["b"],dimstyle=STYLE,dxfattribs={"layer":DIM})
        if row["kind"]=="aligned":
            style=ms.add_aligned_dim(distance=row["offset_mm"],**kw)
        else:
            edge=row["edge"]+row["side"]*12*scale
            horizontal=row["kind"]=="span_x"
            style=ms.add_linear_dim(base=(0,edge) if horizontal else (edge,0),
                                    angle=0 if horizontal else 90,**kw)
        style.render()
        dim=style.dimension
        row["handle"]=dim.dxf.handle
        # Bounding boxes are approximate, so err on the side of flagging a clash.
        box=bbox.extents(e for e in dim.virtual_entities() if e.dxftype() in {"TEXT","MTEXT"})
        require(box.has_data,"未生成尺寸文字。")
        box=BoundingBox2d([box.extmin,box.extmax])
        require(not any(box.has_intersection(other) for other in labels),
                "尺寸文字重叠，请调整标注方向或 offset_mm。")
        labels.append(box)


def sheet_layout(doc, ext, scale):
    paper=doc.layouts.new(LAYOUT)
    paper.page_setup(size=PAPER,units="mm",scale=(1,1),name="ISO_A3")
    paper.add_lwpolyline([(10,10),(410,10),(410,287),(10,287)],close=True,
                         dxfattribs={"layer":FRAME})
    paper.add_line((10,31),(410,31),dxfattribs={"layer":FRAME})
    for x,t in [(16,"LAYOUT   /   DESIGN REVIEW"),(151,"CHECK SITE DIMENSIONS BEFORE USE"),
                (317,f"PLAN   1:{scale}     MM     A3")]:
        paper.add_text(t,height=3,dxfattribs={"layer":FRAME}).set_placement((x,18))
    paper.add_viewport(center=(210,159),size=WINDOW,view_center_point=ext.center.xy,
                       view_height=WINDOW[1]*scale,dxfattribs={"layer":VIEW,"flags":16384})
    doc.layouts.set_active_layout(LAYOUT)


def make_sheet(folder: Path, plan: dict, drawing: Path) -> dict:
    """Dimension the declared geometry without altering the source DXF or its layouts."""
    path=Path(folder)/"dimensioned.dxf"
    require(not path.exists() and path.resolve()!=Path(drawing).resolve(),"标注图已存在，请选择新目录。")
    doc=ezdxf.readfile(drawing)
    require(doc.units==4 and plan["units"]=="mm" and doc.dxfversion>="AC1015",
            "标注图需要统一为毫米的 DXF R2000 或更新格式。")
    require(all(k not in doc.layers for k in (DIM,FRAME,VIEW)) and
            STYLE not in doc.dimstyles and LAYOUT not in doc.layouts,
            "底图含同名标注图层、样式或布局，请先核对并分离。")
    ms=doc.modelspace()
    originals={(e.dxf.handle,e.dxftype()) for e in ms}
    extent=bbox.extents(ms)
    require(extent.has_data,"模型空间中没有可用于图幅的图元。")
    rows=list(dimensions(plan,extent))
    # Include custom dimension endpoints and their offsets in the tentative fit.
    for row in rows:
        if row["kind"]=="aligned":
            a,b=row["a"],row["b"]
            k=row["offset_mm"]/row["mm"]
            delta=((a[1]-b[1])*k,(b[0]-a[0])*k)
            extent.extend([a,b]+[(x+delta[0],y+delta[1]) for x,y in (a,b)])
    ratio=max(extent.size.x/(WINDOW[0]-32),extent.size.y/(WINDOW[1]-32))
    scale=next((s for s in (1,2,5,10,20,25,50,75,100,150,200,250,500,1000,2000,5000,10000)
                if s>=ratio),None)
    require(scale is not None,"超出图幅可用比例范围，请分图。")
    for layer,weight in [(DIM,18),(FRAME,30),(VIEW,13)]:
        doc.layers.add(layer,color=7,lineweight=weight,plot=layer!=VIEW)
    add_dimensions(doc,rows,scale)
    ext=bbox.extents(ms)
    sheet_layout(doc,ext,scale)
    doc.saveas(path)
    reopened=ezdxf.readfile(path)
    audit=reopened.audit()
    require(not audit.errors and not audit.fixes and reopened.units==4,"标注图 CAD 回读失败。")
    copied=reopened.modelspace()
    require(originals.issubset({(e.dxf.handle,e.dxftype()) for e in copied}) and
            len(copied)==len(originals)+len(rows),"标注图原有图元或新增尺寸数量异常。")
    for row in rows:
        dim=reopened.entitydb[row["handle"]]
        require(dim.dxftype()=="DIMENSION" and dim.dxf.layer==DIM and dim.dxf.dimstyle==STYLE
                and dim.dxf.geometry in reopened.blocks and dim.dxf.text=="<>"
                and abs(dim.get_measurement()-row["mm"])<.001,"尺寸回读不符。")
    paper=reopened.layouts.get(LAYOUT)
    view=next(v for v in paper.query("VIEWPORT") if v.dxf.layer==VIEW)
    d=paper.dxf_layout.dxf
    require((d.paper_width,d.paper_height)==PAPER and d.scale_numerator==d.scale_denominator
            and abs(view.dxf.view_height/view.dxf.height-scale)<1e-6 and
            not reopened.layers.get(VIEW).dxf.plot,"纸空间或视口比例不符。")
    check=bbox.extents(copied)
    for i in range(2):
        center=view.dxf.view_center_point[i]
        require(max(abs(pt[i]-center) for pt in (check.extmin,check.extmax)) <= (WINDOW[i]/2-1)*scale,
                "图元或标注超出视口，请检查图幅与偏移。")
    return dict(file=path.name,layer=DIM,layout=LAYOUT,paper_mm=PAPER,viewport_scale=f"1:{scale}",
                scope="墙体平面外包（无墙时取房间）与所含场界的投影跨度。定制尺寸为端点实距。",
                review="尺寸由方案几何量取。实地尺寸、标注避让与设备打印设置需复核。",
                count=len(rows),dimensions=rows)
