# 同一底图上的方案比选

用户说「换个摆法」「多给两套」「想兼顾办公和休息」时使用。先锁定必须保留的东西，再提出有实际差别的方案。室内可以比较床头朝向与桌面大小，院子可以比较餐位与坐凳位置，公园可以比较不同的观景座位。先明确每套能改善什么，会牺牲什么。

## 准备一次比选

1. 按[空间规划](space-planning.md)建立一份可追溯的方案。把要求写成[可量的目标](design-standards.md)，包括不参加排序但需要展示的读数。不同方案共用墙体、门窗、场界、路径、操作包络规则和目标。需要换路网或改造墙体时另做一组底图，分别核验。
2. 在 `locked` 填入所有确定不动的家具、厨卫设备及室外物件的 ID。对象本身的 `retained` 或 `locked` 为真时也禁止调整。坐标与实际对象逐一核对，不能靠删家具或降低限值通过。
3. 编写 study.json。下例以已有 desk-work 和 coffee-main 的室内方案为前提。其 brief.targets 包含对应的「书桌宽度」和「沙发与茶几间距」，书桌允许换规格。未授权时不改现有实物。用项目的实际 ID、偏好和坐标替换示意值。

```json
{
  "title": "窗边工作区怎么布置",
  "intro": "优先放下长桌。510 毫米为本轮取物距离的试排偏好。",
  "locked": ["sink-window"],
  "priorities": [
    {"label": "书桌宽度", "prefer": "max"},
    {"label": "沙发与茶几间距", "prefer": "near", "value": 510}
  ],
  "choices": [
    {"title": "现状"},
    {"title": "加长桌面", "note": "靠窗增大工作面，检查退椅和取物空间。",
     "changes": {"desk-work": {"asset":"desk-1800", "at":[900,3740], "label":"窗侧长桌"}},
     "search": {"ids":["coffee-main"], "offsets_mm":[[0,0],[-50,0],[50,0]]}}
  ]
}
```

- 每个 choice 从原始基准独立开始。`changes` 以既有物件 ID 为键，支持 at、angle、label、同类 [asset](asset-library.md)，或室内 size 和矩形室外物件的 size_mm、height_mm。换规格时同步检查操作区及配套椅子。需要比较配色可额外写 style。
- `search` 是可选的有限平移试排。在 changes 之后对 ids 整组施加同一组世界坐标偏移，每次均从修改后的位置开始。要包含原位，写 [0,0]。每个位置都须独立通过几何与必达目标检查。
- `priorities` 从前到后比较，第一个不同的指标决定先后。max 取较大，min 取较小，near 按离 value 的距离比较。组内相同保留先尝试的位置，组间相同并列。没有明确偏好时省略 priorities 和 search，只并列展示。试排只比较给定候选，不宣称全局最优。

## 出图和复查

```text
python scripts/design.py work/方案.json work/比选 --compare work/study.json --sheet --model-data
```

需要时沿用 [运行指南](start.md) 的 --underlay、--base-dxf 或室内 --frame。打开 compare.html 核对差异、损失、未通过原因，逐套进入 review.html 检查原图叠合和实际使用动作。全部失败时保留记录，修正输入后用新目录再试。baseline.json、study.json 和 comparison.json 分别保留底图数据、试排要求和每次读数，原始底图另存。

在各 option-XX 目录按[建模](model.md)和[渲染](rendering.md)说明生成 model.skp、model.blend、styled.blend 或 overview.png。可选将构件目录输出到比选目录的 构件目录.html。最后执行以下命令刷新生成的比选页，页面只链接已存在的文件。刷新会重写 compare.html，若曾手改请先另存。刷新前确认模型确实来自对应版本。

```text
python scripts/compare_page.py work/比选
```

交付时把整个比选目录放在一起。对选中的方案继续修改，使用具体 option-XX 的 plan.json 和 [上一版目录](start.md#只改一处)。

## 庭院方案如何比较

在同一底图的 choices 里给出各自的 `garden`。只写需要替换的字段，列表必须提供替换后的完整内容。可选 surfaces、routes、stops、objects、landscape、title、assumptions。场界、保护区、入口、坡面和门扇保持基准。保留旧对象的 ID、属性和位置。锁定物件不允许在整表替换时被删掉。检查新增空白地表，改路后同步更新 stops、座位接驳和维护站位。无需让普通用户写 JSON。

Agent 可以从两份已校验的同场地数据抽取上述字段，把每份的设计意图写入 note。下例仅示意如何准备比选文件，base 与 option 分别为已读入的完整计划。使用 [运行入口](start.md) 传入相同基准和 --compare，保留原有室内。场地之外或只改墙体的不同底图分开验算。

```python
fields = ("surfaces", "routes", "stops", "objects", "landscape", "title", "assumptions")
def garden_part(plan):
    yard = plan.get("courtyard", plan)
    return {k: yard[k] for k in fields if k in yard}

study = {"choices": [
    {"title": "保留现状铺地", "garden": garden_part(base)},
    {"title": "扩大种植与停留区", "garden": garden_part(option)}
]}
```

先分别检查保留项、开门、同时退椅、植物成株与支路终点。再读 comparison.json 的 garden_layouts 和各自 garden.html。工具按地表、游线、植物、景物和围合的几何区别计数，单纯挪家具不增加庭院数量。几厘米的坐标变化也可能计为不同，仍要由设计者说明对观看和使用的真实影响。没有明确用户优先顺序时并列展示。

只改上一版时直接运行 --previous。比选和局部续改是两条入口，保持一份共同的输入依据。
