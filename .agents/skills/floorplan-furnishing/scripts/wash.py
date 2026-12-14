"""Prepare selected raw frames and package reviewed prompts. Never send an image online."""
from pathlib import Path
import hashlib,json,math,os,re,shutil,tempfile

TYPES={"interior":"室内与窗景","exterior":"庭院与建筑外景","detail":"景观特写",
       "aerial":"斜向鸟瞰","topdown":"正射顶视","cutaway":"剖切透视"}
FORMATS={"PNG":".png","JPEG":".jpg","WEBP":".webp"}
SETTINGS="各套都从同一张原始渲染开始，选参考图编辑，保留原幅。先试图再按可用档位出高分辨率。"


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def field(d,k):
    check(isinstance(d,dict) and isinstance(d.get(k),str) and d[k].strip(),f"请看图后填写 {k}。")
    return d[k].strip()


def slug(s):
    check(isinstance(s,str) and re.fullmatch("[A-Za-z0-9_-]{1,64}",s) and
          not re.fullmatch("(?i)(con|nul|prn|aux|lpt[0-9]|com[0-9]|source)",s),
          f"请使用简短英文字母、数字、短横线或下划线作 ID。收到 {s}")
    return s


def read(path):
    data=json.loads(path.read_text("utf-8-sig"))
    check(isinstance(data,dict),"请输入一份 JSON 对象。")
    return data


def dump(data):
    return json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)


def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_image(path):
    try:
        from PIL import Image
    except ImportError:
        raise ValueError("检查图像需 Pillow。可在项目环境运行 python -m pip install Pillow。")
    check(path.is_file(),f"找不到图片 {path.name}。")
    try:
        with Image.open(path) as img:
            ext=FORMATS.get(img.format)
            check(ext and not getattr(img,"is_animated",False),"请提供单帧 PNG、JPEG 或 WebP。")
            w,h=img.size
            if img.getexif().get(274,1) in (5,6,7,8):
                w,h=h,w
            img.load()
    except (OSError,Image.DecompressionBombError) as exc:
        raise ValueError(f"无法读取 {path.name}，请检查原图。") from exc
    g=math.gcd(w,h)
    return dict(width=w,height=h,ratio=f"{w//g}:{h//g}",sha256=digest(path)),ext


def draft(src,dest):
    check(dest.suffix.lower()==".json" and not dest.exists(),"请给草稿指定新的 .json 文件。")
    plan={}
    if src.is_dir():
        if (src/"plan.json").is_file():
            plan=read(src/"plan.json")
        cams=plan.get("courtyard",plan).get("landscape",{}).get("cameras",[])
        cams=cams or [{"id":"overview","label":"模型预览"}]
        shots=[]
        for c in cams:
            f=src/(slug(c["id"])+".png")
            if f.is_file():
                shots.append((c,f))
            else:
                print("跳过缺图机位",f.name)
    else:
        shots=[({"id":"shot-01","label":"原始视图"},src)]
    check(shots,"没有可用的同版实模图。请先渲染或指定单张图片。")
    data=dict(title=plan.get("title","空间摄影")+" · 洗图",views=[])
    for c,f in shots:
        info,_=inspect_image(f)
        try:
            image=Path(os.path.relpath(f.resolve(),dest.parent.resolve())).as_posix()
        except ValueError:
            image=f.resolve().as_posix()
        row=dict(id=c["id"],label=c.get("label",c["id"]),image=image,**info,
                 type="",style="",checks=[dict(location="",issue="",action="")],
                 variants=[dict(id=k,label=v,reason="",prompt="") for k,v in
                           [("clear","晴日基准"),("autumn","自然秋色"),("mood","推荐氛围")]],toggles=[])
        if c.get("lens"):
            row["lens_mm"]=c["lens"]
        data["views"].append(row)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x",encoding="utf8") as f:
        f.write(dump(data)+"\n")
    print(f"共 {len(shots)} 张原图。由 Agent 逐张看图，填写机位、排查与英文提示词。",dest)


def copy_image(src,folder,stem,expected=None):
    info,suffix=inspect_image(src)
    check(expected is None or expected==info["sha256"],f"{src.name} 与检查时版本不同，请重新看图并更新记录。")
    target=folder/(stem+suffix)
    shutil.copyfile(src,target)
    check(digest(target)==info["sha256"],"复制期间图片发生变化。")
    info["image"]=folder.name+"/"+target.name
    return info


def prepare_variant(item,kind,base,folder,image):
    key=slug(field(item,"id"))
    body=field(item,"prompt")
    check(re.search("[a-zA-Z]{3,}",body) and not re.search(r"\[.{1,110}?\]|\{\{.+?\}\}|\x60{3}",body),
          "请填入可独立使用的英文提示词，去掉占位符和代码围栏。")
    if kind=="topdown":
        count=len(re.findall(r"[.?!]+(?=\s|$)",body))
        check(8<=count<=10,f"正射顶视图应为 8–10 个完整英文句子，检测到 {count} 句。")
    sha=hashlib.sha256(body.encode()).hexdigest()
    txt=folder/(key+".txt")
    txt.write_bytes(body.encode("utf8"))
    row=dict(id=key,label=field(item,"label"),reason=field(item,"reason"),prompt=body,
             prompt_sha256=sha,file=folder.name+"/"+txt.name,result=None)
    proof=item.get("result")
    if proof is not None:
        f=base/field(proof,"image")
        check(proof.get("source_sha256",image["sha256"])==image["sha256"] and proof.get("prompt_sha256",sha)==sha,
              "该结果的原图或提示词已改变，请移除旧结果并从原图重新复核。")
        r=copy_image(f,folder,key+"-ai",proof.get("sha256"))
        verdict=proof.get("verdict","待复核")
        check(verdict in ("待复核","通过","退回"),"AI 图状态只能用待复核、通过或退回。")
        note=str(proof.get("note") or "").strip()
        if verdict!="待复核":
            check(note,"请记录实际复看结论。")
        if verdict=="通过":
            check(proof.get("sha256")==r["sha256"] and proof.get("source_sha256")==image["sha256"]
                  and proof.get("prompt_sha256")==sha,"请按实际复看的原图、提示词和成图核对三份摘要。")
            check(abs(r["height"]*image["width"]-r["width"]*image["height"])<=max(image["width"],image["height"]),
                  "成图比例已改变，请核实裁切，不能直接拉伸。")
        r.update(verdict=verdict,note=note,source_sha256=image["sha256"],prompt_sha256=sha)
        row["result"]=r
    return row


def prepare(data,base,work):
    def unique(rows):
        check(isinstance(rows,list) and rows,"请至少选择一个机位或一套提示词。")
        keys=[slug(field(r,"id")).lower() for r in rows]
        check(len(keys)==len(set(keys)),"请给每个机位和同机位各套提示词分配唯一 ID。")
    shots=data.get("views")
    unique(shots)
    output=dict(title=field(data,"title"),views=[])
    for s in shots:
        key=field(s,"id")
        folder=work/key
        folder.mkdir()
        kind=field(s,"type")
        check(kind in TYPES,"可选机位 "+", ".join(TYPES))
        image=copy_image(base/field(s,"image"),folder,"source",field(s,"sha256"))
        obs=s.get("checks")
        check(isinstance(obs,list) and obs,f"{key} 需要先看图，填写观察与处理。")
        checks=[{k:field(c,k) for k in ("location","issue","action")} for c in obs]
        options=s.get("toggles",[])
        check(isinstance(options,list) and all(isinstance(x,str) and x.strip() for x in options),"微调句用列表。")
        rows=s.get("variants")
        unique(rows)
        output["views"].append(dict(id=key,label=field(s,"label"),type=TYPES[kind],view_type=kind,
                style=str(s.get("style","")),checks=checks,**image,settings=s.get("settings") or SETTINGS,
                variants=[prepare_variant(item,kind,base,folder,image) for item in rows],toggles=options))
    sources={s["sha256"] for s in output["views"]}
    proofs=[r["result"]["sha256"] for s in output["views"] for r in s["variants"] if r["result"]]
    check(not sources.intersection(proofs) and len(proofs)==len(set(proofs)),
          "请勿将原图或同一张 AI 图重复用作不同场景的成片。")
    return output


def markdown(data):
    def cell(s):
        return s.replace("|",r"\|").replace("\n"," ")
    out=["# "+data["title"],"各套从原始渲染开始。AI 图只用于表现，尺寸和位置查 CAD 与原生模型。"]
    for v in data["views"]:
        out.extend(["## "+v["label"]+" · "+v["type"],f'![原始渲染]({v["image"]})',
                    f'{v["width"]} × {v["height"]} px · {v["ratio"]}　{v["settings"]}',
                    "位置 | 画面观察 | 处理\n---|---|---\n"+"\n".join(
                        " | ".join(cell(c[k]) for k in ("location","issue","action")) for c in v["checks"])])
        for item in v["variants"]:
            out.extend(["### "+item["label"],item["reason"],"~~~text\n"+item["prompt"]+"\n~~~"])
            r=item["result"]
            if r:
                out.append(f'![AI 洗图]({r["image"]})\n\nAI 表现图 · {r["verdict"]}　{r["note"]}')
        if v["toggles"]:
            out.extend(["### 按问题追加",*["- "+s for s in v["toggles"]]])
    return "\n\n".join(out)+"\n"


def package(src,dest):
    check(not dest.exists(),"请指定全新的交付目录，保留上一轮。")
    src=src.resolve()
    dest.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".wash-") as container:
        work=Path(container)/"output"
        work.mkdir()
        report=prepare(read(src),src.parent,work)
        (work/"prompts.md").write_text(markdown(report),encoding="utf8")
        (work/"manifest.json").write_text(dump(report)+"\n",encoding="utf8")
        template=(Path(__file__).resolve().parents[1]/"assets/wash.html").read_text("utf8")
        payload=dump(report).replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
        check(template.count("__WASH_DATA__")==1,"请检查洗图页面模板。")
        (work/"index.html").write_text(template.replace("__WASH_DATA__",payload),encoding="utf8")
        check(not dest.exists(),"输出目录已存在。")
        work.rename(dest)
    variants=[m for s in report["views"] for m in s["variants"]]
    print(f'{len(report["views"])} 个机位，{len(variants)} 套提示词，{sum(m["result"] is not None for m in variants)} 张 AI 图。',dest/"index.html")
