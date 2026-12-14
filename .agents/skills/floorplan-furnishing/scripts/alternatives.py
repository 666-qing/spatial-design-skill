"""Evaluate the same brief over explicit alternatives and finite translation grids."""
from copy import copy,deepcopy
import json
import math
from pathlib import Path
import shutil
import uuid

from catalog import resolve_assets
from layout_checks import require


def finite(x):
    return type(x) in (int,float) and math.isfinite(x)


def coordinates(point):
    require(isinstance(point,list) and len(point)==2 and all(map(finite,point)),
            "位移和坐标使用两个有限毫米数。")
    return point


def update(row, delta, outdoor, locked):
    key=row["id"]
    require(key not in locked and not row.get("retained") and not row.get("locked"),
            f"保留项不可调整 {key}")
    sizes={"size_mm","height_mm"} if outdoor else {"size"}
    allow={"at","angle","asset","label"} | sizes
    require(isinstance(delta,dict) and set(delta)<=allow,f"{key} 只能调整位置、角度、选型、名称和尺寸。")
    if outdoor and "size_mm" in delta:
        require("size_mm" in row, f"{key} 采用半径定位，不能修改矩形尺寸。")
    for field, count in (("size",3),("size_mm",2)):
        if field in delta:
            size=delta[field]
            require(isinstance(size,list) and len(size)==count and all(finite(x) and x>0 for x in size),
                    f"{key} 的 {field} 须含 {count} 个正数。")
    if "height_mm" in delta:
        h=delta["height_mm"]
        require(finite(h) and h>0, f"{key} 的高度须为正数。")
    if "asset" in delta:
        require(not sizes.intersection(delta),"选型和自填尺寸请二选一。")
        for field in sizes:
            row.pop(field,None)
    elif sizes.intersection(delta):
        row.pop("asset",None)
    if "at" in delta:
        coordinates(delta["at"])
    if "angle" in delta:
        require(finite(delta["angle"]),"旋转角度须为有限数字。")
    row.update(delta)


def variant(base,choice,locked,ids,shift):
    candidate=deepcopy(base)
    if "garden" in choice:
        garden=choice["garden"]
        old=base.get("courtyard",base)
        yard=candidate.get("courtyard",candidate)
        require("boundary" in yard and isinstance(garden,dict) and garden
                and set(garden)<={"surfaces","routes","stops","objects","landscape","title","assumptions"},
                "庭院比选须沿用同一场界、地形、保护区和出入口。")
        yard.update(deepcopy(garden))
        yard.setdefault("landscape",{})
        require(isinstance(yard["landscape"],dict),"请保留庭院核对数据。")
        from garden_check import _changes,_areas
        _changes(yard,old,_areas(yard))
        now={x["id"]:x for x in yard["objects"]}
        for item in old["objects"]:
            if item["id"] in locked:
                require(now.get(item["id"])==item,f'保留项不可调整 {item["id"]}')
        unfilled=_areas(yard)["unassigned_m2"]
        require(unfilled<=_areas(old)["unassigned_m2"]+.0001,"改版增加了未交代的空白地表。")
    rows={}
    for outside,features in [(False,candidate.get("items",[])),(True,candidate.get("courtyard",candidate).get("objects",[]))]:
        for obj in features:
            require(obj["id"] not in rows,f'对象重名 {obj["id"]}')
            rows[obj["id"]]=(obj,outside)
    edits=choice.get("changes",{})
    require(isinstance(edits,dict) and (set(edits)|set(ids))<=set(rows),"请检查修改对象的 ID。")
    for key,delta in edits.items():
        row,outside=rows[key]
        update(row,delta,outside,locked)
    for key in ids:
        row,outside=rows[key]
        update(row,{"at":[a+b for a,b in zip(row["at"],shift)]},outside,locked)
    if "style" in choice:
        candidate["style"]=choice["style"]
    candidate["title"]=choice["title"]
    if choice.get("note"):
        candidate["assumptions"]=[choice["note"],*candidate.get("assumptions",[])]
    return candidate


def ordered_metrics(spec,base):
    targets=base.get("brief",{}).get("targets",[])
    labels=[t.get("label") for t in targets]
    require(all(isinstance(k,str) and k.strip() for k in labels) and len(labels)==len(set(labels)),
            "比较方案请给每项目标写一个不重复的 label。")
    order=spec.get("priorities",[])
    require(isinstance(order,list),"priorities 应为有顺序的列表。")
    for rule in order:
        require(rule["label"] in labels and rule["prefer"] in ("max","min","near"),"优先项目标不存在或比较方向无效。")
        if rule["prefer"]=="near":
            require(finite(rule.get("value")),"near 需要给出期望值 value。")
    return order


def rank(metrics,order):
    values={r["label"]:r["value"] for r in metrics}
    result=[]
    for rule in order:
        value=values[rule["label"]]
        kind=rule["prefer"]
        result.append(-value if kind=="max" else value if kind=="min" else abs(value-rule["value"]))
    return tuple(result)


def object_states(plan):
    return {ob["id"]:ob for rows in (plan.get("items",[]),plan.get("courtyard",plan).get("objects",[]))
            for ob in rows}


def compare(args,prepared,spec,generate):
    from compare_page import write_page
    plan,source,previous=prepared
    resolve_assets(plan)
    base=object_states(plan)
    blocked=set(spec.get("locked",[]))
    require(blocked<=base.keys(),"保留清单含未知对象。")
    require(set(spec)<={"title","intro","locked","priorities","choices"},"比选文件中含不支持的字段。")
    order=ordered_metrics(spec,plan)
    choices=spec["choices"]
    require(isinstance(choices,list) and len(choices)>=2,"至少提供两套方案。")
    names=[v["title"] for v in choices]
    require(len(set(names))==len(names) and all(isinstance(v,str) and v.strip() for v in names),"每套方案用不同的名称。")
    require(not args.out.exists(),"请为比选结果另选一个新目录。")
    data=dict(title=spec.get("title","空间方案比选"),intro=spec.get("intro",""),priorities=order,
              locked=sorted(blocked),options=[],preferred=[])
    data["labels"]={"site":"场地"}
    for group in ("rooms","keepouts","items","objects"):
        for obj in plan.get(group,[]):
            fallback="预留区 "+obj["id"] if group=="keepouts" else obj["id"]
            data["labels"][obj["id"]]=obj.get("label",fallback)
    for key,obj in base.items():
        data["labels"][key]=obj.get("label",key)
    work=args.out.parent/(".compare-"+uuid.uuid4().hex)
    work.mkdir(parents=True)
    try:
        for n,choice in enumerate(choices,1):
            require(set(choice)<={"title","note","changes","style","search","garden"},"方案字段请对照比选指南。")
            name=f"option-{n:02d}"
            result=dict(name=name,title=choice["title"],note=choice.get("note",""),trials=[],status="rejected")
            grid=choice.get("search")
            ids,shifts=[],[[0,0]]
            if grid is not None:
                ids,shifts=grid["ids"],grid["offsets_mm"]
                require(ids and isinstance(ids,list) and len(set(ids))==len(ids) and
                        isinstance(shifts,list) and shifts,"搜索组需要对象 ID 和偏移列表。")
                require(order,"搜索位移时请给出至少一个优化目标。")
            best=None
            for shift in shifts:
                coordinates(shift)
                attempt=dict(offset_mm=shift)
                result["trials"].append(attempt)
                trial=copy(args)
                trial.out=work/(".trial-"+uuid.uuid4().hex)
                try:
                    candidate=variant(plan,choice,blocked,ids,shift)
                    report,manifest=generate(trial,(candidate,source,previous))
                except ValueError as exc:
                    attempt.update(accepted=False,reason=str(exc))
                    continue
                metrics=report["program"]["targets"]
                score=rank(metrics,order)
                attempt.update(accepted=True,values=[metric["value"] for metric in metrics])
                if best is None or score<best:
                    best=score
                    if (work/name).exists():
                        shutil.rmtree(work/name)
                    trial.out.rename(work/name)
                    changes={k:obj["label"] if "label" in obj else k for k,obj in object_states(candidate).items() if obj!=base.get(k)}
                    for k in base.keys()-object_states(candidate).keys():
                        changes[k]="移除 "+base[k].get("label",k)
                    if "garden" in report:
                        result["garden"]={k:report["garden"][k] for k in ("hard_m2","soft_m2","gravel_m2","water_m2")}
                    result.update(status="accepted",folder=name,labels=changes,targets=metrics,
                                  shift_mm=shift,search_ids=ids,palette=report.get("palette"),
                                  drawing=manifest["drawing"],sheet="sheet" in report)
                else:
                    shutil.rmtree(trial.out)
            data["options"].append(result)
        valid=[v for v in data["options"] if v["status"]=="accepted"]
        if len(valid)>1 and ("courtyard" in plan or plan["scenario"]!="interior"):
            from garden_check import _features
            def garden_signature(item):
                obj=json.loads((work/item["folder"]/"plan.json").read_text("utf8"))
                features=_features(obj.get("courtyard",obj),True)
                return sorted(v for v in features.values() if v[0]!="家具")
            signatures=[garden_signature(item) for item in valid]
            count=sum(s not in signatures[:i] for i,s in enumerate(signatures))
            data["garden_layouts"]=count
            if count==1:
                data["intro"]+=" 本次共用同一套场地分区、游线与种植布置。"
            else:
                data["intro"]+=f" 通过检查的方案包含 {count} 种场地布置，请分别查看各版庭院。"
        if order and valid:
            best=min(rank(x["targets"],order) for x in valid)
            data["preferred"]=[x["name"] for x in valid if rank(x["targets"],order)==best]
        for filename,info in (("comparison.json",data),("study.json",spec),("baseline.json",plan)):
            (work/filename).write_text(json.dumps(info,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf8")
        write_page(work,data)
        require(not args.out.exists(),"目标目录已存在。")
        work.rename(args.out)
    except BaseException:
        shutil.rmtree(work,ignore_errors=True)
        raise
    print(f"通过 {len(valid)}/{len(choices)} 套。",args.out/"compare.html")
    if not valid:
        raise ValueError("没有方案通过检查。请按 compare.html 中的原因调整原方案。")
