"""Compose an offline design review from saved CAD linework and declared checks."""
import html
from pathlib import Path
from string import Template

from shapely.geometry import LineString

KINDS = {"bed":"床","wardrobe":"衣柜","desk":"书桌","table":"餐桌","chair":"座椅","bench":"座凳",
         "fridge":"冰箱","sink":"水槽","counter":"备餐台","hob":"灶台","toilet":"坐便器","basin":"洗手盆",
         "sofa":"沙发","shower":"淋浴区","tree":"乔木","shrub":"灌木","rock":"景石","light":"灯具",
         "deck":"平台","water":"水面","paving":"铺装","planting":"花境","lawn":"草地"}
TITLES = {"interior":"室内布置","courtyard":"庭院设计","landscape":"景观设计"}


def esc(value):
    return html.escape(str(value), quote=True)


def row(key, title, value):
    return (f'<button class="entry" data-key="{esc(key)}" type="button" aria-pressed="false">'
            f'<span>{esc(title)}</span><b>{esc(value)}</b></button>')


def review_overlay(plan, report):
    regions = []
    def add(points, key):
        coords = " ".join(f"{x:.3f},{-y:.3f}" for x,y in points)
        regions.append(f'<polygon data-feature="{esc(key)}" points="{coords}"/>')
    for clearance in report.get("operating_clearances",[]):
        add(clearance["polygon_mm"],clearance["item"])
    for area in plan.get("keepouts",[]):
        add(area["polygon"],area["id"])
    for data in report.get("chair_pullbacks",[]):
        add(data["polygon_mm"],data["seat"])
    for data in report.get("object_access",[]):
        add(data["polygon_mm"],data["id"])
    for route in plan.get("routes",[]):
        shape = LineString(route["points"]).buffer(route["clear_width_mm"]/2,cap_style="flat",join_style="mitre")
        add(shape.exterior.coords,route["id"])
    more = ""
    if "courtyard" in plan:
        more=review_overlay(plan["courtyard"],report["courtyard"])
        add(report["connection"]["polygon_mm"],report["connection"]["route"])
    return '<g class="overlay">' + "".join(regions) + '</g>' + more


def site_rows(plan,report):
    schedule,info=[],[]
    info.append(f'场地 {report["site_area_m2"]:,.1f} m²')
    info.append(f'已检查 {len(report["routes"])} 段通行带')
    for item in plan["surfaces"]:
        key = item["id"]
        schedule.append(row(key,item.get("label") or KINDS[item["kind"]],f'{report["surface_area_m2"][key]:g} m²'))
    for item in plan["objects"]:
        prefix = "保留" if item.get("retained") else ""
        schedule.append(row(item["id"],prefix+(item.get("label") or KINDS[item["kind"]]),f'高 {item["height_mm"]:g} mm'))
    labels = {r["id"]:r.get("label",r["id"]) for r in plan["routes"]}
    checks = [row(r["id"],labels[r["id"]],f'净宽 {r["tested_clear_width_mm"]:g} mm') for r in report["routes"]]
    names = {o["id"]:o.get("label") or KINDS[o["kind"]] for o in plan["objects"]}
    for data in report["chair_pullbacks"]:
        checks.append(row(data["seat"],names[data["seat"]],f'退椅 {data["pullback_mm"]:g} mm'))
    for data in report["object_access"]:
        checks.append(row(data["id"],names[data["id"]],f'接近通道 {data["tested_access_width_mm"]:g} mm'))
    label = "分区与设施"
    legend = "通行与使用范围"
    return info,schedule,checks,label,legend


def planning_details(report):
    program=report.get("program",{})
    sections=[]
    def table(title,heads,rows):
        if not rows:
            return
        header="".join(f"<th>{esc(v)}</th>" for v in heads)
        body="".join("<tr>"+"".join(f"<td>{esc(v)}</td>" for v in row)+"</tr>" for row in rows)
        sections.append(f'<details><summary>{esc(title)}</summary><div style="overflow-x:auto">'
                        f'<table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div></details>')
    def limits(t):
        values=[]
        if t["min"] is not None:
            values.append("≥ "+str(t["min"]))
        if t["max"] is not None:
            values.append("≤ "+str(t["max"]))
        return "　".join(values) or "仅测量"
    metrics=[]
    for t in program.get("targets",[]):
        status="测量值" if t["met"] is None else ("达到要求" if t["required"] else "达到偏好") if t["met"] else "未达偏好"
        metrics.append((t["label"],f'{t["value"]:.6g} {t["unit"]}',limits(t),status,t["source"] or "方案几何"))
    table("项目目标与图上读数",["核对项","读数","目标","状态","依据"],metrics)
    rooms=[(x["label"],*(f'{x[k]:.2f}' for k in ("area_m2","footprint_m2","unoccupied_m2","clearance_m2")))
           for x in program.get("rooms",[])]
    table("室内面积 · 平方米",["空间","净边界内","家具设备","扣除家具后","操作预留"],rooms)
    if program.get("site"):
        site=program["site"]
        sections.append(f'<p>场界内水平投影 {site["area_m2"]:.2f} m²，已分配地表 {site["surface_m2"]:.2f} m²，'
                        f'未分配 {site["unassigned_m2"]:.2f} m²。</p>')
    if report.get("sheet"):
        sheet=report["sheet"]
        table(f'标注图 · A3 横向 · 视口 {sheet["viewport_scale"]}',["序号","图上长度","单位"],
              [(i+1,f'{r["mm"]:.2f}',"mm") for i,r in enumerate(sheet["dimensions"])])
    if report.get("palette"):
        pal=report["palette"]
        suffix=" · 部分材质保留原配色" if pal["keep"] else ""
        colors="".join(f'<i style="display:inline-block;background:{esc(v)};width:20px;height:14px;border:1px solid #ccc;margin-left:4px"></i>' for v in pal["swatches"])
        sections.append(f'<p>Blender 配色建议 · {esc(pal["label"])} {colors}{suffix}</p>')
    return "".join(sections)


def make_review(folder, plan, report, manifest):
    mode = plan["scenario"]
    title = plan.get("title", TITLES[mode])
    info = []
    schedule = []
    openings = report.get("openings", report.get("opening_review", {}))
    if mode == "interior":
        info.append(f'室内图块 {report["readback_inserts"]} 件')
        faces = (report.get("wall_topology") or {}).get("face_areas_mm2",[])
        if faces:
            info.append(f'已核对 {len(faces)} 个墙带闭合面')
        for item in plan["items"]:
            w,d,_ = item["size"]
            schedule.append(row(item["id"],item.get("label") or KINDS.get(item["kind"],item["kind"]),f"{w:g} × {d:g} mm"))
        names = {item["id"]:item.get("label",item["id"]) for item in plan["items"]}
        checks = [row(c["item"],names[c["item"]],f'预留 {c["depth_mm"]:g} mm') for c in report.get("operating_clearances",[])]
        label = "家具及设备"
        legend = "门前与家具净空"
    else:
        info,schedule,checks,label,legend=site_rows(plan,report)
    scene=TITLES[mode]
    if "courtyard" in plan:
        scene="室内与庭院"
        joint=report["connection"]
        site_info,objects,distances,_,_=site_rows(plan["courtyard"],report["courtyard"])
        info.append(site_info[0].replace("场地","庭院约"))
        info.append(f'通院测试宽度 {joint["tested_clear_width_mm"]} mm')
        schedule+=['<h2 id="yard">庭院设施与绿化</h2>',*objects]
        checks=[row(joint["route"],"跨门通道",f'净宽 {joint["tested_clear_width_mm"]} mm'),*distances,*checks]
        legend="通道与净空"
    if openings.get("checked"):
        info.append(f'已核对 {openings["checked"]} 扇门')
    notes = list(plan.get("assumptions",[]))
    if "courtyard" in plan:
        notes.extend(plan["courtyard"].get("assumptions",[]))
        drops=joint["step_drops_mm"]
        if drops:
            notes.insert(0,"通院门前后包含台阶，各段高差（向下为正）为 "+"、".join(f"{v:g}" for v in drops)+" 毫米。通行带只核对平面宽度。")
    notes.extend(report.get("program",{}).get("notes",[]))
    if "sheet" in report:
        notes.append(report["sheet"]["review"])
    if report["preview_omissions"]:
        notes.append("部分原图元素请在 CAD 查看：" + "、".join(f"{k} × {n}" for k,n in report["preview_omissions"].items()))
    delta = manifest["changes"]
    if delta is not None:
        for key,word in [("added","新增"),("updated","修改"),("removed","移除")]:
            if delta[key]:
                notes.insert(0,word+" · "+"、".join(delta[key]))
    svg = (folder/"preview.svg").read_text("utf8")
    svg = svg[svg.index("<svg"):].replace("</svg>",review_overlay(plan,report)+"</svg>")
    underlay_switch = ""
    comparison = ""
    if "registration" in report:
        from underlay import image_element
        reg = report["registration"]
        image = image_element(folder/"underlay.png",reg)
        svg = svg.replace(">",">"+image,1)
        underlay_switch = '<label><input type="checkbox" data-layer="image"> 原图叠合</label>'
        errors = reg["check_errors_mm"]
        status = f"独立复量点最大偏差 {max(errors):.2f} 毫米" if errors else "待独立尺寸复核"
        dims = reg.get("dimensions",[])
        if dims:
            problem = sum(d["pending"] for d in dims)
            status = f"已比对 {len(dims)} 段标注，{problem} 处需复量"
            details=[]
            for d in dims:
                state = "待复量" if d["pending"] else "容差内"
                if d["pending"]:
                    notes.insert(0,d["label"]+" · "+d["note"])
                details.append(f'<tr><td>{esc(d["label"])}</td><td>{d["given_mm"]:g}</td>'
                               f'<td>{d["measured_mm"]:g}</td><td>{d["delta_mm"]:+g}</td><td>{state}</td></tr>')
            comparison=(f'<details><summary>原图标注对照  ·  {status}</summary>'
                        '<table><caption>单位为毫米。差值为图上读数减去原标注。</caption>'
                        '<thead><tr><th>位置</th><th>标注</th><th>图上</th><th>差值</th><th>状态</th></tr></thead>'
                        '<tbody>'+"".join(details)+'</tbody></table></details>')
        notes.append(f'底图比例 {reg["mm_per_pixel"]:g} 毫米/像素，{status}。')
    frame_link = '<a href="frame.dxf" download>底图</a>' if (folder/"frame.dxf").exists() else ""
    template = Template((Path(__file__).resolve().parents[1]/"assets/review.html").read_text("utf8"))
    if "sheet" in report:
        frame_link += '<a href="dimensioned.dxf" download>标注图</a>'
    comparison = planning_details(report) + comparison
    if "garden" in report:
        frame_link += '<a href="garden.html">庭院设计与推敲</a><a href="garden.svg">庭院彩平</a><a href="garden-check.json">景观数据</a>'
    output = template.substitute(underlay_switch=underlay_switch,frame_link=frame_link,title=esc(title),mode=scene,svg=svg,comparison=comparison,
        summary="".join(f"<span>{esc(s)}</span>" for s in info),
        inventory="".join(schedule),legend=legend,label=label,checks=('<div id="checks"><h2>已核对的预留尺寸</h2>'+"".join(checks)+"</div>") if checks else "",
        notes="".join(f"<li>{esc(n)}</li>" for n in notes),drawing=manifest["drawing"])
    (folder/"review.html").write_text(output,encoding="utf8")
