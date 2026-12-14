"""Resolve opt-in parametric items and export a searchable, offline CAD symbol sheet."""
from html import escape
import json
from pathlib import Path

ASSETS=Path(__file__).resolve().parents[1]/"assets"


def read_catalog():
    return json.loads((ASSETS/"catalog.json").read_text("utf-8"))


def resolve_assets(plan):
    items=read_catalog()
    used=[]
    for outdoor,rows in [(False,plan.get("items",[])),(True,plan.get("courtyard",plan).get("objects",[]))]:
        for row in rows:
            if "asset" not in row:
                continue
            key=row["asset"]
            if key not in items:
                raise ValueError(f"未收录的构件 {key}，请用 --catalog 查询或给出实物尺寸。")
            part=items[key]
            if (part["category"]=="户外")!=outdoor:
                raise ValueError(f"构件 {key} 的室内外坐标约定与当前列表不一致。")
            values={"kind":part["kind"]}
            if not outdoor:
                values.update(size=part["size"])
            elif "size" in part:
                values.update(size_mm=part["size"][:2],height_mm=part["size"][2])
            else:
                values.update({k:v for k,v in part.items() if k.endswith("_mm")})
            for field,value in values.items():
                if field in row and value!=row[field]:
                    raise ValueError(f'{row["id"]} 的 {field} 与 {key} 不符。使用实物尺寸请删除 asset 引用。')
                row[field]=value
            row.setdefault("label",part["label"])
            used.append(dict(id=row["id"],asset=key,label=row["label"],**values))
    return used


def symbol(part):
    import ezdxf
    from ezdxf.path import make_path
    from fixtures import add_details
    ms=ezdxf.new("R2010").modelspace()
    if "size" in part:
        w,d,_=part["size"]
        ms.add_lwpolyline([(0,0),(w,0),(w,d),(0,d)],close=True)
        add_details(ms,part["kind"],w,d)
    else:
        r=part["radius_mm"]
        w=d=2*r
        ms.add_circle((r,r),r)
        if "trunk_radius_mm" in part:
            ms.add_circle((r,r),part["trunk_radius_mm"])
    pad=max(w,d)*.07
    paths=[]
    for e in ms:
        pts=" ".join(f"{v.x:.2f},{d-v.y:.2f}" for v in make_path(e).flattening(.5))
        paths.append(f'<polyline points="{pts}" vector-effect="non-scaling-stroke"/>')
    return f'<svg viewBox="{-pad} {-pad} {w+2*pad} {d+2*pad}" aria-hidden="true">'+"".join(paths)+"</svg>"


def export_catalog(dest):
    items=read_catalog()
    if dest is None:
        print(json.dumps(items,ensure_ascii=False,indent=2))
        return
    if dest.suffix.lower()!=".html" or dest.exists():
        raise ValueError("请为构件目录指定新的 .html 文件。")
    cards=[]
    for key,part in items.items():
        dims=(" × ".join(map(str,part["size"])) if "size" in part else
              f'直径 {2*part["radius_mm"]} × 高 {part["height_mm"]}')
        cards.append(f'<article data-group="{escape(part["category"])}">{symbol(part)}'
                     f'<h2>{escape(part["label"])}</h2><div>{dims} mm</div><code>{escape(key)}</code></article>')
    groups="".join(f'<option>{escape(h)}</option>' for h in dict.fromkeys(p["category"] for p in items.values()))
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x",encoding="utf-8") as f:
        f.write((ASSETS/"catalog.html").read_text("utf-8").replace("<!--groups-->",groups).replace("<!--cards-->","".join(cards)))
