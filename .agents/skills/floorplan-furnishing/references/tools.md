# 方案字段与诊断

从[运行入口](start.md)开始。这里给 Agent 查字段。已有方案按原 ID 局部更新，新方案先整理使用需求和几何关系，再选择最接近的样例。各场景字段都以随包 JSON 为可运行示范。

## 通用约定

| 字段 | 语义 |
|---|---|
| scenario / units | 取 interior、courtyard 或 landscape。units 固定为 mm。点按 [x,y]，高程和长宽用毫米。角度从 +X 轴逆时针为正 |
| title / assumptions | 核对页标题与面向使用者的设计依据，列出关键尺寸来源、建议值、尚待复核项。各对象可用 label 作为人读名称 |
| id / polygon | 构件 ID 在一次委托的多个版本中保持稳定。polygon 为依序的顶点数组，脚本闭合轮廓。使用简单无内孔多边形，洞口以独立分片表达 |
| registration | 可选的原图像素与 CAD 毫米对应关系。仅给出 `--underlay` 时使用，见[原图叠合](input.md#原图叠合) |
| base_controls | 只在套入现有 DXF 时使用。至少两处不同控制点，每个填 handle、vertex（从 0 起）、xy，可设 tolerance_mm。须从独立确认的对应点取坐标。默认误差限 0.1 mm 用于坐标回读 |
| opening_review | count 是已识别门扇总数，basis 是依据。确认无门扇时写 0 和原因。若可单独提取源图门弧，在 arc_layers 列出图层，并逐门标明 arc_handle。原生弧匹配能检验圆心、半径和扫角。否则由 Agent 对门逐项核对 |

可用 `--inspect` 提取原图控制点与弧候选。尤其注意块内门、推拉门以及带橱柜弧线的混合层。只有原图与方案空间关系本身经过核对，控制点检查才有价值。

## 室内 · [完整输入](../assets/studio.json)

| 字段 | 填写方法 |
|---|---|
| rooms | id、polygon、required（待新增种类及最低数量）。净边界取完成面。已有家具另列为保留物，避免重复计数 |
| shell | 构件 id、polygon、底标高 z、高度 height。role 取 wall、opening 或 fixed。plan 控制框架轮廓输出，平面构件默认 obstacle 为真。板、窗台、门楣与玻璃按实际标高分件 |
| wall_review | faces 是预期墙带闭合面数，先从设计几何确定。有底图时指定 base_layers。以原墙轮廓建模时开启 compare_base_footprint 比对双向边界覆盖，footprint_tolerance_mm 默认 0.5 |
| doors | 每扇平开门的 id、hinge、width、关闭位置 angle、有符号 sweep。开启 opening_review.check_wall_sweep 可查门扇与已建墙体或固定物相交。给出 leaf_mm、height_mm 和 z 可生成打开的门板。其他门型另画实际使用范围 |
| keepouts | 各项填 id、polygon。包括已有家具、设备检修范围、要求留出的通道。脚本对已列区域检查避让；连续可达性由 Agent 走完整条路径复量 |
| items | 每件填 id、room、kind、at、size、angle。size 为局部宽、深、高；at 是旋转前左下角。局部 +Y 为背面。桌椅用 faces 关联目标 ID，可设 max_edge_gap_mm |
| items[].clearances | 可给多个操作带，每项含 side（front、back、left、right）和 depth_mm。需同时使用的操作带赋同一 state，重叠时要求重新排布。分时共用的空间在说明中写明 |

家具输入示例（节选，需引用已存在的房间和桌子）：

```json
{"id":"work-chair","kind":"chair","room":"studio","at":[3140,3900],"size":[500,530,850],"angle":180,"faces":"desk-3","max_edge_gap_mm":200,"clearances":[{"side":"back","depth_mm":350,"state":"work"}]}
```

脚本复查同层投影，按件写图块、按房间清点。桌下收纳、台面叠放和吊柜等需额外结合高度判断。未内置的家具种类先以实际尺寸包络表达，深化再换产品图块。

## 庭院与景观 · [庭院](../assets/courtyard.json) / [公园](../assets/pocket-park.json)

| 字段 | 填写方法 |
|---|---|
| boundary / entries / stops | 场界顶点数组；entries 为入口名到边界点的映射，stops 为停留或养护节点名到内部点的映射。交汇处拆段并复用节点名 |
| grade / levels | grade 的 origin 为 [x,y,z]，rise_per_mm 为两个方向的高程增量比，basis 记数据来源；levels 以 id、at 给出核对点。仅覆盖单一坡面 |
| routes | id、from、to、points、clear_width_mm。折线两端必须对准相应节点。max_grade 和 max_cross_grade 可分别指定纵、横坡目标（0.02 表示 2%）。报告是经测试的通行带宽度 |
| gates | 与平开门相同，另填 entry 关联入口。leaf_thickness_mm 可给打开门扇厚度。核对门线位置、实际净宽与开门后的通行带 |
| surfaces | id、kind、polygon、thickness_mm。kind 取 paving、deck、planting、lawn、water；水面另给 water_level_mm。独立分区应可成面。保护区内只有明确无扰动的保留表面才设 disturbs_roots 为 false |
| objects | at 是**中心**。乔木 tree、灌木 shrub、灯 light、石 rock 取 radius_mm；bench、chair、table 取 size_mm 宽深与 angle。均给 height_mm。树另给 trunk_radius_mm。保留树设 retained 和 protection_radius_mm；其他保护区用 protected 的 id 和 polygon |
| objects 的使用条件 | 餐椅可用 faces、max_edge_gap_mm 和 pullback_mm。按同时退椅检查，操作范围须在可用地面内。坐凳须给 service_route、access_width_mm、max_access_gap_mm 描述座位接驳带，其他物件可用同一组字段核对接近空间 |
| drains | id、points、outlet。沿有证据的坡面从高到低。排水方向检查只覆盖指定点列，排水能力与最终出口需另外确认 |

室内与庭院需要共用一张图及一个模型时，见[室内外连接字段](connected.md)。

## 断线与成面

先取一个图幅、一个标高、同类边界。图层名按自己的 CAD 替换。第一条检查近接点，第二条按已知墙带面数执行严格验收。只想看诊断时去掉 --expect-faces。

```text
python scripts/find_near_gaps.py assets/cedar-studio.dxf --layer ExistingShell --within-mm 2.1
python scripts/wall_topology.py assets/cedar-studio.dxf --layer ExistingShell --expect-faces 2
```

近接点工具按真实直线、圆弧和多段线 bulge 算距离。一条缝可能从两端各报一次。半径 2.1 mm 是找 2 mm 错位的示例。成面工具按 chord-mm 可调的弦误差离散曲线，检查闭合面、切边、悬线、无效环、重合长度和跳过项。切线接点另按原弧复核。未展开的块和不支持的对象先在分析副本处理。按[修线方法](layout-cad.md)确认真实洞口、修订源节点、复查输出。

## 遇到问题

- **底图不匹配**　确认单位、图幅偏移、镜像和坐标原点。对着真实墙角或场界修订坐标，复量另一方向。
- **门弧计数冲突**　检查是否选了柜门所在图层，或漏掉块内门。高度不明的门头先标为方案值。
- **家具、操作带或通道冲突**　按错误中的对象 ID 定位，先改可移动项。确实装不下时列出差多少以及哪两项互斥，请用户做具体取舍。
- **游路断开或坡度超目标**　对照端点名、整条通行带、路面拼接、门柱与坡向；回到路径或铺装修订。
- **上一版被手工改过**　检查原件与手改件的差异，在方案源中合并，重建新的起始版本。保留用户添加的必要细部。
