"""An offline comparison. All measurements come from the accepted plan reports."""
from html import escape
import re
from pathlib import Path
from string import Template

def esc(value):
    return escape(str(value),quote=True)


def rejection(message,labels):
    def name(key):
        return labels.get(key) or key
    match=re.fullmatch(r"(\S+) (front|back|left|right) clearance obstructed by (\S+)",message)
    if match:
        obj,side,other=match.groups()
        direction={"front":"前方","back":"后方","left":"左侧","right":"右侧"}[side]
        return f"{name(other)}占用了{name(obj)}{direction}的操作空间"
    match=re.fullmatch(r"(\S+) (overlaps|outside) (\S+)",message)
    if match:
        obj,how,other=match.groups()
        if how=="outside":
            return f"{name(obj)}超出了{name(other)}的边界"
        return f"{name(obj)}与{name(other)}重叠"
    return message


def reason(rule,units):
    title=esc(rule["label"])
    if rule["prefer"]=="near":
        return f'{title}接近 {rule["value"]:g} {esc(units.get(rule["label"],""))}'
    return title+("较大" if rule["prefer"]=="max" else "较小")


def write_page(folder,data):
    valid=[o for o in data["options"] if o["status"]=="accepted"]
    cards=[]
    has_views=bool(valid) and all(re.fullmatch(r"option-[0-9]{2,}",v["folder"])
        and (folder/v["folder"]/"overview.png").is_file() for v in valid)
    controls='<button id="views" type="button" aria-pressed="false">切换到模型预览</button>' if has_views else ""
    if (folder/"构件目录.html").is_file():
        controls+=' <a href="构件目录.html">查看构件目录</a>'
    for o in valid:
        name=o["folder"]
        if not re.fullmatch(r"option-[0-9]{2,}",name) or o["drawing"] not in ("furnished.dxf","site-layout.dxf"):
            raise ValueError("请核对方案目录名及 CAD 文件名。")
        links=[("wash/index.html","AI 洗图"),("garden.html","庭院推敲"),("frame.dxf","框架图"),("overview.png","模型大图"),("model.skp","SketchUp"),("styled.blend","Blender 着色版"),("model.blend","Blender")]
        files="".join(f'<a href="{name}/{file}">{caption}</a>' for file,caption in links if (folder/name/file).is_file())
        art="garden.svg" if (folder/name/"garden.svg").is_file() else "preview.svg"
        detail=""
        if "garden" in o:
            g=o["garden"]
            detail=f'<p>硬铺 {g["hard_m2"]:.2f} ㎡　种植与草地 {g["soft_m2"]:.2f} ㎡</p>'
        views=f'data-model="{name}/overview.png" data-plan="{name}/{art}"' if has_views else ""
        hero=name in data["preferred"]
        rank='<strong>符合优先顺序</strong>' if hero else ""
        change='、'.join(esc(n) for n in o["labels"].values()) or "保留原位置与规格"
        label=esc(o["title"])
        palette=o["palette"]
        style=esc(palette["label"]) if palette else "原配色"
        sheet=f'<a href="{name}/dimensioned.dxf" download>标注图</a>' if o["sheet"] else ""
        cards.append(f"""<section class="card">
        <header><small>方案 {name[-2:]} · {style}</small>{rank}</header><h2>{label}</h2>
        <a href="{name}/review.html" aria-label="核对{label}"><img {views} alt="{label}" src="{name}/{art}"></a>
        <p>{esc(o["note"])}</p>{detail}
        <details><summary>调整对象 · {len(o["labels"])}</summary>{change}</details>
        <nav><a href="{name}/review.html">核对平面</a><a href="{name}/{o["drawing"]}" download>CAD</a>{sheet}{files}</nav></section>""")
    rows=[]
    if valid and valid[0]["targets"]:
        names="".join('<th>'+esc(v["title"])+'</th>' for v in valid)
        specs=valid[0]["targets"]
        for i,s in enumerate(specs):
            cells=[]
            for v in valid:
                metric=v["targets"][i]
                extra=' <span>未达偏好</span>' if metric["met"] is False else ""
                val=f'{metric["value"]:.2f}'.rstrip("0").rstrip(".")
                cells.append(f'<td>{val}{extra}</td>')
            rows.append(f'<tr><td>{esc(s["label"])}<small>　{esc(s["unit"])}</small></td>'+"".join(cells)+"</tr>")
        rows=['<div class="metrics"><table><thead><tr><th>核对项</th>'+names+'</tr></thead><tbody>',*rows,'</tbody></table></div>']
    attempted=0
    reasons=[]
    for o in data["options"]:
        labels={**data.get("labels",{}),**o.get("labels",{})}
        for trial in o["trials"]:
            attempted+=1
            flag="已通过"
            if not trial["accepted"]:
                flag="未通过 · "+esc(rejection(trial["reason"],labels))
            xy="平移 "+esc(trial["offset_mm"])+" mm" if len(o["trials"])>1 else "按方案位置"
            reasons.append(f'<li>{esc(o["title"])}　{xy}　{flag}</li>')
    units={m["label"]:m["unit"] for m in valid[0]["targets"]} if valid else {}
    order=' → '.join(reason(rule,units) for rule in data["priorities"])
    lead=("依次比较 "+order+"。前一项相同才比较下一项。") if order else "并列展示通过检查的布置。"
    if not valid:
        lead="没有方案通过检查，请展开下方试排记录。"
    elif len(data["preferred"])>1:
        lead+=" 多个方案并列。"
    template=Path(__file__).resolve().parents[1]/"assets/compare.html"
    html=Template(template.read_text("utf-8")).substitute(title=esc(data["title"]),intro=esc(data["intro"]),
          lead=lead,controls=controls,count=len(valid),attempted=attempted,cards="".join(cards),
          table="".join(rows),reasons="".join(reasons))
    (folder/"compare.html").write_text(html,encoding="utf-8")


if __name__=="__main__":
    import argparse,json
    parser=argparse.ArgumentParser(description="按已有的比选数据与模型刷新 compare.html")
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    try:
        data=json.loads((args.folder/"comparison.json").read_text("utf-8"))
        write_page(args.folder,data)
    except (OSError,KeyError,ValueError,TypeError) as exc:
        parser.error(str(exc))
