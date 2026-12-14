"""Offline landscape review. Only render markup from the local map generator."""
from pathlib import Path
from html import escape
from string import Template
from urllib.parse import urlsplit
import json,re
from garden_map import write_map


def esc(v):
    return escape(str(v),quote=True)


def link(url,label):
    if isinstance(url,str) and urlsplit(url).scheme in {"http","https"} and urlsplit(url).netloc:
        return f'<a href="{esc(url)}" rel="noreferrer">{esc(label)}</a>'
    return esc(label)


def button(key,i,text):
    return f'<button data-tab="{key}" data-value="{i}" aria-pressed="{str(i==0).lower()}">{esc(text)}</button>'


def sheet(folder,plan,report,prior=None):
    yard=plan.get("courtyard",plan)
    land=yard["landscape"]
    title=esc(yard.get("title","庭院与景观"))
    strategy=esc(land.get("strategy","按图查看铺地分区、植物、停留点与通路。"))
    delta=report.get("changes")
    readout=[]
    for key,name in [("site_area_m2","范围"),("soft_m2","种植与草地"),("hard_m2","连续硬铺"),
                     ("gravel_m2","装饰砾石"),("water_m2","水面"),("unassigned_m2","待分配")]:
        v=report[key]
        if v<=0: continue
        old=""
        if delta:
            change=delta.get(key.replace("_m2","_delta_m2"))
            if change is not None and abs(change)>.001:
                old=f'　<span>原 {v-change:.2f}</span>'
        readout.append(f'<div><b>{v:.2f}</b>{name} ㎡{old}</div>')
    readout.append(f'<div><b>{report["retained_count"]}</b>保留点位</div>')
    materials={"brick":"陶砖","stone":"石材","gravel":"砾石","soil":"种植床","paving":"铺地","lawn":"草地","deck":"平台","timber":"木铺地","water":"水面","planting":"种植"}
    mat="".join(f'<b>{esc(materials.get(m,m))}　{v:.2f} ㎡</b>' for m,v in report["materials_m2"].items())
    maps=[]
    tabs=[]
    for i,(d,n) in enumerate([(plan,"本版"),(prior,"上一版")]):
        if not d or "boundary" not in d.get("courtyard",d): continue
        file=folder/("garden.svg" if not i else "previous-garden.svg")
        write_map(d,file)
        # Isolate patterns when displaying two similar SVGs in one document.
        raw=file.read_text("utf8").replace('id="',f'id="scene{i}-').replace("url(#",f"url(#scene{i}-")
        maps.append(f'<div data-set="plan" data-value="{i}" {"hidden" if i else ""}>{raw}</div>')
        tabs.append(button("plan",i,n))
    anchors=[]
    for i,row in enumerate(land.get("anchors",[])):
        anchors.append(f'<div class="point"><i>{esc(row["n"])}</i><div><h3>{esc(row.get("label",""))}</h3><p>{esc(row.get("note",""))}</p></div></div>')
    if not anchors:
        anchors=[f'<p>{esc(r.get("label",r["id"]))}　{r["clear_width_mm"]:g} mm</p>' for r in yard["routes"]]
    plants=[]
    for item in report["planting"]:
        sp=item["species"]
        note=next((n for n in land.get("plant_notes",[]) if sp.startswith(n["key"])),{})
        plants.append(f'<div class="spec"><span>× {item["count"]}</span><h3>{esc(note.get("name",sp))}</h3>'
                      f'<small>{link(note.get("url"),sp if note else item["form"])}</small><p>{esc(note.get("role",""))}</p></div>')
    if not plants:plants.append("<p>尚未指定新植物种类与规格。</p>")
    process=[]
    for i,(label,problem,change) in enumerate(land.get("iterations",[]),1):
        process.append(f'<div class="point"><i>{i:02}</i><div><h3>{esc(label)}</h3><p>{esc(problem)} {esc(change)}</p></div></div>')
    diff=""
    if delta:
        diff='<p>与上一版相比，空间调整涉及'+esc("、".join(delta["spatial_groups"]) or "无新分区或景物位置变化")+'。</p>'
    notes=[*report["warnings"]]
    for v in report["views"]:
        impact="遇到 "+"、".join(v["blockers"]) if v["blockers"] else "所查室外体量未挡住目标线"
        notes.append(v["label"]+"　"+impact)
    notes+=["视线按所列室外物件与屏障估算。门窗、玻璃、真实枝叶和周边建筑另从实模复看。"]
    notes+=[r.get("label",r["id"])+"　"+str(r["clear_width_mm"])+" mm" for r in yard["routes"]]
    tolist=lambda seq:"".join(f'<li>{esc(s)}</li>' for s in seq)
    frames=[]
    controls=[]
    pairs=[]
    for c in land.get("cameras",[]):
        key=c["id"]
        if not re.fullmatch("[A-Za-z0-9_-]+",key) or not (folder/(key+".png")).is_file():continue
        i=len(frames)
        label=c.get("label",key)
        controls.append(button("view",i,label))
        frames.append(f'<figure data-set="view" data-value="{i}" {"hidden" if i else ""}><a href="{key}.png">'
                      f'<img src="{key}.png" alt="{esc(label)}"></a><figcaption>{esc(c.get("note",label))}　点图放大</figcaption></figure>')
        if (folder/("before-"+key+".png")).is_file():
            pair=[]
            for prefix,tag in [("before-","试排"),("","本版")]:
                pair.append(f'<figure><a href="{prefix}{key}.png"><img src="{prefix}{key}.png" alt="{esc(label)} {tag}"></a>'
                            f'<figcaption>{esc(label)} · {tag}</figcaption></figure>')
            pairs.append('<div class="duo">'+"".join(pair)+'</div>')
    gallery=('<section class="gallery" id="images"><h2>从模型里看庭院</h2><div class="bar">'+"".join(controls)+'</div>'+"".join(frames)+'</section>') if frames else ""
    available=[("wash/index.html","AI 洗图与提示词"),("review.html","原图与 CAD 核对"),("garden.svg","彩色总平面"),("site-layout.dxf","平面 CAD"),
               ("dimensioned.dxf","标注 CAD"),("model.skp","SketchUp 布局"),("garden.blend","Blender 景观"),
               ("model.blend","Blender 基础模型"),("garden-check.json","复核数据"),("plan.json","继续修改")]
    files="".join(f'<a href="{n}">{s}</a>' for n,s in available if (folder/n).is_file())
    src=plan.get("source_note")
    if isinstance(src,dict) and src.get("url"):files+=link(src["url"],"原始图纸来源")
    data=Template((Path(__file__).resolve().parents[1]/"assets/garden.html").read_text("utf8"))
    if (folder/"wash/index.html").is_file():
        nav_wash='<a href="wash/index.html">AI 洗图</a>'
    else:
        nav_wash=""
    html=data.substitute(title=title,strategy=strategy,metrics="".join(readout),nav=('<a href="#images">实模视点</a>' if frames else "")+nav_wash,
          switch="".join(tabs) if len(tabs)>1 else "",maps="".join(maps),materials=mat,anchors="".join(anchors),
          gallery=gallery,plants="".join(plants),delta=diff,process="".join(process),pairs="".join(pairs),
          review=tolist(notes),care=tolist(land.get("care",yard.get("assumptions",[]))),links=files)
    (folder/"garden.html").write_text(html,encoding="utf8")


if __name__=="__main__":
    import argparse
    cli=argparse.ArgumentParser(description="从已出图的方案与本版模型视图刷新 garden.html")
    cli.add_argument("folder",type=Path)
    cli.add_argument("--previous",type=Path)
    args=cli.parse_args()
    def load(d):
        return json.loads((d/"plan.json").read_text("utf8"))
    try:
        doc=load(args.folder)
        old=load(args.previous) if args.previous else None
        checked=json.loads((args.folder/"garden-check.json").read_text("utf8"))
        if old:
            from garden_check import evaluate
            if evaluate(doc.get("courtyard",doc),old.get("courtyard",old))!=checked:
                raise ValueError("本版或对照版本有变化，请重新生成核对数据。")
        sheet(args.folder,doc,checked,old)
    except (KeyError,TypeError,ValueError,OSError) as e:
        cli.error(str(e))
