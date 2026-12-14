"""User-facing CLI for a plan, a local example or an inspection of a DXF."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import uuid

ASSETS = Path(__file__).resolve().parents[1] / "assets"
EXAMPLES = {"interior": "studio", "courtyard": "courtyard", "landscape": "pocket-park"}


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1024*1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def read_json(path):
    return json.loads(path.read_text("utf-8-sig"))


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf8")


def doctor():
    from importlib import import_module
    print("Python", sys.version.split()[0], sys.executable)
    ready = sys.version_info >= (3, 10)
    for package, minimum in [("ezdxf", (1, 4)), ("shapely", (2, 0))]:
        try:
            version = import_module(package).__version__
            major, minor = map(int, version.split(".")[:2])
            compatible = major == minimum[0] and minor >= minimum[1]
            print(package, version, "OK" if compatible else "请核对版本")
            ready &= compatible
        except (ImportError, OSError, ValueError) as exc:
            print(package, str(exc))
            ready = False
    if not ready:
        print('请用 Python 3.10+ 在项目环境中运行 python -m pip install "ezdxf>=1.4,<2" "shapely>=2,<3"')
        return 1
    for package in ("pypdfium2","PIL"):
        try:
            import_module(package)
            print(package,"可用（PDF 取图与洗图交付）" if package=="PIL" else "可用（PDF 取图）")
        except (ImportError,OSError):
            print(package,'洗图交付需 python -m pip install Pillow' if package=='PIL' else 'PDF 取图需 python -m pip install "pypdfium2>=5,<6" Pillow')
    print("平面工具可用。导出三维另需对应的 Blender 或 SketchUp 环境。")
    return 0


def prepare(args):
    if args.example:
        if args.previous or args.base_dxf or args.underlay:
            raise ValueError("示例使用随包数据。自有项目请提供方案 JSON 与底图。")
        args.model_data = True
        args.plan = ASSETS / (EXAMPLES[args.example] + ".json")
        if args.example == "interior":
            args.base_dxf = ASSETS / "cedar-studio.dxf"
            args.underlay = ASSETS / "cedar-studio.png"
            args.frame = True
    q = read_json(args.plan)
    mode = q["scenario"]
    if "courtyard" in q or "connection" in q:
        if mode!="interior" or q.get("courtyard",{}).get("scenario")!="courtyard" or not q.get("connection"):
            raise ValueError("室内连院必须同时提供室内方案、courtyard 子方案和 connection 门口数据。")
    if mode not in EXAMPLES:
        raise ValueError("scenario 可选 interior、courtyard 或 landscape")
    base = args.base_dxf.resolve() if args.base_dxf else None
    previous = None
    if args.previous:
        previous = read_json(args.previous / "revision.json")
        if previous["scenario"] != mode:
            raise ValueError("上一版场景与此次方案不一致。请检查版本目录。")
        args.frame = args.frame or previous.get("frame",False)
        args.sheet = args.sheet or previous.get("sheet",False)
        if "sheet_sha256" in previous and digest(args.previous/"dimensioned.dxf") != previous["sheet_sha256"]:
            raise ValueError("上一版标注图有手工修改，请核实尺寸与批注。")
        args.model_data = args.model_data or previous.get("model_data",False)
        last = args.previous / previous["drawing"]
        if digest(last) != previous["drawing_sha256"]:
            raise ValueError("上一版 CAD 有手工改动。请先核对改动并合并到方案源。")
        if previous.get("underlay_sha256"):
            if not args.underlay:
                args.underlay = args.previous / "underlay.png"
            if digest(args.underlay) != previous["underlay_sha256"]:
                raise ValueError("原图像已经改变，先重新标定并核对控制点。")
        if not base and previous["base"]:
            base = args.previous / previous["base"]
        if (digest(base) if base else None) != previous["base_sha256"]:
            raise ValueError("原始底图已变化。请先复量控制点并核对变更。")
    if base and base.suffix.lower() != ".dxf":
        raise ValueError("底图需使用毫米 DXF。DWG 请先从兼容 CAD 宿主另存副本。")
    if args.frame and mode != "interior":
        raise ValueError("--frame 用于室内独立底图，场地按图层区分现状与设计。")
    return q, base, previous


def features_and_delta(plan, previous):
    features = {}
    for group in ("items", "shell", "doors", "surfaces", "objects", "routes", "gates",
                  "levels", "protected", "drains"):
        for item in plan.get(group, []):
            key = group + "/" + item["id"]
            if key in features:
                raise ValueError(f"重复 ID {key}")
            features[key] = item
    for group in ("boundary", "grade", "rooms", "entries", "stops", "keepouts", "registration",
                  "wall_review", "opening_review", "base_controls", "brief", "dimensions", "style", "style_keep", "landscape"):
        if group in plan:
            features[group] = plan[group]
    if "courtyard" in plan:
        nested,_ = features_and_delta(plan["courtyard"],None)
        features.update({"courtyard/"+k:v for k,v in nested.items()})
        features["connection"]=plan["connection"]
    delta = None
    if previous:
        old = previous["features"]
        delta = {"added":sorted(features.keys() - old.keys()),
                 "removed":sorted(old.keys() - features.keys()),
                 "updated":sorted(k for k in features.keys() & old.keys() if features[k] != old[k])}
    return features, delta


def generate(args, prepared=None):
    from furnish import build as indoor
    from site_layout import build as outdoor
    from preview import draw_preview
    from review import make_review

    plan, base, previous = prepared if prepared is not None else prepare(args)
    from catalog import resolve_assets
    from program import evaluate
    used = resolve_assets(plan)
    palette = None
    keep=plan.get("style_keep",[])
    materials={"wall","floor","step","paving","oak","walnut","pine","case","feet","counter",
               "sofa","seat","duvet","cushion","garden","water","lighting"}
    if not isinstance(keep,list) or any(not isinstance(k,str) or k not in materials for k in keep):
        raise ValueError("请核对 style_keep 中的保留材质类别，详见 references/design-style.md。")
    if "style" in plan:
        palettes=read_json(ASSETS/"palettes.json")
        if plan["style"] not in palettes:
            raise ValueError("未知配色。可选 "+", ".join(palettes))
        look=palettes[plan["style"]]
        palette=dict(key=plan["style"],label=look["label"],swatches=look["swatches"],keep=plan.get("style_keep",[]))
    features, delta = features_and_delta(plan, previous)
    mode = plan["scenario"]
    if args.out.exists():
        raise ValueError(f"输出目录已存在，另选新版本目录。{args.out}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    # A sibling folder inherits normal workspace access, including on Windows.
    work = args.out.parent / (".layout-" + uuid.uuid4().hex)
    work.mkdir()
    try:
        source = None
        if base:
            source = work / "source.dxf"
            shutil.copyfile(base, source)
            if digest(source) != digest(base):
                raise ValueError("拷贝期间源图变化，请重新读取。")
        underlay = None
        if args.underlay:
            from underlay import registration
            shutil.copyfile(args.underlay, work / "underlay.png")
            underlay = registration(work / "underlay.png", plan)
        if "courtyard" in plan:
            from linked import build_linked
            build_linked(plan, work, source, args.model_data, args.frame)
        elif mode == "interior":
            indoor(plan, work, source, args.model_data, frame=args.frame)
        else:
            outdoor(plan, work, source, args.model_data)
        path = work / ("furnished.dxf" if mode == "interior" and "courtyard" not in plan else "site-layout.dxf")
        preview = draw_preview(path, work / "preview.svg")
        report = read_json(work / "layout-check.json")
        if source:
            report["source"] = source.name
        if underlay:
            report["registration"] = underlay
        report["preview_omissions"] = preview
        report["scenario"] = mode
        report["program"] = evaluate(plan,report)
        report["catalog_items"] = used
        yard=plan.get("courtyard",plan)
        prior=read_json(args.previous/"plan.json") if args.previous and (args.previous/"plan.json").is_file() else {}
        old=prior.get("courtyard",prior)
        if "landscape" in yard or "landscape" in old:
            if mode=="interior" and "courtyard" not in plan:
                raise ValueError("室内带院的 landscape 应写在 courtyard 内，核实是否漏掉上一版庭院。")
            from garden_check import evaluate as check_garden
            report["garden"]=check_garden(yard,old if "boundary" in old else None)
            save_json(work/"garden-check.json",report["garden"])
        if palette:
            report["palette"] = palette
        if args.sheet:
            from cad_sheet import make_sheet
            report["sheet"]=make_sheet(work,plan,path)
        save_json(work / "layout-check.json", report)
        manifest = dict(scenario=mode, base=source.name if source else None,
                        base_sha256=digest(source) if source else None, drawing=path.name,
                        drawing_sha256=digest(path), features=features, changes=delta,
                        underlay_sha256=digest(work / "underlay.png") if underlay else None,
                        frame=bool(args.frame), model_data=bool(args.model_data))
        if args.sheet:
            manifest.update(sheet=True,sheet_sha256=digest(work/"dimensioned.dxf"))
        save_json(work / "revision.json", manifest)
        save_json(work / "plan.json", plan)
        make_review(work, plan, report, manifest)
        if "garden" in report:
            from garden_review import sheet
            sheet(work,plan,report["garden"],prior)
        if args.out.exists():
            raise ValueError("目标目录已由另一任务生成，请选择新路径。")
        work.rename(args.out)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    if prepared is None:
        print("已生成", args.out / "review.html", "·", args.out / path.name)
    return report,manifest


def main():
    parser = argparse.ArgumentParser(description="空间布局、建模与洗图 · 室内 / 庭院 / 景观")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--wash-draft",action="store_true",help="单张原图或本版渲染目录 → 待填的洗图草稿 JSON")
    actions.add_argument("--wash",action="store_true",help="按已审图的洗图 JSON 导出离线提示词与可选 AI 图")
    actions.add_argument("--catalog",action="store_true",help="列出参数化家具与室外构件，可选一个新 HTML 文件")
    parser.add_argument("--sheet",action="store_true",help="另出带原生尺寸和 A3 布局的 DXF")
    parser.add_argument("--compare",type=Path,metavar="JSON",help="按同一底图搜索多个方案，生成比较页")
    actions.add_argument("--doctor", action="store_true", help="检查 Python 环境")
    actions.add_argument("--pdf",type=Path,metavar="PDF",help="输出指定页面为 PNG，需给出目标文件和 --page")
    parser.add_argument("--page",type=int,help="取图页码，从 1 开始")
    parser.add_argument("--rotation",type=int,default=0,help="取图时顺时针旋转 0、90、180 或 270 度")
    parser.add_argument("--width",type=int,default=1800,help="转正后取图宽度，单位为像素")
    parser.add_argument("--image-only",action="store_true",help="只截取该页唯一的大图")
    actions.add_argument("--inspect", type=Path, metavar="DXF", help="只读检视原始 DXF")
    actions.add_argument("--example", choices=EXAMPLES, help="从随包示例生成一套可编辑方案")
    parser.add_argument("plan", type=Path, nargs="?", help="方案 JSON，使用示例时省略")
    parser.add_argument("out", type=Path, nargs="?", help="新的输出目录")
    parser.add_argument("--base-dxf", type=Path, help="原始毫米底图")
    parser.add_argument("--frame",action="store_true", help="另存未加本轮家具的室内底图")
    parser.add_argument("--underlay",type=Path,metavar="PNG",help="叠加已标定的原始平面图")
    parser.add_argument("--previous", type=Path, help="需继续修改的上一版目录")
    parser.add_argument("--model-data", action="store_true", help="输出同版建模几何")
    args = parser.parse_args()
    if args.wash or args.wash_draft:
        if not args.plan or not args.out or any((args.example,args.sheet,args.frame,args.model_data,args.previous,
                                                args.underlay,args.base_dxf,args.compare,args.page,args.image_only)):
            parser.error("洗图请单独使用 --wash-draft 原图或目录 草稿.json 或 --wash 草稿.json 新目录。")
        from wash import draft,package
        (draft if args.wash_draft else package)(args.plan,args.out)
        return 0
    if args.catalog:
        from catalog import export_catalog
        if args.out:
            parser.error("--catalog 后只需一个新 HTML 路径。")
        export_catalog(args.plan)
        return 0
    if args.pdf:
        if not args.plan or args.out or not args.page:
            parser.error("示例 --pdf 原图.pdf 提取.png --page 2 --rotation 90")
        from pdf_plan import export_page
        print(json.dumps(export_page(args.pdf,args.plan,args.page,args.rotation,args.width,args.image_only),ensure_ascii=False))
        return 0
    if args.doctor:
        return doctor()
    if args.inspect:
        from inspect_dxf import inspect_drawing
        print(json.dumps(inspect_drawing(args.inspect), indent=2, ensure_ascii=False))
        return 0
    if args.example:
        if args.out:
            parser.error("示例只需场景名和一个新目录")
        args.out = args.plan
    if not args.out:
        parser.error("请提供方案 JSON 与新目录，或使用 --example interior 输出目录")
    if args.compare:
        from alternatives import compare
        compare(args,prepare(args),read_json(args.compare),generate)
    else:
        generate(args)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ImportError as exc:
        sys.exit(f"依赖加载失败，请先运行 design.py --doctor。{exc}")
    except KeyError as exc:
        sys.exit(f"缺少字段或引用的对象 ID {exc}。请对照 references/tools.md 和相应场景样例。")
    except (ValueError, OSError, IndexError, TypeError, ZeroDivisionError) as exc:
        sys.exit(f"请检查本次输入。{exc}")
